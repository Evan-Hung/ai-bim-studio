"""测试 BHM-DT 智能体工具库。
"""

import sys
import os
import json
import unittest
from pathlib import Path

# 将 src 加入模块路径
sys.path.append(str(Path(__file__).parent.parent / "src"))

from report_layer.agent_tools import AgentTools, get_tools_metadata

class TestAgentTools(unittest.TestCase):

    def test_visual_defect_analysis(self):
        res_str = AgentTools.visual_defect_analysis(450.0, 120.0, 2.5, 0.15)
        res = json.loads(res_str)
        self.assertEqual(res["status"], "success")
        self.assertIn("jtg_h21_initial_grade", res)
        self.assertAlmostEqual(res["physical_dimensions"]["width_mm"], 2.5 * 0.15)

    def test_simulate_spatial_degradation(self):
        res_str = AgentTools.simulate_spatial_degradation(150.0, "C40")
        res = json.loads(res_str)
        self.assertEqual(res["status"], "success")
        self.assertEqual(res["field_size"], "20x20")
        self.assertIn("degraded_properties_edge", res)

    def test_conformal_health_diagnosis(self):
        res_str = AgentTools.conformal_health_diagnosis(25000.0, 1.8, 0.35)
        res = json.loads(res_str)
        self.assertEqual(res["status"], "success")
        self.assertIn("predicted_state_set_indices", res)

    def test_counterfactual_retrofit_optimization(self):
        res_str = AgentTools.counterfactual_retrofit_optimization(22000.0, 1.5, 0.38)
        res = json.loads(res_str)
        self.assertEqual(res["status"], "success")
        self.assertIn("optimal_adjustments", res)

    def test_query_spec_rag(self):
        res_str = AgentTools.query_spec_rag("裂缝宽度限值")
        res = json.loads(res_str)
        self.assertEqual(res["status"], "success")
        self.assertGreater(len(res["retrieved_clauses"]), 0)

    def test_metadata(self):
        meta = get_tools_metadata()
        self.assertEqual(len(meta), 5)
        self.assertEqual(meta[0]["name"], "visual_defect_analysis")

if __name__ == "__main__":
    unittest.main()
