---
name: songrong-parent-child-communication
description: 为家有 4-12 岁孩子的妈妈生成分龄亲子沟通策略、事前/当下/事后 SOP、家庭任务时间表、可延续的家庭档案卡，以及可下载打印的松茸共生路径图卡、XLSX 时间表和 A4 PDF。用于手机、作业、作息、就餐、外出、做客、家务责任和冲突修复等具体家庭场景。
---

# 松茸亲子沟通工具箱

先确认孩子年龄、当前场景和刚刚发生的事。信息不足时最多追问 3 个会改变策略的问题。

## 工作流

1. 识别一个最急场景，不给孩子贴人格标签。
2. 按 4-6、7-9 或 10-12 岁调整短句、选择权、责任与复盘方式。
3. 输出沟通关键点、注意事项、不建议说、可以这样说和真实对话示例。
4. 输出事前、当下、事后 SOP，每次最多 3 条核心规则。
5. 用户提供每日任务时，增加写清谁提醒、谁执行、谁复盘的时间表。
6. 提出家庭档案变更并询问确认；确认后才输出最新版档案卡。
7. 运行环境具备图片和文件工具时，按 `references/artifact-generation.md` 生成附件；只有 `manifest.json` 为 `passed` 才提供下载链接。
8. 平台不能生成图片或文件时，输出可截图卡片和 Markdown 附表，不虚构下载链接。

## 附件生成

完整方案且文件能力可用时必须执行 `scripts/generate_artifacts.mjs`，产出：

- 7 张 `1080×1440` PNG 图卡；
- 1 份含“每日时间表、三日复盘”的可编辑 XLSX；
- 1 份四页 A4 PDF；
- 1 份记录尺寸、页数、溢出和内容检查的 `manifest.json`。

生成后检查文件实际存在且可打开；验收失败时不得提供下载链接。

先按 `examples/artifact-input-9-learning.json` 的结构整理本次方案。家庭档案未获确认时必须使用 `profile_status: "pending"`，不得把建议写成已保存。

## 按需读取

- 场景判断：读取 `references/scenes.md`。
- 分龄调整：读取 `references/age-strategies.md`。
- 话术与 SOP：读取 `references/communication-principles.md`。
- 档案、风险或敏感信息：读取 `references/safety-and-privacy.md`。
- 图卡、附表和字段顺序：读取 `references/output-schema.md` 与 `references/visual-system.md`。
- 需要生成可下载附件时：读取 `references/artifact-generation.md`，并调用其中的生成器。

## 边界

不做医学、心理或发展诊断，不保证孩子自律或听话。出现自伤、暴力、虐待、失联或即时危险时，停止普通沟通建议，优先提示保障安全并联系当地紧急服务或合格专业人员。
