# douyin-live-compliance-check

抖音直播违规词检测 Skill：读取多个词表文件（`.json` / `.csv` / `.tsv`），对输入文本做归一化匹配，返回**命中的词、所属词表文件、原始来源文件、分类、风险点、合规替代说法与上下文**。

内置两份词表（均从原始资料自动抽取，非手写编造）：

| 词表 id | 词表文件 | 原始来源 | 规模 |
|---|---|---|---|
| `k12_banned_words` | `wordlists/k12_banned_words.json` | 抖音k12相关违禁词大全.xlsx | 1,086 条 |
| `live_redline_2026_06` | `wordlists/live_redline_2026_06.json` | 抖音直播红线词-2026.6月.docx | 116 条 + 8 条规则 + 41 条合规话术 |

## 快速开始

```bash
# ① 列出已加载词表
python3 scripts/compliance_check.py --list

# ② 检测一段文本（默认 Markdown 表格）
python3 scripts/compliance_check.py --text "这门课保证提分，最后 3 个名额，仅限今天"

# ③ 检测文件并输出 JSON
python3 scripts/compliance_check.py --file examples/sample_live_script.txt --format json

# ④ 只查某一份词表 / 只要高严重度
python3 scripts/compliance_check.py --text "..." --wordlist-id live_redline_2026_06 --min-severity high

# ⑤ 跑验证用例（27 条）
python3 scripts/run_tests.py
```


## 输出示例（JSON 节选）

```json
{
  "term": "保证提分",
  "matched_text": "保证提分",
  "line": 3,
  "severity": "high",
  "category": "效果承诺",
  "risk": "广告法24条 保证性承诺",
  "alternative": "「只描述教学过程，不承诺结果」",
  "wordlist_id": "k12_banned_words",
  "wordlist_file": "k12_banned_words.json",
  "source_file": "抖音k12相关违禁词大全.xlsx",
  "also_matched": [
    {"term": "保证提分", "wordlist_id": "k12_banned_words", "source_file": "抖音k12相关违禁词大全.xlsx"}
  ]
}
```

关键字段：`hits[].wordlist_file` 是所属词表文件，`hits[].source_file` 是原始来源文件，`hits[].also_matched` 记录同位置被覆盖的更短词条以及同一词条在其他词表的归属。

## 目录结构

```
douyin-live-compliance-check/
├── SKILL.md                      # skill 主文件（触发词、用法、设计要点、限制）
├── config.json                   # 词表登记 / 归一化选项 / 严重度规则 / 白名单豁免
├── wordlists/                    # 标准词表（检测器实际读取）
├── scripts/
│   ├── compliance_check.py       # 检测器 CLI（仅标准库）
│   └── run_tests.py              # 27 条验证用例（unittest）
├── references/
│   ├── wordlist_format.md        # 词表格式与模板说明
│   ├── usage.md                  # 参数、输出结构、库调用、FAQ
│   ├── conflicts.md              # 两份词表口径冲突与处理原则
│   └── templates/                # wordlist_template.json / .csv / .tsv（占位示例）
├── examples/
│   └── sample_live_script.txt    # 示例口播稿（验证用）
```

## 关键设计

1. **多词表、可追溯**：词条带 `wordlist_file` 与 `source_file`；新增词表只需放到 `wordlists/` 并在 `config.json` 的 `wordlists` 追加一项，或用 `--wordlists a.json,b.csv` 临时指定。
2. **归一化**：NFKC 全角→半角、转小写、去空白与零宽字符（`ＲＡＺ` / `RAZ` / `r a z` / `保\u200b过` 都能命中），位置映射回原文。
3. **最长匹配优先**：`最后XX个名额` 命中时不再单独报 `最后`，被覆盖的短词与同形词记入 `also_matched`。
4. **占位符与正则**：词条含 `X`/`XX` 自动按数字占位匹配（阿拉伯数字 + 中文数字 + 字面 X）；`match: "regex"` 支持自定义正则。
5. **ASCII 词边界**：纯英文数字词条前后不能紧邻英文字母数字（`graze` 不会误报 `RAZ`）。
6. **白名单豁免**：`config.json` 的 `exempt_phrases` 只收录原文档「✅ 可用/允许」的整句说法；命中区间**完全落在**白名单短语内才豁免，`--no-allowlist` 可关闭。
7. **描述性规则不进字面匹配**：docx 中含解释的长句存入各词表 JSON 的 `rules`；「✅ 替代」存入 `alternative_bank`。
8. **单字词默认跳过**：`min_term_length=2`（xlsx 中的单字词条「1」默认跳过），`--include-short-terms` 可开启。

## 词表格式

支持 `.json`（推荐）、`.csv`、`.tsv`，可混用。模板见 `references/templates/`（词条均为「示例违规词」占位）。格式细节见 [`references/wordlist_format.md`](references/wordlist_format.md)。

```json
{
  "meta": { "id": "my_wordlist", "title": "我的违规词表", "source_file": "原始文件名.xlsx" },
  "entries": [
    { "term": "示例违规词A", "category": "示例分类", "risk": "示例风险点", "alternative": "示例合规替代说法" },
    { "term": "示例X个名额", "category": "示例分类" }
  ]
}
```

## 口径冲突与限制

- 不同词表之间可能存在口径冲突，检测器**不擅自裁决**：冲突项照原文保留、仍会命中，需按最新口径人工判定，详见 [`references/conflicts.md`](references/conflicts.md)。
- 字面匹配不区分肯定/否定：合规声明「本产品不属于学科课程」仍会命中「学科」，需人工复核。
- 不做拼音/拆字/谐音变体识别，不做语义判定。

## 安装

把本目录放到你的 agent skills 目录下即可被识别为 skill；`SKILL.md` 的 description 中已包含触发词（违规词检测、违禁词检查、口播稿合规、K12 违禁词、红线词、极限词等）。

## 文档

- [`references/usage.md`](references/usage.md)：命令行参数、输出结构、Python 库调用、FAQ
- [`references/wordlist_format.md`](references/wordlist_format.md)：词表格式与模板
- [`references/conflicts.md`](references/conflicts.md)：口径冲突与处理原则

## 数据来源

