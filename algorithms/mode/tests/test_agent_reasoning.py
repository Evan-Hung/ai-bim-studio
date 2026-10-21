"""测试 BHM-DT 智能体大脑推理流。
"""

import sys
import os
import unittest
from pathlib import Path

# 将 src 加入模块路径
sys.path.append(str(Path(__file__).parent.parent / "src"))

from config_loader import load_yaml_config
from report_layer.agent_brain import AgenticTwinBrain

class TestAgentReasoning(unittest.TestCase):

    def test_react_loop(self):
        config = load_yaml_config()
        brain = AgenticTwinBrain(config)
        
        print("\n" + "=" * 50)
        print("🤖 [BHM-DT Agent 推理过程仿真开始]")
        print("=" * 50)
        
        user_query = "分析三号主梁侧面的混凝土裂缝，并输出符合JTG H21规范的定期检测评估与反事实维护报告。"
        print(f"用户提问: {user_query}\n")
        
        steps_run = 0
        final_ans = None
        
        for step in brain.execute_chat_flow(user_query):
            steps_run += 1
            print(f"【步骤 {step['step']}】")
            print(f"  🧠 思考: {step['thought']}")
            if step["action"]:
                print(f"  🎬 动作: {step['action']}")
                print(f"  📥 输入: {step['action_input']}")
                obs_str = str(step['observation'])
                if len(obs_str) > 100:
                    obs_str = obs_str[:100] + "..."
                print(f"  👁️ 观测: {obs_str}")
            if step["final_answer"]:
                final_ans = step["final_answer"]
                print(f"  🎯 最终专家报告:")
                print(final_ans)
            print("-" * 50)

        self.assertGreater(steps_run, 0)
        self.assertIsNotNone(final_ans)
        self.assertIn("JTG/T H21-2011", final_ans)
        self.assertIn("反事实", final_ans)

if __name__ == "__main__":
    unittest.main()
