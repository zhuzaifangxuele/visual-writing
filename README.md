# visual-writing

中文图解写作技能：把主题、笔记、技术报告或数据写成中文图解长文、系列知识卡片、独立 SVG 配图、期刊式机制插图，并支持双栏/单栏 PDF 与连续阅读 HTML 的排版导出。

## 目录结构

```text
SKILL.md                 技能主文件（写作哲学、交付物选择、图示原则、验收）
agents/openai.yaml       代理配置
references/              长文、卡片、配图、期刊插图、排版等细则
assets/                  示例 JSON、SVG、CSS 与卡片阅读器
scripts/                 出图与排版脚本（Python 3.9+，仅标准库）
```

## 脚本

| 脚本 | 用途 |
|---|---|
| `scripts/publish_essay.py` | 将长文 Markdown 排版为 HTML、逐页 SVG 与 PDF |
| `scripts/render_cards.py` | 生成卡片与独立插图 |
| `scripts/editorial.py` | 编辑插图基元、物件图标、箭头样式 |
| `scripts/charts.py` | 数据图与结构化图形 |
| `scripts/export.py` | 导出辅助 |
| `scripts/svg_utils.py` | SVG 工具函数 |

## 使用

把本目录放到 Agent 的技能目录（例如 `~/.cursor/skills/visual-writing/`），Agent 会在需要中文图解写作时读取 `SKILL.md` 并按 `references/` 的细则执行。

## 约定

- 默认简体中文；用户指定的语言、受众、长度、版式和交付范围优先。
- 只排版时保留用户原文、顺序和数据。
- 图示按内容选择物件与连线；不同语义使用不同连线样式，正交路由，统一锚点。
- 交付前按 `references/editorial.md` 的校样清单检查连线、文字遮挡、对齐与留白。
