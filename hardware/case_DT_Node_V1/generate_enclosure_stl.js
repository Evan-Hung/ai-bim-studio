// Node.js 脚本：生成包含太阳能嵌装槽的 DT-Node V1.0 3D 外壳 STL 文件
const fs = require('fs');
const path = require('path');

const outDir = 'C:\\JunzanLi_project\\digital-twin-platform\\hardware\\case_DT_Node_V1\\enclosure_3d';
if (!fs.existsSync(outDir)) {
    fs.mkdirSync(outDir, { recursive: true });
}

class Mesh {
    constructor() {
        this.triangles = [];
    }

    addQuad(v1, v2, v3, v4) {
        this.triangles.push([v1, v2, v3]);
        this.triangles.push([v1, v3, v4]);
    }

    addBox(x, y, z, dx, dy, dz) {
        const v = [
            [x, y, z],
            [x + dx, y, z],
            [x + dx, y + dy, z],
            [x, y + dy, z],
            [x, y, z + dz],
            [x + dx, y, z + dz],
            [x + dx, y + dy, z + dz],
            [x, y + dy, z + dz]
        ];
        this.addQuad(v[0], v[3], v[2], v[1]); // 底面 (Z-)
        this.addQuad(v[4], v[5], v[6], v[7]); // 顶面 (Z+)
        this.addQuad(v[0], v[1], v[5], v[4]); // 前面 (Y-)
        this.addQuad(v[2], v[3], v[7], v[6]); // 后面 (Y+)
        this.addQuad(v[0], v[4], v[7], v[3]); // 左面 (X-)
        this.addQuad(v[1], v[2], v[6], v[5]); // 右面 (X+)
    }

    toStlString(solidName = "DT_NODE") {
        let out = `solid ${solidName}\n`;
        for (const tri of this.triangles) {
            const [p1, p2, p3] = tri;
            const u = [p2[0]-p1[0], p2[1]-p1[1], p2[2]-p1[2]];
            const w = [p3[0]-p1[0], p3[1]-p1[1], p3[2]-p1[2]];
            let nx = u[1]*w[2] - u[2]*w[1];
            let ny = u[2]*w[0] - u[0]*w[2];
            let nz = u[0]*w[1] - u[1]*w[0];
            const len = Math.sqrt(nx*nx + ny*ny + nz*nz) || 1;
            nx /= len; ny /= len; nz /= len;

            out += `  facet normal ${nx.toFixed(4)} ${ny.toFixed(4)} ${nz.toFixed(4)}\n`;
            out += `    outer loop\n`;
            out += `      vertex ${p1[0].toFixed(3)} ${p1[1].toFixed(3)} ${p1[2].toFixed(3)}\n`;
            out += `      vertex ${p2[0].toFixed(3)} ${p2[1].toFixed(3)} ${p2[2].toFixed(3)}\n`;
            out += `      vertex ${p3[0].toFixed(3)} ${p3[1].toFixed(3)} ${p3[2].toFixed(3)}\n`;
            out += `    endloop\n`;
            out += `  endfacet\n`;
        }
        out += `endsolid ${solidName}\n`;
        return out;
    }
}

// 1. 生成底壳 (Bottom Enclosure)
const bottomMesh = new Mesh();
// 底板
bottomMesh.addBox(0, 0, 0, 54, 38, 2.0);
// 四周外壁 (从 Z=2 到 Z=14)
bottomMesh.addBox(0, 0, 2, 54, 2.0, 12);               // 前壁 (Y-)
bottomMesh.addBox(0, 36, 2, 54, 2.0, 12);              // 后壁 (Y+)
bottomMesh.addBox(0, 2, 2, 2.0, 34, 12);               // 左壁 (X-)
bottomMesh.addBox(52, 2, 2, 2.0, 34, 12);              // 右壁 (X+)
// 四角内柱 (用于热熔 M3 铜螺母, 高度 8mm, 台阶支撑 PCB)
bottomMesh.addBox(2, 2, 2, 6, 6, 8);                   // 左下柱
bottomMesh.addBox(46, 2, 2, 6, 6, 8);                  // 右下柱
bottomMesh.addBox(2, 30, 2, 6, 6, 8);                  // 左上柱
bottomMesh.addBox(46, 30, 2, 6, 6, 8);                 // 右上柱
// 止口外凸起 (Lip: 高出 1.2mm, 厚度 1.0mm, 用于扣合上盖)
bottomMesh.addBox(0.9, 0.9, 14, 52.2, 0.9, 1.2);
bottomMesh.addBox(0.9, 36.2, 14, 52.2, 0.9, 1.2);
bottomMesh.addBox(0.9, 1.8, 14, 0.9, 34.4, 1.2);
bottomMesh.addBox(52.2, 1.8, 14, 0.9, 34.4, 1.2);

fs.writeFileSync(path.join(outDir, 'DT_Node_Bottom_Case.stl'), bottomMesh.toStlString('DT_Node_Bottom_Case'));
console.log('✅ 已生成更新版底壳 STL: DT_Node_Bottom_Case.stl');

// 2. 生成上盖 (Top Enclosure with Solar Recess 太阳能沉槽)
// 外形: 54mm x 38mm x 7mm, 顶面带 50mm x 34mm x 2mm 的太阳能板嵌入槽
const topMesh = new Mesh();
// 顶盖基底 (Z=4 到 Z=7)
topMesh.addBox(0, 0, 4, 54, 38, 1.2);
// 太阳能板周围边框 (Z=5.2 到 Z=7.2，形成内嵌保护槽)
topMesh.addBox(0, 0, 5.2, 54, 2.5, 2.0);              // 前挡沿
topMesh.addBox(0, 35.5, 5.2, 54, 2.5, 2.0);           // 后挡沿
topMesh.addBox(0, 2.5, 5.2, 2.5, 33, 2.0);            // 左挡沿
topMesh.addBox(51.5, 2.5, 5.2, 2.5, 33, 2.0);         // 右挡沿
// 四周配合侧壁 (从 Z=0 到 Z=4，扣入底壳)
topMesh.addBox(0, 0, 0, 54, 2.0, 4);
topMesh.addBox(0, 36, 0, 54, 2.0, 4);
topMesh.addBox(0, 2, 0, 2.0, 34, 4);
topMesh.addBox(52, 2, 0, 2.0, 34, 4);
// 四角螺丝固定沉头柱
topMesh.addBox(2, 2, 0, 5, 5, 4);
topMesh.addBox(47, 2, 0, 5, 5, 4);
topMesh.addBox(2, 31, 0, 5, 5, 4);
topMesh.addBox(47, 31, 0, 5, 5, 4);

fs.writeFileSync(path.join(outDir, 'DT_Node_Top_Lid.stl'), topMesh.toStlString('DT_Node_Top_Lid'));
console.log('✅ 已生成带太阳能沉槽的上盖 STL: DT_Node_Top_Lid.stl');
