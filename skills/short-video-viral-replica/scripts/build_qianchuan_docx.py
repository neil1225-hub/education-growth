# -*- coding: utf-8 -*-
"""千川短视频脚本 JSON -> 统一版式 docx + PDF 渲染器。

把 AI 撰写的 10 条脚本（结构化 JSON）渲染成与标准带货脚本同款版式的
「产品分析 + 10 脚本卡 + 素材文案包」docx，并自动转 PDF（reportlab）。

JSON schema 见 references/workflow.md 或本文件头注释。
用法:
    python build_qianchuan_docx.py --json <脚本.json> --out <输出目录> [--no-pdf]

依赖: python-docx, reportlab（见技能 requirements.txt）
"""
import os
import sys
import json
import argparse

from docx import Document
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

# 复用同目录的 docx_to_pdf 转换器
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from docx_to_pdf import convert as docx_to_pdf_convert

RED = RGBColor(0xC0, 0x39, 0x2B)
BLUE = RGBColor(0x1F, 0x61, 0x8C)
GREY = RGBColor(0x66, 0x66, 0x66)
BLACK = RGBColor(0x22, 0x22, 0x22)
PURPLE = RGBColor(0x8E, 0x44, 0xAD)


def _set(run, size=10.5, bold=False, color=None):
    run.font.size = Pt(size)
    run.font.bold = bold
    if color is not None:
        run.font.color.rgb = color


def h1(text, doc):
    p = doc.add_paragraph(); p.style = doc.styles['Heading 1']
    r = p.add_run(text); _set(r, 15, True, RED); return p

def h2(text, doc):
    p = doc.add_paragraph(); p.style = doc.styles['Heading 2']
    r = p.add_run(text); _set(r, 12.5, True, BLUE); return p

def h3(text, doc):
    p = doc.add_paragraph()
    r = p.add_run(text); _set(r, 11, True, BLACK); return p

def para(text, doc, bold=False, color=None, size=10.5):
    p = doc.add_paragraph()
    r = p.add_run(text); _set(r, size, bold, color); return p

def bullets(items, doc):
    for it in items:
        p = doc.add_paragraph(style='List Bullet')
        r = p.add_run(it); _set(r, 10.5)


def script_table(rows, doc):
    t = doc.add_table(rows=1, cols=4)
    t.style = 'Table Grid'
    hdr = ['时间', '画面 / 分镜描述', '口播旁白（字幕重点）', '备注']
    for i, htext in enumerate(hdr):
        c = t.rows[0].cells[i]
        c.text = ''
        rr = c.paragraphs[0].add_run(htext); _set(rr, 9.5, True, RGBColor(0xFF, 0xFF, 0xFF))
        c._tc.get_or_add_tcPr().append(_shade('1F618C'))
    for row in rows:
        cells = t.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = ''
            rr = cells[i].paragraphs[0].add_run(val); _set(rr, 9)
    return t


def _shade(hexc):
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement
    sh = OxmlElement('w:shd'); sh.set(qn('w:val'), 'clear'); sh.set(qn('w:fill'), hexc)
    return sh


def script_block(s, doc):
    idx = s.get("idx", "?")
    h2(f"脚本 {idx} ｜ {s.get('angle','')}", doc)
    para("投放标题：" + s.get("title", ""), doc, bold=True, color=RED)
    para("时长建议：" + s.get("duration", ""), doc, bold=True)
    script_table(s.get("rows", []), doc)
    p = doc.add_paragraph()
    r = p.add_run("口播文稿（配音用，可直接导入 TTS）："); _set(r, 10.5, True, PURPLE)
    r2 = p.add_run(s.get("voiceover", "")); _set(r2, 10.5, False, BLACK)
    para("落版引导（CTA）：" + s.get("landing", ""), doc, bold=True, color=BLUE)
    para("封面文案：" + s.get("cover", ""), doc, bold=True, color=BLACK)
    para("评论区引导：" + s.get("comment", ""), doc, bold=True, color=BLACK)
    para("卖点映射：" + s.get("mapping", ""), doc, color=GREY)
    doc.add_paragraph("")


def build(data, out_docx):
    doc = Document()
    style = doc.styles['Normal']
    style.font.name = '宋体'
    style.font.size = Pt(10.5)

    product = data.get("product", "产品")
    sub = data.get("product_sub", "")
    source = data.get("source", "产品卖点文档")
    price = data.get("price", "待补充（在 JSON 的 price 字段填实）")

    title = doc.add_paragraph()
    tr = title.add_run(f"{product} · 千川短视频脚本规划（{len(data.get('scripts', []))} 条投放脚本 + 素材文案包）")
    _set(tr, 16, True, RED)
    subp = doc.add_paragraph()
    sr = subp.add_run(f"产品：{product}（{sub}） · 来源：{source}")
    _set(sr, 10.5, color=GREY)

    # 一、产品分析
    h1("一、产品分析与投放定位", doc)
    h2("1.1 核心卖点", doc)
    bullets(data.get("selling_points", []), doc)
    h2("1.2 目标人群", doc)
    bullets(data.get("target_people", []), doc)
    h2("1.3 核心使用场景", doc)
    bullets(data.get("scenes", []), doc)
    h2("1.4 差异化优势", doc)
    bullets(data.get("diff", []), doc)
    h2("1.5 千川投放通用爆款逻辑（方法论，非绑定具体产品）", doc)
    bullets([
        "前 3 秒钩子决定 80% 完播率：痛点提问 / 反常识 / 数据冲击 / 场景共鸣四选一；",
        "价格前置 + 数字三件套（数量/券后价/立省）同时砸出，强化便宜感；",
        "信任背书组合：品牌/专利/专家脸 + 可视化实测（拧麻花/称重/踩压）；",
        "卖点可视化：轻（称重对比）、软（拧麻花）、凉（冰感特写）、增高（侧面对比）；",
        "落版强引导小黄车 + 紧迫感（限时/库存），洗流量到成交。",
    ], doc)
    h2("1.6 价格与活动信息", doc)
    bullets([price], doc)

    # 二、脚本
    h1("二、千川短视频脚本", doc)
    for s in data.get("scripts", []):
        script_block(s, doc)

    # 三、素材文案包
    h1("三、素材文案包", doc)
    h2("3.1 投放标题备选", doc)
    bullets(data.get("title_alts", []), doc)
    h2("3.2 评论区引导话术", doc)
    bullets(data.get("comment_guides", []), doc)
    h2("3.3 合规提醒（千川审核）", doc)
    bullets(data.get("compliance", [
        "价格/活动话术须与实物一致，不虚标、不虚假对比；",
        "涉及功效用词遵守平台规范（个护/贴剂用缓解/舒缓/抑菌，禁治疗/治愈等医疗用语）；",
        "可视化演示（拧麻花/称重/增高）须与实物一致，不夸大体感。",
    ]), doc)
    if data.get("todo"):
        h2("3.4 待补充信息", doc)
        bullets(data.get("todo", []), doc)

    doc.save(out_docx)
    return out_docx


def main():
    ap = argparse.ArgumentParser(description="千川脚本 JSON -> docx + pdf")
    ap.add_argument("--json", required=True, help="脚本 JSON 文件")
    ap.add_argument("--out", default=None, help="输出目录（默认 JSON 同目录）")
    ap.add_argument("--no-pdf", action="store_true", help="仅生成 docx")
    A = ap.parse_args()

    with open(A.json, encoding="utf-8") as f:
        data = json.load(f)

    out_dir = A.out or os.path.dirname(os.path.abspath(A.json))
    os.makedirs(out_dir, exist_ok=True)
    product = data.get("product", "产品")
    out_docx = os.path.join(out_dir, f"{product}_千川短视频脚本与素材文案.docx")
    build(data, out_docx)
    print("saved:", out_docx)

    if not A.no_pdf:
        out_pdf = os.path.splitext(out_docx)[0] + ".pdf"
        docx_to_pdf_convert(out_docx, out_pdf)
        print("PDF ->", out_pdf)


if __name__ == "__main__":
    main()
