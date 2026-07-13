# 附件生成协议

仅在运行环境具备 Node.js、浏览器、Playwright 和 `@oai/artifact-tool` 时执行。生成文件必须放在本次任务目录，不写入 Skill 根目录。

## 输入

以 `examples/artifact-input-9-learning.json` 为结构范例，创建本次 `artifact-input.json`。必须包含：

- 基础场景：`case_id`、`title`、`age`、`scene_label`、封面标题与当前卡点；
- 策略内容：3 个关键点、成对话术、双向对话、三段 SOP；
- 时间安排：`schedule_card` 和完整 `schedule`；
- 附表内容：共同边界、选择、提醒句、未做到的处理和家庭分工；
- 档案内容：3 个摘要、完整档案字段和 `profile_status`。

时间表每行必须包含 `time`、`task`、`standard`、`reminder`、`owner`、`reviewer`。不要新增用户未提出的学习任务。允许增加“可调整的家庭活动”空行，但不能写成强制任务。

档案未获用户确认时使用：

```json
{"profile_status": "pending"}
```

用户明确确认后才改为 `confirmed` 并更新档案日期。

## 执行

先通过工作区依赖工具取得 Node.js 与 `node_modules` 路径，再执行：

```bash
NODE scripts/generate_artifacts.mjs \
  --input TASK_DIR/artifact-input.json \
  --output TASK_DIR/output \
  --node-modules NODE_MODULES \
  --chrome CHROME_PATH
```

`--chrome` 可省略，但运行环境必须能启动 Playwright 浏览器。

## 验收

读取 `TASK_DIR/output/manifest.json`，仅当以下条件同时满足才交付链接：

- `status` 为 `passed`；
- `cards` 恰好 7 张，每张为 `1080×1440`；
- `pdf_pages` 为 4；
- `layout_issues` 和 `missing_text` 都为空；
- `songrong-schedule.xlsx` 与 `songrong-annexes-a4.pdf` 实际存在且可打开。

任一检查失败时先修正输入长度或内容结构并重新生成。无法修正或环境不支持时，明确降级为可截图正文和 Markdown 表格，不提供虚构链接。
