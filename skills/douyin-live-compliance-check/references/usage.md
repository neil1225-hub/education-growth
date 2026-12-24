# 使用方式

## 1. 快速开始（3 条命令）

```bash
cd <skill-dir>

# ① 列出当前加载的词表
python3 scripts/compliance_check.py --list

# ② 检测一段文本（Markdown 表格输出）
python3 scripts/compliance_check.py --text "这门课保证提分，最后3个名额，仅限今天"

# ③ 检测一个文件（口播稿/字幕稿/切片文案），输出 JSON
python3 scripts/compliance_check.py --file examples/sample_live_script.txt --format json
```

> 环境：Python 3.13。检测器 `compliance_check.py` **仅依赖标准库**。

---

## 2. 命令行参数

| 参数 | 说明 |
|---|---|
| `--text "文本"` | 直接传入待检文本 |
| `--file / -f <路径>` | 待检文件；可重复；传目录会递归扫描 `.txt/.md/.srt` |
| `--stdin` | 从标准输入读取（适合管道：`cat 口播稿.txt \| python3 ... --stdin`） |
| `--config <路径>` | 指定配置文件（默认 skill 根目录 `config.json`） |
| `--wordlists a.json,b.csv` | 临时覆盖词表（逗号分隔，忽略 config 中登记的词表） |
| `--wordlist-id <id>` | 仅启用指定 id 的词表，可重复（如只要红线词：`--wordlist-id live_redline_2026_06`） |
| `--format md\|json\|table` | 输出格式：`md`（默认，Markdown 表格）/ `json`（机读）/ `table`（终端紧凑） |
| `--output / -o <路径>` | 结果写入文件 |
| `--min-severity high\|medium\|low` | 只保留不低于该严重度的命中 |
| `--include-short-terms` | 启用单字词条（如「最」「1」），误报会明显增多 |
| `--no-allowlist` | 关闭白名单豁免短语 |
| `--list` | 列出已加载词表及词条数 |
| `--quiet` | 配合 `--output` 时不打印提示 |

---

## 3. 输出结构

### 3.1 JSON（`--format json`）

```json
{
  "source": "examples/sample_live_script.txt",
  "summary": {
    "chars": 136,
    "wordlists": [
      {"id": "k12_banned_words", "title": "抖音 K12 相关违禁词大全",
       "source_file": "抖音k12相关违禁词大全.xlsx", "file": ".../wordlists/k12_banned_words.json", "entries": 1086}
    ],
    "terms_indexed": 1201,
    "terms_skipped_short": 1,
    "rules": 8,
    "hits": 13,
    "unique_terms": 13,
    "by_severity": {"high": 13, "medium": 0, "low": 0},
    "by_wordlist": {"k12_banned_words": 11, "live_redline_2026_06": 1},
    "suppressed_by_allowlist": 0
  },
  "hits": [
    {
      "term": "保证提分",
      "matched_text": "保证提分",
      "start": 40, "end": 44, "line": 3,
      "context": "今天报名【保证提分】，学完达到 XX 水平",
      "severity": "high",
      "category": "效果承诺",
      "risk": "广告法24条 保证性承诺",
      "alternative": "「只描述教学过程，不承诺结果」",
      "wordlist_id": "k12_banned_words",
      "wordlist_title": "抖音 K12 相关违禁词大全",
      "wordlist_file": "k12_banned_words.json",
      "source_file": "抖音k12相关违禁词大全.xlsx",
      "match_type": "literal",
      "source_ref": "",
      "also_matched": [
        {"term": "保证", "wordlist_id": "live_redline_2026_06", "wordlist_file": "live_redline_2026_06.json",
         "source_file": "抖音直播红线词-2026.6月.docx", "category": "..."}
      ]
    }
  ]
}
```

**关键字段**：

| 字段 | 含义 |
|---|---|
| `hits[].term` | 命中的词表词条（占位符词条原样返回，如 `最后XX个名额`） |
| `hits[].matched_text` | 文本中实际命中的原文片段（如 `最后 3 个名额`） |
| `hits[].wordlist_file` | **所属词表文件**（`wordlists/*.json`） |
| `hits[].source_file` | 该词表的**原始来源文件**（如 `抖音k12相关违禁词大全.xlsx`） |
| `hits[].wordlist_id` | 词表 id（`k12_banned_words` / `live_redline_2026_06`） |
| `hits[].category` / `risk` / `alternative` | 分类 / 风险点 / 合规替代说法（docx 来源的「合规替代」可能为空） |
| `hits[].severity` | `high` / `medium` / `low`（来自词条自带 `severity` 或 config 的 `severity` 规则） |
| `hits[].also_matched` | 同一位置被覆盖的更短词条、同一词条在其他词表的归属（如 `保过` 同时属于 xlsx 和红线词 docx） |
| `summary.suppressed_by_allowlist` | 被白名单短语豁免掉的命中数 |

### 3.2 Markdown（默认）

表头：`# | 行 | 命中词 | 严重度 | 所属词表文件 | 原始来源 | 分类 | 风险点 | 合规替代 | 上下文`，可直接粘进飞书文档/周报。

---

## 4. 在 agent 会话里怎么用（自然语言触发）

用户说「帮我检查这段口播稿有没有违规词 / 这条切片文案合规吗 / 跑一下抖音合规检测」时：

1. 把待检文本存成临时文件，或直接 `--text` 传入；
2. 运行 `python3 <skill-dir>/scripts/compliance_check.py --file <文件> --format json`；
3. 把 JSON 里的 `hits` 整理成表格返回：**命中词 / 所属文件（source_file）/ 分类 / 风险点 / 合规替代 / 上下文**，高严重度排前面；
4. 命中数为 0 时直接告知「未命中」；
5. 遇到 `references/conflicts.md` 里列出的冲突词（磨耳朵、分级阅读、3-12岁等）或否定句命中（「不属于学科课程」），加一句「需人工确认口径」。

### 与直播监控链路衔接

直播复盘流程（录制 → 转写 → 文稿整理 → 话术分析）中，转写稿整理完后可追加一步：

```bash
python3 scripts/compliance_check.py --file <转写稿.txt> --format json -o <转写稿>.compliance.json
```

把 `hits` 按 `wordlist_id` / `severity` 汇总即可得到「本场口播违规词命中分布」。

---

## 5. 作为 Python 库调用

```python
import sys
sys.path.insert(0, "<skill-dir>/scripts")
import compliance_check as cc

cfg, wordlists = cc.load_config(cc.DEFAULT_CONFIG)
engine = cc.Engine(cfg, wordlists)
result = engine.detect("这门课保证提分")
for h in result["hits"]:
    print(h["term"], h["source_file"], h["category"])
```

---

## 6. 验证用例

```bash
python3 scripts/run_tests.py        # 27 条用例，全部通过
```

| 用例组 | 覆盖点 |
|---|---|
| `TestWordlists` | 2 个词表加载与条数（1086/116）、来源文件归属、描述性规则不进词条、xlsx 重复词合并 |
| `TestDetection` | 命中归属词表/来源文件、最长匹配优先、`also_matched` 覆盖短词、同词多词表、全角/大小写/空格/零宽归一化、ASCII 词边界（`graze` 不误报 RAZ）、占位符变体、单字词默认跳过、白名单豁免与关闭、空文本、行号与上下文、结果顺序稳定 |
| `TestCustomWordlists` | 临时构造 json / csv / tsv 三种格式词表混用（含 regex 词条） |
| `TestCli` | `--text` / `--file` / `--min-severity` / `--wordlist-id` / `--wordlists` / `--list` / Markdown 输出 / 无输入报错 |

---

## 7. 常见问题

| 问题 | 处理 |
|---|---|
| 想临时加一个词 | 新建 `wordlists/xxx.csv`（或 json）→ 加进 `config.json` 的 `wordlists` → `--list` 验证 |
| 某个词误报太多 | 在 `config.json` 的 `exempt_phrases` 加白名单短语（整句说法），或在 `ignore_terms` 排除词条 |
| 否定句也被报（「不属于学科课程」） | 字面匹配不区分肯定/否定，属预期行为；结果里标注人工确认 |
| 想只看某一份词表的命中 | `--wordlist-id live_redline_2026_06`（或 `--wordlists wordlists/xxx.json`） |
| 词表条数变了导致测试失败 | 测试里硬编码了 1086/116，源文件更新后同步改 `scripts/run_tests.py` |
