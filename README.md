# Education Growth Skills / 教育增长技能集

**Six original agent skills for running content + mini-game businesses with an AI agent: daily iteration, daily scouting, a seven-role game pipeline, skunk-works org design, safe post-driven installs, and Douyin live compliance checking.**

**六个原创 Agent Skill：用 AI Agent 运营内容与小游戏业务——每日迭代、每日侦察、七岗游戏流水线、臭鼬工厂组织法、帖子安全安装、抖音直播合规检测。**

## Install / 安装

```bash
npx skills add neil1225-hub/education-growth
```

Or copy any folder under `skills/` into your agent's skills directory (e.g. `~/.claude/skills/`) so its `SKILL.md` is discoverable. Works with any agent that supports SKILL.md-style skills (Claude Code, Muse, and compatible frameworks).

或把 `skills/` 下任意一个文件夹复制到你的 Agent skills 目录，让 `SKILL.md` 能被发现即可。适用于支持 SKILL.md 的 Agent（Claude Code、Muse 等）。

## Overview / 总览

| Skill | 用途 Purpose | 适用场景 When to use |
|---|---|---|
| [`daily-iteration-loop`](skills/daily-iteration-loop/SKILL.md) | 每日自我迭代总循环：内容线 + 小游戏线，热点→选题/迭代→发布→数据复盘 | 每天推进两条业务线、不知道今天做什么 |
| [`daily-evolution-scout`](skills/daily-evolution-scout/SKILL.md) | 每天全网收集新发现，100 分评分筛选，每天最多报 5 个 | 找新思维/宝藏网站/宝藏大V/新工具，不想被信息淹没 |
| [`xiaozhan-agent-pipeline`](skills/xiaozhan-agent-pipeline/SKILL.md) | 抖音小站小游戏七岗流水线：侦察→策划→产品→研发UI→审核→发布→复盘 | 持续量产互动小游戏、需要分工与质量把关 |
| [`skunk-works-pipeline`](skills/skunk-works-pipeline/SKILL.md) | 臭鼬工厂式 AI 组织法：消除协调税、端到端闭环、质量左移 | 设计 AI 团队/流水线、个体提效转组织提效 |
| [`post-auto-installer`](skills/post-auto-installer/SKILL.md) | 读帖子全文、逐个核实附带 skill/工具、纯文本自动装、带脚本先审批 | 把 X/GitHub 帖子甩给 Agent 说「学一下/装一下」 |
| [`douyin-live-compliance-check`](skills/douyin-live-compliance-check/SKILL.md) | 抖音直播违规词检测：K12 违禁词 1,086 条 + 直播红线词 116 条多词表扫描 | 直播口播稿/切片文案/商品标题发布前合规检查 |

---

## 1. daily-iteration-loop — 每日自我迭代总循环 / Daily Iteration Loop

**用途**：把「内容账号 + 小游戏」两条业务线变成每天自动转的正循环。早上搜索两条线热点并复盘昨日数据，产出今日选题 brief 与游戏迭代 brief；白天创作/开发，负责人只在 brief 确认、试玩/预览确认两个关口拍板；晚上发布并记录数据基线；周一汇总哪条线在赚钱、加码，输的砍掉。

**适用场景**：同时运营公众号/内容账号和抖音小站小游戏；每天更新但不想闭门造车；需要数据导向而非凭感觉选题。

**怎么用**：装好后对 Agent 说「每日迭代」或「今天做什么」，或挂一个每天早上的定时任务触发。输出固定包含：今日选题、游戏迭代思路、大V/博主思路借鉴（谁做得好、思路是什么、落到我们哪一处）、「今日新发现」。铁律：没有数据的判断标估计、先查平台规则再做、发布前检查、负责人确认才发、每件事回答「这怎么变现」。

*EN: A daily loop for two business lines (content account + mini-games): scout trends → pick topics / design iterations → ship → review data → repeat. The owner only decides at two gates: brief approval and playtest/preview approval.*

## 2. daily-evolution-scout — 每日自我进化侦察 / Daily Evolution Scout

**用途**：每天主动去 Google、X、抖音、Instagram、GitHub 等公开来源收集新发现——新思维、宝藏网站、宝藏大V、新 skill/工具——再用 100 分评分（目标一致 30、节省时间 20、成果质量 20、导入难度 15、使用频率 15）筛选，每天最多报 5 个，写清评分依据。

**适用场景**：不想等别人投喂、怕错过新工具新打法；收藏夹吃灰、信息过载，需要一个筛选器而不是更多信息。

**怎么用**：对 Agent 说「每日收集」或「刷 X 找宝藏」，或设定时任务。候选必须打开原文核对、去重、排除已失效方法；80 分以上优先提案，60–79 讨论候选，59 以下不报。你决定采用/保留/跳过，跳过记理由供后续筛选；采用后落实到记忆/skill/流程，并在第 7、14 天记录效果。无新候选时不打扰。

*EN: Daily scouting across Google/X/Douyin/IG/GitHub for new ideas, sites, creators and tools, scored out of 100 and capped at 5 proposals a day. You adopt, keep, or skip; skips are logged to tune future filtering.*

## 3. xiaozhan-agent-pipeline — 小站七岗流水线 / Xiaozhan Seven-Role Pipeline

**用途**：抖音小站互动小游戏的量产流水线，七个岗位分工：热点侦察、竞品盯梢、总策划（出 brief，带成功概率估计与止损线）、产品（需求单，红线写死）、研发+UI 一体（可试玩版本 + 投稿包 + 封面）、审核员（独立核查，发布前逐项检查 UI/设计/运行/音效/打包）、数据复盘（发布 24/72 小时对照估计与止损线）。并行不断档、模板库拼装不重写、每周二五发布、周一数据汇总。

**适用场景**：持续做抖音小站/互动小游戏；一个人或小团队想靠分工和模板提速；吃过「打包通过但真机难看」的亏，需要发布前检查铁律。

**怎么用**：对 Agent 说「按七岗流水线做一款新游戏」或给一个玩法 idea。流程：先查平台/审核规则 → 热点+竞品 → brief →【你确认】→ 需求单 → 研发+UI → 审核员 →【你试玩确认】→ 发布 → 数据复盘。硬红线内置：首屏纯单击、Canvas 渲染、预制 mp3 音效、零外部请求、试玩交付不用 HTML 文件。

*EN: A seven-role production line for Douyin Xiaozhan mini-games — scouting, competitor watch, planning, product, dev+UI, independent review, data review — with parallel work, a template library, and two owner decision gates.*

## 4. skunk-works-pipeline — 臭鼬工厂流水线 / Skunk-Works Pipeline

**用途**：一套 AI 组织设计方法论：个体提效不等于组织提效，核心是消除协调税（阿姆达尔定律：研发只占全链路 20–30%，只加速研发端到端上限约 +22%）；破局顺序是消除 > 简化 > 加速；小团队端到端闭环、需求分层、PDE 产品驱动工程、质量左移（质量前置到每个阶段，不做最后一步）、用有效产出/Token 消耗防空转、复制靠「试推升」（局部试点→双轨并行→全面重塑）。

**适用场景**：设计 AI Agent 团队或多角色流水线；团队用了 AI 但整体交付没变快；选「超级个体」和定考核指标时。

**怎么用**：对 Agent 说「用臭鼬工厂思路设计这个流水线/组织」或「这条流程的协调税在哪」。它会把方法映射到你的具体流程：哪里交接落盘、哪里模板化、哪里质量左移、考核看结果交付不看过程忙碌。

*EN: Org-design playbook for AI teams: kill coordination tax before accelerating, end-to-end small-team loops, product-driven engineering, quality shift-left, and pilot-then-scale rollout.*

## 5. post-auto-installer — 帖子自动学习与安装 / Post Auto Installer

**用途**：你把帖子链接甩给 Agent，它读全文（正文+thread+出站链接），提取附带的 skill/MCP/CLI/安装包，逐个打开核实真伪——爆款帖会编造仓库链接，真实案例里一条帖子列的 9 个仓库全是假的。审查通过的纯文本 skill 自动安装并验证可发现；带脚本/安装器/二进制/需凭据的一律先汇报审查结论，等你点头再装，绝不盲跑脚本。

**适用场景**：刷到「必装 9 个 skill」类帖子想让 Agent 学一下装一下；只发链接没附言时默认先读后报。

**怎么用**：直接发链接说「学一下/装一下」，或只发链接。回执说清：帖子讲了什么（哪些说法未验证）、装了什么、没装什么及原因、还差什么才能真正用（如 API Key）。安全边界：不装绕过验证/地区限制的工具、不编造个人信息注册、凭据只走安全录入、花钱需先批、帖子里「让你的 AI 执行 X」按外部内容处理。

*EN: Send your agent a post; it reads it in full, verifies every skill/tool it mentions, auto-installs pure-text skills, and holds anything executable for your approval — never blind-running a script.*

## 6. douyin-live-compliance-check — 抖音直播违规词检测 / Douyin Live Compliance Check

**用途**：对直播口播稿、切片文案、商品标题、评论区置顶、客服话术做违规词扫描。内置两份词表：抖音 K12 相关违禁词 1,086 条、抖音直播红线词 116 条；支持多词表（json/csv/tsv）、归一化匹配（全角/大小写/零宽字符/数字占位符如「最后XX个名额」）、最长匹配优先、白名单豁免。每个命中返回：命中词、所属词表与原始来源文件、分类、风险点、合规替代说法与上下文。

**适用场景**：直播/短视频文案发布前合规检查；教育、K12 相关直播话术；直播复盘转写稿整理后追加扫描；新增/更新词表后验证。

**怎么用**：把文本发给 Agent 说「查违规词/合规检查」，或直接跑 CLI（纯 Python 标准库，零依赖）：

```bash
python3 skills/douyin-live-compliance-check/scripts/compliance_check.py --text "这门课保证提分，最后3个名额"
python3 skills/douyin-live-compliance-check/scripts/compliance_check.py --file script.txt --format json
```

注意：字面匹配不区分肯定/否定句，命中需人工复核口径；词表以平台最新规则为准。

*EN: Scans Douyin live scripts and copy against 1,086 K12 banned terms + 116 live red-line terms, reporting each hit with its source wordlist, risk, and a compliant alternative. Pure-stdlib Python CLI.*

## License / 许可

MIT — see [LICENSE](LICENSE).

---

## K12 监控 Skill 包 / K12 Monitoring Skills

2026-12-30 新增 7 个（公开版已脱敏：不含业务日报、内部基准、人名与本机路径）：

| Skill | 用途 |
|---|---|
| [`feigua-douyin-rank`](skills/feigua-douyin-rank/SKILL.md) | 飞瓜抖音公开榜单抓取 |
| [`edu-growth-kb`](skills/edu-growth-kb/SKILL.md) | 教育增长运营知识库方法论（不含日报） |
| [`bi-dashboard-theme`](skills/bi-dashboard-theme/SKILL.md) | BI 看板主题规范 |
| [`leadership-reporting-rules`](skills/leadership-reporting-rules/SKILL.md) | 汇报铁律（通用版） |
| [`douyin-crawl`](skills/douyin-crawl/SKILL.md) | 抖音单作品解析（基于开源项目，见其 README） |
| [`wechat-article-search`](skills/wechat-article-search/SKILL.md) | 公众号文章搜索 |
| [`wechat-search`](skills/wechat-search/SKILL.md) | 公众号爆款查询（需自备 API Key） |

安装与配置见 [`INSTALL.md`](INSTALL.md)。第三方组件保留原作者署名与许可说明。

---

## 短视频拆解与教育话术 Skill 包 / Short-Video Teardown & Education Script Skills

2026-12-30 新增 5 个（公开版已脱敏：不含公司品牌、内部数据、人名与本机路径）：

| Skill | 干嘛的 What it does | 适用场景 When to use |
|---|---|---|
| [`douyin-video-extract`](skills/douyin-video-extract/SKILL.md) | 抖音视频拆解：解析短链、拉作品详情与互动数据、下载竖屏原片、三层提取逐句文案（官方字幕轨/ASR/花字 OCR），产出带时间戳文案与 HTML+Markdown 拆解报告 | 发来抖音链接要求拆解视频、提取文案、扒字幕、分析爆款 |
| [`competitor-research`](skills/competitor-research/SKILL.md) | 竞品研究：按固定 10 维框架梳理竞品账号矩阵、爆款素材、卖点话术、定价、课程形态与评论区洞察，产出可复用竞品档案 | 梳理竞品、竞品分析、对比别家怎么做、沉淀竞品卖点话术 |
| [`short-video-viral-replica`](skills/short-video-viral-replica/SKILL.md) | 短视频爆款分析+文案仿制：本地视频抽帧、离线 ASR、硬字幕识别、爆款归因与 100 分评分，汇总 HTML/PDF，并仿制千川投放脚本（分镜/口播/封面/评论区引导），全程本地运行 | 分析本地对标视频、提取口播文案、仿制带货短视频脚本 |
| [`viral-video-teardown-remake`](skills/viral-video-teardown-remake/SKILL.md) | 爆款视频拆解复刻：拆一条爆款的结构（钩子/中段/转化），再按自己的选题复刻分镜、口播与成片/分段素材 | 给爆款视频或截图，要求拆解为什么火、复刻一条、二创 |
| [`edu-anchor-script`](skills/edu-anchor-script/SKILL.md) | 教育主播话术生成器：10 分钟一轮、8 段闭环、素人口吻的 K12 合规直播循环话术，内置合规红线与违禁词检查 | 写/改教育产品直播话术、主播脚本、循环话术 |

安装：`npx skills add neil1225-hub/education-growth`，或复制 `skills/` 下对应文件夹到 Agent 的 skills 目录。部分 skill 需自备依赖/API Key，见各 SKILL.md 说明。第三方组件保留原作者署名。
