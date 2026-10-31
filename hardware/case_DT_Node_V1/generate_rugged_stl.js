// Node.js 脚本：生成具备 IP67 防水密封圈槽与防撞加厚包角的坚固型外壳 STL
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
        this.addQuad(v[0], v[3], v[2], v[1]);
        this.addQuad(v[4], v[5], v[6], v[7]);
        this.addQuad(v[0], v[1], v[5], v[4]);
        this.addQuad(v[2], v[3], v[7], v[6]);
        this.addQuad(v[0], v[4], v[7], v[3]);
        this.addQuad(v[1], v[2], v[6], v[5]);
    }

    toStlString(solidName = "RUGGED_ENCLOSURE") {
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

// 1. 生成具备加厚壁与密封槽的抗摔底壳
// 尺寸略有增加 (56mm x 40mm x 15mm)，壁厚 2.5mm，四角外突防撞筋
const bottomMesh = new Mesh();
// 基础底板 (Z=0 到 Z=2.5)
bottomMesh.addBox(0, 0, 0, 56, 40, 2.5);

// 加厚外壁 (Z=2.5 到 Z=15)
bottomMesh.addBox(0, 0, 2.5, 56, 2.5, 12.5);              // 前壁
bottomMesh.addBox(0, 37.5, 2.5, 56, 2.5, 12.5);           // 后壁
bottomMesh.addBox(0, 2.5, 2.5, 2.5, 35, 12.5);            // 左壁
bottomMesh.addBox(53.5, 2.5, 2.5, 2.5, 35, 12.5);         // 右壁

// 四个角部的加厚防撞包角 (Rugged Bumpers - 各外凸 2.0mm)
bottomMesh.addBox(-2, -2, 0, 7, 7, 15);
bottomMesh.addBox(51, -2, 0, 7, 7, 15);
bottomMesh.addBox(-2, 35, 0, 7, 7, 15);
bottomMesh.addBox(51, 35, 0, 7, 7, 15);

// 顶部端面的硅胶防水密封圈凸缘 (Seal Tongue: 宽 1.0mm, 高 1.2mm)
bottomMesh.addBox(1.5, 1.5, 15, 53, 1.0, 1.2);
bottomMesh.addBox(1.5, 37.5, 15, 53, 1.0, 1.2);
bottomMesh.addBox(1.5, 2.5, 15, 1.0, 35, 1.2);
bottomMesh.addBox(53.5, 2.5, 15, 1.0, 35, 1.2);

fs.writeFileSync(path.join(outDir, 'DT_Node_Rugged_Bottom.stl'), bottomMesh.toStlString('DT_Node_Rugged_Bottom'));
console.log('✅ 已生成抗摔防水加厚底壳 STL: DT_Node_Rugged_Bottom.stl');

// 2. 生成抗摔防水顶盖 (带密封圈压槽与太阳能沉槽)
const topMesh = new Mesh();
// 顶盖主体基座 (Z=4 到 Z=7)
topMesh.addBox(0, 0, 4, 56, 40, 3.0);
// 太阳能面板内嵌保护边框 (Z=7 到 Z=9)
topMesh.addBox(0, 0, 7, 56, 2.5, 2.0);
topMesh.addBox(0, 37.5, 7, 56, 2.5, 2.0);
topMesh.addBox(0, 2.5, 7, 2.5, 35, 2.0);
topMesh.addBox(53.5, 2.5, 7, 2.5, 35, 2.0);
// 四角防撞包角
topMesh.addBox(-2, -2, 4, 7, 7, 5);
topMesh.addBox(51, -2, 4, 7, 7, 5);
topMesh.addBox(-2, 35, 4, 7, 7, 5);
topMesh.addBox(51, 35, 4, 7, 7, 5);
// 下部配合公口壁 (Z=0 到 Z=4，压紧密封圈)
topMesh.addBox(2.0, 2.0, 0, 52, 2.0, 4);
topMesh.addBox(2.0, 36.0, 0, 52, 2.0, 4);
topMesh.addBox(2.0, 4.0, 0, 2.0, 32, 4);
topMesh.addBox(52.0, 4.0, 0, 2.0, 32, 4);

fs.writeFileSync(path.join(outDir, 'DT_Node_Rugged_Top.stl'), topMesh.toStlString('DT_Node_Rugged_Top'));
console.log('✅ 已生成抗摔防水加厚顶盖 STL: DT_Node_Rugged_Top.stl');
