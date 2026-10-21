#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PI-STDT 数字孪生框架：有限元 INP 参数化改写接口 (Parametric FEM Rewrite Interface)
1. 自动生成一个带有多材料属性定义的仿真 Abaqus .inp 模板文件
2. 解析并在对应材料卡片 (*Material, name=CONCRETE_n) 底下的 *Elastic 数据行中正则替换弹性模量
3. 重写输出为新的物理输入文件，用于有限元计算自适应更新
"""

import os
import re
from pathlib import Path

class FEMUpdater:
    """Abaqus .inp 输入文件改写与有限元参数回传类"""
    def __init__(self, template_path: str = "concrete_frame_template.inp"):
        self.template_path = Path(template_path)
        # 自动初始化模拟模板
        if not self.template_path.exists():
            self.generate_mock_inp_template()

    def generate_mock_inp_template(self):
        """生成具有 18 个混凝土构件和材料段定义的标准模拟 .inp 文本文件"""
        print(f"[FEM INP INIT] 正在本地自动初始化模拟 Abaqus .inp 输入模板: {self.template_path.name}")
        content = []
        content.append("** ABAQUS INPUT FILE MOCK TEMPLATE FOR PI-STDT DT LOOP")
        content.append("*Heading")
        content.append("** Job name: concrete_3story_frame Model name: Model-1")
        content.append("**")
        content.append("** NODE AND ELEMENT DEFINITIONS")
        content.append("*Node")
        content.append("      1,           0.,           0.,           0.")
        content.append("      2,        2500.,           0.,           0.")
        content.append("** ... Element connection cards ...")
        
        # 为 18 个不同物理节点/构件生成对应的材料卡片
        for n in range(1, 19):
            content.append(f"** Material definition for Component (Sensor Node) {n}")
            content.append(f"*Material, name=CONCRETE_{n}")
            content.append("*Elastic")
            content.append(f" 3.000000e+04, 0.2") # 初始弹性模量 E0 = 30000 MPa, 泊松比 0.2
            content.append("*Density")
            content.append(" 2.5e-09,")
            content.append("**")
            
        content.append("*Step, name=Dynamic_Implicit, perturbation")
        content.append("*Dynamic")
        content.append("0.01, 10.0")
        content.append("*End Step")
        
        with open(self.template_path, 'w', encoding='utf-8') as f:
            f.write("\n".join(content) + "\n")
            
    def update_inp_elasticity(self, output_path: str, stiffness_reductions: dict) -> bool:
        """
        根据反演的刚度折减系数, 自动改写 INP 中对应材料的弹性模量
        stiffness_reductions: dict, 格式为 {1: gamma_1, 2: gamma_2, ..., 18: gamma_18}
        gamma_n 在 0 到 1.0 之间
        """
        output_file = Path(output_path)
        if not self.template_path.exists():
            print(f"[ERR] 找不到输入模板文件: {self.template_path}")
            return False
            
        with open(self.template_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
            
        updated_lines = []
        idx = 0
        n_lines = len(lines)
        
        # 匹配材料定义卡片 *Material, name=CONCRETE_{id}
        material_pattern = re.compile(r"^\*Material,\s*name=CONCRETE_(\d+)", re.IGNORECASE)
        
        while idx < n_lines:
            line = lines[idx]
            match = material_pattern.match(line.strip())
            
            if match:
                comp_id = int(match.group(1))
                updated_lines.append(line)
                
                # 寻找其下紧跟的 *Elastic 定义
                idx += 1
                elastic_found = False
                while idx < n_lines:
                    sub_line = lines[idx]
                    updated_lines.append(sub_line)
                    if sub_line.strip().lower() == "*elastic":
                        elastic_found = True
                        break
                    idx += 1
                    
                # 如果找到了 *Elastic，则改写下一行（即弹性属性数据行：E, Nu）
                if elastic_found and idx + 1 < n_lines:
                    idx += 1
                    data_line = lines[idx]
                    
                    # 匹配原弹性模量 (通常可能是科学计数法或浮点数)
                    data_tokens = [t.strip() for t in data_line.strip().split(',')]
                    if len(data_tokens) >= 1:
                        try:
                            # 原始 E0
                            E_original = float(data_tokens[0])
                            
                            # 获取该构件的刚度折减因子 (默认不折减)
                            gamma = stiffness_reductions.get(comp_id, 0.0)
                            
                            # 计算校准后的物理弹性模量 En = E0 * (1 - gamma)
                            E_updated = E_original * (1.0 - gamma)
                            
                            # 构造新的一行，泊松比保持不变
                            poisson = data_tokens[1] if len(data_tokens) > 1 else "0.2"
                            new_data_line = f" {E_updated:e}, {poisson}\n"
                            updated_lines.append(new_data_line)
                            
                        except ValueError:
                            updated_lines.append(data_line)
                    else:
                        updated_lines.append(data_line)
            else:
                updated_lines.append(line)
            idx += 1
            
        # 写入新的物理输入文件
        with open(output_file, 'w', encoding='utf-8') as f:
            f.writelines(updated_lines)
            
        return True

if __name__ == "__main__":
    # 测试改写器
    template = "concrete_frame_template.inp"
    updater = FEMUpdater(template)
    
    # 模拟输入：1-18 个传感器对应的刚度退化估计
    mock_reductions = {
        3: 0.15,  # 3号构件折减 15%
        8: 0.45,  # 8号构件折减 45%
        15: 0.30  # 15号构件折减 30%
    }
    
    out_inp = "temp_updated_structure.inp"
    success = updater.update_inp_elasticity(out_inp, mock_reductions)
    if success:
        print("[OK] 测试改写成功！正在验证改写结果...")
        # 简单查看改写后的是否含有更改
        with open(out_inp, 'r', encoding='utf-8') as f:
            text = f.read()
            if "2.550000e+04, 0.2" in text and "1.650000e+04, 0.2" in text:
                print("[SUCCESS] 改写参数完全精确匹配！物理模量回传验证通过。")
            else:
                print("[WARN] 未找到更新后的弹性模量。")
                
        # 清理临时测试文件
        if os.path.exists(out_inp):
            os.remove(out_inp)
        if os.path.exists(template):
            os.remove(template)
