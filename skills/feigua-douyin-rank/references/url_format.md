# 飞瓜 URL 格式与字段说明

## URL 构造规则

两类 URL 模板：

```
# 非 area 类型（fans / growing / bluev / tag）
https://dy.feigua.cn/rank/{type}/{cat}/{period}/{dateStr}.html

# area 类型（仅支持全省全部，cat 固定 0）
https://dy.feigua.cn/rank/area/{region}/0/{period}/{dateStr}.html
```

- `type`：榜单类型，5 选 1
  - `fans` 涨粉榜
  - `growing` 成长榜
  - `bluev` 蓝V榜
  - `tag` 行业榜
  - `area` 地区榜（路径顺序：region 在前、cat 在后，且 cat 必须为 0 才能 SSR 抓取）
- `cat`：分类 ID（仅非 area 类型使用，见 categories.md）
- `region`：仅 `type=area` 使用。飞瓜地区代码体系**与国标 GB/T 2260 完全不同**，且混合省/市级。经实测只有以下 ID 能 SSR 渲染出完整数据：
  - `11` 浙江
  - `12` 安徽
  - `13` 福建
  - `33` 澳门（数据量小，常不足 20 条）
  - 其他数字（35=北京市、44=承德市、71=沈阳市 等）多对应**市级**，数据靠 JS 异步加载，HTML 抓不到
- `period`：`day` 或 `month`（`week` 已废弃，飞瓜返回 404）
- `dateStr`：日榜 `YYYYMMDD`（如 `20260729`），月榜 `YYYYMM`（如 `202607`）

### URL 示例

```
https://dy.feigua.cn/rank/fans/13/day/20260729.html          # 教育校园涨粉日榜
https://dy.feigua.cn/rank/fans/13/month/202607.html          # 教育校园涨粉月榜
https://dy.feigua.cn/rank/growing/13/day/20260729.html       # 教育校园成长日榜
https://dy.feigua.cn/rank/bluev/13/day/20260729.html         # 教育校园蓝V日榜（品牌店）
https://dy.feigua.cn/rank/tag/13/day/20260729.html           # 教育校园行业日榜（飞瓜指数综合）
https://dy.feigua.cn/rank/area/13/0/day/20260729.html         # 福建省 全部分类 达人日榜（注意路径顺序）
```

## 不可抓的路径（验证失败）

以下路径在 2026-07-29 实测时返回空响应（HTTP 200 但 body 为空）或数据 JS 异步加载：

- `/rank/video/{cat}/{period}/{dateStr}.html` 视频榜：空响应
- `/rank/live/{cat}/{period}/{dateStr}.html` 直播榜：空响应
- `/rank/product/{cat}/{period}/{dateStr}.html` 商品榜：空响应
- `/rank/sales/{cat}/{period}/{dateStr}.html` 销售榜：空响应
- `/rank/daren/{cat}/{period}/{dateStr}.html` 达人榜：空响应
- `/rank/area/{region}/{cat≠0}/...` 地区榜按二级分类：数据 JS 异步加载，HTML 抓不到
- `/rank/area/{市级region}/0/...` 地区榜市级：数据 JS 异步加载

周榜 `/rank/fans/{cat}/week/{startDate}-{endDate}.html`：飞瓜直接返回 404 页面（"糟糕，你访问的页面飞走了"），即使格式正确也不可用。

达人详情页 `/bloggeropen/{HASH}` 页面能打开，但所有指标数据（粉丝趋势、视频列表、直播记录）均通过 JS 异步加载，需登录态调用飞瓜内部 API，本 skill 不解析。

## 各榜单 cells 字段含义

脚本输出的 `cells` 是去掉排名/头像/详情按钮后剩余 `<td>` 单元格的纯文本数组。

### fans 涨粉榜

| 索引 | 字段 | 示例 |
|------|------|------|
| 0 | 粉丝增量 | "1.2w" 或 "8446" |
| 1 | 总粉丝 | "351.1w" |

### growing 成长榜

| 索引 | 字段 | 示例 |
|------|------|------|
| 0 | 飞瓜指数 | "72.5" |
| 1 | 总粉丝 | "13.7w" |
| 2 | 粉丝增量 | "3964" |
| 3 | 点赞增量 | "8.5w" |
| 4 | 评论增量（部分行有第5格） | — |

### tag 行业榜

| 索引 | 字段 | 示例 |
|------|------|------|
| 0 | 飞瓜指数 | "976.0" |
| 1 | 总粉丝 | "139.5w" |
| 2 | 点赞增量 | "27.0w" |
| 3 | 评论增量 | "2483" |
| 4 | 转发增量 | "3.2w" |

### bluev 蓝V榜

| 索引 | 字段 | 示例 |
|------|------|------|
| 0 | 飞瓜指数 | "795.3" |
| 1 | 总粉丝 | "847.6w" |
| 2 | 粉丝增量 | "1.8w" |
| 3 | 点赞增量 | "22" |
| 4 | 评论增量 | "263" |

注意：bluev 榜常出现负数（如 "-195"、"-1216"），表示该指标下降。

### area 地区榜

| 索引 | 字段 | 示例 |
|------|------|------|
| 0 | 飞瓜指数 | "1227.5" |
| 1 | 总粉丝 | "3703.5w" |
| 2 | 点赞增量 | "18.2w" |
| 3 | 评论增量 | "6874" |
| 4 | 转发增量 | "1192" |

注意：area 榜的 `<tr>` 第一个 `<td>` **不含 trend 标记**，仅排名数字。脚本会返回 `trend: 'none'`。

## 趋势标记 trend 取值

解析自第一个 `<td>` 内的 `<em class="rank-trend...">` 标签：

| trend 值 | 含义 | 飞瓜原始 HTML |
|---------|------|---------------|
| `upN` | 较前一日上升 N 位 | `<em class="rank-trend rank-trend-up"><i class="fa fa-long-arrow-up"></i>N</em>` |
| `downN` | 较前一日下降 N 位 | `<em class="rank-trend rank-trend-down"><i class="fa fa-long-arrow-down"></i>N</em>` |
| `new` | 新进榜 | `<em class="rank-trend rank-trend-new">NEW</em>`（部分页面用 `_NEW_` markdown 形式） |
| `steady` | 保持名次 | `<em class="rank-trend">--</em>` |
| `unknown` | 无法识别 | （极少出现） |

注意：行业榜（tag）和地区榜（area）的 `<tr>` 第一个 `<td>` **不含 trend 标记**，仅排名数字。脚本会返回 `unknown`。

## 数据单位

飞瓜数据用 `w` 表示万：
- `1.2w` = 12000
- `351.1w` = 3511000
- `8446`（无 w）= 8446

脚本保留原始字符串，由调用方按需转数字。
