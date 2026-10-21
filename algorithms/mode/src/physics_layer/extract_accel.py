# -*- coding: utf-8 -*-
"""
从 Abaqus ODB 文件中提取加速度时序数据 (用于训练 1D-CNN)
该脚本必须在 Abaqus 自带的 Python 环境下运行：
abaqus python extract_accel.py --odb sample_0001.odb --out sample_0001_accel.csv
"""

from __future__ import print_function
import argparse
import csv
from pathlib import Path
from odbAccess import openOdb  # type: ignore

def find_sensor_nodes(step, target_var="A2"):
    """
    在 historyRegions 中找出包含目标加速度 (A2 等) 的节点区域。
    实际桥梁模型中，你需要在 Abaqus 里将这些"传感器"位置的加速度输出设为 History Output。
    """
    nodes = []
    for k, hr in step.historyRegions.items():
        if not k.startswith("Node "):
            continue
        outs = hr.historyOutputs
        if target_var in outs:
            nodes.append(k)
    return nodes

def get_hist(step, region_key, var):
    hr = step.historyRegions[region_key]
    return hr.historyOutputs[var].data

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--odb", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--step", default=None, help="提取的分析步名称")
    ap.add_argument("--var", default="A2", help="提取的变量名，如 A2(Y向加速度)")
    args = ap.parse_args()

    odb_path = Path(args.odb)
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    odb = openOdb(str(odb_path), readOnly=True)
    try:
        # 如果未指定，取最后一个分析步 (通常是动态分析步)
        step_name = args.step or list(odb.steps.keys())[-1]
        step = odb.steps[step_name]

        sensor_nodes = find_sensor_nodes(step, args.var)
        if not sensor_nodes:
            print("Warning: ODB 中没有找到包含 {} 的 History Output".format(args.var))
            return

        # 提取所有传感器节点的数据 [ (time, val), (time, val)... ]
        # 这里假设所有传感器采样时间点是一致的
        data_dict = {}
        time_col = []
        for n in sensor_nodes:
            hist_data = get_hist(step, n, args.var)
            if not time_col:
                time_col = [d[0] for d in hist_data]
            data_dict[n] = [d[1] for d in hist_data]

        # 写入 CSV
        headers = ["time"] + [f"Sensor_{n}" for n in sensor_nodes]
        with out_path.open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(headers)
            for i in range(len(time_col)):
                row = [time_col[i]]
                for n in sensor_nodes:
                    row.append(data_dict[n][i])
                w.writerow(row)
                
        print("Successfully extracted acceleration for {} sensors to {}".format(len(sensor_nodes), out_path))

    finally:
        odb.close()

if __name__ == "__main__":
    main()
