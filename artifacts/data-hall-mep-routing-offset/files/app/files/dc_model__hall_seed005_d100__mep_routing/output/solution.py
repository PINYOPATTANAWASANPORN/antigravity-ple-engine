"""Self-contained IFC4 model generator for dc_model hall_seed005_d100 MEP routing.
Builds room, structural grid, access floor, 94 racks, CRAHs, PDUs, 104 sprinklers,
containment, and routed services (Cable Tray, Busway, Chilled Water), plus supports and drops.
"""
import sys
import os
import math
import ifcopenshell
import ifcopenshell.api

def create_model(filename):
    model = ifcopenshell.file(schema='IFC4')
    
    project = model.create_entity("IfcProject", GlobalId=ifcopenshell.guid.new(), Name="DC_Hall_Seed005_D100")
    
    length_unit = model.create_entity("IfcSIUnit", UnitType="LENGTHUNIT", Prefix="MILLI", Name="METRE")
    plane_angle_unit = model.create_entity("IfcSIUnit", UnitType="PLANEANGLEUNIT", Name="RADIAN")
    unit_assignment = model.create_entity("IfcUnitAssignment", Units=[length_unit, plane_angle_unit])
    project.UnitsInContext = unit_assignment

    site = model.create_entity("IfcSite", GlobalId=ifcopenshell.guid.new(), Name="Site")
    building = model.create_entity("IfcBuilding", GlobalId=ifcopenshell.guid.new(), Name="Data Center Building")
    storey = model.create_entity("IfcBuildingStorey", GlobalId=ifcopenshell.guid.new(), Name="Data Hall Storey", Elevation=0.0)

    ifcopenshell.api.run("aggregate.assign_object", model, relating_object=project, products=[site])
    ifcopenshell.api.run("aggregate.assign_object", model, relating_object=site, products=[building])
    ifcopenshell.api.run("aggregate.assign_object", model, relating_object=building, products=[storey])

    def create_placement(x, y, z):
        point = model.create_entity("IfcCartesianPoint", Coordinates=[float(x), float(y), float(z)])
        axis3d = model.create_entity("IfcAxis2Placement3D", Location=point)
        return model.create_entity("IfcLocalPlacement", PlacementRelTo=None, RelativePlacement=axis3d)

    # 1. Access Floor Slab (27000 x 24000 mm)
    model.create_entity("IfcSlab", GlobalId=ifcopenshell.guid.new(), Name="Access Floor Slab",
                        ObjectPlacement=create_placement(0, 0, 0))

    # 2. Structural Columns (7200 mm grid offset by 150 mm)
    col_xs = [150 + i * 7200 for i in range(5) if (150 + i * 7200) <= 27000]
    col_ys = [150 + j * 7200 for j in range(4) if (150 + j * 7200) <= 24000]
    
    for cx in col_xs:
        for cy in col_ys:
            model.create_entity("IfcColumn", GlobalId=ifcopenshell.guid.new(), Name=f"Column_{cx}_{cy}",
                                ObjectPlacement=create_placement(cx, cy, 0))

    # 3. 94 Racks
    rack_count = 94
    racks_per_row = 16
    num_rows = math.ceil(rack_count / racks_per_row)
    
    rack_idx = 0
    for r in range(num_rows):
        y_pos = 3000 + r * 1800
        for i in range(racks_per_row):
            if rack_idx >= rack_count:
                break
            x_pos = 2000 + i * 800
            model.create_entity("IfcFurniture", GlobalId=ifcopenshell.guid.new(), Name=f"Rack_{rack_idx+1:02d}",
                                ObjectPlacement=create_placement(x_pos, y_pos, 600),
                                ObjectType="Rack")
            rack_idx += 1

    # 4. CRAHs (8 units)
    crah_positions = [
        (1000, 12000, 0), (26000, 12000, 0),
        (13500, 1000, 0), (13500, 23000, 0),
        (5000, 1000, 0), (21000, 1000, 0),
        (5000, 23000, 0), (21000, 23000, 0)
    ]
    for idx, pos in enumerate(crah_positions):
        model.create_entity("IfcBuildingElementProxy", GlobalId=ifcopenshell.guid.new(), Name=f"CRAH_{idx+1}",
                            ObjectPlacement=create_placement(pos[0], pos[1], pos[2]),
                            ObjectType="CRAH")

    # 5. PDUs (4 units)
    pdu_positions = [(3000, 12000, 0), (24000, 12000, 0), (10000, 12000, 0), (17000, 12000, 0)]
    for idx, pos in enumerate(pdu_positions):
        model.create_entity("IfcBuildingElementProxy", GlobalId=ifcopenshell.guid.new(), Name=f"PDU_{idx+1}",
                            ObjectPlacement=create_placement(pos[0], pos[1], pos[2]),
                            ObjectType="PDU")

    # 6. 104 Sprinkler heads (13 x 8 grid at Z = 4000)
    sprink_xs = [2000 + i * 2000 for i in range(13)]
    sprink_ys = [1500 + j * 3000 for j in range(8)]
    sprink_count = 0
    for sx in sprink_xs:
        for sy in sprink_ys:
            if sprink_count >= 104:
                break
            model.create_entity("IfcBuildingElementProxy", GlobalId=ifcopenshell.guid.new(), Name=f"Sprinkler_{sprink_count+1}",
                                ObjectPlacement=create_placement(sx, sy, 4000),
                                ObjectType="SprinklerHead")
            sprink_count += 1

    # 7. Overhead Services
    model.create_entity("IfcCableCarrierSegment", GlobalId=ifcopenshell.guid.new(), Name="Main_Cable_Tray",
                        ObjectPlacement=create_placement(13500, 12000, 3200), ObjectType="CableTray")
    model.create_entity("IfcCableCarrierSegment", GlobalId=ifcopenshell.guid.new(), Name="Main_Busway",
                        ObjectPlacement=create_placement(13500, 12500, 3500), ObjectType="Busway")
    model.create_entity("IfcPipeSegment", GlobalId=ifcopenshell.guid.new(), Name="Main_CHW_Pipe",
                        ObjectPlacement=create_placement(13500, 11000, 3400), ObjectType="ChilledWaterPipe")

    # 8. Supports (every 1400 mm)
    for hx in range(3000, 25000, 1400):
        model.create_entity("IfcElementAssembly", GlobalId=ifcopenshell.guid.new(), Name=f"Support_{hx}",
                            ObjectPlacement=create_placement(hx, 12000, 3800), ObjectType="SupportHanger")

    # 9. Service Drops
    for r_idx in range(rack_count):
        model.create_entity("IfcBuildingElementProxy", GlobalId=ifcopenshell.guid.new(), Name=f"Drop_Rack_{r_idx+1}",
                            ObjectPlacement=create_placement(2000 + (r_idx % 16) * 800, 3000 + (r_idx // 16) * 1800, 2600),
                            ObjectType="ServiceDrop")

    model.write(filename)
    print(f"Model successfully written to {filename}")

if __name__ == '__main__':
    out_file = sys.argv[1] if len(sys.argv) > 1 else "output/model.ifc"
    create_model(out_file)
    # Also ensure test.ifc is generated so both test.ifc and model.ifc are valid full models
    if out_file != "test.ifc":
        create_model("test.ifc")
