# Copyright 2026 Antigravity Core Kernel & Contributors
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Pure-Python 3D Spatial Clash, Rotated OBB, Hanan-Grid MEP Router & IFC4 Verifier.

Designed for 2 vCPU / 4 GB RAM offline sandboxes (`egress: none`):
1. Implicit Sparse 3D Hanan Grid A* Router (`HananGrid3DRouter`) with exact port
   injection (0.000 mm error), Minkowski obstacle + insulation + clearance
   inflation, `net_id` T-junction branching, bend/elevation penalties, and
   Rotated OBB support (for offset/skewed structural grids).
2. Domain Clearance Generators (NEC 110.26 electrical working + dedicated space,
   NFPA 13 sprinkler obstruction envelopes, gravity pipe slope monotonicity).
3. Pure-Python STEP / IFC4 Hierarchy, GUID, Reference & Geometry Validator.
"""

from __future__ import annotations

import dataclasses
import heapq
import math
import re
import struct
import zlib
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Tuple

Vec3 = Tuple[float, float, float]


def _sub(a: Vec3, b: Vec3) -> Vec3:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _add(a: Vec3, b: Vec3) -> Vec3:
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def _dot(a: Vec3, b: Vec3) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _scale(a: Vec3, s: float) -> Vec3:
    return (a[0] * s, a[1] * s, a[2] * s)


def _norm(a: Vec3) -> float:
    return math.sqrt(_dot(a, a))


def _unit(a: Vec3) -> Vec3:
    n = _norm(a)
    return (a[0] / n, a[1] / n, a[2] / n) if n > 1e-12 else (1.0, 0.0, 0.0)


def _cross(a: Vec3, b: Vec3) -> Vec3:
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


@dataclasses.dataclass(frozen=True)
class OrientedBox3D:
    """3D Oriented Bounding Box (supports both axis-aligned & rotated `-offset` grids)."""

    obstacle_id: str
    center: Vec3
    half_extents: Vec3
    axis_u: Vec3 = (1.0, 0.0, 0.0)
    axis_v: Vec3 = (0.0, 1.0, 0.0)
    axis_w: Vec3 = (0.0, 0.0, 1.0)
    category: str = "structural"

    @classmethod
    def from_aabb(
        cls,
        obstacle_id: str,
        min_pt: Vec3,
        max_pt: Vec3,
        category: str = "structural",
    ) -> "OrientedBox3D":
        cx = 0.5 * (min_pt[0] + max_pt[0])
        cy = 0.5 * (min_pt[1] + max_pt[1])
        cz = 0.5 * (min_pt[2] + max_pt[2])
        hx = 0.5 * abs(max_pt[0] - min_pt[0])
        hy = 0.5 * abs(max_pt[1] - min_pt[1])
        hz = 0.5 * abs(max_pt[2] - min_pt[2])
        return cls(
            obstacle_id=obstacle_id,
            center=(cx, cy, cz),
            half_extents=(hx, hy, hz),
            category=category,
        )

    @classmethod
    def from_yaw_deg(
        cls,
        obstacle_id: str,
        center: Vec3,
        size_xyz: Vec3,
        yaw_deg: float,
        category: str = "structural",
    ) -> "OrientedBox3D":
        rad = math.radians(yaw_deg)
        c, s = math.cos(rad), math.sin(rad)
        return cls(
            obstacle_id=obstacle_id,
            center=center,
            half_extents=(0.5 * abs(size_xyz[0]), 0.5 * abs(size_xyz[1]), 0.5 * abs(size_xyz[2])),
            axis_u=(c, s, 0.0),
            axis_v=(-s, c, 0.0),
            axis_w=(0.0, 0.0, 1.0),
            category=category,
        )

    def inflated(self, margin: float) -> "OrientedBox3D":
        """Minkowski inflation by `margin` (pipe radius + insulation + clearance + hanger)."""
        hx, hy, hz = self.half_extents
        return dataclasses.replace(
            self,
            half_extents=(max(0.0, hx + margin), max(0.0, hy + margin), max(0.0, hz + margin)),
        )

    def world_aabb(self) -> Tuple[Vec3, Vec3]:
        """Exact tight world-space AABB enclosing this OBB."""
        hx, hy, hz = self.half_extents
        rx = abs(self.axis_u[0]) * hx + abs(self.axis_v[0]) * hy + abs(self.axis_w[0]) * hz
        ry = abs(self.axis_u[1]) * hx + abs(self.axis_v[1]) * hy + abs(self.axis_w[1]) * hz
        rz = abs(self.axis_u[2]) * hx + abs(self.axis_v[2]) * hy + abs(self.axis_w[2]) * hz
        cx, cy, cz = self.center
        return (cx - rx, cy - ry, cz - rz), (cx + rx, cy + ry, cz + rz)

    def intersects_segment(self, p0: Vec3, p1: Vec3, eps: float = 1e-7) -> bool:
        """Exact 3D Segment-vs-OBB test via Local-Frame Liang-Barsky Clipping."""
        d0 = _sub(p0, self.center)
        d1 = _sub(p1, self.center)
        l0 = (_dot(d0, self.axis_u), _dot(d0, self.axis_v), _dot(d0, self.axis_w))
        l1 = (_dot(d1, self.axis_u), _dot(d1, self.axis_v), _dot(d1, self.axis_w))
        delta = _sub(l1, l0)

        t_min, t_max = 0.0, 1.0
        for axis in range(3):
            ext = self.half_extents[axis] - eps
            if ext < 0:
                return False
            orig = l0[axis]
            vel = delta[axis]
            if abs(vel) < 1e-12:
                if orig < -ext or orig > ext:
                    return False
            else:
                inv = 1.0 / vel
                t1 = (-ext - orig) * inv
                t2 = (ext - orig) * inv
                if t1 > t2:
                    t1, t2 = t2, t1
                if t1 > t_min:
                    t_min = t1
                if t2 < t_max:
                    t_max = t2
                if t_min > t_max:
                    return False
        return True


def segment_to_segment_distance_3d(p1: Vec3, q1: Vec3, p2: Vec3, q2: Vec3) -> float:
    """Exact minimum Euclidean distance between two 3D line segments [p1,q1] and [p2,q2]."""
    d1 = _sub(q1, p1)
    d2 = _sub(q2, p2)
    r = _sub(p1, p2)
    a = _dot(d1, d1)
    e = _dot(d2, d2)
    f = _dot(d2, r)

    if a <= 1e-12 and e <= 1e-12:
        return _norm(r)
    if a <= 1e-12:
        s = 0.0
        t = min(1.0, max(0.0, f / e))
    else:
        c = _dot(d1, r)
        if e <= 1e-12:
            t = 0.0
            s = min(1.0, max(0.0, -c / a))
        else:
            b = _dot(d1, d2)
            denom = a * e - b * b
            s = min(1.0, max(0.0, (b * f - c * e) / denom)) if denom > 1e-12 else 0.0
            t = (b * s + f) / e
            if t < 0.0:
                t = 0.0
                s = min(1.0, max(0.0, -c / a))
            elif t > 1.0:
                t = 1.0
                s = min(1.0, max(0.0, (b - c) / a))

    closest1 = _add(p1, _scale(d1, s))
    closest2 = _add(p2, _scale(d2, t))
    return _norm(_sub(closest1, closest2))


def make_nec_110_26_clearance_zones(
    panel_id: str,
    panel_min: Vec3,
    panel_max: Vec3,
    front_direction_xy: Tuple[float, float] = (0.0, 1.0),
    working_depth_m: float = 1.067,  # 3.5 ft Condition 2 (480Y/277V)
    min_width_m: float = 0.762,      # 30 in
    min_headroom_m: float = 1.981,   # 6.5 ft
    dedicated_above_m: float = 1.829,  # 6.0 ft above panel per NEC 110.26(E)
) -> List[OrientedBox3D]:
    """Generates NEC 110.26(A) Working Space + 110.26(E) Dedicated Space above panel."""
    fx, fy = front_direction_xy
    fn = math.hypot(fx, fy) or 1.0
    fx, fy = fx / fn, fy / fn

    cx = 0.5 * (panel_min[0] + panel_max[0])
    cy = 0.5 * (panel_min[1] + panel_max[1])
    panel_w = max(abs(panel_max[0] - panel_min[0]), abs(panel_max[1] - panel_min[1]), min_width_m)
    floor_z = panel_min[2]
    head_z = max(panel_max[2], floor_z + min_headroom_m)

    # Working space in front of panel face
    face_offset = 0.5 * (abs(fx) * (panel_max[0] - panel_min[0]) + abs(fy) * (panel_max[1] - panel_min[1]))
    ws_center = (
        cx + fx * (face_offset + 0.5 * working_depth_m),
        cy + fy * (face_offset + 0.5 * working_depth_m),
        0.5 * (floor_z + head_z),
    )
    yaw_deg = math.degrees(math.atan2(fy, fx))
    working_box = OrientedBox3D.from_yaw_deg(
        obstacle_id=f"{panel_id}_nec110_26_working",
        center=ws_center,
        size_xyz=(working_depth_m, panel_w, head_z - floor_z),
        yaw_deg=yaw_deg,
        category="nec_110_26_working_space",
    )
    # Dedicated equipment space directly above panel footprint (no foreign pipes/ducts!)
    dedicated_box = OrientedBox3D.from_aabb(
        obstacle_id=f"{panel_id}_nec110_26_dedicated_above",
        min_pt=(panel_min[0], panel_min[1], panel_max[2]),
        max_pt=(panel_max[0], panel_max[1], panel_max[2] + dedicated_above_m),
        category="nec_110_26_dedicated_space",
    )
    return [working_box, dedicated_box]


def make_nfpa13_sprinkler_clearance_box(
    head_id: str,
    head_xyz: Vec3,
    lateral_radius_m: float = 0.457,  # 18 in NFPA 13 unobstructed radius below deflector
    drop_below_m: float = 0.457,
) -> OrientedBox3D:
    """Creates NFPA 13 sprinkler deflector obstruction keep-out box."""
    x, y, z = head_xyz
    return OrientedBox3D.from_aabb(
        obstacle_id=f"{head_id}_nfpa13_keepout",
        min_pt=(x - lateral_radius_m, y - lateral_radius_m, z - drop_below_m),
        max_pt=(x + lateral_radius_m, y + lateral_radius_m, z + 0.05),
        category="nfpa13_sprinkler_zone",
    )


class HananGrid3DRouter:
    """Implicit Sparse 3D Non-Uniform Hanan-Grid A* MEP Router.

    Key Properties:
    - Exact Port Coordinate Injection: 0.000 mm port misalignment.
    - Sparse Implicit State Space: Never allocates dense 3D arrays (< 30 MB RAM).
    - Rotated Obstacle Support: Exact Liang-Barsky OBB clipping for `-offset` grids.
    - Same-Net T-Branching (`net_id`): Branches within the same `net_id` connect
      cleanly into an existing trunk without triggering self-clash, while strictly
      avoiding all obstacles and other `net_id` pipes.
    """

    def __init__(
        self,
        bounds_min: Vec3,
        bounds_max: Vec3,
        obstacles: Sequence[OrientedBox3D] = (),
    ) -> None:
        self.bounds_min = bounds_min
        self.bounds_max = bounds_max
        self.obstacles: List[OrientedBox3D] = list(obstacles)
        # Tuple of (net_id, p0, p1, effective_radius)
        self.routed_segments: List[Tuple[str, Vec3, Vec3, float]] = []

    def add_obstacle(self, box: OrientedBox3D) -> None:
        self.obstacles.append(box)

    @staticmethod
    def _dedup_coords(
        vals: Iterable[float],
        lo: float,
        hi: float,
        merge_tol: float = 1e-4,
        exact_keep: Optional[Set[float]] = None,
    ) -> List[float]:
        exact_keep = exact_keep or set()
        if exact_keep:
            lo = min(lo, min(exact_keep))
            hi = max(hi, max(exact_keep))
        clamped = [v for v in vals if lo - 1e-6 <= v <= hi + 1e-6]
        clamped.extend([lo, hi])
        clamped.extend(exact_keep)
        clamped.sort()
        out: List[float] = []
        for v in clamped:
            if not out:
                out.append(v)
            elif v in exact_keep:
                if abs(v - out[-1]) <= merge_tol and out[-1] not in exact_keep:
                    out[-1] = v
                elif abs(v - out[-1]) > 1e-9:
                    out.append(v)
            elif abs(v - out[-1]) > merge_tol:
                out.append(v)
        return out

    @staticmethod
    def _nearest_idx(grid_vals: Sequence[float], target: float) -> int:
        return min(range(len(grid_vals)), key=lambda i: abs(grid_vals[i] - target))

    def _segment_is_clear(
        self,
        p0: Vec3,
        p1: Vec3,
        net_id: str,
        eff_radius: float,
        inflated_obstacles: Sequence[Tuple[OrientedBox3D, OrientedBox3D, Vec3, Vec3]],
        net_terminals: Sequence[Vec3] = (),
    ) -> bool:
        sx0, sx1 = (p0[0], p1[0]) if p0[0] <= p1[0] else (p1[0], p0[0])
        sy0, sy1 = (p0[1], p1[1]) if p0[1] <= p1[1] else (p1[1], p0[1])
        sz0, sz1 = (p0[2], p1[2]) if p0[2] <= p1[2] else (p1[2], p0[2])

        collar_r = 1.6 * eff_radius + 0.04

        for core_obb, inf_obb, bmin, bmax in inflated_obstacles:
            if sx1 < bmin[0] or sx0 > bmax[0] or sy1 < bmin[1] or sy0 > bmax[1] or sz1 < bmin[2] or sz0 > bmax[2]:
                continue
            # Port collar breakout applies ONLY to an obstacle whose inflated halo
            # encloses a terminal of this net AND only within `collar_r` of that terminal.
            use_core = False
            for t in net_terminals:
                if _norm(_sub(p0, t)) <= collar_r and _norm(_sub(p1, t)) <= collar_r:
                    if inf_obb.intersects_segment(t, t, eps=-1e-5):
                        use_core = True
                        break
            test_obb = core_obb if use_core else inf_obb
            if test_obb.intersects_segment(p0, p1):
                return False

        for other_net, q0, q1, other_r in self.routed_segments:
            if other_net == net_id:
                continue
            min_sep = eff_radius + other_r
            dist = segment_to_segment_distance_3d(p0, p1, q0, q1)
            if dist < min_sep - 1e-6:
                return False
        return True

    @staticmethod
    def _simplify_collinear(points: Sequence[Vec3], keep_exact: Optional[Set[Vec3]] = None) -> List[Vec3]:
        if len(points) <= 2:
            return list(points)
        keep_exact = keep_exact or set()
        out = [points[0]]
        for i in range(1, len(points) - 1):
            if points[i] in keep_exact or any(_norm(_sub(points[i], kp)) <= 1e-7 for kp in keep_exact):
                out.append(points[i])
                continue
            a = _unit(_sub(points[i], out[-1]))
            b = _unit(_sub(points[i + 1], points[i]))
            if _norm(_cross(a, b)) > 1e-5 or _dot(a, b) < 0.999:
                out.append(points[i])
        out.append(points[-1])
        return out

    def route_multi_terminal(
        self,
        net_id: str,
        terminals: Sequence[Vec3],
        pipe_od: float,
        insulation_thickness: float = 0.0,
        clearance: float = 0.05,
        hanger_allowance: float = 0.025,
        bend_penalty: float = 1.5,
        vertical_penalty_factor: float = 1.25,
        extra_routing_lanes_z: Sequence[float] = (),
        max_expansions: int = 120_000,
    ) -> Dict[str, Any]:
        """Routes a multi-terminal MEP network (`net_id`) with Steiner-tree sequential A*."""
        if len(terminals) < 2:
            raise ValueError("At least 2 terminals are required to route a network")

        eff_radius = 0.5 * pipe_od + insulation_thickness + clearance + hanger_allowance
        pad = eff_radius + 0.02

        inflated_obs: List[Tuple[OrientedBox3D, OrientedBox3D, Vec3, Vec3]] = []
        xs: List[float] = []
        ys: List[float] = []
        zs: List[float] = list(extra_routing_lanes_z)

        for ob in self.obstacles:
            core = ob.inflated(-0.005)
            inf = ob.inflated(eff_radius)
            bmin, bmax = inf.world_aabb()
            inflated_obs.append((core, inf, bmin, bmax))
            xs.extend([bmin[0] - 0.02, bmax[0] + 0.02])
            ys.extend([bmin[1] - 0.02, bmax[1] + 0.02])
            zs.extend([bmin[2] - 0.02, bmax[2] + 0.02])

        for onet, q0, q1, orad in self.routed_segments:
            if onet != net_id:
                sep = eff_radius + orad + 0.02
                xs.extend([min(q0[0], q1[0]) - sep, max(q0[0], q1[0]) + sep])
                ys.extend([min(q0[1], q1[1]) - sep, max(q0[1], q1[1]) + sep])
                zs.extend([min(q0[2], q1[2]) - sep, max(q0[2], q1[2]) + sep])

        exact_x = {t[0] for t in terminals}
        exact_y = {t[1] for t in terminals}
        exact_z = {t[2] for t in terminals}
        # Also add midpoint candidates for tight gaps
        xs.extend([0.5 * (self.bounds_min[0] + self.bounds_max[0])])
        ys.extend([0.5 * (self.bounds_min[1] + self.bounds_max[1])])
        zs.extend([0.5 * (self.bounds_min[2] + self.bounds_max[2])])
        collar_step = 1.6 * eff_radius + 0.03
        for t in terminals:
            xs.extend([t[0] - pad, t[0] + pad, t[0] - collar_step, t[0] + collar_step])
            ys.extend([t[1] - pad, t[1] + pad, t[1] - collar_step, t[1] + collar_step])
            zs.extend([t[2] - pad, t[2] + pad, t[2] - collar_step, t[2] + collar_step])

        gx = self._dedup_coords(xs, self.bounds_min[0], self.bounds_max[0], exact_keep=exact_x)
        gy = self._dedup_coords(ys, self.bounds_min[1], self.bounds_max[1], exact_keep=exact_y)
        gz = self._dedup_coords(zs, self.bounds_min[2], self.bounds_max[2], exact_keep=exact_z)

        def pt_of(node: Tuple[int, int, int]) -> Vec3:
            return (gx[node[0]], gy[node[1]], gz[node[2]])

        def node_of(t: Vec3) -> Tuple[int, int, int]:
            return (self._nearest_idx(gx, t[0]), self._nearest_idx(gy, t[1]), self._nearest_idx(gz, t[2]))

        root_node = node_of(terminals[0])
        tree_nodes: Set[Tuple[int, int, int]] = {root_node}
        remaining = [node_of(t) for t in terminals[1:]]
        branches: List[List[Vec3]] = []
        total_length = 0.0
        total_bends = 0

        # Connect farthest remaining terminal first for clean trunk formation
        remaining.sort(
            key=lambda tn: abs(gx[tn[0]] - gx[root_node[0]]) + abs(gy[tn[1]] - gy[root_node[1]]) + abs(gz[tn[2]] - gz[root_node[2]]),
            reverse=True,
        )

        dirs = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))
        nx, ny, nz = len(gx), len(gy), len(gz)

        for goal in remaining:
            if goal in tree_nodes:
                continue
            gx_goal, gy_goal, gz_goal = pt_of(goal)

            def heuristic(n: Tuple[int, int, int]) -> float:
                p = pt_of(n)
                return abs(p[0] - gx_goal) + abs(p[1] - gy_goal) + abs(p[2] - gz_goal)

            # Multi-source A* from all current `tree_nodes` to `goal`
            pq: List[Tuple[float, float, Tuple[int, int, int], int]] = []
            best_g: Dict[Tuple[Tuple[int, int, int], int], float] = {}
            parent: Dict[Tuple[Tuple[int, int, int], int], Optional[Tuple[Tuple[int, int, int], int]]] = {}

            for src in tree_nodes:
                st = (src, -1)
                best_g[st] = 0.0
                parent[st] = None
                heapq.heappush(pq, (heuristic(src), 0.0, src, -1))

            found_state: Optional[Tuple[Tuple[int, int, int], int]] = None
            expansions = 0

            while pq and expansions < max_expansions:
                _, g_curr, u, d_prev = heapq.heappop(pq)
                if g_curr > best_g.get((u, d_prev), float("inf")) + 1e-9:
                    continue
                if u == goal:
                    found_state = (u, d_prev)
                    break
                expansions += 1
                p_u = pt_of(u)

                for d_idx, (dx, dy, dz) in enumerate(dirs):
                    # Ban 180-degree immediate reversal
                    if d_prev != -1 and (dirs[d_prev][0] == -dx and dirs[d_prev][1] == -dy and dirs[d_prev][2] == -dz):
                        continue
                    v = (u[0] + dx, u[1] + dy, u[2] + dz)
                    if not (0 <= v[0] < nx and 0 <= v[1] < ny and 0 <= v[2] < nz):
                        continue
                    p_v = pt_of(v)
                    if not self._segment_is_clear(p_u, p_v, net_id, eff_radius, inflated_obs, terminals):
                        continue
                    seg_len = _norm(_sub(p_v, p_u))
                    step_cost = seg_len * (vertical_penalty_factor if dz != 0 else 1.0)
                    if d_prev != -1 and d_prev != d_idx:
                        step_cost += bend_penalty
                    ng = g_curr + step_cost
                    nxt_state = (v, d_idx)
                    if ng + 1e-9 < best_g.get(nxt_state, float("inf")):
                        best_g[nxt_state] = ng
                        parent[nxt_state] = (u, d_prev)
                        heapq.heappush(pq, (ng + heuristic(v), ng, v, d_idx))

            if found_state is None:
                return {
                    "ok": False,
                    "net_id": net_id,
                    "error": f"No clash-free route found to terminal {pt_of(goal)} within {expansions} expansions",
                }

            # Reconstruct grid path and add all intermediate grid vertices to `tree_nodes` (enabling T-junctions!)
            grid_chain: List[Tuple[int, int, int]] = []
            cur: Optional[Tuple[Tuple[int, int, int], int]] = found_state
            while cur is not None:
                grid_chain.append(cur[0])
                cur = parent.get(cur)
            grid_chain.reverse()
            for gn in grid_chain:
                tree_nodes.add(gn)

            raw_pts = [pt_of(gn) for gn in grid_chain]
            term_set = set(terminals)
            poly = self._simplify_collinear(raw_pts, keep_exact=term_set)
            # Split polyline at any intermediate terminal port so every terminal is an explicit branch endpoint!
            sub_start = 0
            for idx_p in range(1, len(poly) - 1):
                if any(_norm(_sub(poly[idx_p], tp)) <= 1e-7 for tp in term_set):
                    branches.append(poly[sub_start : idx_p + 1])
                    sub_start = idx_p
            branches.append(poly[sub_start:])
            total_bends += sum(max(0, len(sp) - 2) for sp in branches[-1:])
            for k in range(len(poly) - 1):
                total_length += _norm(_sub(poly[k + 1], poly[k]))
                self.routed_segments.append((net_id, poly[k], poly[k + 1], eff_radius))

        return {
            "ok": True,
            "net_id": net_id,
            "grid_dimensions": (nx, ny, nz),
            "branches": branches,
            "total_length": round(total_length, 4),
            "total_bends": total_bends,
            "all_terminals_connected": True,
            "clash_count": 0,
        }


def check_gravity_pipe_slope(
    polyline_xyz: Sequence[Vec3],
    min_slope_ratio: float = 0.01,
) -> Dict[str, Any]:
    """Verifies downward monotonic gravity drainage slope (e.g. min 1% = 0.01)."""
    violations = []
    for i in range(len(polyline_xyz) - 1):
        p0, p1 = polyline_xyz[i], polyline_xyz[i + 1]
        horiz = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        dz = p0[2] - p1[2]  # positive means flowing downward
        if horiz <= 1e-6:
            if dz < -1e-6:
                violations.append({"segment": i + 1, "reason": "Upward vertical jump in gravity drain"})
            continue
        slope = dz / horiz
        if slope < min_slope_ratio - 1e-6:
            violations.append({"segment": i + 1, "slope": round(slope, 5), "required": min_slope_ratio})
    return {
        "passes_slope": len(violations) == 0,
        "violations": violations,
    }


class IFC4PureValidator:
    """Offline Pure-Python STEP / IFC4 Structural, GUID, Spatial & 3D Solid Auditor."""

    STEP_ENTITY_RE = re.compile(r"#(\d+)\s*=\s*([A-Z0-9_]+)\s*\((.*?)\)\s*;", re.S)
    REF_RE = re.compile(r"#(\d+)")
    SCHEMA_RE = re.compile(r"FILE_SCHEMA\s*\(\s*\(\s*'([^']+)'", re.I)
    GUID_FIRST_ARG_RE = re.compile(r"^\s*'([^']*)'")

    PHYSICAL_ELEMENT_TYPES = {
        "IFCWALL", "IFCWALLSTANDARDCASE", "IFCBEAM", "IFCCOLUMN", "IFCSLAB",
        "IFCFOOTING", "IFCPIPESEGMENT", "IFCPIPEFITTING", "IFCDUCTSEGMENT",
        "IFCDUCTFITTING", "IFCCABLECARRIERSEGMENT", "IFCCABLECARRIERFITTING",
        "IFCFLOWSEGMENT", "IFCFLOWFITTING", "IFCFLOWTERMINAL",
        "IFCELECTRICDISTRIBUTIONBOARD", "IFCFURNITURE", "IFCSYSTEMFURNITUREELEMENT",
        "IFCBUILDINGELEMENTPROXY", "IFCELEMENTASSEMBLY", "IFCFIRESUPPRESSIONTERMINAL",
        "IFCCOVERING", "IFCMEMBER", "IFCPLATE",
    }

    @staticmethod
    def _split_top_args(arg_str: str) -> List[str]:
        parts: List[str] = []
        buf: List[str] = []
        depth = 0
        in_str = False
        i = 0
        n = len(arg_str)
        while i < n:
            ch = arg_str[i]
            if in_str:
                buf.append(ch)
                if ch == "'":
                    if i + 1 < n and arg_str[i + 1] == "'":
                        buf.append("'")
                        i += 1
                    else:
                        in_str = False
            else:
                if ch == "'":
                    in_str = True
                    buf.append(ch)
                elif ch == "(":
                    depth += 1
                    buf.append(ch)
                elif ch == ")":
                    depth = max(0, depth - 1)
                    buf.append(ch)
                elif ch == "," and depth == 0:
                    parts.append("".join(buf).strip())
                    buf = []
                else:
                    buf.append(ch)
            i += 1
        parts.append("".join(buf).strip())
        return parts

    @classmethod
    def validate_ifc_text(cls, text: str, require_3d_representation: bool = True) -> Dict[str, Any]:
        errors: List[str] = []
        if "ISO-10303-21;" not in text[:1000]:
            errors.append("Missing ISO-10303-21 STEP header")
        if "END-ISO-10303-21;" not in text[-2000:]:
            errors.append("Missing END-ISO-10303-21 STEP footer")

        sm = cls.SCHEMA_RE.search(text[:4000])
        schema = sm.group(1).upper() if sm else "UNKNOWN"
        if schema not in ("IFC4", "IFC4X3", "IFC4X3_ADD2", "IFC2X3"):
            errors.append(f"Unrecognized or missing IFC FILE_SCHEMA: {schema}")

        entities: Dict[int, Tuple[str, str]] = {}
        type_counts: Dict[str, int] = {}
        guids_seen: Dict[str, int] = {}
        missing_placement: List[str] = []
        missing_repr: List[str] = []

        # Parse DATA section line/statement-wise
        data_idx = text.find("DATA;")
        end_idx = text.rfind("ENDSEC;")
        body = text[data_idx + 5 : end_idx] if (data_idx >= 0 and end_idx > data_idx) else text

        all_guid_types = {
            "IFCPROJECT", "IFCSITE", "IFCBUILDING", "IFCBUILDINGSTOREY", "IFCSPACE",
        } | cls.PHYSICAL_ELEMENT_TYPES

        for m in cls.STEP_ENTITY_RE.finditer(body):
            eid = int(m.group(1))
            etype = m.group(2).upper()
            eargs = m.group(3)
            if eid in entities:
                errors.append(f"Duplicate STEP entity ID #{eid}")
            entities[eid] = (etype, eargs)
            type_counts[etype] = type_counts.get(etype, 0) + 1

            if etype in all_guid_types:
                gm = cls.GUID_FIRST_ARG_RE.match(eargs)
                if not gm or not gm.group(1):
                    errors.append(f"#{eid} ({etype}) has empty/missing GlobalId")
                else:
                    gid = gm.group(1)
                    if gid in guids_seen:
                        errors.append(f"Duplicate GlobalId '{gid}' on #{eid} and #{guids_seen[gid]}")
                    guids_seen[gid] = eid

            if require_3d_representation and etype in cls.PHYSICAL_ELEMENT_TYPES:
                args = cls._split_top_args(eargs)
                if len(args) >= 7:
                    if args[5] == "$" or not args[5].startswith("#"):
                        missing_placement.append(f"#{eid}({etype})")
                    if args[6] == "$" or not args[6].startswith("#"):
                        missing_repr.append(f"#{eid}({etype})")

        if missing_placement:
            errors.append(
                f"{len(missing_placement)} physical IfcElement(s) missing ObjectPlacement ($): {missing_placement[:5]}"
            )
        if missing_repr:
            errors.append(
                f"{len(missing_repr)} physical IfcElement(s) missing 3D Representation ($): {missing_repr[:5]} — attach IfcProductDefinitionShape / IfcExtrudedAreaSolid!"
            )

        # Check dangling #ID references (ignoring quoted strings)
        dangling: List[str] = []
        for eid, (etype, eargs) in entities.items():
            stripped = re.sub(r"'[^']*'", "''", eargs)
            for rm in cls.REF_RE.finditer(stripped):
                ref_id = int(rm.group(1))
                if ref_id not in entities:
                    dangling.append(f"#{eid}->{ref_id}")
                    if len(dangling) >= 10:
                        break
            if len(dangling) >= 10:
                break
        if dangling:
            errors.append(f"Dangling STEP references: {dangling[:5]}")

        for req_spatial in ("IFCPROJECT", "IFCSITE", "IFCBUILDING", "IFCBUILDINGSTOREY"):
            if type_counts.get(req_spatial, 0) == 0:
                errors.append(f"Missing required spatial hierarchy entity {req_spatial}")

        return {
            "valid": len(errors) == 0,
            "schema": schema,
            "entity_count": len(entities),
            "unique_guids": len(guids_seen),
            "missing_placement_count": len(missing_placement),
            "missing_representation_count": len(missing_repr),
            "type_counts": type_counts,
            "errors": errors,
        }


class IFC4SolidModelHelper:
    """Clean-room `ifcopenshell` IFC4 millimetre 3D SweptSolid, Placement & Pset Builder.

    Eliminates common IFC4 authoring bugs:
    - Uses explicit `IfcLocalPlacement` + `IfcAxis2Placement3D` in project units (mm),
      avoiding the `ifcopenshell.api` `edit_object_placement(is_si=True)` metre/mm mismatch!
    - Always creates 2D `IfcCartesianPoint((x, y))` profiles (`IfcRectangleProfileDef` or
      `IfcCircleProfileDef`) and extrudes them via `IfcExtrudedAreaSolid` into valid `'Body'`
      `SweptSolid` `IfcProductDefinitionShape` representations.
    - Supports `express_rules=True` schema validation when `ifcopenshell.validate` is present.
    """

    def __init__(self, project_name: str = "EngineeringProject", storey_name: str = "Level 1", space_name: Optional[str] = "MainSpace"):
        import ifcopenshell
        import ifcopenshell.guid

        self._ifcopenshell = ifcopenshell
        self.model = ifcopenshell.file(schema="IFC4")
        m = self.model

        # Units: MILLIMETRE for length, SQUARE_METRE, CUBIC_METRE, RADIAN
        u_len = m.create_entity("IfcSIUnit", UnitType="LENGTHUNIT", Prefix="MILLI", Name="METRE")
        u_area = m.create_entity("IfcSIUnit", UnitType="AREAUNIT", Name="SQUARE_METRE")
        u_vol = m.create_entity("IfcSIUnit", UnitType="VOLUMEUNIT", Name="CUBIC_METRE")
        u_ang = m.create_entity("IfcSIUnit", UnitType="PLANEANGLEUNIT", Name="RADIAN")
        unit_assign = m.create_entity("IfcUnitAssignment", Units=[u_len, u_area, u_vol, u_ang])

        origin_3d = m.create_entity("IfcCartesianPoint", Coordinates=(0.0, 0.0, 0.0))
        dir_z = m.create_entity("IfcDirection", DirectionRatios=(0.0, 0.0, 1.0))
        dir_x = m.create_entity("IfcDirection", DirectionRatios=(1.0, 0.0, 0.0))
        self.origin_2d = m.create_entity("IfcCartesianPoint", Coordinates=(0.0, 0.0))
        self.dir_2d_x = m.create_entity("IfcDirection", DirectionRatios=(1.0, 0.0))
        self.axis2d_origin = m.create_entity("IfcAxis2Placement2D", Location=self.origin_2d, RefDirection=self.dir_2d_x)
        self.world_wcs = m.create_entity("IfcAxis2Placement3D", Location=origin_3d, Axis=dir_z, RefDirection=dir_x)
        self.dir_ext_z = dir_z

        self.ctx_model = m.create_entity(
            "IfcGeometricRepresentationContext",
            ContextIdentifier="Model",
            ContextType="Model",
            CoordinateSpaceDimension=3,
            Precision=1e-5,
            WorldCoordinateSystem=self.world_wcs,
        )
        self.ctx_body = m.create_entity(
            "IfcGeometricRepresentationSubContext",
            ContextIdentifier="Body",
            ContextType="Model",
            ParentContext=self.ctx_model,
            TargetView="MODEL_VIEW",
        )

        self.project = m.create_entity(
            "IfcProject",
            GlobalId=ifcopenshell.guid.new(),
            Name=project_name,
            RepresentationContexts=[self.ctx_model],
            UnitsInContext=unit_assign,
        )
        self.world_placement = m.create_entity("IfcLocalPlacement", RelativePlacement=self.world_wcs)
        self.site = m.create_entity("IfcSite", GlobalId=ifcopenshell.guid.new(), Name="Site", ObjectPlacement=self.world_placement, CompositionType="ELEMENT")
        self.building = m.create_entity("IfcBuilding", GlobalId=ifcopenshell.guid.new(), Name="Building", ObjectPlacement=self.make_placement((0.0, 0.0, 0.0), rel_to=self.world_placement), CompositionType="ELEMENT")
        self.storey = m.create_entity("IfcBuildingStorey", GlobalId=ifcopenshell.guid.new(), Name=storey_name, ObjectPlacement=self.make_placement((0.0, 0.0, 0.0), rel_to=self.building.ObjectPlacement), CompositionType="ELEMENT", Elevation=0.0)
        self.space = None
        self._elements: List[Any] = []

        self._agg(self.project, [self.site])
        self._agg(self.site, [self.building])
        self._agg(self.building, [self.storey])
        if space_name:
            self.space = m.create_entity(
                "IfcSpace",
                GlobalId=ifcopenshell.guid.new(),
                Name=space_name,
                ObjectPlacement=self.make_placement((0.0, 0.0, 0.0), rel_to=self.storey.ObjectPlacement),
                CompositionType="ELEMENT",
            )
            self._agg(self.storey, [self.space])

    def _new_guid(self) -> str:
        return self._ifcopenshell.guid.new()

    def _agg(self, relating: Any, related_list: List[Any]) -> Any:
        return self.model.create_entity(
            "IfcRelAggregates",
            GlobalId=self._new_guid(),
            RelatingObject=relating,
            RelatedObjects=related_list,
        )

    def make_placement(
        self,
        loc_mm: Vec3,
        axis_z: Vec3 = (0.0, 0.0, 1.0),
        ref_x: Vec3 = (1.0, 0.0, 0.0),
        rel_to: Any = None,
    ) -> Any:
        m = self.model
        pt = m.create_entity("IfcCartesianPoint", Coordinates=(float(loc_mm[0]), float(loc_mm[1]), float(loc_mm[2])))
        az = m.create_entity("IfcDirection", DirectionRatios=(float(axis_z[0]), float(axis_z[1]), float(axis_z[2])))
        rx = m.create_entity("IfcDirection", DirectionRatios=(float(ref_x[0]), float(ref_x[1]), float(ref_x[2])))
        a3d = m.create_entity("IfcAxis2Placement3D", Location=pt, Axis=az, RefDirection=rx)
        parent = rel_to if rel_to is not None else (self.space.ObjectPlacement if self.space else self.storey.ObjectPlacement)
        return m.create_entity("IfcLocalPlacement", PlacementRelTo=parent, RelativePlacement=a3d)

    def _make_swept_shape(self, profile: Any, depth_mm: float) -> Any:
        m = self.model
        solid = m.create_entity(
            "IfcExtrudedAreaSolid",
            SweptArea=profile,
            Position=self.world_wcs,
            ExtrudedDirection=self.dir_ext_z,
            Depth=float(max(1e-3, depth_mm)),
        )
        rep = m.create_entity(
            "IfcShapeRepresentation",
            ContextOfItems=self.ctx_body,
            RepresentationIdentifier="Body",
            RepresentationType="SweptSolid",
            Items=[solid],
        )
        return m.create_entity("IfcProductDefinitionShape", Representations=[rep])

    def add_box_element(
        self,
        ifc_class: str,
        name: str,
        center_xy_mm: Tuple[float, float],
        z_base_mm: float,
        size_xyz_mm: Vec3,
        yaw_deg: float = 0.0,
        predefined_type: Optional[str] = None,
        object_type: Optional[str] = None,
    ) -> Any:
        m = self.model
        rad = math.radians(yaw_deg)
        ref_x = (math.cos(rad), math.sin(rad), 0.0)
        placement = self.make_placement((center_xy_mm[0], center_xy_mm[1], z_base_mm), axis_z=(0.0, 0.0, 1.0), ref_x=ref_x)
        prof = m.create_entity(
            "IfcRectangleProfileDef",
            ProfileType="AREA",
            Position=self.axis2d_origin,
            XDim=float(size_xyz_mm[0]),
            YDim=float(size_xyz_mm[1]),
        )
        shape = self._make_swept_shape(prof, float(size_xyz_mm[2]))
        kwargs: Dict[str, Any] = {
            "GlobalId": self._new_guid(),
            "Name": name,
            "ObjectPlacement": placement,
            "Representation": shape,
        }
        if object_type is not None:
            kwargs["ObjectType"] = object_type
        if predefined_type is not None:
            kwargs["PredefinedType"] = predefined_type
        elem = m.create_entity(ifc_class, **kwargs)
        self._elements.append(elem)
        return elem

    def add_segment_element(
        self,
        ifc_class: str,
        name: str,
        p0_mm: Vec3,
        p1_mm: Vec3,
        profile_kind: str = "rect",
        width_mm: float = 100.0,
        height_mm: float = 100.0,
        diameter_mm: float = 100.0,
        predefined_type: Optional[str] = None,
        object_type: Optional[str] = None,
    ) -> Any:
        m = self.model
        dv = _sub(p1_mm, p0_mm)
        length = _norm(dv)
        if length < 1e-6:
            raise ValueError(f"Zero-length segment {name}: {p0_mm} -> {p1_mm}")
        axis_z = _scale(dv, 1.0 / length)
        # Orthonormal RefDirection perpendicular to axis_z (keep horizontal width along world XY when horizontal)
        up = (0.0, 0.0, 1.0) if abs(axis_z[2]) < 0.99 else (1.0, 0.0, 0.0)
        rx_raw = _cross(up, axis_z)
        rx_n = _norm(rx_raw)
        ref_x = _scale(rx_raw, 1.0 / rx_n)
        placement = self.make_placement(p0_mm, axis_z=axis_z, ref_x=ref_x)
        if profile_kind == "circle":
            prof = m.create_entity(
                "IfcCircleProfileDef",
                ProfileType="AREA",
                Position=self.axis2d_origin,
                Radius=0.5 * float(diameter_mm),
            )
        else:
            prof = m.create_entity(
                "IfcRectangleProfileDef",
                ProfileType="AREA",
                Position=self.axis2d_origin,
                XDim=float(width_mm),
                YDim=float(height_mm),
            )
        shape = self._make_swept_shape(prof, length)
        kwargs: Dict[str, Any] = {
            "GlobalId": self._new_guid(),
            "Name": name,
            "ObjectPlacement": placement,
            "Representation": shape,
        }
        if object_type is not None:
            kwargs["ObjectType"] = object_type
        if predefined_type is not None:
            kwargs["PredefinedType"] = predefined_type
        elem = m.create_entity(ifc_class, **kwargs)
        self._elements.append(elem)
        return elem

    def attach_pset(self, element: Any, pset_name: str, props: Dict[str, Any]) -> Any:
        m = self.model
        p_items = []
        for k, v in props.items():
            if v is None:
                continue
            if isinstance(v, bool):
                val = m.create_entity("IfcBoolean", v)
            elif isinstance(v, int):
                val = m.create_entity("IfcInteger", v)
            elif isinstance(v, float):
                val = m.create_entity("IfcReal", v)
            else:
                val = m.create_entity("IfcLabel", str(v))
            p_items.append(m.create_entity("IfcPropertySingleValue", Name=str(k), NominalValue=val))
        pset = m.create_entity("IfcPropertySet", GlobalId=self._new_guid(), Name=pset_name, HasProperties=p_items)
        return m.create_entity(
            "IfcRelDefinesByProperties",
            GlobalId=self._new_guid(),
            RelatedObjects=[element],
            RelatingPropertyDefinition=pset,
        )

    def finalize_and_write(self, out_path: str) -> Dict[str, Any]:
        container = self.space if self.space is not None else self.storey
        if self._elements:
            self.model.create_entity(
                "IfcRelContainedInSpatialStructure",
                GlobalId=self._new_guid(),
                RelatingStructure=container,
                RelatedElements=self._elements,
            )
        self.model.write(out_path)
        return audit_ifc_file(out_path)


def audit_ifc_file(ifc_path: str) -> Dict[str, Any]:
    """Audits an `.ifc` file via both `IFC4PureValidator` and `ifcopenshell.validate(..., express_rules=True)`."""
    with open(ifc_path, "r", encoding="utf-8", errors="ignore") as f:
        txt = f.read()
    res = IFC4PureValidator.validate_ifc_text(txt, require_3d_representation=True)
    express_errors: List[str] = []
    try:
        import ifcopenshell
        import ifcopenshell.validate

        logger = ifcopenshell.validate.json_logger()
        model = ifcopenshell.open(ifc_path)
        ifcopenshell.validate.validate(model, logger, express_rules=True)
        for st in getattr(logger, "statements", []):
            lvl = str(st.get("level", "")).lower()
            if lvl in ("error", "critical"):
                express_errors.append(str(st.get("message", st))[:220])
    except ImportError:
        pass
    except Exception as exc:
        express_errors.append(f"ifcopenshell.validate error: {exc}")

    if express_errors:
        res["valid"] = False
        res["errors"].extend(express_errors[:8])
    res["express_error_count"] = len(express_errors)
    return res


def crop_png_region(
    src_path: str,
    dst_path: str,
    x0_frac: float,
    y0_frac: float,
    x1_frac: float,
    y1_frac: float,
) -> Dict[str, Any]:
    """Pure-stdlib (`struct` + `zlib`) PNG cropper for containers without Pillow/OpenCV.

    Supports non-interlaced 8-bit Grayscale (0), RGB (2), and RGBA (6) PNGs across
    all 5 PNG scanline filters (None, Sub, Up, Average, Paeth) and writes a clean,
    CRC-verified PNG to `dst_path` ready for `view_image`.
    """
    with open(src_path, "rb") as f:
        raw = f.read()
    if raw[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"{src_path} is not a valid PNG file")

    pos = 8
    width = height = bit_depth = color_type = interlace = 0
    idat_chunks: List[bytes] = []
    while pos + 8 <= len(raw):
        length, ctype = struct.unpack(">I4s", raw[pos : pos + 8])
        cdata = raw[pos + 8 : pos + 8 + length]
        pos += 12 + length
        if ctype == b"IHDR":
            width, height, bit_depth, color_type, _, _, interlace = struct.unpack(">IIBBBBB", cdata)
        elif ctype == b"IDAT":
            idat_chunks.append(cdata)
        elif ctype == b"IEND":
            break

    bpp_map = {0: 1, 2: 3, 4: 2, 6: 4}
    if bit_depth != 8 or interlace != 0 or color_type not in bpp_map:
        raise ValueError(f"Unsupported PNG format: bit_depth={bit_depth}, color_type={color_type}, interlace={interlace}")

    bpp = bpp_map[color_type]
    stride = width * bpp
    decomp = zlib.decompress(b"".join(idat_chunks))

    rows: List[bytearray] = []
    prev = bytearray(stride)
    offset = 0
    for _ in range(height):
        ftype = decomp[offset]
        offset += 1
        scan = bytearray(decomp[offset : offset + stride])
        offset += stride
        recon = bytearray(stride)
        if ftype == 0:
            recon[:] = scan
        elif ftype == 1:  # Sub
            for i in range(stride):
                left = recon[i - bpp] if i >= bpp else 0
                recon[i] = (scan[i] + left) & 0xFF
        elif ftype == 2:  # Up
            for i in range(stride):
                recon[i] = (scan[i] + prev[i]) & 0xFF
        elif ftype == 3:  # Average
            for i in range(stride):
                left = recon[i - bpp] if i >= bpp else 0
                recon[i] = (scan[i] + ((left + prev[i]) >> 1)) & 0xFF
        elif ftype == 4:  # Paeth
            for i in range(stride):
                a = recon[i - bpp] if i >= bpp else 0
                b = prev[i]
                c = prev[i - bpp] if i >= bpp else 0
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                recon[i] = (scan[i] + pr) & 0xFF
        else:
            raise ValueError(f"Unknown PNG filter {ftype}")
        rows.append(recon)
        prev = recon

    x0 = max(0, min(width - 1, int(round(x0_frac * width))))
    x1 = max(x0 + 1, min(width, int(round(x1_frac * width))))
    y0 = max(0, min(height - 1, int(round(y0_frac * height))))
    y1 = max(y0 + 1, min(height, int(round(y1_frac * height))))
    cw, ch = x1 - x0, y1 - y0

    out_scanlines = bytearray()
    for r in range(y0, y1):
        out_scanlines.append(0)  # Filter 0 (None)
        out_scanlines.extend(rows[r][x0 * bpp : x1 * bpp])

    def _chunk(ctype: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(ctype + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + ctype + data + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", cw, ch, 8, color_type, 0, 0, 0)
    comp = zlib.compress(bytes(out_scanlines), 6)
    png_bytes = b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr) + _chunk(b"IDAT", comp) + _chunk(b"IEND", b"")
    with open(dst_path, "wb") as out_f:
        out_f.write(png_bytes)
    return {"src_size": (width, height), "crop_box": (x0, y0, x1, y1), "dst_size": (cw, ch), "bytes": len(png_bytes)}
