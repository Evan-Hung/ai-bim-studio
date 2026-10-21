import os

def generate_frame_data(n_bays_x=2, n_bays_z=1, n_stories=3, span_x=5000., span_z=5000., height=3000.):
    nodes = {}
    elements = []
    
    nx = n_bays_x + 1
    nz = n_bays_z + 1
    nodes_per_floor = nx * nz
    
    # 1. Generate Nodes
    node_id = 1
    for floor in range(n_stories + 1):
        y = floor * height
        for z_idx in range(nz):
            z = z_idx * span_z
            for x_idx in range(nx):
                x = x_idx * span_x
                nodes[node_id] = (x, y, z)
                node_id += 1
                
    # 2. Generate Elements
    elem_id = 1
    
    # Columns (Y-direction)
    for floor in range(n_stories):
        for i in range(1, nodes_per_floor + 1):
            bottom_node = floor * nodes_per_floor + i
            top_node = (floor + 1) * nodes_per_floor + i
            elements.append((elem_id, bottom_node, top_node))
            elem_id += 1
            
    # Beams (X-direction and Z-direction)
    for floor in range(1, n_stories + 1):
        base_node = floor * nodes_per_floor
        # X-direction beams
        for z_idx in range(nz):
            for x_idx in range(nx - 1):
                n1 = base_node + z_idx * nx + x_idx + 1
                n2 = n1 + 1
                elements.append((elem_id, n1, n2))
                elem_id += 1
                
        # Z-direction beams
        for x_idx in range(nx):
            for z_idx in range(nz - 1):
                n1 = base_node + z_idx * nx + x_idx + 1
                n2 = n1 + nx
                elements.append((elem_id, n1, n2))
                elem_id += 1

    return nodes, elements, nodes_per_floor

def write_base_inp(filepath):
    nodes, elements, nodes_per_floor = generate_frame_data(n_bays_x=2, n_bays_z=1, n_stories=3, span_x=3000., span_z=4000., height=3000.)
    
    inp_content = "*Heading\n** 3-Story 2x1 Bay Frame Structure Model\n*Preprint, echo=NO, model=NO, history=NO, contact=NO\n\n"
    
    # Write Nodes
    inp_content += "** --- Nodes ---\n*Node\n"
    for nid, (x, y, z) in nodes.items():
        inp_content += f"{nid:7d}, {x:11.1f}, {y:11.1f}, {z:11.1f}\n"
        
    # Write Elements (NO leading blank line)
    inp_content += "** --- Elements (B31 Beam Elements) ---\n*Element, type=B31\n"
    
    # Track Z-beams
    z_beam_eids = []
    
    for eid, n1, n2 in elements:
        inp_content += f"{eid:7d}, {n1:7d}, {n2:7d}\n"
        # Determine if it's a Z-beam by checking node coordinates
        x1, y1, z1 = nodes[n1]
        x2, y2, z2 = nodes[n2]
        if abs(x1 - x2) < 1.0 and abs(y1 - y2) < 1.0 and abs(z1 - z2) > 1.0:
            z_beam_eids.append(eid)
        
    # Write Nsets (NO leading blank line to avoid Abaqus data parsing errors)
    inp_content += "** --- Node Sets ---\n"
    base_nodes = list(range(1, nodes_per_floor + 1))
    inp_content += "*Nset, nset=BaseNodes\n" + ", ".join(map(str, base_nodes)) + "\n"
    
    for floor in range(1, 4):
        f_nodes = list(range(floor * nodes_per_floor + 1, (floor + 1) * nodes_per_floor + 1))
        inp_content += f"*Nset, nset=Floor{floor}Nodes\n" + ", ".join(map(str, f_nodes)) + "\n"
        
    inp_content += "*Elset, elset=ZBeams\n" + ", ".join(map(str, z_beam_eids)) + "\n"
    
    # Create Col_XBeams elset by excluding ZBeams
    col_x_beams = [eid for eid in range(1, len(elements) + 1) if eid not in z_beam_eids]
    # Write in chunks of 10 to avoid long lines, ENSURE trailing commas for continuation
    inp_content += "*Elset, elset=Col_XBeams\n"
    for i in range(0, len(col_x_beams), 10):
        chunk = col_x_beams[i:i+10]
        line = ", ".join(map(str, chunk))
        if i + 10 < len(col_x_beams):
            inp_content += line + ",\n"
        else:
            inp_content += line + "\n"
    
    # Write Sections, BCs, Steps
    inp_content += """** --- Beam Section Properties ---
*Beam Section, elset=Col_XBeams, material=Concrete, section=RECT
400., 400.
0., 0., -1.
*Beam Section, elset=ZBeams, material=Concrete, section=RECT
400., 400.
-1., 0., 0.
** --- Boundary Conditions ---
*Boundary
BaseNodes, ENCASTRE
** --- Amplitude for Dynamic Loading ---
*Amplitude, name=SINE_LOAD
0., 0., 0.5, 1.0, 1.0, -1.0, 1.5, 1.0
2.0, -1.0, 2.5, 1.0, 3.0, -1.0, 3.5, 1.0
4.0, -1.0, 4.5, 1.0, 5.0, 0.
** --- Step: Dynamic Implicit Analysis ---
*Step, name=Vibration, nlgeom=YES, inc=1000
*Dynamic
0.01, 5.0
** --- Loads ---
*Cload, amplitude=SINE_LOAD
20, 1, 100000.
** --- Output Requests ---
*Output, history, time interval=0.01
*Node Output, nset=Floor1Nodes
A1, A2, A3
*Node Output, nset=Floor2Nodes
A1, A2, A3
*Node Output, nset=Floor3Nodes
A1, A2, A3
*End Step
"""
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(inp_content)
    print(f"Base building INP (2x1 bay) generated successfully at: {filepath}")

if __name__ == "__main__":
    out_file = r"C:\JunzanLi_project\数字孪生\data\raw\abaqus_inp\base_building_model.inp"
    write_base_inp(out_file)
