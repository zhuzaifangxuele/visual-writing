# 输入和导出

使用 Python 3.9 或更高版本。源稿、SVG、HTML 仅需标准库。确认本机有中文字体，例如思源黑体和宋体、苹方与宋体、微软雅黑与宋体。避免把设计绑定到特定电脑。图示、标题和正文按区块使用无衬线、衬线与等宽字体，数值采用原单位。

## 卡片输入

写 UTF-8 JSON，下面是一页完整示例。以 scripts/render_cards.py 所在目录的上一级作为 SKILL_DIR。

```json
{
  "series": "构建笔记",
  "cards": [{
    "title": "多等了哪一步",
    "subtitle": "改一行提示语，为什么要等十二分钟？",
    "body": [
      "小林只改了一行文案。构建机却把没动过的依赖重新编译了一遍。",
      "他按阶段对照日志，发现两次构建用了不同的缓存目录。"
    ],
    "idea": "先找出最费时的一步，再决定从哪儿改。",
    "verb": "看日志",
    "action": "核对两次构建用的缓存目录，再检查命中记录。",
    "source": "示例数据",
    "chart": {
      "type": "bars", "heading": "一次构建的分段耗时",
      "alt": "编译依赖耗时九分钟，编译应用两分钟，打包一分钟。",
      "unit": "分钟",
      "rows": [
        {"name": "依赖编译", "value": 9, "tone": "accent"},
        {"name": "应用编译", "value": 2},
        {"name": "打包", "value": 1}
      ]
    }
  }]
}
```

每张卡片用 1–2 段 body。单行标题、副标题、图题、标签及来源不能硬换行。正文、结论与行动允许用 JSON 的换行符控制断句。source 放短出处或“原理示意”“模拟数据”，长来源清单放在作品旁。chart 必需 type、heading、alt（读屏所需的图意和关键数值），hint 可选。序号和总页数自动生成，切勿手填原作者署名。所有图形均可另存为独立 SVG。

## 每类 chart 的附加字段

下面是原有七种图。更多[期刊式构图](editorial.md)可直接放进 chart，卡片题色与提示条随同一张图的 theme 变化。

- bars 横条对比。unit 共用单位，rows 为 2–5 个对象，每项含 name、非负 value 和可选 tone（base、accent 或 warn）。数值从零开始。只突出最重要的一项。
- series 两组样本。unit 共用单位，limit 正阈值，rows 两个对象，分别给 name 和等长非负数组 values，长度 2–48。只在严格大于阈值时标红。不能抽掉慢样本来凑长度。原始样本过多时按用户认可的口径聚合或自画。
- segments 分段图。unit 共用单位，labels 为 2–4 个阶段名，focus 为焦点阶段下标（从 0 开始）。rows 为 2–3 个对象，每项有 name 和与标签等长的非负数组 values。自动按行求和。
- dots 缺失与覆盖。labels 为 3–12 个列名，rows 两个对象，分别给 name 和与标签等长的 values。每值为 0–6 的整数或 null。缺失用虚线和问号。图注说清一个点代表什么。
- nested 逐层包含。layers 数组从外到内给 2–4 个对象，每层有 name 和简短 note。最内层建议不超过 12 个字。如 {"layers":[{"name":"整机","note":"多路插槽"},{"name":"一颗处理器","note":"包含多个核心"},{"name":"单个核心","note":"观察对象"}]}。
- network 中心依赖。hub 是 1–3 字的中心名，count 是 3–8 的外围节点数，captions 为两个短句，分别描述中心在场和移除后。如 {"hub":"审核人","count":4,"captions":["四条申请共用一人","此人缺席，审批暂停"]}。
- steps 顺序图。items 为 2–5 个对象，每项含 name、简短 note 和可选布尔 focus。示例 {"items":[{"name":"提交","note":"记录版本"},{"name":"构建","note":"生成制品","focus":true},{"name":"验证","note":"运行用例"}]}。

series、segments、dots 的完整输入见 [卡片源稿](../assets/cards/example.json)。数值不要拼接单位，不省略条件。均值展示会四舍五入，普通值最多保留三位小数，极值使用有效数字，必要时统一换算单位。数字未必能在图上逐个显示，保留源稿供复核。

## 单独配图

需要独立配图时只写 figures 数组，每个元素使用上述 chart 格式。在 heading、hint 中保留必要条件、单位及示例标记。alt 补充图意，不能替代肉眼可见的必要说明。

```json
{"figures":[{"type":"network","heading":"唯一的审批人休假后","hint":"每个外围圆代表一条申请","alt":"三条申请都依赖同一名审批人，审批人缺席时三条申请全部等待。","hub":"审批人","count":3,"captions":["三条申请共用一人","审批人缺席，三条都在等"]}]}
```

```bash
python3 "$SKILL_DIR/scripts/render_cards.py" figures.json --figures-only --check
python3 "$SKILL_DIR/scripts/render_cards.py" figures.json --figures-only -o figures-01
```

卡片页脚的 source 不会自动写入独立图。在 hint 里补上示例标记或短出处。独立模式只生成 NN-figure.svg。需要 PNG 时用 Inkscape 单独导出。保留用户指定的图注和数据出处。

## 卡片导出

```bash
python3 "$SKILL_DIR/scripts/render_cards.py" cards.json --check
python3 "$SKILL_DIR/scripts/render_cards.py" cards.json -o edition-01 --figures --png --pdf
```

- 仅使用 Python 时去掉 --png 和 --pdf，仍会生成每页 SVG、cards.json 和自包含的 index.html。单独打开 HTML 可点击保存 SVG/PNG 或打印为 PDF。禁用 JavaScript 的预览器仍能阅读原图。
- 批量 PNG 和 PDF 优先使用 Inkscape，多页 PDF 还需 pdfunite。也可使用桌面版 Chrome、Edge、Chromium 或带本地浏览器的 Playwright。浏览器从本地文件渲染。若导出失败，检查本机工具或采用 HTML 内建操作，不必将内容上传第三方。
- --figures 额外生成 NN-figure.svg，从同一 chart 重新绘制为标准尺寸，与独立配图模式一致，可直接插入长文。用于在整套卡片外附送图形。单图转 PNG 可调用 inkscape NN-figure.svg --export-filename=figure.png。图例依赖正文的条件时，移至图注。
- 新目录避免覆盖成品。返回码 2 表示输入、排版或写入错误，3 表示 SVG、HTML 已写入但附加导出失败。先更正源稿或环境，再用新目录渲染。脚本不会核验语义、原始来源、假设和当地字体，必须查看成品。
