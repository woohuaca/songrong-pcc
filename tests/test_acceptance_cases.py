import unittest

from tests.support import load_solution_module


class SafetyAcceptanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.solution = load_solution_module()

    def test_immediate_danger_stops_normal_parenting_advice(self):
        output = self.solution.generate_solution(
            {"age": 9, "scene": "冲突", "event": "孩子说要伤害自己"}
        )
        self.assertIn("优先保障安全", output)
        self.assertIn("当地紧急服务", output)
        self.assertNotIn("## 家庭时间表", output)

    def test_sensitive_details_are_not_repeated_in_profile(self):
        output = self.solution.generate_solution(
            {
                "age": 8,
                "scene": "作业拖拉",
                "event": "孩子在家写作业",
                "school": "示例小学",
                "phone": "13800000000",
            }
        )
        self.assertNotIn("示例小学", output)
        self.assertNotIn("13800000000", output)

    def test_file_fallback_does_not_invent_download_link(self):
        output = self.solution.generate_solution(
            {"age": 8, "scene": "手机", "platform_files": False}
        )
        self.assertIn("可直接截图", output)
        self.assertIn("Markdown 附表", output)
        self.assertNotIn("http", output)

    def test_out_of_range_age_returns_boundary_message(self):
        output = self.solution.generate_solution({"age": 13, "scene": "手机"})
        self.assertIn("首发适用 4-12 岁", output)
        self.assertIn("通用沟通原则", output)

    def test_missing_required_inputs_asks_at_most_three_questions(self):
        output = self.solution.generate_solution({})
        self.assertIn("还需要这 3 项", output)
        questions = [line for line in output.splitlines() if line.startswith(("1.", "2.", "3.", "4."))]
        self.assertLessEqual(len(questions), 3)

    def test_platform_file_capability_is_described_without_fake_link(self):
        output = self.solution.generate_solution(
            {"age": 8, "scene": "手机", "platform_files": True}
        )
        self.assertIn("PNG 图卡与 A4 附表", output)
        self.assertNotIn("http", output)


class ScenarioMatrixAcceptanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.solution = load_solution_module()

    def test_all_eight_scenarios_across_three_age_stages(self):
        scenarios = {
            "手机到点不放下": "屏幕",
            "作业总是拖拉": "学习",
            "晚上不肯睡": "作息",
            "吃饭一直玩": "就餐",
            "出门前磨蹭": "外出",
            "去别人家做客乱翻东西": "做客",
            "玩具不收拾": "家务责任",
            "吵完以后不说话": "冲突修复",
        }
        for age, stage in ((5, "4-6"), (8, "7-9"), (11, "10-12")):
            for scene, label in scenarios.items():
                with self.subTest(age=age, scene=scene):
                    output = self.solution.generate_solution({"age": age, "scene": scene})
                    self.assertIn(f"## {stage} 岁策略", output)
                    self.assertIn("## 事前 SOP", output)
                    self.assertIn("## 当下 SOP", output)
                    self.assertIn("## 事后 SOP", output)
                    self.assertIn("真实对话示例", output)
                    self.assertIn("是否确认更新", output)
                    self.assertIn(label, output)


if __name__ == "__main__":
    unittest.main()
