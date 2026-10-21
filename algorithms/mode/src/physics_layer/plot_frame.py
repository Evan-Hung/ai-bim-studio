import os
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D

def parse_inp_and_plot(filepath, out_paths):
    nodes = {}
    elements = []
    
    with open(filepath, 'r') as f:
        lines = f.readlines()
        
    mode = None
    for line in lines:
        line = line.strip()
        if not line or line.startswith('**'):
            continue
        if line.startswith('*Node'):
            mode = 'node'
            continue
        elif line.startswith('*Element'):
            mode = 'element'
            continue
        elif line.startswith('*Nset') or line.startswith('*Elset') or line.startswith('*Beam Section') or line.startswith('*Boundary'):
            mode = None
            
        if mode == 'node':
            parts = line.split(',')
            if len(parts) >= 4:
                nid = int(parts[0])
                nodes[nid] = (float(parts[1]), float(parts[2]), float(parts[3]))
        elif mode == 'element':
            parts = line.split(',')
            if len(parts) >= 3:
                # B31 element has ID, N1, N2
                elements.append((int(parts[1]), int(parts[2])))

    # 设置支持中文和负号的字体
    plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'Arial']
    plt.rcParams['axes.unicode_minus'] = False

    fig = plt.figure(figsize=(10, 8))
    ax = fig.add_subplot(111, projection='3d')

    # Plot nodes
    xs = [coord[0] for coord in nodes.values()]
    zs = [coord[1] for coord in nodes.values()] # Map Y to Z for upright (高度)
    ys = [coord[2] for coord in nodes.values()] # Map Z to Y (横向)

    ax.scatter(xs, ys, zs, c='red', marker='o', s=60, edgecolors='black', depthshade=True, label="测点传感器节点 (Nodes)")

    # Plot elements
    # 为了更好地区分梁和柱，我们可以根据单元端点高度是否相同来区分：
    # 如果两个端点的高度 (Y坐标，即 coord[1]) 相同，说明是水平梁，用蓝色画。
    # 如果高度不同，说明是竖向柱，用深灰色或黑色画。
    for n1, n2 in elements:
        if n1 in nodes and n2 in nodes:
            x_coords = [nodes[n1][0], nodes[n2][0]]
            y_coords = [nodes[n1][2], nodes[n2][2]] # Z 轴
            z_coords = [nodes[n1][1], nodes[n2][1]] # Y 轴 (高度)
            
            # 判断是柱还是梁
            if abs(nodes[n1][1] - nodes[n2][1]) > 1.0:
                # 柱 (Columns)
                ax.plot(x_coords, y_coords, z_coords, c='#2C3E50', linewidth=3, linestyle='-', label='框架柱 (Columns)' if '框架柱 (Columns)' not in ax.get_legend_handles_labels()[1] else "")
            else:
                # 梁 (Beams)
                ax.plot(x_coords, y_coords, z_coords, c='#2980B9', linewidth=2, linestyle='-', label='框架梁 (Beams)' if '框架梁 (Beams)' not in ax.get_legend_handles_labels()[1] else "")

    ax.set_xlabel('X (纵向, mm)', fontsize=11, labelpad=10)
    ax.set_ylabel('Z (横向, mm)', fontsize=11, labelpad=10)
    ax.set_zlabel('Y (高度, mm)', fontsize=11, labelpad=10)
    
    # 精确设定坐标刻度
    ax.set_xticks([0, 3000, 6000])
    ax.set_yticks([0, 4000])
    ax.set_zticks([0, 3000, 6000, 9000])
    
    ax.set_xlim(-500, 6500)
    ax.set_ylim(-500, 4500)
    ax.set_zlim(-500, 9500)
    
    ax.set_title('3层空间框架结构模型 (2跨 × 1跨)', fontsize=14, pad=20, fontweight='bold')
    
    # 调整视角以获得最佳立体空间感
    ax.view_init(elev=20, azim=-60)
    
    # 优化网格样式
    ax.grid(True, linestyle='--', alpha=0.5)
    
    ax.legend(loc='upper right', framealpha=0.9)

    plt.tight_layout()
    for path in out_paths:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        plt.savefig(path, dpi=300)
        print(f"Plot saved successfully to {path}.")
    plt.close()

if __name__ == "__main__":
    inp_file = r"C:\JunzanLi_project\数字孪生\data\raw\abaqus_inp\base_building_model.inp"
    out_files = [
        r"C:\JunzanLi_project\数字孪生\毕业论文\figures\frame_structure_model.png",
        r"C:\JunzanLi_project\数字孪生\毕业论文\模板\gdutthesis-0.1f\figures\frame_structure_model.png",
        r"C:\Users\12830\.gemini\antigravity-ide\brain\4b4eda16-2b25-4b49-87fb-5949964c9e1f\frame_structure_model.png"
    ]
    parse_inp_and_plot(inp_file, out_files)
