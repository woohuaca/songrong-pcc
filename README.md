# 松茸亲子沟通工具箱 Skill 发布包

当前版本：`v1.0.0-beta`

公开仓库：`https://github.com/woohuaca/songrong-pcc`

这是面向小红书平台内 Skill 的公开内测发布包，首发适用家有 4-12 岁孩子的妈妈。它把一个具体冲突场景转化为分龄沟通策略、事前/当下/事后 SOP、家庭任务时间表和可延续的家庭档案卡。

首轮开放 30 个免费内测场景。公开评论只需要“孩子年龄 + 一个具体场景”，不收集姓名、学校、住址、联系方式或医疗信息。

## 上传发布

1. 在小红书 Skill 创建页填写 `skill_config.json` 中的名称与描述。
2. 将 `upload_prompt.md` 作为主提示词上传或粘贴。
3. 平台支持知识库时，添加 `red_skills/songrong-parent-child-communication/references/` 下的文件。
4. 平台支持模板资产时，添加 `assets/` 下的附表与图卡模板。
5. 发布前用 `examples/` 中的三组输入各试一次，并检查安全场景。

平台字段可能更新；如平台只提供一个提示词输入框，单独使用 `upload_prompt.md` 即可完成首发。

## 第一次使用

用户最少输入：孩子年龄、一个具体场景、刚刚发生了什么。

示例：

> 孩子 8 岁，说好七点结束手机，但每次都说再玩五分钟。每天要做作业 30 分钟、阅读 20 分钟，爸爸晚上能负责屏幕收尾。请给我完整方案。

Skill 应输出分龄策略、沟通关键点、不建议说/可以这样说、双向对话、三段 SOP、责任时间表、一个观察项和档案更新建议。

## 下次继续

每次结束时，Skill 先展示建议更新的档案字段，并询问“是否确认更新家庭档案卡？”。用户确认后保存最新版。若平台没有可靠跨会话记忆，让用户下次粘贴家庭档案卡，不重复收集敏感信息。

## 平台能力降级

只有平台明确支持图片和文件生成时，才声称生成 PNG 或 A4 文件。否则输出可直接截图的卡片正文和 Markdown 附表，不虚构下载链接。

本包的 `preview/output/` 提供经过本地验收的视觉样例，并不代表平台一定能动态生成同类文件。

在具备本地文件工具的运行环境中，Skill 会调用 `scripts/generate_artifacts.mjs`，根据每次方案的结构化数据生成 7 张 PNG、可编辑 XLSX、四页 A4 PDF 和验收清单。结构范例见 `examples/artifact-input-9-learning.json`。

## 运行测试

在本目录运行：

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
```

渲染视觉样例需要 Node、Playwright、Artifact Tool 和 Chrome。先用环境变量指定本机运行时：

```bash
export SONGRONG_NODE="/path/to/node"
export SONGRONG_NODE_MODULES="/path/to/node_modules"
export SONGRONG_CHROME="/path/to/chrome"

"$SONGRONG_NODE" red_skills/songrong-parent-child-communication/scripts/generate_artifacts.mjs \
  --input examples/artifact-input-9-learning.json \
  --output preview/output \
  --node-modules "$SONGRONG_NODE_MODULES" \
  --chrome "$SONGRONG_CHROME"
```

没有这些依赖时，核心策略与文本测试仍可运行，附件端到端测试会明确跳过。

## 小红书首发素材

`xhs-posts/` 中已整理三篇待发布内容：

- `087-songrong-skill-launch`：产品亮相，7 张图卡；
- `088-age5-dinner-skill-demo`：6 岁就餐场景演示，7 张图卡；
- `089-songrong-skill-beta-30`：30 人免费内测招募，5 张图卡。

每篇均包含长短正文、标签、置顶评论、回复模板、发布清单和结果记录。素材只完成到本地待发布状态，最终发布仍由账号持有人在小红书后台确认。

## 发布前检查

- 名称、描述和年龄范围与 `skill_config.json` 一致。
- 8 类场景和 3 个年龄段都能正确分流。
- 每次最多 3 条核心规则，包含事前/当下/事后 SOP。
- 时间表写清谁提醒、谁执行、谁复盘。
- 家庭档案更新前得到用户确认。
- 自伤、暴力、虐待、失联或即时危险会停止普通建议。
- 商品介绍不承诺长期记忆、文件下载或孩子行为改变。
- 价格、平台费用和退款规则以实际发布页为准。

## 版权与使用

本项目暂未授予开源许可。除平台审核、正式发布和购买后约定的个人使用外，未经书面许可，不得复制、改编、再分发或商业使用本项目的提示词、策略库、视觉模板与生成脚本。版权所有，保留所有权利。
