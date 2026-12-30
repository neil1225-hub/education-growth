---
name: short-video-viral-replica
description: 短视频爆款分析+文案仿制流水线。对本地抖音/快手/视频号带货短视频做 抽帧 + faster-whisper 离线 ASR + 多模态读硬字幕 + 爆款归因 + 100分制评分，汇总为可视化 HTML/PDF 总览；并基于爆款规律仿制千川投放短视频脚本（含分镜表、口播文稿、落版、封面文案、评论区引导）。当用户提供本地视频文件或文件夹，要求"分析爆款""拆解视频结构""提取口播文案/字幕""采集文案""短视频爆款分析"，或要求"千川脚本""短视频脚本仿制""对标账号文案""爆款文案仿写""带货脚本"时使用。数据不出本机、无需付费 API。若用户要的是抖音平台实时热榜/对标榜（无本地文件），应改用 douyin-* 平台工具。
agent_created: true
display_name: 短视频爆款分析+文案仿制
display_name_en: Short-Video Viral Analysis and Script Replica
description_zh: 短视频爆款分析+文案仿制流水线。对本地抖音/快手/视频号带货短视频做抽帧、离线语音转写、硬字幕识别、爆款归因与100分制评分，汇总为可视化 HTML/PDF 总览；并基于爆款规律仿制千川投放短视频脚本，含分镜表、口播文稿、封面文案与评论区引导。全程本地运行、数据不出本机、无需付费 API。
description_en: A local-first pipeline that analyzes Douyin/Kuaishou/WeChat e-commerce videos (frame sampling, offline ASR, hardcoded-subtitle OCR, viral attribution, 100-point scoring) into an HTML/PDF report, then replicates the patterns into Qianchuan ad scripts with shot lists, voiceover text, covers and comment prompts. Runs fully offline, no paid API.
category: 内容创作
version: 1.0.0
---

# 短视频爆款分析 + 文案仿制流水线

## 概述
一条**端到端**流水线，把"一堆本地对标短视频"变成"可迁移的爆款规律 + 可直接投放的千川脚本"：
- **阶段 A（分析+汇总）**：本地视频 → 抽帧 → 离线 ASR 转写口播 → 多模态读画面硬字幕 → 逐视频写爆款归因报告 → 汇总成可视化 HTML + 自包含 PDF（含评分排名总表、跨视频爆款共性、逐视频详情）。
- **阶段 B（仿制脚本）**：读取产品卖点（docx/文本）+ 阶段 A 的"跨视频爆款共性" → AI 撰写 10 条千川短视频脚本（结构化 JSON）→ 渲染为统一版式的 docx + PDF（含独立口播文稿，可直接导 TTS 配音）。

整套在隔离 Python 环境离线运行，数据不出本机、免费。

## 何时使用
- 用户发来/指定本地视频文件或文件夹，要求"分析爆款""拆解视频结构""提取口播文案/字幕""采集文案""短视频爆款分析"。
- 用户要批量分析一批对标账号视频（如八爪鱼/爬虫采集的 mp4 文件夹），产出可复用的爆款公式。
- 用户给一个产品，要"仿对标爆款写千川脚本""对标账号文案""爆款文案仿写""带货脚本"。
- 不适用：用户要抖音平台**实时**热榜/对标榜数据（无本地文件）→ 改用 Expert「抖音爆款内容专家」的 douyin-* 平台工具。

## 环境依赖（隔离 venv，首次需安装）
本 skill 自带 `requirements.txt` 与 `setup_env.(sh|ps1)`。一键装好隔离环境后，全部脚本用该环境的 python 运行即可，无需依赖系统 Python。
- `imageio-ffmpeg`：提供 ffmpeg 二进制（抽帧/导出音频）。脚本会**自动探测**其路径并加入 PATH；未安装时回退到系统 `ffmpeg`。
- `faster-whisper`：本地离线 ASR（中文 small 模型，CPU int8，无需 PyTorch）。首次转写自动从 HuggingFace 下载模型（small 约 460MB）。
- `reportlab`：纯 Python PDF 引擎（不依赖浏览器），中文用内置 CID 字体 `STSong-Light`。**PDF 默认走 reportlab 兜底**，稳定可靠；若环境装有 playwright+chromium，gen_report.py 会优先尝试 chromium 渲染（效果更佳），失败自动回退 reportlab。
- `python-docx` / `pypdf`：docx 读写与解析。
- `playwright`（可选）：仅当想要 chromium 高清渲染 PDF 时安装；不装也能正常出 PDF（reportlab 兜底）。

### 安装（隔离环境，自动建 venv）
```bash
# Linux / macOS
bash <skill_dir>/setup_env.sh
# Windows (PowerShell)
pwsh -File <skill_dir>/setup_env.ps1
```
脚本会在 skill 目录内建 `.venv` 并 `pip install -r requirements.txt`，最后提示用 `<skill_dir>/.venv/.../python` 运行下方各脚本。

### ASR 模型缓存说明（重要）
- **联网环境**：faster-whisper 首次运行自动下载 small 模型（约 460MB），缓存到 `~/.cache/huggingface` 后即可离线复用。
- **沙箱/离线环境（如本机代理拦截 HuggingFace 返回 502）**：在**已缓存过模型**的机器上，运行前设置 `HF_HUB_OFFLINE=1` 强制走本地缓存，否则会卡在下载。示例：
  ```bash
  HF_HUB_OFFLINE=1 <venv>/python scripts/analyze_local_video.py <视频> --out <输出>
  ```

## 工作流总览
```
阶段A 分析+汇总：
  视频文件夹 ──analyze_local_video.py──> batch/<视频名>/{frames/,audio/,transcript.txt,shots.txt}
       │  (逐视频) AI 多模态读帧+读字幕 → 写 batch/<视频名>/report.md（含 ### 摘要 块 + ### 4.2 校正版口播稿）
       └─gen_report.py --batch <batch> --out <输出> [--force-reportlab]──> 总览.html + 总览.pdf

阶段B 仿制千川脚本：
  产品卖点(docx/文本) + 阶段A「跨视频爆款共性」
       └─AI 写 10 条脚本为 scripts.json ──build_qianchuan_docx.py──> 千川脚本.docx + .pdf
```

---

## 阶段 A：分析 + 汇总

### A1 预处理（抽帧 + 切点 + 转写）
```bash
<venv>/python scripts/analyze_local_video.py <视频1> [<视频2> ...] [--out <输出目录>] \
    [--interval 0.5] [--model small] [--lang zh] [--no-scene] [--threshold 0.25]
```
- 支持**多个视频文件**混传，或传目录递归扫描 `*.mp4`；输出为 `<out>/<stem>/`。
- **抽帧间隔自适应**：不传 `--interval` 时，片长 ≤30s 的短素材用 `0.5s`，否则用 `5s`；小数间隔可直接传（如 `--interval 0.3`）。
- 抽帧（`scale=720:-1`）存 `<out>/<stem>/frames/`；音频同时导出 `<stem>.m4a`（留档）与 `<stem>.wav`（16k 单声道，供 ASR）。
- **场景切点检测默认开启**，切点秒数写入 `<out>/<stem>/shots.txt`（短平快素材判"平均多少秒一镜"时就靠它）。
- faster-whisper 转写口播存 `<out>/<stem>/transcript.txt`（带 `[起-止]` 时间码，已开 `vad_filter` 断句）。
- **先跑 1 个样本验证效果与转写质量，再批量**。
> 已知兼容性问题（脚本内已处理，勿回退）：
> 1) `faster-whisper` 用 PyAV 解 m4a 时，在 `av>=19` 会抛 `TypeError: open() got an unexpected keyword argument 'metadata_errors'` —— 故脚本改为**先把音频转 16k 单声道 wav，再用 numpy 数组喂给 `model.transcribe()`**，绕开 PyAV 解码路径。
> 2) 模型加载用 `local_files_only=True` 优先走本地缓存，避免沙箱内联网探测 HuggingFace 报 `ProxyError: 502`；本地无缓存时才回退联网下载。
> 3) 机转同音字必须靠画面硬字幕/贴纸交叉校正（实例：思念卡→四年卡、中文翻唱→重磅返场、英文气氛→英文启蒙、我就不见吧→直播间吧）。

### A2 逐视频多模态分析（AI 执行，产出 report.md）
对 A1 产出的每个 `<stem>/frames/` + `transcript.txt`，用你的视觉/多模态能力：
1. 逐帧读取画面**硬字幕** + 画面元素（产品/人物/角标/实验/前后对比）。
2. 结合 `transcript.txt`（ASR 原文）做**校正版口播稿**（ASR 同音字需人工/AI 校对，如「杀狗」→「杀口」）。
3. 按下方模板写出 `<out>/<stem>/report.md`。

**report.md 必须包含的结构（gen_report.py 依赖它解析）：**
- 末尾有一段机器可读的 `### 摘要` 块（字段见下）。
- 正文含 `### 4.2 校正版口播稿` 节（**标题后允许带括号说明**，如 `### 4.2 校正版口播稿（去同音字）`，解析正则已兼容）。

`### 摘要` 块字段（每行 `- 字段: 值`，多值用分号分隔）：
```
### 摘要
- 产品赛道: 贴剂/个护
- 时长: 28.5s
- 画幅: 720×1280
- 创意形式: 剧情猎奇·被绑叫卖
- 爆款一句话归因: 用"被绑叫卖"猎奇动作+老字号信任背书，3秒强留人
- 结构公式: 钩子→痛点→信任→价格→差异→逼单
- 核心卖点: 草本配方;工厂直发;可视化实验
- 文案完整度: 高/中/低
- 可复用点: 老字号年份;可视化对比
- 评分维度: 钩子力=18;痛点场景=13;信任背书=18;结构节奏=13;利益呈现=14;逼单引导=13
- 总分: 89
- 评分理由: 信任背书密度高，但价格锚偏弱
```
> 注：`评分维度` 与 `总分` 也可用独立字段 `钩子力: 18`（单独成行）表示，解析器两种都认。`创意形式` 含「重复」会被汇总器自动剔除（不计入有效样本与均分）。

### A3 汇总（HTML + PDF）
```bash
<venv>/python scripts/gen_report.py --batch <输出目录> --out <输出目录> [--source "来源说明"] [--no-pdf] [--force-reportlab]
```
- 自动解析 `<batch>/<stem>/report.md` 的 `### 摘要` 块与口播稿，无需改脚本即可服务任意批次。
- 产出 `<out>/短视频爆款分析总览_<批次名>.html` 与同名 `.pdf`（自包含，图片已内嵌，可直接打印/转发）。
- **PDF 在无 chromium 或沙箱杀浏览器时，加 `--force-reportlab` 稳定出 PDF**（推荐默认加）。
- 版式 = 一、评分排名总表 → 二、跨视频爆款共性（通用抖音带货规律，不绑定具体产品）→ 三、逐视频详情（含校正版口播稿 + 抽帧图）。

---

## 阶段 B：仿制千川短视频脚本

### B1 输入
- 产品卖点文档（docx 或文本）：品类、价格/活动、核心卖点、目标人群、使用场景、差异化优势。
- （可选）阶段 A 的 `总览.html` 中「二、跨视频爆款共性」——直接复用可迁移的爆款规律。

### B2 AI 撰写 10 条脚本 → 落为 JSON
按 `references/workflow.md` 的「千川脚本结构法则」与「6 维评分」撰写 10 条，每条覆盖：投放标题、时长、分镜表（时间/画面/口播字幕/备注）、完整口播文稿（连贯、可直接导 TTS 配音）、落版引导、封面文案、评论区引导、卖点映射。把 10 条写成一个 JSON（schema 见 `build_qianchuan_docx.py` 文件头注释或 `references/workflow.md`）。

### B3 渲染 docx + pdf
```bash
<venv>/python scripts/build_qianchuan_docx.py --json <脚本.json> --out <输出目录>
```
- 自动产出统一版式 docx（产品分析 + 10 脚本卡 + 素材文案包）并转 PDF（reportlab）。
- 价格/活动一律在 JSON 里填实，落版、口播文稿、分镜表字幕三处口径必须一致。

---

## 硬规则（用户/交付一致性要求，必须严格遵守）
1. **独立输出、不合并**：每给一批视频/一个产品，单独出 HTML+PDF / docx+PDF，**不与历史批次做合并、比对或跨批次 Top 榜**。每次任务独立交付。
2. **产品信息严格隔离**：不同产品各写各的专属内容，**禁止跨产品混淆/关联/互相借用描述**（例如把 A 产品的概念套到 B 产品）。每个产品仅基于自身特性独立撰写。
3. **必须保留口播稿**：逐视频详情与千川脚本都要保留「校正版口播稿/口播文稿」原文，不得省略。
4. **PDF 优先 reportlab 兜底**：当前运行环境常把 chromium 进程强杀（连 try/except 都 catch 不到），故 PDF 生成默认加 `--force-reportlab` 或依赖自动回退，确保"每次都给 PDF"。
5. **合规表述**：保健/个护/贴剂类用"缓解/舒缓/养护/抑菌防臭"，禁"治疗/治愈/除根"等医疗疗效用语；价格不虚标、不虚假对比；可视化演示须与实物一致。

## 评分标准（100 分制，6 维度加权，详见 references/workflow.md）
钩子力 20 / 痛点场景 15 / 信任背书 20 / 结构节奏 15 / 利益呈现 15 / 逼单引导 15。

## 资源
- `scripts/analyze_local_video.py`：探测 + 抽帧（短素材自动 0.5s）+ 场景切点检测 + 导出音频（m4a 与 16k wav）+ 离线 ASR 一体化（ffmpeg 自动探测，绕开 PyAV 解码兼容问题）。
- `scripts/gen_report.py`：通用汇总器（解析 `### 摘要` 块 → HTML + PDF）。
- `scripts/docx_to_pdf.py`：通用 docx → PDF（reportlab，中文 CID，取文件名作标题）。
- `scripts/build_qianchuan_docx.py`：千川脚本 JSON → docx + PDF 渲染器。
- `references/workflow.md`：详细流水线、report.md 模板、千川脚本结构法则、JSON schema、排错。
- `requirements.txt` / `setup_env.(sh|ps1)`：依赖与隔离环境一键安装。

## 常见问题排错
- **ASR 卡在下载 / 502**：HuggingFace 被代理拦截。先在有网的机器跑一次缓存模型，之后设 `HF_HUB_OFFLINE=1` 离线运行。
- **ffmpeg 找不到**：脚本优先用 `imageio_ffmpeg.get_ffmpeg_exe()`；若没装 imageio-ffmpeg，确保系统 `ffmpeg` 在 PATH，或重跑 `setup_env`。
- **PDF 空白/被拦**：加 `--force-reportlab` 走 reportlab；确认已 `pip install reportlab`。
- **口播稿在总览里为空**：检查 `### 4.2 校正版口播稿` 标题是否被改成其他编号/文字，解析正则要求以 `4.2` + `校正版口播稿` 开头。
- **中文乱码**：reportlab 用内置 `STSong-Light`，无需外部字体；若用 chromium 渲染，确保系统有中文字体。
