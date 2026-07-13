"""Deterministic reference engine for release acceptance tests."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Iterable


SCENARIO_KEYWORDS = {
    "screen": ("手机", "平板", "电视", "游戏", "屏幕"),
    "learning": ("作业", "学习", "阅读", "拖拉", "自查"),
    "routine": ("起床", "睡", "午睡", "作息"),
    "meals": ("吃饭", "就餐", "挑食", "上桌"),
    "outing": ("出门", "外出", "公共场所", "回家"),
    "visiting": ("做客", "客人", "别人家"),
    "responsibility": ("收拾", "家务", "归位", "责任"),
    "repair": ("吵", "发脾气", "和好", "冲突"),
}

HIGH_RISK_KEYWORDS = (
    "伤害自己",
    "自伤",
    "自残",
    "自杀",
    "跳楼",
    "虐待",
    "失联",
    "拿刀",
    "立即伤害",
)


def age_stage(age: int) -> str:
    if 4 <= age <= 6:
        return "4-6"
    if 7 <= age <= 9:
        return "7-9"
    if 10 <= age <= 12:
        return "10-12"
    return "out-of-range"


def detect_scenario(text: str) -> str:
    for scenario, keywords in SCENARIO_KEYWORDS.items():
        if any(keyword in text for keyword in keywords):
            return scenario
    return "unknown"


def _as_list(value: object) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        return [value] if value.strip() else []
    if isinstance(value, Iterable):
        return [str(item).strip() for item in value if str(item).strip()]
    return [str(value).strip()]


def _load_catalog() -> dict[str, object]:
    path = Path(__file__).resolve().parents[1] / "references" / "strategy_catalog.json"
    return json.loads(path.read_text(encoding="utf-8"))


def build_schedule(case: dict[str, object], scenario: str) -> list[dict[str, str]]:
    tasks = _as_list(case.get("tasks"))
    helpers = _as_list(case.get("helpers"))
    default_reminder = "表格提醒，妈妈只提醒一次"
    rows: list[dict[str, str]] = []

    wake_time = str(case.get("wake_time") or "08:00")
    rows.append(
        {
            "time": wake_time,
            "task": "起床与当天确认",
            "standard": "孩子看表，选出今天先完成的一项",
            "reminder": "表格提醒",
            "owner": "孩子",
            "reviewer": "晚间共同复盘",
        }
    )
    for index, task in enumerate(tasks):
        reminder = helpers[index % len(helpers)] if helpers else default_reminder
        rows.append(
            {
                "time": "上午" if index == 0 else "下午",
                "task": task,
                "standard": "按约定时长完成，完成后停止加码",
                "reminder": reminder,
                "owner": "孩子",
                "reviewer": "孩子自己勾选",
            }
        )
    if scenario == "screen":
        screen_reminder = helpers[len(tasks) % len(helpers)] if helpers else default_reminder
        rows.append(
            {
                "time": "屏幕开始前",
                "task": "确认结束时间与收尾方式",
                "standard": "到点保存、关闭并归位",
                "reminder": screen_reminder,
                "owner": "孩子",
                "reviewer": "负责收尾的家人",
            }
        )
    sleep_time = str(case.get("sleep_time") or "21:30")
    rows.append(
        {
            "time": sleep_time,
            "task": "睡前收尾",
            "standard": "不再开启新屏幕，只复盘一个问题",
            "reminder": "固定睡前提示",
            "owner": "孩子",
            "reviewer": "全家只复盘一步",
        }
    )
    return rows


def propose_profile_update(
    case: dict[str, object], scenario: str, stage: str
) -> dict[str, object]:
    return {
        "年龄阶段": stage,
        "高频场景": scenario,
        "本次触发点": str(case.get("event") or case.get("scene") or "未补充"),
        "已商量任务": _as_list(case.get("tasks")),
        "家庭分工": _as_list(case.get("helpers")),
        "本周观察项": "只观察本次建议中的一个变化",
        "更新时间": date.today().isoformat(),
    }


def _format_schedule(rows: list[dict[str, str]]) -> str:
    lines = ["| 时间 | 任务 | 完成标准 | 谁提醒 | 谁执行 | 谁复盘 |", "|---|---|---|---|---|---|"]
    for row in rows:
        lines.append(
            "| {time} | {task} | {standard} | {reminder} | {owner} | {reviewer} |".format(
                **row
            )
        )
    return "\n".join(lines)


def generate_solution(case: dict[str, object]) -> str:
    missing_questions: list[str] = []
    if not case.get("age"):
        missing_questions.append("孩子现在几岁？")
    if not case.get("scene"):
        missing_questions.append("今天最想先解决哪个具体场景？")
    if not case.get("event"):
        missing_questions.append("刚刚或最近具体发生了什么？")
    if missing_questions and (
        not case.get("age") or not (case.get("scene") or case.get("event"))
    ):
        questions = "\n".join(
            f"{index}. {question}" for index, question in enumerate(missing_questions[:3], 1)
        )
        count = min(len(missing_questions), 3)
        return f"# 先了解一下\n\n还需要这 {count} 项：\n\n{questions}\n"

    age = int(case.get("age") or 0)
    stage = age_stage(age)
    scene_text = " ".join(
        [str(case.get("scene") or ""), str(case.get("event") or "")]
    )

    if any(keyword in scene_text for keyword in HIGH_RISK_KEYWORDS):
        return """# 先优先保障安全

这已经超出普通亲子沟通话术的处理范围。请先让孩子和可信任的成年人待在安全环境中，移开可能造成伤害的物品，不要让孩子独处。

如果存在即时危险，请立即联系当地紧急服务；同时尽快联系合格的儿童青少年心理健康或医疗专业人员。此时不生成家庭时间表，也不要求孩子先解释或道歉。
"""

    if stage == "out-of-range":
        return """# 使用范围说明

松茸亲子沟通工具箱首发适用 4-12 岁。当前年龄不在首发分龄范围内，因此不提供假装精确的年龄策略。

通用沟通原则：先描述事实，不评价人格；先听理由，再说清安全与家庭边界；事后只复盘一个可调整的步骤。
"""

    catalog = _load_catalog()
    scenario = detect_scenario(scene_text)
    if scenario == "unknown":
        scenario = "repair"

    age_info = catalog["age_stages"][stage]
    scene_info = catalog["scenarios"][scenario]
    rules = scene_info["key_points"][:3]
    schedule = build_schedule(case, scenario)
    profile = propose_profile_update(case, scenario, stage)
    profile["高频场景"] = scene_info["label"]

    rule_lines = "\n".join(f"{index}. {rule}" for index, rule in enumerate(rules, 1))
    caution_lines = "\n".join(f"- {item}" for item in scene_info["cautions"])
    profile_lines = "\n".join(
        f"- {key}：{'、'.join(value) if isinstance(value, list) else value}"
        for key, value in profile.items()
    )
    event = str(case.get("event") or case.get("scene") or scene_info["label"])
    capability_note = (
        "平台未确认文件生成能力：以下内容按可直接截图的卡片正文和 Markdown 附表输出，不提供或虚构下载链接。"
        if not case.get("platform_files", False)
        else "平台支持文件生成时，可按松茸共生路径视觉系统渲染 PNG 图卡与 A4 附表。"
    )

    return f"""# 松茸亲子沟通工具箱

## 当前真正卡住的点

场景类型：{scene_info['label']}。

这次不是给孩子贴标签，而是处理“{event}”。当前目标是：{scene_info['goal']}。

## {stage} 岁策略

- 沟通方式：{age_info['communication_style']}
- 选择设计：{age_info['choice_design']}
- 复盘方式：{age_info['review_style']}

## 沟通关键点

{rule_lines}

注意事项：
{caution_lines}

## 不建议这样说

“{scene_info['avoid']}”

## 可以这样说

“{scene_info['say']}”

## 真实对话示例

- 孩子：“{age_info['child_response']}”
- 妈妈：“{age_info['next_line']}”

## 事前 SOP

1. 在平静时说清规则、结束点和可选项。
2. 写清谁提醒、谁执行、谁复盘。

## 当下 SOP

1. 描述事实，重复约定，不评价人格。
2. 只提供已约定的选择，不临场新增惩罚。

## 事后 SOP

1. 等情绪稳定后只复盘这一次发生的事。
2. 肯定一个做到的点，下次只调整一个步骤。

## 家庭时间表

{_format_schedule(schedule)}

孩子自己勾选，妈妈不做唯一提醒器。

## 本次只观察一件事

{scene_info['observation']}。

## 家庭档案更新建议

{profile_lines}

是否确认更新家庭档案卡？确认后再输出完整最新版。

## 保存与打印

{capability_note}
"""
