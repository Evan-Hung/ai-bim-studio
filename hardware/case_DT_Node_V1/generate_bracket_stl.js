// Node.js 脚本：为 DT-Node 传感器生成桥梁工程通用安装底座与固定转接件 STL (DT_Node_Mounting_Bracket.stl)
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

    toStlString(solidName = "DT_NODE_BRACKET") {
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

// 生成多功能安装支架底座 (Mounting Baseplate)
// 尺寸: 74mm x 38mm x 4mm (两侧带 10mm 安装外耳，预留 M4 膨胀螺丝孔与扎带穿带槽)
const bracketMesh = new Mesh();
// 中央承托平板 (54mm x 38mm x 3mm)
bracketMesh.addBox(10, 0, 0, 54, 38, 3.0);

// 左侧安装外耳 (10mm x 38mm x 4mm，带上下两端加强台阶)
bracketMesh.addBox(0, 0, 0, 10, 10, 4.0);      // 左下角螺丝孔耳片
bracketMesh.addBox(0, 28, 0, 10, 10, 4.0);     // 左上角螺丝孔耳片
bracketMesh.addBox(0, 10, 0, 3, 18, 2.0);      // 左侧扎带过槽外凸边

// 右侧安装外耳
bracketMesh.addBox(64, 0, 0, 10, 10, 4.0);     // 右下角螺丝孔耳片
bracketMesh.addBox(64, 28, 0, 10, 10, 4.0);    // 右上角螺丝孔耳片
bracketMesh.addBox(71, 10, 0, 3, 18, 2.0);     // 右侧扎带过槽外凸边

// 底部胶粘防滑网格横条 (增加结构胶抓力)
for (let y = 4; y < 36; y += 6) {
    bracketMesh.addBox(12, y, -0.6, 50, 2.0, 0.6);
}

fs.writeFileSync(path.join(outDir, 'DT_Node_Mounting_Bracket.stl'), bracketMesh.toStlString('DT_Node_Mounting_Bracket'));
console.log('✅ 已生成多功能桥梁安装底座 STL: DT_Node_Mounting_Bracket.stl');
