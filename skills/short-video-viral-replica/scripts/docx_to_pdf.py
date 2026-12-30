# -*- coding: utf-8 -*-
"""通用 docx -> PDF 转换（reportlab 纯 Python，中文 STSong-Light + CJK 换行）。
可移植版：PDF 标题自动取源文件名；用法 python docx_to_pdf.py <in.docx> [out.pdf]。
"""
import sys
import os
from docx import Document
from docx.document import Document as _Doc
from docx.oxml.table import CT_Tbl
from docx.oxml.text.paragraph import CT_P
from docx.table import Table as DocxTable
from docx.text.paragraph import Paragraph as DocxParagraph
import xml.sax.saxutils as sx

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Table, TableStyle,
                                Spacer, KeepTogether)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont

pdfmetrics.registerFont(UnicodeCIDFont('STSong-Light'))
CJK = 'STSong-Light'

USABLE_W = 175 * mm

def esc(s):
    return sx.escape(s or '')

def run_rich(run):
    t = esc(run.text)
    if not t:
        return ''
    col = None
    try:
        if run.font and run.font.color and run.font.color.rgb:
            c = run.font.color.rgb
            r, g, b = (c[0], c[1], c[2])
            col = '#%02X%02X%02X' % (r, g, b)
    except Exception:
        col = None
    if col:
        t = '<font color="%s">%s</font>' % (col, t)
    if run.bold:
        t = '<b>%s</b>' % t
    if run.italic:
        t = '<i>%s</i>' % t
    return t

def para_rich(p):
    parts = [run_rich(r) for r in p.runs]
    if parts and any(parts):
        return ''.join(parts)
    return esc(p.text)

def iter_block_items(parent):
    if isinstance(parent, _Doc):
        parent_el = parent.element.body
        parent_obj = parent
    else:
        parent_el = parent
        parent_obj = parent
    for child in parent_el.iterchildren():
        if isinstance(child, CT_P):
            yield DocxParagraph(child, parent_obj)
        elif isinstance(child, CT_Tbl):
            yield DocxTable(child, parent_obj)

ST_H1 = ParagraphStyle('h1', fontName=CJK, fontSize=14, leading=18,
                       textColor=colors.HexColor('#C0392B'), spaceBefore=10, spaceAfter=5)
ST_H2 = ParagraphStyle('h2', fontName=CJK, fontSize=11.5, leading=15,
                       textColor=colors.HexColor('#1F618C'), spaceBefore=7, spaceAfter=3)
ST_BODY = ParagraphStyle('body', fontName=CJK, fontSize=9.5, leading=13.5, spaceAfter=3, wordWrap='CJK')
ST_BULLET = ParagraphStyle('bullet', fontName=CJK, fontSize=9.5, leading=13.5, spaceAfter=2, wordWrap='CJK', leftIndent=8)
ST_CELL = ParagraphStyle('cell', fontName=CJK, fontSize=8, leading=10.5, wordWrap='CJK')
ST_CELL_H = ParagraphStyle('cellh', fontName=CJK, fontSize=8, leading=10.5, wordWrap='CJK',
                           textColor=colors.white)

def make_para(p):
    txt = para_rich(p)
    sn = p.style.name
    if sn == 'Heading 1':
        return Paragraph(txt, ST_H1)
    if sn == 'Heading 2':
        return Paragraph(txt, ST_H2)
    if sn == 'List Bullet':
        return Paragraph('• ' + txt, ST_BULLET)
    txt = txt.strip()
    if not txt:
        return Spacer(1, 3)
    return Paragraph(txt, ST_BODY)

def get_colwidths(n):
    if n == 5:
        return [18*mm, 42*mm, 55*mm, 32*mm, 28*mm]
    if n == 4:
        return [40*mm, 50*mm, 45*mm, 40*mm]
    if n == 3:
        return [55*mm, 60*mm, 60*mm]
    if n == 2:
        return [60*mm, 115*mm]
    return [USABLE_W / n] * n

def make_table(tbl):
    n = len(tbl.columns)
    widths = get_colwidths(n)
    data = []
    for ri, row in enumerate(tbl.rows):
        cells = []
        for cell in row.cells:
            paras = [p for p in cell.paragraphs if p.text.strip()]
            if not paras:
                paras = [cell.paragraphs[0]] if cell.paragraphs else [None]
            flow = []
            for p in paras:
                if p is None:
                    flow.append(Paragraph('', ST_CELL))
                    continue
                txt = para_rich(p)
                if ri == 0:
                    txt = '<font color="#ffffff"><b>%s</b></font>' % txt if txt else txt
                    flow.append(Paragraph(txt, ST_CELL_H))
                else:
                    flow.append(Paragraph(txt, ST_CELL))
            cells.append(flow[0] if len(flow) == 1 else flow)
        data.append(cells)
    t = Table(data, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([
        ('FONTNAME', (0, 0), (-1, -1), CJK),
        ('FONTSIZE', (0, 0), (-1, -1), 8),
        ('GRID', (0, 0), (-1, -1), 0.4, colors.HexColor('#d5dae2')),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1F618C')),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f3f6fa')]),
        ('LEFTPADDING', (0, 0), (-1, -1), 3),
        ('RIGHTPADDING', (0, 0), (-1, -1), 3),
        ('TOPPADDING', (0, 0), (-1, -1), 2),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
    ]))
    return KeepTogether([t, Spacer(1, 5)])

def convert(docx_path, pdf_path):
    doc = Document(docx_path)
    story = []
    for blk in iter_block_items(doc):
        if isinstance(blk, DocxTable):
            story.append(make_table(blk))
        else:
            story.append(make_para(blk))
    title = os.path.splitext(os.path.basename(docx_path))[0]
    doc_t = SimpleDocTemplate(pdf_path, pagesize=A4,
                              leftMargin=18*mm, rightMargin=18*mm,
                              topMargin=16*mm, bottomMargin=16*mm,
                              title=title)
    doc_t.build(story)

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("用法: python docx_to_pdf.py <in.docx> [out.pdf]")
        sys.exit(1)
    src = sys.argv[1]
    dst = sys.argv[2] if len(sys.argv) > 2 else (src[:-5] + '.pdf' if src.lower().endswith('.docx') else src + '.pdf')
    convert(src, dst)
    print('OK ->', dst)
