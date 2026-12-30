# K12 每日监控 Skill 安装包（2026-12-30）

本包汇总每日 K12 监控自动化实际用到 + 公众号抓取相关的 7 个 skill，均为原目录完整拷贝（含 SKILL.md 与 scripts；公开版已脱敏），无硬编码密钥。

## 一、包内清单

| 目录 | 用途 | 频率 | 依赖 / 配置 |
|---|---|---|---|
| `feigua-douyin-rank` | 飞瓜抖音教育榜（cat=13）涨粉/蓝V/行业三榜各 TOP20 | 每日必用 | Node 22+（内置 fetch），免 API Key |
| `edu-growth-kb` | 「教育行业增长运营专家」经验库（公开版 SKILL.md，不含业务日报） | 每日必用 | 无；按日报写入 `references/K12监控日报_日期.md` 并补 SKILL.md 索引 |
| `bi-dashboard-theme` | HTML 看板/报告 BI 主题规范（浅色底/白卡/涨红跌绿只表方向） | 每日必用 | 无 |
| `leadership-reporting-rules` | 管理层 汇报铁律（周报/月报/对稿会前加载） | 汇报类产出时 | 无；本机不走 内部服务器路径 |
| `douyin-crawl` | 抖音单作品/图集解析与下载 | 按需（发现爆款才用） | Python 3 + `requests` + `gmssl`，见 `requirements.txt` |
| `wechat-article-search` | 搜狗微信文章搜索（标题/摘要/时间/公众号/链接） | 按需 | Node，零第三方依赖，免 Key |
| `wechat-search` | 公众号爆款文章查询（阅读数/热度评分/时间窗/订阅推送/HTML 报告） | 按需 | 需 `REDFOX_API_KEY`（https://redfox.hk/settings/api-keys） |

## 二、安装步骤

### macOS / Linux
```bash
unzip -q K12监控_Skill安装包_2026-12-30.zip -d /tmp/k12skills
mkdir -p ~/.workbuddy/skills
cp -R /tmp/k12skills/skills/* ~/.workbuddy/skills/
```
若目标机已有同名 skill，请先备份再覆盖：
```bash
mkdir -p ~/skills_backup_20261230
cp -R ~/.workbuddy/skills/<要替换的skill> ~/skills_backup_20261230/
```

### Windows（PowerShell）
```powershell
Expand-Archive -Path .\K12监控_Skill安装包_2026-12-30.zip -DestinationPath $env:TEMP\k12skills
Copy-Item -Recurse -Force "$env:TEMP\k12skills\skills\*" "$env:USERPROFILE\.workbuddy\skills\"
```

## 三、安装后配置与验收

```bash
# 1. 飞瓜三榜（应输出 20 条 JSON）
node ~/.workbuddy/skills/feigua-douyin-rank/scripts/feigua_rank.js --type=fans --cat=13 --period=day --date=20261230

# 2. 公众号爆款检索（需先配置 Key）
export REDFOX_API_KEY="ak_xxxx..."
python3 ~/.workbuddy/skills/wechat-search/scripts/<对应脚本> --help

# 3. 抖音单作品解析（需先装依赖）
python3 -m venv ~/.workbuddy/skills/douyin-crawl/.venv
~/.workbuddy/skills/douyin-crawl/.venv/bin/pip install -r ~/.workbuddy/skills/douyin-crawl/requirements.txt
```

## 四、已知问题（安装前须知）

1. `wechat-article-search`：2026-12-30 实测脚本可跑但搜狗侧返回 0 条，疑似限流/接口失效；需原文链接与阅读量时优先 `wechat-search`。
2. `wechat-search`：未配置 `REDFOX_API_KEY` 时不可用。
3. `douyin-crawl`：本机原 `.venv` 缺失，需按上面命令重建；单视频解析免 cookie，用户主页/翻页需登录态 cookie。
4. `edu-growth-kb` 公开版不含业务日报 references。

## 五、配套

日报推送脚本不在本包内，使用者按自身工作区配置。
