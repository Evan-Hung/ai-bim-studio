// DT-Node V1.0 参数化外壳设计源码 (OpenSCAD)
// 结构包含：底壳、上盖、止口凸缘、M3热熔螺母柱、Type-C开孔、强力磁铁沉孔

$fn = 40;

// ================= 全局工程参数 (单位: mm) =================
pcb_length    = 48.0;   // PCB 长度
pcb_width     = 32.0;   // PCB 宽度
pcb_thickness = 1.6;    // PCB 板厚

clearance     = 0.25;   // 单边装配间隙 (针对 3D 打印收缩预留)
wall_thick    = 2.0;    // 外壳壁厚
box_height    = 14.0;   // 底壳外总高
lid_height    = 6.0;    // 上盖外总高

screw_hole_d  = 4.0;    // M3 热熔铜螺母预埋孔径 (压入后胀紧)
screw_post_d  = 7.5;    // 螺母柱外径
post_height   = 7.0;    // 螺母支撑柱高度 (兼作 PCB 承托台阶)

// 外壳外部总尺寸
outer_l = pcb_length + (wall_thick + clearance) * 2; // ~ 52.5 mm
outer_w = pcb_width + (wall_thick + clearance) * 2;  // ~ 36.5 mm

// 倒角圆角半径
corner_r = 3.0;

module rounded_box(l, w, h, r) {
    hull() {
        translate([r, r, 0]) cylinder(h=h, r=r);
        translate([l-r, r, 0]) cylinder(h=h, r=r);
        translate([r, w-r, 0]) cylinder(h=h, r=r);
        translate([l-r, w-r, 0]) cylinder(h=h, r=r);
    }
}

// ---------------- 1. 底壳模型 ----------------
module bottom_enclosure() {
    difference() {
        // 实体外壳
        rounded_box(outer_l, outer_w, box_height, corner_r);
        
        // 内部掏空容纳腔
        translate([wall_thick, wall_thick, wall_thick])
            cube([outer_l - wall_thick*2, outer_w - wall_thick*2, box_height]);
        
        // 侧壁 Type-C 开孔 (宽 9.6mm, 高 4.0mm, 圆角)
        translate([outer_l/2 - 4.8, -0.5, wall_thick + post_height - 1.2])
            cube([9.6, wall_thick + 1, 4.0]);
            
        // 底部强力磁铁沉孔 (直径 12.2mm, 深 2.5mm，用于吸附钢构件)
        translate([outer_l/2, outer_w/2, -0.5])
            cylinder(d=12.2, h=3.0);
    }

    // 四角 M3 热熔螺母支撑柱
    for (pos = [
        [wall_thick + clearance + 3.0, wall_thick + clearance + 3.0],
        [outer_l - wall_thick - clearance - 3.0, wall_thick + clearance + 3.0],
        [wall_thick + clearance + 3.0, outer_w - wall_thick - clearance - 3.0],
        [outer_l - wall_thick - clearance - 3.0, outer_w - wall_thick - clearance - 3.0]
    ]) {
        translate([pos[0], pos[1], wall_thick]) {
            difference() {
                cylinder(d=screw_post_d, h=post_height);
                // 预留热熔孔
                cylinder(d=screw_hole_d, h=post_height + 0.1);
            }
        }
    }
}

// ---------------- 2. 上盖模型 ----------------
module top_lid() {
    difference() {
        rounded_box(outer_l, outer_w, lid_height, corner_r);
        
        // 上盖内部凹槽与减重
        translate([wall_thick + 0.2, wall_thick + 0.2, -0.1])
            cube([outer_l - (wall_thick+0.2)*2, outer_w - (wall_thick+0.2)*2, lid_height - wall_thick]);
            
        // 顶部 LED 导光微孔 (直径 2.0mm)
        translate([outer_l/2, outer_w - 6.0, -0.5])
            cylinder(d=2.0, h=lid_height + 1.0);
    }
}

// 默认渲染底壳，若要查看上盖可取消注释
bottom_enclosure();
// translate([0, outer_w + 10, 0]) top_lid();
