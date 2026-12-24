---
name: douyin-live-compliance-check
description: 抖音直播违规词检测。读取多个词表文件（json/csv/tsv），对输入文本做归一化匹配，返回命中词、所属词表文件、原始来源文件、分类、风险点、合规替代说法与上下文。内置两份词表：抖音 K12 相关违禁词大全（1086 条）、抖音直播红线词 2026.6 月版（116 条）。触发词：违规词检测、违禁词检查、合规检查、口播稿合规、直播话术合规、切片文案检测、K12 违禁词、红线词、极限词、广告法违禁词、敏感词扫描。
---

# 抖音直播违规词检测（douyin-live-compliance-check）

对直播口播稿、切片文案、商品标题、评论区置顶、客服话术等文本做违规词扫描，**输出每个命中词属于哪份词表、哪个原始文件**，并给出风险点与合规替代说法。

## 什么时候用

- 用户给出任意直播/短视频/商品/客服文本，要求查违规词、违禁词、敏感词、合规风险；
- 用户提到「红线词」「极限词」「K12 违禁词」「广告法」「口播稿检查」；
- 直播复盘链路（录制 → 转写 → 文稿整理 → 话术分析）中，转写稿整理完成后追加合规扫描；
- 用户要求新增/更新词表后验证。

## 目录结构

```
<skill-dir>/
├── SKILL.md                      # 本文件
├── config.json                   # 词表登记、归一化/匹配选项、严重度规则、白名单豁免短语
├── wordlists/                    # 标准词表（检测器实际读取）
│   ├── k12_banned_words.json     # 1086 条 ← 抖音k12相关违禁词大全.xlsx
│   ├── live_redline_2026_06.json # 116 条 + 8 条规则 + 41 条合规话术 ← 抖音直播红线词-2026.6月.docx
├── scripts/
│   ├── compliance_check.py       # 检测器 CLI（仅标准库）
│   └── run_tests.py              # 27 条验证用例（unittest）
├── references/
│   ├── wordlist_format.md        # 词表格式与模板说明
│   ├── usage.md                  # 命令行参数、输出结构、库调用、FAQ
│   ├── conflicts.md              # 两份词表口径冲突与处理原则
│   └── templates/                # wordlist_template.json / .csv / .tsv
└── examples/
    └── sample_live_script.txt    # 示例口播稿（验证用）
```

## 核心用法

```bash
S=<skill-dir>

# 检测文本（默认 Markdown 表格）
python3 $S/scripts/compliance_check.py --text "这门课保证提分，最后3个名额"

# 检测文件，输出 JSON（推荐给 agent 解析）
python3 $S/scripts/compliance_check.py --file <文本文件> --format json

# 只看某份词表 / 只要高严重度
python3 $S/scripts/compliance_check.py --text "..." --wordlist-id live_redline_2026_06
python3 $S/scripts/compliance_check.py --text "..." --min-severity high

# 列出已加载词表
python3 $S/scripts/compliance_check.py --list
```

**返回给用户时**，把 `hits` 整理成表格，必须包含：命中词 / 命中原文片段 / 行号 / 严重度 / **所属词表文件（`source_file`）** / 分类 / 风险点 / 合规替代 / 上下文；高严重度排前。`hits` 为空则直接说「未命中」。遇到 `references/conflicts.md` 里的冲突词或否定句命中（如「不属于学科课程」仍命中「学科」），补一句「需人工确认口径」。

## 关键设计（改词表/改代码前必读）

1. **词表来源可追溯**：每条词条带 `wordlist_file`（wordlists/*.json）与 `source_file`（原始 docx/xlsx 文件名）；结果里同时给出。
2. **归一化**：NFKC 全角→半角、转小写、去空白与零宽字符；「ＲＡＺ」「RAZ」「r a z」「保\u200b过」都能命中。索引映射回原文位置，`start/end/line/context` 都基于原文。
3. **最长匹配优先**：alternation 按词条长度降序编译；同一位置命中「最后XX个名额」时不再单独报「最后」，被覆盖的短词与同形词记入 `also_matched`。
4. **占位符**：词条含 `X`/`XX`（如 `最后XX个名额`、`X天速成`、`学完达到 XX 水平`）自动转数字占位匹配（阿拉伯数字+中文数字+字面 X）；`match:"regex"` 支持自定义正则。
5. **ASCII 词边界**：纯英文数字词条（RAZ/Phonics/KET 等）前后不能紧邻英文字母数字，`graze` 不会误报 RAZ；前后接中文仍命中。
6. **白名单豁免**：`config.json` 的 `exempt_phrases` 只收原文档「✅ 可用/允许」的整句说法；命中区间**完全落在**白名单短语内才豁免（如「原版阅读素材」内的「原版阅读」），`summary.suppressed_by_allowlist` 记录处数；`--no-allowlist` 可关。
7. **描述性规则不进字面匹配**：docx 里含解释的长句（如「虚假原价：外面卖 199，今天 9.9（无 7 天真实成交价依据）」）存到各词表 JSON 的 `rules`，避免误报；「✅ 替代」存 `alternative_bank`。
8. **单字词默认跳过**：xlsx 有单字词条「1」，`min_term_length=2` 默认跳过（`summary.terms_skipped_short=1`），`--include-short-terms` 可开。
9. **冲突不裁决**：不同词表口径可能冲突，冲突项照原文保留、仍会命中，需人工按最新口径判定，详见 `references/conflicts.md`。

## 新增 / 更新词表

- 支持 `.json`（推荐）、`.csv`、`.tsv`，格式见 `references/wordlist_format.md` 与 `references/templates/`；
- 放到 `wordlists/` 后在 `config.json` → `wordlists` 追加 `{id, path, enabled, note}`，`--list` 验证即生效；
- 临时试用不改 config：`--wordlists a.json,path/to/b.csv`；

## 验证

```bash
python3 <skill-dir>/scripts/run_tests.py
# Ran 28 tests ... OK
```

## 依赖

- 检测：Python 3.13 标准库即可。

## 已知限制

- 字面匹配不区分肯定/否定：合规声明句「本产品不属于学科课程」仍会命中「学科」，需人工复核；
- 不做变体/拼音/拆字/谐音识别（如「提 分」中间插非空白字符、「提fen」）；
- 不做语义判定，描述性规则只在 `rules` 里供人工对照；
- 词表口径以平台最新规则为准，过期需人工更新 `wordlists/`。
