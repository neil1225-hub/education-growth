---
name: douyin-crawl
description: "抖音无水印视频/图集解析与作品列表采集（免费、开源）。基于 GitHub zouzanyan/douyin_crawl，单视频/图集分享链接解析【无需 cookie、无需 API Key】，走移动端分享页提取无水印直链+标题+作者；填免费抖音登录 cookie 后可翻页拉取抖音号全部作品列表。用于 K12 教育竞品视频存档、抖音号动态监控、无水印素材采集。当用户提到『抖音视频解析/无水印下载/抖音号作品/竞品视频存档/抖音监控』或提供抖音分享链接、抖音号主页时使用。"
---

# douyin-crawl —— 抖音免费解析与采集

> 来源：https://github.com/zouzanyan/douyin_crawl （MIT 风格，仅供个人学习研究）
> 包装：本目录的 `skill_run.py` 提供非交互 JSON 接口，供 skill / 自动化调用。

## 核心能力 & 免费度

| 能力 | 是否需要 cookie | 说明 |
|------|----------------|------|
| **单视频/图集分享链接解析** | ❌ 免 cookie | 粘贴抖音分享文本/短链，返回无水印视频直链 + 标题 + 作者 + 图集原图 URL |
| 抖音号作品列表 | ⚠️ 可选 | 免 cookie 仅 ~41 条且不能翻页；填免费登录 cookie 可翻页拿全部 |

**与已删除的 redfox 类 skill 的区别**：那些要**付费 API Key**；本项目只用**你自己免费注册的抖音号 cookie**，零成本。

## ⚠️ 2026-08-12 实测变更：匿名 sec_uid 解析已失效

> 当日验证：抖音收紧匿名访问，**从「抖音号数字 ID / 昵称」解析 `sec_uid` 的匿名路径全部失效**，每日监控类任务（先解析 TOP10 账号 sec_uid 再拉作品）必须带 `DOUYIN_COOKIE`。

失效的三条匿名路径（勿再依赖）：
1. `iesdouyin.com/web/api/v2/user/info/?unique_id={数字ID}` → 返回 `status_code:5「参数不合法」`（补 `aid/version_name/device_id` 等参数也无效）。
2. `iesdouyin.com/share/user/{数字ID}` → 返回 JS 壳页面，无 `sec_uid`、不重定向到 `douyin.com/user/...`。
3. 匿名 `aweme/v1/web/general/search/single/`（昵称/数字搜索）→ 返回 `None`（等效历史 2483 需登录）。

**仍可用（无需改动）**：
- 已知 `sec_uid` 后调 `/aweme/v1/web/aweme/post/` 拉作品列表 + `statistics`（点赞/评论/转发）——匿名仍正常返回。
- 单视频/图集 `parse`（分享链接）免 cookie 正常。

**正确做法（每日监控）**：设 `DOUYIN_COOKIE` 后走 `user.search_user_sec_uid(keyword, cookie=...)` 解析 sec_uid，再拉作品。`video_board.py`（K12 日报视频板块）已按此实现：无 cookie 时该账号标注「数据未获取（需登录态）」兜底，不阻塞其他账号。

`DOUYIN_COOKIE` 获取：浏览器登录 douyin.com → F12 → Network → 任意接口 → 复制 Request Headers 的 `Cookie` 整串。⚠️ 敏感，仅本地环境变量临时传入，切勿写入文件/日志/推送。

### 🔑 最优解：sec_uid 本地缓存，彻底绕开「每日登录」

> 2026-08-12 验证：`sec_uid` 是抖音账号的**永久稳定唯一 ID**（账号不注销就不变），而匿名拉作品（`/aweme/v1/web/aweme/post/`）**仅需 sec_uid、不需 cookie**。因此每日监控真正依赖登录的只有「换 sec_uid」这步——把它变成**一次性**即可。

**做法**（`video_board.py` 已内置）：
1. 维护本地缓存 `sec_uid_cache.json`：`{飞瓜分享号数字ID: {sec_uid, name, resolved_at}}`。
2. 跑批时先查缓存命中即匿名出数；**仅当榜单出现全新账号（缓存未命中）且有 `DOUYIN_COOKIE` 时**，才走登录态搜索补一次缓存。
3. 缓存写入后，后续每天该账号匿名直出，**不再需要 cookie**。

**结论**：
- 「每日全自动出数」≠「每日登录」。登录只在 TOP 榜出现新面孔时才偶发需要（教育榜 TOP10 轮换慢，往往数周才需补一次）。
- 解决「登录掉线」焦虑的根本办法是**缓存 + 把 cookie 放本地文件/自动化环境变量**，掉线时重导一次即可，无需改代码、不进聊天框。
- 批量匿名请求会被抖音限流（偶发返回空/非0状态码）；`get_recent_posts` 已加 3 次退避重试（2/4/6s）应对。
- 缓存映射自检：每次拉完作品取 `author.nickname` 与飞瓜名比对，不符即标「缓存串号」防错。

### 📌 完整运行手册 & 2026-08-13 校正（必读）
- **完整端到端手册**已沉淀在监控工作区：`<your-workspace>/运行手册.md`（含本机 Chrome Cookie 自动抽取、iesdouyin+真实抖音号解析、venv 必用、缓存机制、FAQ）。任何 agent 读完即可复现，尚未接入每日自动化（团队还要优化）。
- **校正**：上文「iesdouyin 返回 status_code:5」是**匿名**情形；带有效 `DOUYIN_COOKIE` + **真实抖音号 unique_id**（非 iesdouyin 分享号）时该接口**正常返回 sec_uid**（见手册 §3–§4）。
- **关键**：缓存 sec_uid 只解决"换 ID 免登录"，**作品拉取 `/aweme/v1/web/aweme/post/` 仍需 Cookie 才稳**——cache-only 复跑会被限流返回空（近7天全 0）。每日自动化要稳定出视频明细，必须常驻 `DOUYIN_COOKIE`。

## 运行环境

- 受管 Python venv：`.venv/bin/python`（依赖已装：gmssl + requests）
- 调用方式统一走 `skill_run.py`（避免交互菜单、避免自动下载文件）

## 用法

### 1) 解析单个抖音分享链接（免 cookie ✅，最常用）

```bash
~/.workbuddy/skills/douyin-crawl/.venv/bin/python \
  ~/.workbuddy/skills/douyin-crawl/skill_run.py \
  parse "8.76 lcA:/ 复制打开抖音搜索  https://v.douyin.com/xxxx/"
```

输出（单行 JSON）：
```json
{"aweme_id":"7312...","title":"高考数学压轴题精讲","author":"闪电数学","type":"video","source_url":"https://v.douyin.com/xxxx/","video_url":"https://aweme.snssdk.com/aweme/v1/play/?video_id=...&ratio=default&line=0"}
```
图集类型会返回 `image_urls` 数组而非 `video_url`。

### 2) 拉取抖音号作品列表（可选 cookie）

```bash
# 免 cookie（仅前 ~41 条）
~/.workbuddy/skills/douyin-crawl/.venv/bin/python \
  ~/.workbuddy/skills/douyin-crawl/skill_run.py \
  user "https://www.douyin.com/user/MS4wAC...." --count 20 --pages 1

# 带登录 cookie 翻页（推荐用于监控品牌号）
DOUYIN_COOKIE="your_login_cookie_here" \
~/.workbuddy/skills/douyin-crawl/.venv/bin/python \
  ~/.workbuddy/skills/douyin-crawl/skill_run.py \
  user "闪电数学" --count 20 --pages 5
```

`DOUYIN_COOKIE` 获取：浏览器登录 douyin.com → F12 → Network → 任意接口 → 复制 Request Headers 里的 `Cookie` 整串。

> ⚠️ cookie 含登录态，属敏感信息。不要写入文件/日志/推送内容；仅在本地环境变量临时传入。用户未主动提供时不要使用。

## 在 K12 监控日报中的角色

```
数据采集层:
  feigua-douyin-rank  → 教育涨粉/蓝V榜单（公开页，零依赖）
  douyin-crawl(parse) → 竞品单条视频无水印存档 + 标题/作者（免 cookie）   ← 本 skill
  douyin-crawl(user)  → 闪电数学/青豆书房等品牌号新作品监控（需 cookie）
        ↓
  competitor-research / edu-growth-kb  → 分析沉淀
        ↓
  lark-doc + lark-im  → 飞书文档 + 推送（需连飞书 connector）
```

典型用法：
- 日报里发现某竞品爆款视频 → 用 `parse` 存下无水印直链 + 文案，归档到 `edu-growth-kb/references/`
- 监控「闪电数学」等品牌号 → 用 `user`（带 cookie）拉最近作品，比对更新频率/选题

## 局限 & 注意事项

- **拿不到直播间 GMV / 实时在线人数**：抖音对直播间数据保护严格，本项目不覆盖，市场也无免费方案。
- **单视频解析不含互动量**（点赞/评论数）：分享页不返回。需要互动数据请用 `user` 模式（部分字段）或飞瓜榜单。
- 匿名访问抖音号有风控（返回 2483 / 412），稍后重试或填 cookie 即可。
- 仅供个人学习研究，下载内容版权归原作者；遵守抖音使用条款与相关法律法规。
