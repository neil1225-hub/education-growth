---
name: feigua-douyin-rank
description: 通过飞瓜数据公开 SEO 榜单页（dy.feigua.cn/rank/）抓取抖音达人/品牌排行榜。覆盖 5 类公开榜单（涨粉榜/成长榜/蓝V榜/行业榜/地区榜）、41 个内容分类（教育校园=13、亲子=3、母婴=21、颜值=330 等）、日榜与月榜两个时间维度。脚本不依赖 API Key、不依赖外部包，基于 Node.js 原生 fetch 抓 HTML + 正则解析，输出结构化 JSON。当需要获取抖音达人涨粉榜、抖音品牌/教辅品牌榜、抖音教育/亲子/母婴创作者增长榜、抖音地区达人榜、抖音行业飞瓜指数榜时使用。周榜因飞瓜返回 404 不可用；视频榜/直播榜/商品榜/达人详情均被登录墙拦截，本 skill 不覆盖。适用场景：K12 教育行业每日监控、抖音品牌增长追踪、达人榜单归档、竞品 IP 监控。
agent_created: true
---

# 飞瓜抖音榜单抓取 Skill

## 概述

通过飞瓜数据公开 SEO 榜单页（无需登录的 `dy.feigua.cn/rank/` 路径）抓取抖音达人/品牌排行榜，输出结构化 JSON。覆盖 5 类公开榜单 × 41 个分类 × 日榜/月榜两个时间维度。

## 可抓与不可抓（重要）

**可稳定抓取**（5 类公开 SEO 榜单）：
- 涨粉榜 `fans`：达人粉丝增量榜（最常用）
- 成长榜 `growing`：飞瓜指数成长榜
- 蓝V榜 `bluev`：蓝V达人榜（含大量品牌官店，可看品牌侧）
- 行业榜 `tag`：行业飞瓜指数榜
- 地区榜 `area`：**仅少数省级 ID 能 SSR 抓取**，市级数据是 JS 异步加载不可抓

**不可抓**（被登录墙/JS 渲染拦截，本 skill 不覆盖）：
- 视频榜 `video`：返回空响应
- 直播榜 `live`：返回空响应
- 商品榜 `product`：返回空响应
- 达人详情 `bloggeropen`：页面存在但数据靠 JS 异步加载
- 周榜 `week`：飞瓜直接 404（"页面飞走了"），路径格式虽为 `/week/20260720-20260726.html` 但不可用
- area 榜市级子地区：`area/{region}/{cat≠0}/...` 数据异步加载，HTML 抓不到

## 使用方式

### 方式 1：脚本抓取（推荐，自动化场景）

执行 `scripts/feigua_rank.js`：

```bash
# 抓教育校园分类(13) 7月29日涨粉日榜
node scripts/feigua_rank.js --type=fans --cat=13 --date=20260729

# 抓教育校园分类 7月月榜
node scripts/feigua_rank.js --type=fans --cat=13 --period=month --date=202607

# 抓教育校园分类 7月29日蓝V榜（看品牌店）
node scripts/feigua_rank.js --type=bluev --cat=13 --date=20260729

# 抓教育校园分类 7月29日行业榜（飞瓜指数综合榜）
node scripts/feigua_rank.js --type=tag --cat=13 --date=20260729

# 抓教育校园分类 福建地区 7月29日地区榜
node scripts/feigua_rank.js --type=area --region=13 --date=20260729

# 同时抓日榜+月榜，输出到文件
node scripts/feigua_rank.js --type=fans --cat=13 --date=20260729 --save=feigua_fans_edu_20260729.json
node scripts/feigua_rank.js --type=fans --cat=13 --period=month --date=202607 --save=feigua_fans_edu_202607_month.json
```

脚本输出 JSON 数组到 stdout（便于管道处理）或 `--save` 指定文件。每条记录字段：

```json
{
  "rank": 1,
  "name": "薛老师教数学",
  "avatar": "https://logocdn.feigua.cn/BloggLogo/xxx.jpg",
  "trend": "up1",
  "detail_url": "https://dy.feigua.cn/bloggeropen/XXX",
  "cells": ["1.2w", "351.1w"],
  "page_title": "抖音教育校园达人涨粉排行榜-2026年07月29日日榜单-飞瓜数据",
  "fetched_at": "2026-07-29T05:35:12.456Z"
}
```

字段含义：
- `rank`：名次（整数）
- `name`：达人名
- `avatar`：头像 URL
- `trend`：趋势标记，取值 `upN`（上升N位）、`downN`（下降N位）、`new`（新上榜）、`steady`（保持，飞瓜显示 `--`）
- `detail_url`：飞瓜详情页（注意：详情页数据靠 JS 加载，本 skill 不解析）
- `cells`：其余 `<td>` 单元格的纯文本数组，各类榜单含义不同，详见 `references/fields.md`
- `page_title`：页面 `<title>`，含分类名+日期+榜单类型，可用于校验抓对了
- `fetched_at`：抓取时间 ISO 字符串

### 方式 2：WebFetch 兜底（脚本失败或环境无 Node.js）

当脚本不可用时，用 WebFetch 工具 + 固定 prompt 模板抓单页。Prompt 模板见 `references/webfetch_prompt.md`。

示例：
```
WebFetch url=https://dy.feigua.cn/rank/fans/13/day/20260729.html
prompt=Extract TOP 20 entries from this Douyin education campus daily fan-growth ranking. For each entry return: rank (number), creator name, daily follower growth (e.g. "1.2w" or "8446"), total followers (e.g. "351.1w"), trend marker (one of: NEW / up N / down N / -- meaning steady), and detail page URL. Output as JSON array. If login wall, say "LOGIN WALL".
```

WebFetch 输出已自动 markdown 化，趋势标记会被转成 `_1_` / `_--_` / `_NEW_` 这种格式，需手工或后续处理映射回 up/down/new/steady。

## 参数与 URL 构造规则

URL 模板（详细见 `references/url_format.md`）：

```
https://dy.feigua.cn/rank/{type}/{cat}/{period}/{dateStr}.html        # 非 area 类型
https://dy.feigua.cn/rank/area/{region}/0/{period}/{dateStr}.html     # area 类型，cat 固定 0
```

- `type`：fans / growing / bluev / tag / area
- `cat`：分类 ID（仅非 area 类型使用），教育校园=13、亲子=3、母婴=21、颜值=330 等，完整列表见 `references/categories.md`
- `region`：仅 `type=area` 使用。飞瓜地区代码体系与国标不同：**仅 11=浙江、12=安徽、13=福建** 这几个省能 SSR 抓到完整数据，其他代码大多对应市级（数据 JS 异步加载不可抓）
- `period`：day 或 month（week 已废弃）
- `dateStr`：日榜用 `YYYYMMDD`，月榜用 `YYYYMM`

## 列字段含义对照（各类榜单）

| 榜单类型 | cells[0] | cells[1] | cells[2] | cells[3] | cells[4] |
|---------|---------|---------|---------|---------|---------|
| fans 涨粉榜 | 粉丝增量 | 总粉丝 | — | — | — |
| growing 成长榜 | 飞瓜指数 | 总粉丝 | 粉丝增量 | 点赞增量 | 评论增量 |
| tag 行业榜 | 飞瓜指数 | 总粉丝 | 点赞增量 | 评论增量 | 转发增量 |
| bluev 蓝V榜 | 飞瓜指数 | 总粉丝 | 粉丝增量 | 点赞增量 | 评论增量 |
| area 地区榜 | 飞瓜指数 | 总粉丝 | 点赞增量 | 评论增量 | 转发增量 |

详细字段说明与所有分类 ID 见 `references/`。

## 实战场景

### 场景 A：K12 教育每日监控

每日跑 4 个榜单，覆盖达人侧 + 品牌侧：

```bash
# 1. 达人涨粉日榜（看哪个老师/达人今天在涨）
node scripts/feigua_rank.js --type=fans --cat=13 --date=YYYYMMDD --save=fans_day.json
# 2. 蓝V榜（看教辅品牌店、官方旗舰店的飞瓜指数变化，识别闪电数学/青豆书房/五三等品牌）
node scripts/feigua_rank.js --type=bluev --cat=13 --date=YYYYMMDD --save=bluev_day.json
# 3. 行业榜（综合飞瓜指数，看头部 IP 排名）
node scripts/feigua_rank.js --type=tag --cat=13 --date=YYYYMMDD --save=tag_day.json
# 4. 月榜（看月度趋势，每月初补抓一次）
node scripts/feigua_rank.js --type=fans --cat=13 --period=month --date=YYYYMM --save=fans_month.json
```

跨分类监控可同时跑：教育校园(13)、亲子(3)、母婴(21)。

### 场景 B：跨行业扫描

需要扫多个分类时，循环调用：

```bash
for cat in 13 3 21 4 14 23; do
  node scripts/feigua_rank.js --type=fans --cat=$cat --date=YYYYMMDD --save=fans_cat${cat}.json
done
```

### 场景 C：对比日榜 vs 月榜

月榜是月中到月底累计涨粉，体量远大于日榜（如五三英语木老舅月涨 110.6w 但日涨 2796）。两者配合用：
- 日榜看短期爆发（爆款视频、热点借势）
- 月榜看长期趋势（稳定内容输出、IP 沉淀）

## 注意事项

1. **抓取频率**：飞瓜公开 SEO 页对单 IP 无明显限流，但建议日抓不超过 50 次。若加入定时任务，每日 1 次批量抓 4-6 个榜单即可。
2. **数据时效**：日榜当日数据通常在凌晨 1-2 点后稳定，建议每日 8 点后抓取更准确。月榜在月底次日出齐。
3. **解析稳健性**：飞瓜偶尔会改版页面结构。脚本依赖 `<tbody id="js-blogger-container">`（涨粉榜）或 `<tbody>` 下的 `<tr>` 结构。若返回空数组，先用 WebFetch 抓一次确认页面结构是否变化，再调整脚本正则。
4. **数据口径**：飞瓜"1.2w"=1.2万、"351.1w"=351.1万。脚本原样保留字符串，由调用方按需转数字。
5. **趋势标记说明**：`--` 表示保持名次（steady），`NEW` 表示新进榜，`↑N`/`↓N` 表示较前一日上升/下降 N 位。
