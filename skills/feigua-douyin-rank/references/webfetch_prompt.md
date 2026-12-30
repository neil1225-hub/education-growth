# WebFetch 兜底 Prompt 模板

当 `scripts/feigua_rank.js` 不可用（如环境无 Node.js 22+、或脚本因页面结构变化失效）时，用 本地工作区 内置的 WebFetch 工具抓单页。WebFetch 会自动把 HTML 转 markdown，所以解析逻辑不同。

## 涨粉榜 WebFetch prompt

URL: `https://dy.feigua.cn/rank/fans/{cat}/day/{YYYYMMDD}.html`

```
Extract TOP 20 entries from this Douyin {分类名} daily fan-growth ranking (page title contains "达人涨粉排行榜"). For each entry return as a JSON array:
- rank: integer rank
- name: creator name (text after the avatar image)
- growth: follower growth this day (e.g. "1.2w" or "8446")
- total: total follower count (e.g. "351.1w")
- trend: one of "new" (page shows NEW), "upN" (preceded by ↑N), "downN" (preceded by ↓N), "steady" (page shows --)
- detail_url: the bloggeropen detail URL

In the markdown representation, each row looks like:
  01
  _1_![](avatar-url)薛老师教数学1.2w351.1w[详情](detail-url)

The "_1_" before the avatar is the trend marker: "_N_" means up N, "_NEW_" means new entry, "_--_" means steady.

If the page shows "页面飞走了" or login wall, say "LOGIN WALL OR 404" and stop.
Output: pure JSON array, no other commentary.
```

## 蓝V榜 WebFetch prompt

URL: `https://dy.feigua.cn/rank/bluev/{cat}/day/{YYYYMMDD}.html`

```
Extract TOP 20 entries from this Douyin {分类名} daily Blue-V ranking (page title contains "蓝v排行榜"). For each entry return JSON:
- rank, name, feigua_index (e.g. "795.3"), total_followers (e.g. "847.6w"),
  fan_growth (e.g. "1.8w", can be negative like "-195"),
  like_growth (e.g. "22"), comment_growth (e.g. "263"), detail_url

If "页面飞走了" or empty body, say "LOGIN WALL OR 404".
Output: pure JSON array.
```

## 行业榜 WebFetch prompt

URL: `https://dy.feigua.cn/rank/tag/{cat}/day/{YYYYMMDD}.html`

```
Extract TOP 20 entries from this Douyin {分类名} industry ranking (page title contains "行业排行榜"). For each entry return JSON:
- rank, name, feigua_index, total_followers, like_growth, comment_growth, share_growth, detail_url

If "页面飞走了" or empty, say "LOGIN WALL OR 404".
Output: pure JSON array.
```

## 地区榜 WebFetch prompt

URL: `https://dy.feigua.cn/rank/area/{cat}/{region}/day/{YYYYMMDD}.html`

```
Extract TOP 20 entries from this Douyin regional ranking (page title contains "达人排行榜" with a province name). For each entry return JSON:
- rank, name, feigua_index, total_followers, like_growth, comment_growth, share_growth, detail_url

If "页面飞走了" or empty, say "LOGIN WALL OR 404".
Output: pure JSON array.
```

## 月榜 WebFetch prompt

URL: `https://dy.feigua.cn/rank/fans/{cat}/month/{YYYYMM}.html`

```
Extract TOP 20 entries from this Douyin {分类名} MONTHLY fan-growth ranking (page title contains "月榜单"). For each entry return JSON:
- rank, name, growth (e.g. "110.6w"), total (e.g. "120.3w"), trend, detail_url

Note monthly growth is 10-100x daily growth, do not confuse the two.

If "页面飞走了" or empty, say "LOGIN WALL OR 404".
Output: pure JSON array.
```

## 使用注意

1. WebFetch 有 15 分钟缓存，同一 URL 重复抓返回缓存结果，适合复盘；不适合抓最新数据（用脚本）。
2. WebFetch 输出是 markdown 化的文本，趋势标记会被转成 `_1_` / `_--_` / `_NEW_`，需要在 prompt 里明确告诉模型如何映射。
3. WebFetch 对单页响应超长会自动 summarize，可能丢失尾部条目。如需完整 TOP20，在 prompt 里强调"Output: pure JSON array, no other commentary"。
4. WebFetch 不能并发抓多页，每次只抓 1 个 URL。如需批量抓 4-6 个榜单，脚本方式更高效。
