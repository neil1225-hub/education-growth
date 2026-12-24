# 词表格式与模板

检测器支持 **3 种词表文件格式**：`.json`（推荐，信息最全）、`.csv`、`.tsv`。三种格式可混用，全部在 `config.json` 的 `wordlists` 数组登记即可。

---

## 1. JSON 格式（推荐）

```json
{
  "meta": {
    "id": "my_wordlist",              // 词表唯一 id（也用于 --wordlist-id 过滤、结果归属）
    "title": "我的违规词表",           // 展示名
    "version": "2026-12",
    "source_file": "原始文件名.xlsx",   // 原始资料文件名（结果里会显示）
    "generated_at": "2026-12-24",
    "notes": "抽取口径说明"
  },
  "entries": [
    {
      "term": "示例违规词",            // 必填：违禁词/表述
      "category": "示例分类",          // 选填：分类
      "risk": "示例风险点",            // 选填：风险说明（如「广告法9条」）
      "alternative": "示例合规替代说法", // 选填：合规替代
      "severity": "high",             // 选填：high / medium / low；不填按 config.severity 推断
      "match": "substring",           // 选填：substring（默认）| placeholder | regex
      "pattern": "",                  // match=regex 时必填：正则（作用于归一化后的文本）
      "source_ref": "",               // 选填：原文出处（章节/段落）
      "notes": ""                     // 选填：备注
    }
  ],
  "rules": [                          // 选填：描述性规则（不参与字面匹配，供人工复核）
    { "text": "原文整句", "section": "章节", "rule": "规则摘要", "reason": "为何不做字面匹配" }
  ],
  "alternative_bank": []              // 选填：合规话术库（仅参考）
}
```

**最简形式**：`entries` 里每一项可以是纯字符串（`["示例违规词A", "示例违规词B"]`），等价于只填 `term`；顶层也允许直接写数组。

### 匹配方式说明

| match | 含义 | 示例 term | 能匹配 |
|---|---|---|---|
| `substring`（默认） | 归一化后子串匹配；词条含 `X`/`XX` 自动按占位符处理 | `最后XX个名额` | 最后3个名额 / 最后 30 个名额 / 最后十个名额 / 最后XX个名额 |
| `placeholder` | 强制占位符模式 | `X天速成` | 7天速成 / 三天速成 |
| `regex` | 自定义正则（作用于归一化文本：全角转半角、小写、去空白） | pattern `示例[0-9]+词` | 示例123词 |

> 归一化规则：NFKC 全角→半角、转小写、去空白与零宽字符。因此「ＲＡＺ」「RAZ」「r a z」视为同一写法。

---

## 2. CSV 格式（UTF-8，带表头）

```csv
类别,违禁词/表述,风险点,合规替代说法
示例分类,示例违规词A,示例风险点A,示例替代说法A
示例分类,示例违规词B,示例风险点B,示例替代说法B
```

表头别名（大小写/中英文均可，检测器自动识别）：

| 字段 | 可接受的表头 |
|---|---|
| term（必填） | `term` / `word` / `违禁词` / `违禁词/表述` / `违禁表述` / `词条` / `关键词` |
| category | `category` / `类别` / `分类` |
| risk | `risk` / `风险点` / `风险` / `风险说明` |
| alternative | `alternative` / `合规替代说法` / `合规替代` / `替代说法` / `替代` |
| severity | `severity` / `严重度` / `等级` / `级别` |
| match | `match` / `匹配方式` |
| notes | `notes` / `备注` / `说明` |

> 以 `#` 开头的行视为注释跳过。

---

## 3. TSV 格式（制表符分隔，UTF-8）

```tsv
term	category	risk	alternative
示例违规词A	示例分类	示例风险点	示例替代说法
```

表头别名同 CSV。

---

## 4. 模板文件

- `references/templates/wordlist_template.json`
- `references/templates/wordlist_template.csv`
- `references/templates/wordlist_template.tsv`

复制后改内容即可；**模板里的词条全部是「示例违规词」占位，不含任何真实违规词**。

---

## 5. 如何接入一个新词表

1. 把文件放到 `wordlists/` 下（或任意路径）；
2. 在 `config.json` → `wordlists` 追加一项：

```json
{
  "id": "my_wordlist",
  "path": "wordlists/my_wordlist.json",
  "enabled": true,
  "note": "来源说明"
}
```

3. 验证：`python3 scripts/compliance_check.py --list`，看到新词表与词条数即生效。
4. 临时试用（不改 config）：`python3 scripts/compliance_check.py --text "..." --wordlists wordlists/a.json,path/to/b.csv`

---

## 6. 内置词表说明

| 词表 | 来源 | 词条数 | 说明 |
|---|---|---|---|
| `k12_banned_words.json` | 抖音k12相关违禁词大全.xlsx | 1086 | 全量 1090 行，4 组同词多类别合并（保留首条，其余类别记入 `also_in_categories`） |
| `live_redline_2026_06.json` | 抖音直播红线词-2026.6月.docx | 116 | 第一～七节「❌ 严禁」顿号列举词 + 表格「违禁表述」；8 条含解释的描述性条款进 `rules`；41 条「✅ 替代」进 `alternative_bank` |
