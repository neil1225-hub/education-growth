# -*- coding: utf-8 -*-
"""通用短视频爆款分析汇总器（解析 batch 目录各 report.md -> HTML + PDF）。可移植版。

从每个子目录的 report.md 末尾「### 摘要」机器可读块自动解析元数据与评分，
无需修改脚本即可服务任意批次（不绑定具体产品/来源）。

report.md 约定（子 agent 产出）：
  ### 摘要
  - 产品赛道: ...
  - 时长: 28.5s
  - 画幅: 720×1280
  - 创意形式: 剧情猎奇·被绑叫卖
  - 爆款一句话归因: ...
  - 结构公式: 钩子→...→逼单
  - 核心卖点: 卖点1;卖点2      （分号分隔）
  - 文案完整度: 高/中/低
  - 可复用点: 点1;点2
  - 评分维度: 钩子力=18;痛点场景=13;信任背书=18;结构节奏=13;利益呈现=14;逼单引导=13
  - 总分: 89
  - 评分理由: ...
  正文需含「### 4.2 校正版口播稿」节，内容为校正口播稿全文（到下一节结束）。

用法：
  python gen_report.py --batch <batch目录> --out <输出目录> [--source "来源说明"] [--no-pdf] [--force-reportlab]
"""
import os
import re
import glob
import urllib.parse
import html
import argparse
import sys

ARGS = argparse.ArgumentParser()
ARGS.add_argument("--batch", required=True, help="含各视频子目录(report.md/frames)的 batch 目录")
ARGS.add_argument("--out", default=None, help="输出目录（默认 batch 的父目录）")
ARGS.add_argument("--source", default="本地视频采集", help="来源说明，显示在报告头（如：八爪鱼采集 / 本地录屏）")
ARGS.add_argument("--no-pdf", action="store_true", help="仅生成 HTML")
ARGS.add_argument("--force-reportlab", action="store_true",
                  help="跳过 chromium，直接用 reportlab 生成 PDF（沙箱拦截浏览器时推荐）")
A = ARGS.parse_args()

BATCH = os.path.abspath(A.batch)
OUT_DIR = os.path.abspath(A.out) if A.out else os.path.dirname(BATCH)
BASE = OUT_DIR
os.makedirs(OUT_DIR, exist_ok=True)
BATCH_NAME = os.path.basename(BATCH.rstrip("/\\")) or "batch"

# ===== 评分标准（100分制，6维度加权）=====
RUBRIC = [
 ("钩子力", 20, "开头3秒能否抓住注意力：价格暴击/猎奇动作/设问悬念/对比冲突的力度与唯一性。"),
 ("痛点场景", 15, "痛点是否具体到人群+时辰+动作（如半夜肩颈僵、运动后拉伤），而非空泛描述。"),
 ("信任背书", 20, "老字号年份+工厂直发+专家脸/正装+可视化实验（滤纸/煮水/白粉/倒粮）的组合密度。"),
 ("结构节奏", 15, "是否跑完带货漏斗（钩子→痛点→信任→价格→差异→逼单），时长与时长适配。"),
 ("利益呈现", 15, "价格前置+数字三件套（数量/券后价/立省）+异议处理（太贵→特惠）的清晰度。"),
 ("逼单引导", 15, "是否强引导直播间、稀缺/紧迫/加赠等转化动作的明确度。"),
]
RUBRIC_HTML = "".join(
    f"<tr><td><b>{t}</b></td><td class='rw'>{w}</td><td>{d}</td></tr>" for t, w, d in RUBRIC)

# ===== 解析 report.md =====
def parse_report(md_path, stem):
    text = open(md_path, encoding="utf-8").read()
    meta, corrected, breakdown = {}, "", {}
    m = re.search(r"###\s*摘要\s*\n(.*?)(?=\n##|\Z)", text, re.S)
    if m:
        for line in m.group(1).splitlines():
            line = line.strip()
            if line.startswith("- "):
                kv = line[2:].split(":", 1)
                if len(kv) == 2:
                    meta[kv[0].strip()] = kv[1].strip()
    m2 = re.search(r"###\s*4\.2\s*校正版口播稿.*?\n(.*?)(?=\n###|\n##|\Z)", text, re.S)
    if m2:
        corrected = m2.group(1).strip()
    DIM = ["钩子力", "痛点场景", "信任背书", "结构节奏", "利益呈现", "逼单引导"]
    for k in DIM:
        if k in meta:
            try:
                breakdown[k] = int(re.sub(r"[^0-9].*$", "", meta[k]).strip() or 0)
            except ValueError:
                pass
    if not breakdown and "评分维度" in meta:
        for part in re.split(r"[;；]", meta["评分维度"]):
            if "=" in part:
                k, v = part.split("=", 1)
                try:
                    breakdown[k.strip()] = int(v.strip())
                except ValueError:
                    pass
    meta["breakdown"] = breakdown
    try:
        meta["score"] = int(re.sub(r"[^0-9].*$", "", meta.get("评分", meta.get("总分", "0"))).strip() or 0)
    except ValueError:
        meta["score"] = 0
    if not meta.get("评分理由"):
        mm = re.search(r"评分一句话理由[：:]\s*(.+)", text)
        if mm:
            meta["评分理由"] = mm.group(1).strip()
    return meta, corrected

def frame_imgs(stem):
    d = os.path.join(BATCH, stem, "frames")
    if not os.path.isdir(d):
        return []
    out = []
    for f in sorted(glob.glob(os.path.join(d, "*.jpg"))):
        rel = os.path.relpath(f, BASE).replace("\\", "/")
        out.append(urllib.parse.quote(rel, safe="/"))
    return out

# ===== 收集 =====
items = []
for d in sorted(os.listdir(BATCH)):
    rp = os.path.join(BATCH, d, "report.md")
    if os.path.isfile(rp):
        meta, corrected = parse_report(rp, d)
        meta["stem"] = d
        meta["corrected"] = corrected
        meta["imgs"] = frame_imgs(d)
        meta["selling"] = [x for x in re.split(r"[;；]", meta.get("核心卖点", "")) if x.strip()]
        meta["reuse"] = [x for x in re.split(r"[;；]", meta.get("可复用点", "")) if x.strip()]
        items.append(meta)

if not items:
    print("未找到任何 report.md，先运行分析子任务。")
    sys.exit(1)

valid = [x for x in items if "重复" not in x.get("创意形式", "")]
ranked = sorted(items, key=lambda x: -x.get("score", 0))
avg = round(sum(x.get("score", 0) for x in valid) / len(valid), 1) if valid else 0
tracks = sorted({x.get("产品赛道", "").strip() for x in valid if x.get("产品赛道", "").strip()})
track_label = str(len(tracks)) if tracks else "—"

def comp_badge(c):
    m = {"高": "ok", "中": "mid", "低": "low"}
    return f'<span class="badge {m.get(c,"mid")}">文案 {c}</span>'

rows, cards = [], []
for i, d in enumerate(ranked, 1):
    stem = d["stem"]
    form = d.get("创意形式", "")
    dur = d.get("时长", "")
    res = d.get("画幅", "")
    attr = d.get("爆款一句话归因", "")
    formula = d.get("结构公式", "")
    comp = d.get("文案完整度", "中")
    score = d.get("score", 0)
    is_dup = "重复" in form
    if is_dup:
        continue
    img_html = "".join(f'<img class="thumb" src="{u}" alt="{html.escape(stem)} 帧" loading="lazy">' for u in d["imgs"])
    selling = "".join(f"<li>{html.escape(s)}</li>" for s in d["selling"])
    reuse = "".join(f"<li>{html.escape(s)}</li>" for s in d["reuse"])
    corrected = html.escape(d["corrected"]).replace("\n", "<br>")
    note = d.get("note", "") or d.get("评分理由", "")
    note_html = f'<p class="note">⚠️ {html.escape(note)}</p>' if note else ""
    brk = d.get("breakdown", {})
    brk_html = " · ".join(f"{k}{brk.get(k,'')}" for k in ["钩子力","痛点场景","信任背书","结构节奏","利益呈现","逼单引导"] if k in brk)
    rep_link = urllib.parse.quote(os.path.relpath(os.path.join(BATCH, stem, "report.md"), BASE).replace("\\","/"), safe="/")
    rows.append(f"""<tr>
<td class="cidx">{i}</td><td class="fname">{html.escape(stem)}</td>
<td>{html.escape(form)}</td><td>{html.escape(dur)}</td><td>{html.escape(res)}</td>
<td class="attr">{html.escape(attr)}</td><td class="formula">{html.escape(formula)}</td>
<td>{comp_badge(comp)}</td><td class="score">{score}</td></tr>""")
    cards.append(f"""<details class="card">
<summary><span class="num">{i}</span> <b>{html.escape(stem)}</b>
<span class="tag">{html.escape(form)}</span> <span class="meta">{html.escape(dur)} · {html.escape(res)}</span> {comp_badge(comp)}<span class="scoretag">★ {score}</span></summary>
<div class="body">
<p class="attr"><b>爆款一句话归因：</b>{html.escape(attr)}</p>
<p class="formula"><b>结构公式：</b>{html.escape(formula)}</p>
<p class="formula"><b>评分维度：</b>{html.escape(brk_html)}</p>
<div class="cols"><div style="flex:1"><b>核心卖点</b><ul>{selling}</ul></div></div>
<div class="copy"><b>校正版口播稿：</b><br><span class="mono">{corrected}</span></div>
{note_html}
<div class="frames"><b>抽帧画面（点击打开大图）：</b><div class="strip">{img_html}</div>
<a class="replink" href="{rep_link}" target="_blank">查看完整分析报告 →</a></div>
</div></details>""")

# ===== 跨视频共性（通用抖音带货规律，适用于任意批次，不绑定具体产品）=====
common = [
 ("合规声明常驻", "多数视频底部常驻小字『优惠以直播间实际为准/无医疗功效承诺/个体差异』，是保健个护类过审标配——投放时务必保留。"),
 ("3秒钩子多形态", "价格暴击(低价/买赠) · 对比冲突(使用前vs使用后) · 猎奇设问(你也这样?) · 顾虑前置破解(不安全?没用?)，3秒内必须给一个留人理由。"),
 ("痛点具体到人群+场景", "越具体到『久坐腰僵/月子受凉/中老年起夜/运动后拉伤』等真实人群+动作，代入感与完播率越高。"),
 ("信任背书组合", "老字号/草本配方+工厂或专家脸出镜+可视化对比实验(前后图/涂抹演示)，组合密度决定可信度。"),
 ("价格前置+数字三件套", "数量+到手价+立省/加赠 同时砸出，把『占便宜』心理前置；用原价/同行价做锚点强化便宜感。"),
 ("逼单引导直播间", "结尾强引导『来我直播间/点小黄车』，短视频负责洗流量、直播间做成交，是带货视频标准转化链路。"),
 ("硬字幕常驻", "关键信息(卖点/价格/行动指令)上屏幕字幕，降低静音播放的流失，提升信息触达。"),
 ("前后对比/效果可视化", "使用前vs使用后的画面或状态对比，是提升说服力的高频手段，尤其适合养护/个护类。"),
]
common_html = "".join(f"<li><b>{html.escape(t)}：</b>{html.escape(c)}</li>" for t, c in common)
HTML = f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>短视频爆款分析总览（含评分）</title>
<style>
*{{box-sizing:border-box}}
body{{font-family:-apple-system,"PingFang SC","Microsoft YaHei",sans-serif;margin:0;background:#f5f7fa;color:#1f2733;line-height:1.6}}
.wrap{{max-width:1080px;margin:0 auto;padding:24px 18px 60px}}
header{{background:linear-gradient(135deg,#ff5a5f,#ff8a4c);color:#fff;border-radius:16px;padding:26px 28px;box-shadow:0 6px 20px rgba(255,90,95,.25)}}
header h1{{margin:0 0 6px;font-size:24px}}
header p{{margin:4px 0;opacity:.95;font-size:14px}}
.stats{{display:flex;gap:14px;flex-wrap:wrap;margin-top:14px}}
.stat{{background:rgba(255,255,255,.18);border-radius:10px;padding:10px 16px}}
.stat b{{font-size:22px;display:block}}
h2{{margin:30px 0 12px;font-size:19px;border-left:5px solid #ff5a5f;padding-left:10px}}
table{{width:100%;border-collapse:collapse;background:#fff;border-radius:12px;overflow:hidden;box-shadow:0 2px 10px rgba(0,0,0,.06);font-size:13px}}
th,td{{padding:10px 9px;border-bottom:1px solid #eef1f5;text-align:left;vertical-align:top}}
th{{background:#2d3340;color:#fff;font-weight:600}}
tr:hover{{background:#fafbfc}}
.cidx{{color:#ff5a5f;font-weight:700;width:30px}}
.fname{{font-weight:700;white-space:nowrap}}
.attr{{max-width:300px}}
.formula{{max-width:240px;color:#5a6573;font-size:12px}}
.badge{{display:inline-block;padding:2px 8px;border-radius:20px;font-size:11px;font-weight:700;color:#fff}}
.badge.ok{{background:#2e9e5b}}.badge.mid{{background:#e0a106}}.badge.low{{background:#d9534f}}
.score{{font-weight:800;color:#ff5a5f;text-align:center;white-space:nowrap}}
.scoretag{{background:#ff5a5f;color:#fff;border-radius:20px;padding:2px 9px;font-size:11px;font-weight:700;margin-left:4px}}
td.rw{{text-align:center;color:#ff5a5f;font-weight:700;width:46px}}
.rubric{{background:#fff}}
.common{{background:#fff;border-radius:12px;padding:8px 22px;box-shadow:0 2px 10px rgba(0,0,0,.06)}}
.common li{{margin:8px 0}}
.card{{background:#fff;border-radius:12px;margin:10px 0;box-shadow:0 2px 10px rgba(0,0,0,.06);overflow:hidden}}
.card summary{{cursor:pointer;padding:14px 18px;list-style:none;display:flex;align-items:center;gap:10px;flex-wrap:wrap}}
.card summary::-webkit-details-marker{{display:none}}
.card summary:hover{{background:#fafbfc}}
.card .num{{background:#ff5a5f;color:#fff;border-radius:50%;width:24px;height:24px;display:inline-flex;align-items:center;justify-content:center;font-size:13px;font-weight:700}}
.card .tag{{background:#eef1f5;color:#5a6573;border-radius:6px;padding:2px 8px;font-size:12px}}
.card .meta{{color:#9aa3b0;font-size:12px}}
.card .body{{padding:4px 20px 20px;border-top:1px solid #eef1f5}}
.card .attr,.card .formula{{background:#fafbfc;border-radius:8px;padding:8px 12px;margin:12px 0;font-size:13px}}
.cols{{display:flex;gap:20px;flex-wrap:wrap}}
.cols>div{{flex:1;min-width:240px}}
.cols ul{{margin:6px 0;padding-left:20px;font-size:13px}}
.copy{{background:#fff8f0;border-left:3px solid #ff8a4c;border-radius:6px;padding:8px 12px;margin:12px 0;font-size:13px}}
.mono{{font-family:"SFMono-Regular",Consolas,monospace;white-space:pre-wrap;line-height:1.7}}
.note{{background:#fff3f3;border-left:3px solid #d9534f;padding:8px 12px;border-radius:6px;color:#a33;font-size:12px}}
.frames{{margin-top:12px}}
.strip{{display:flex;gap:6px;overflow-x:auto;padding:8px 0}}
.thumb{{height:120px;border-radius:8px;border:1px solid #eef1f5;cursor:pointer;transition:transform .15s}}
.thumb:hover{{transform:scale(1.05)}}
.replink{{display:inline-block;margin-top:6px;color:#ff5a5f;font-size:13px;text-decoration:none;font-weight:600}}
.replink:hover{{text-decoration:underline}}
.insights{{background:#fff;border-radius:12px;padding:8px 22px;box-shadow:0 2px 10px rgba(0,0,0,.06)}}
.insights li{{margin:8px 0}}
footer{{text-align:center;color:#9aa3b0;font-size:12px;margin-top:30px}}
@media print{{
  @page{{size:A4;margin:0}}
  body{{background:#fff}}
  .wrap{{max-width:none;padding:14mm 12mm 16mm}}
  .card{{break-inside:avoid;box-shadow:none;border:1px solid #e2e6ec;margin:8px 0}}
  .card summary{{background:#f3f5f8;cursor:default}}
  .strip{{overflow:visible;flex-wrap:wrap;padding:6px 0}}
  .thumb{{height:88px;cursor:default}}
  table{{font-size:11px;box-shadow:none}}
  .cols>div{{min-width:200px}}
  a.replink{{display:none}}
  header{{box-shadow:none;-webkit-print-color-adjust:exact;print-color-adjust:exact}}
}}
</style></head>
<body><div class="wrap">
<header>
<h1>短视频爆款分析总览（含评分）</h1>
<p>批次：{html.escape(BATCH_NAME)} · 来源：{html.escape(A.source)}</p>
<p>分析方式：ffmpeg 抽帧 + faster-whisper 离线 ASR 转写 + 多模态读硬字幕 + 结构拆解 + 100分制评分（数据不出本机）</p>
<div class="stats">
<div class="stat"><b>{len(items)}</b>条视频</div>
<div class="stat"><b>{len(valid)}</b>条独立创意</div>
<div class="stat"><b>{track_label}</b>个产品赛道</div>
<div class="stat"><b>{avg}</b>平均评分</div>
</div>
</header>

<details class="card rubric"><summary>📐 评分标准（100分制 · 点击展开）</summary>
<div class="body"><table style="font-size:13px"><thead><tr><th>维度</th><th>权重</th><th>打分依据</th></tr></thead><tbody>{RUBRIC_HTML}</tbody></table>
<p class="note">说明：满分 100，6 维度加权求和。重复素材不计入有效样本与平均评分。</p></div></details>

<h2>一、评分排名总表（按分数降序 · {len(valid)} 条独立创意）</h2>
<table><thead><tr><th>#</th><th>文件</th><th>创意形式</th><th>时长</th><th>画幅</th><th>爆款一句话归因</th><th>结构公式</th><th>文案</th><th>评分</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table>

<h2>二、跨视频爆款共性</h2>
<ul class="common">{common_html}</ul>

<h2>三、逐视频详情（点击展开 · 含抽帧图与校正口播稿）</h2>
{''.join(cards)}

<footer>生成于本地分析流水线 · 数据与源视频均不出本机 · 完整单视频报告见各 video 目录 report.md</footer>
</div></body></html>"""

OUT_HTML = os.path.join(OUT_DIR, f"短视频爆款分析总览_{BATCH_NAME}.html")
with open(OUT_HTML, "w", encoding="utf-8") as f:
    f.write(HTML)
print("OK ->", OUT_HTML, "大小", len(HTML), "bytes; 独立创意", len(valid), "平均评分", avg)

# ===== PDF 导出（chromium 优先，失败自动回退 reportlab）=====
def chromium_pdf(html_path, pdf_path):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto("file://" + os.path.abspath(html_path))
        page.evaluate("""() => {
            document.querySelectorAll('details').forEach(d => d.open = true);
            document.querySelectorAll('img').forEach(i => { i.loading = 'eager'; i.decoding = 'sync'; });
        }""")
        page.evaluate("""() => new Promise(res => {
            const imgs = [...document.images]; const n = imgs.length;
            if (!n) return res();
            let done = 0;
            const tick = () => { done++; if (done >= n) res(); };
            imgs.forEach(i => { if (i.complete) tick();
                else { i.addEventListener('load', tick, {once:true}); i.addEventListener('error', tick, {once:true}); } });
            setTimeout(res, 10000);
        })""")
        page.pdf(path=pdf_path, format="A4", print_background=True,
                  prefer_css_page_size=True,
                  margin={"top": "0", "bottom": "0", "left": "0", "right": "0"})
        browser.close()
    return True

def reportlab_pdf(html_path, pdf_path, items, avg):
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import mm
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.platypus import (SimpleDocTemplate, Paragraph, Table, TableStyle, Image, KeepTogether, Spacer)
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.cidfonts import UnicodeCIDFont
    pdfmetrics.registerFont(UnicodeCIDFont('STSong-Light'))
    CJK = 'STSong-Light'
    styles = getSampleStyleSheet()
    H1 = ParagraphStyle('H1', parent=styles['Title'], fontName=CJK, fontSize=20, textColor=colors.HexColor('#ff5a5f'), spaceAfter=4)
    SUB = ParagraphStyle('SUB', parent=styles['Normal'], fontName=CJK, fontSize=10, textColor=colors.HexColor('#5a6573'), spaceAfter=8)
    H2 = ParagraphStyle('H2', parent=styles['Heading2'], fontName=CJK, fontSize=14, textColor=colors.HexColor('#2d3340'), spaceBefore=10, spaceAfter=6)
    H3 = ParagraphStyle('H3', parent=styles['Heading3'], fontName=CJK, fontSize=12, textColor=colors.HexColor('#ff5a5f'), spaceBefore=8, spaceAfter=4)
    BODY = ParagraphStyle('BODY', parent=styles['Normal'], fontName=CJK, fontSize=9.5, leading=14, spaceAfter=4)
    SMALL = ParagraphStyle('SMALL', parent=styles['Normal'], fontName=CJK, fontSize=8.5, leading=12, textColor=colors.HexColor('#5a6573'))
    MONO = ParagraphStyle('MONO', parent=styles['Normal'], fontName=CJK, fontSize=8.5, leading=13, backColor=colors.HexColor('#fff8f0'), borderPadding=4, spaceBefore=2, spaceAfter=4)
    def C(t, st=BODY):
        return Paragraph(str(t).replace('\n', '<br/>'), st)
    valid_items = [x for x in items if '重复' not in x.get('创意形式', '')]
    doc = SimpleDocTemplate(pdf_path, pagesize=A4, leftMargin=14*mm, rightMargin=14*mm, topMargin=14*mm, bottomMargin=14*mm, title=f"短视频爆款分析总览_{BATCH_NAME}")
    el = []
    el.append(Paragraph(f"短视频爆款分析总览（{BATCH_NAME}）", H1))
    el.append(Paragraph(f"来源：{A.source} · {len(valid_items)} 条独立创意", SUB))
    el.append(Paragraph("分析方式：ffmpeg 抽帧 + faster-whisper 离线 ASR 转写 + 多模态读硬字幕 + 结构拆解 + 100分制评分", SUB))
    el.append(Paragraph("一、评分标准（100分制 · 6 维度加权）", H2))
    rub = [["维度", "权重", "打分依据"]] + [[t, str(w), d] for t, w, d in RUBRIC]
    rt = Table([[C(c, SMALL) for c in rub[0]]] + [[C(r[0], SMALL), C(r[1], SMALL), C(r[2], SMALL)] for r in rub[1:]], colWidths=[28*mm, 16*mm, 130*mm])
    rt.setStyle(TableStyle([('BACKGROUND', (0,0), (-1,0), colors.HexColor('#2d3340')), ('TEXTCOLOR', (0,0), (-1,0), colors.white),
        ('FONTNAME', (0,0), (-1,-1), CJK), ('FONTSIZE', (0,0), (-1,-1), 8.5), ('GRID', (0,0), (-1,-1), 0.4, colors.HexColor('#e2e6ec')),
        ('VALIGN', (0,0), (-1,-1), 'TOP'), ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#f7f9fb')])]))
    el.append(rt)
    el.append(Paragraph("二、评分排名", H2))
    ranked_valid = sorted(valid_items, key=lambda x: -x.get('score', 0))
    head = ["排名", "文件", "创意形式", "时长", "画幅", "评分"]
    rows = [head]
    for idx, d in enumerate(ranked_valid, 1):
        rows.append([str(idx), d['stem'], d.get('创意形式',''), d.get('时长',''), d.get('画幅',''), str(d.get('score', '-'))])
    tbl = Table([[C(c, SMALL) for c in rows[0]]] + [[C(r[0], SMALL), C(r[1], SMALL), C(r[2], SMALL), C(r[3], SMALL), C(r[4], SMALL), C(r[5], SMALL)] for r in rows[1:]],
                colWidths=[12*mm, 40*mm, 44*mm, 16*mm, 22*mm, 14*mm])
    tbl.setStyle(TableStyle([('BACKGROUND', (0,0), (-1,0), colors.HexColor('#2d3340')), ('TEXTCOLOR', (0,0), (-1,0), colors.white),
        ('FONTNAME', (0,0), (-1,-1), CJK), ('FONTSIZE', (0,0), (-1,-1), 8.5), ('GRID', (0,0), (-1,-1), 0.4, colors.HexColor('#e2e6ec')),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'), ('ALIGN', (5,0), (5,-1), 'CENTER'), ('TEXTCOLOR', (5,1), (5,-1), colors.HexColor('#ff5a5f')),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#f7f9fb')])]))
    el.append(tbl)
    el.append(Paragraph(f"平均评分：{avg} 分（满分 100，越高越值得直接迁移/抄结构）", SMALL))
    el.append(Paragraph("三、逐视频评分与要点", H2))
    for i, d in enumerate(ranked_valid, 1):
        block = []
        block.append(Paragraph(f"{i}. {d['stem']}　★ {d.get('score','-')} 分　[{d.get('创意形式','')} · {d.get('时长','')} · {d.get('画幅','')}]", H3))
        block.append(Paragraph(f"<b>爆款归因：</b>{d.get('爆款一句话归因','')}", BODY))
        block.append(Paragraph(f"<b>结构公式：</b>{d.get('结构公式','')}", BODY))
        sl = ''.join(f'• {x}<br/>' for x in d.get('selling', []))
        block.append(Paragraph("<b>核心卖点：</b><br/>" + sl, BODY))
        block.append(Paragraph("<b>校正版口播稿：</b>", BODY))
        block.append(Paragraph(d.get('corrected', '').replace('\n', '<br/>'), MONO))
        if d.get('note') or d.get('评分理由'):
            block.append(Paragraph(f"⚠️ {d.get('note','') or d.get('评分理由','')}", SMALL))
        imgs = d.get('imgs', [])
        pick = imgs[::max(1, len(imgs)//4)][:4] if imgs else []
        if pick:
            cells = []
            for p in pick:
                fp = os.path.join(BASE, urllib.parse.unquote(p))
                if os.path.isfile(fp):
                    cells.append(Image(fp, width=40*mm, height=40*mm*16/9))
            if cells:
                imgrow = Table([cells], colWidths=[44*mm]*len(cells))
                imgrow.setStyle(TableStyle([('VALIGN', (0,0), (-1,-1), 'TOP'), ('ALIGN', (0,0), (-1,-1), 'CENTER')]))
                block.append(imgrow)
        block.append(Spacer(1, 6))
        el.append(KeepTogether(block))
    doc.build(el)
    print("PDF(reportlab) ->", pdf_path, "大小", os.path.getsize(pdf_path)//1024, "KB")

if not A.no_pdf:
    PDF_PATH = os.path.splitext(OUT_HTML)[0] + ".pdf"
    if A.force_reportlab:
        reportlab_pdf(OUT_HTML, PDF_PATH, items, avg)
    else:
        done = False
        try:
            done = chromium_pdf(OUT_HTML, PDF_PATH)
        except Exception as e:
            print(f"[chromium不可用，转 reportlab] {e}")
        if not done:
            try:
                reportlab_pdf(OUT_HTML, PDF_PATH, items, avg)
            except Exception as e2:
                print(f"[PDF失败] {e2}")
