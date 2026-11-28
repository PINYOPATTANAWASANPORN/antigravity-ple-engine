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
    """Offline Pure-Python STEP / IFC4 Structural, GUID & Spatial Hierarchy Auditor."""

    STEP_ENTITY_RE = re.compile(r"#(\d+)\s*=\s*([A-Z0-9_]+)\s*\((.*?)\)\s*;", re.S)
    REF_RE = re.compile(r"#(\d+)")
    SCHEMA_RE = re.compile(r"FILE_SCHEMA\s*\(\s*\(\s*'([^']+)'", re.I)
    GUID_FIRST_ARG_RE = re.compile(r"^\s*'([^']*)'")

    @classmethod
    def validate_ifc_text(cls, text: str) -> Dict[str, Any]:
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

        # Parse DATA section line/statement-wise
        data_idx = text.find("DATA;")
        end_idx = text.rfind("ENDSEC;")
        body = text[data_idx + 5 : end_idx] if (data_idx >= 0 and end_idx > data_idx) else text

        for m in cls.STEP_ENTITY_RE.finditer(body):
            eid = int(m.group(1))
            etype = m.group(2).upper()
            eargs = m.group(3)
            if eid in entities:
                errors.append(f"Duplicate STEP entity ID #{eid}")
            entities[eid] = (etype, eargs)
            type_counts[etype] = type_counts.get(etype, 0) + 1

            # IfcRoot subclasses start with GlobalId (22-char base64 IFC GUID) when product/spatial
            if etype in {
                "IFCPROJECT", "IFCSITE", "IFCBUILDING", "IFCBUILDINGSTOREY", "IFCSPACE",
                "IFCWALL", "IFCWALLSTANDARDCASE", "IFCBEAM", "IFCCOLUMN", "IFCSLAB",
                "IFCFOOTING", "IFCPIPESEGMENT", "IFCPIPEFITTING", "IFCDUCTSEGMENT",
                "IFCCABLECARRIERSEGMENT", "IFCFLOWTERMINAL", "IFCBUILDINGELEMENTPROXY",
            }:
                gm = cls.GUID_FIRST_ARG_RE.match(eargs)
                if not gm or not gm.group(1):
                    errors.append(f"#{eid} ({etype}) has empty/missing GlobalId")
                else:
                    gid = gm.group(1)
                    if gid in guids_seen:
                        errors.append(f"Duplicate GlobalId '{gid}' on #{eid} and #{guids_seen[gid]}")
                    guids_seen[gid] = eid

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
            "type_counts": type_counts,
            "errors": errors,
        }
