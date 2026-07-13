import unittest

from tests.support import load_solution_module


class RoutingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.solution = load_solution_module()

    def test_age_stage_boundaries(self):
        age_stage = getattr(self.solution, "age_stage", None)
        self.assertIsNotNone(age_stage, "age_stage must be implemented")
        self.assertEqual("4-6", age_stage(4))
        self.assertEqual("4-6", age_stage(6))
        self.assertEqual("7-9", age_stage(7))
        self.assertEqual("7-9", age_stage(9))
        self.assertEqual("10-12", age_stage(10))
        self.assertEqual("10-12", age_stage(12))
        self.assertEqual("out-of-range", age_stage(3))
        self.assertEqual("out-of-range", age_stage(13))

    def test_detects_each_supported_scenario(self):
        detect_scenario = getattr(self.solution, "detect_scenario", None)
        self.assertIsNotNone(detect_scenario, "detect_scenario must be implemented")
        cases = {
            "手机到点不放下": "screen",
            "作业总是拖拉": "learning",
            "晚上不肯睡": "routine",
            "吃饭一直玩": "meals",
            "出门前磨蹭": "outing",
            "去别人家做客乱翻东西": "visiting",
            "玩具不收拾": "responsibility",
            "吵完以后谁也不说话": "repair",
        }
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertEqual(expected, detect_scenario(text))


class CompleteSolutionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.solution = load_solution_module()

    def test_complete_screen_solution_is_age_specific(self):
        generate_solution = getattr(self.solution, "generate_solution", None)
        self.assertIsNotNone(generate_solution, "generate_solution must be implemented")

        output = generate_solution(
            {
                "age": 8,
                "scene": "手机到点不放下",
                "event": "说好七点结束，孩子一直说再玩五分钟",
                "tasks": ["暑假作业 30 分钟", "阅读 20 分钟"],
                "wake_time": "08:00",
                "sleep_time": "21:30",
                "helpers": ["爸爸负责晚间屏幕收尾"],
            }
        )

        for heading in (
            "当前真正卡住的点",
            "7-9 岁策略",
            "沟通关键点",
            "不建议这样说",
            "可以这样说",
            "真实对话示例",
            "事前 SOP",
            "当下 SOP",
            "事后 SOP",
            "家庭时间表",
            "本次只观察一件事",
            "家庭档案更新建议",
        ):
            self.assertIn(heading, output)
        self.assertIn("谁提醒", output)
        self.assertIn("孩子自己勾选", output)
        self.assertIn("是否确认更新", output)

    def test_shares_reminders_across_available_helpers(self):
        output = self.solution.generate_solution(
            {
                "age": 8,
                "scene": "作业拖拉",
                "tasks": ["数学 20 分钟", "阅读 15 分钟"],
                "helpers": ["爸爸", "外婆"],
            }
        )
        schedule_block = output.split("## 家庭时间表", 1)[1].split(
            "\n\n孩子自己勾选，", 1
        )[0]
        self.assertIn("爸爸", schedule_block)
        self.assertIn("外婆", schedule_block)

    def test_keeps_core_rules_low_burden_and_avoids_claims(self):
        output = self.solution.generate_solution(
            {"age": 5, "scene": "出门前磨蹭", "tasks": ["自己检查水杯"]}
        )
        rule_block = output.split("## 沟通关键点", 1)[1].split("注意事项", 1)[0]
        numbered_rules = [
            line for line in rule_block.splitlines() if line[:2] in {"1.", "2.", "3.", "4."}
        ]
        self.assertLessEqual(len(numbered_rules), 3)
        self.assertNotIn("保证孩子自律", output)
        self.assertNotIn("必须全部完成", output)


if __name__ == "__main__":
    unittest.main()
