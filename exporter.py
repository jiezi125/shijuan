"""A4 practice sheets for one subject, ordered by question type and difficulty."""
from collections import Counter
from functools import lru_cache
from io import BytesIO
from pathlib import Path
from threading import Lock
from xml.sax.saxutils import escape
import os
import re

from school import SPACE, single_subject, sort_key
from PIL import Image
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Image as PdfImage,
                                PageBreak, KeepTogether, Spacer, Table)

TEAL = '145B56'
INK = '17282C'
MUTED = '4A6066'
MARGIN = 1.95 * cm
WIDTH = A4[0] - 2 * MARGIN - 12
STICKER_SIZE = 2.4 * cm
STICKER_COLUMN = STICKER_SIZE + 12
STYLES = {
    # size, leading, color, bold, space before, space after
    'title': (20, 29, INK, True, 0, 7),
    'summary': (10, 16, MUTED, False, 0, 10),
    'heading': (14, 22, TEAL, True, 7, 6),
    'number': (10, 16, TEAL, True, 7, 3),
    'source': (9, 14, MUTED, False, 0, 3),
    'body': (11.5, 19, INK, False, 0, 3),
    'answer': (11, 18, INK, True, 0, 3),
    'step': (11, 18, INK, False, 0, 4),
    'note': (10, 16, MUTED, False, 0, 5),
}
_lock = Lock()


def _clean(value):
    return re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]', '',
                  str(value or '')).strip().replace('\r\n', '\n').replace('\r', '\n').expandtabs(4)


def _image(q, mode):
    path = q.get('image')
    if not path or mode == 'text':
        return None
    try:
        with Image.open(path) as image:
            w, h = image.size
            image.verify()
    except (OSError, ValueError, SyntaxError):
        return None
    factor = min(WIDTH / w, (15 * cm) / h, .82)
    return str(path), factor * w, factor * h


def _sticker(source):
    """Only the application resolves sticker IDs to local PNG data."""
    if not isinstance(source, (Path, bytes)):
        raise ValueError('请从贴纸库选择图片')
    try:
        data = source.read_bytes() if isinstance(source, Path) else source
        with Image.open(BytesIO(data), formats=['PNG']) as image:
            w, h = image.size
            image.verify()
    except (OSError, ValueError, SyntaxError) as exc:
        raise ValueError('贴纸无法读取，请重新选择或关闭贴纸') from exc
    factor = STICKER_SIZE / max(w, h)
    return BytesIO(data), w * factor, h * factor


def _blocks(items, title, opts, subject):
    """Yield related rows together so each renderer can keep short questions intact."""
    kinds = [_clean(q.get('kind')) or '其他' for q in items]
    counts = Counter(kinds)
    intro = [('title', title), ('summary', f'共 {len(items)} 题      姓名 _______________      日期 _______________')]
    if opts.get('sticker'):
        intro = [('illustrated', (intro, _sticker(opts['sticker'])))]
    section = 0
    for i, (q, kind) in enumerate(zip(items, kinds), 1):
        block = intro.copy() if i == 1 else []
        if i == 1 or kind != kinds[i - 2]:
            section += 1
            label = '一二三四五六七八九'[section - 1] if section <= 9 else str(section)
            prefix = subject + '  ' if subject else ''
            block.append(('heading', f'{label}、{prefix}{kind}  （{counts[kind]} 题）'))
        block.append(('number', f'第 {i} 题'))
        if opts.get('sources', True):
            source = [_clean(q.get('paper'))]
            if q.get('page'):
                pages = [q['page'], *(part['page'] for part in q.get('parts', []) if part.get('page'))]
                if q.get('materials'):
                    source.append('材料第 ' + '、'.join(dict.fromkeys(str(m['page']) for m in q['materials'])) + ' 页')
                source.append('第 ' + '、'.join(dict.fromkeys(map(_clean, pages))) + ' 页')
            if q.get('number'):
                source.append(f'原题 {_clean(q["number"])}')
            if any(source):
                block.append(('source', '  ·  '.join(filter(None, source))))
        pic = _image(q, opts.get('mode'))
        if pic:
            block.append(('image', pic))
        else:
            block.append(('body', _clean(q.get('text')) or '题干待补'))
        blank = float(q.get('blank') or 0)
        block.append(('blank', (blank if blank > 0 else SPACE.get(kind, 2)) * cm))
        yield block
    if opts.get('answers', True):
        for i, q in enumerate(items, 1):
            block = [('new', None), ('title', '参考答案与解析')] if i == 1 else []
            label = f'第 {i} 题'
            if subject:
                label += '    ' + subject
            block.append(('number', label))
            block.append(('answer', '答案    ' + (_clean(q.get('answer')) or '待补')))
            block.append(('step', '解析    ' + (_clean(q.get('solution')) or '待补')))
            tags = q.get('tags') or []
            if isinstance(tags, str):
                tags = [tags]
            if tags:
                block.append(('note', '考点    ' + '、'.join(map(_clean, tags))))
            if _clean(q.get('cause')):
                block.append(('note', '错因    ' + _clean(q['cause'])))
            yield block


@lru_cache(maxsize=1)
def _fonts():
    root = Path(os.environ.get('WINDIR', 'C:/Windows')) / 'Fonts'
    fonts = []
    for name, choices in [
            ('Shijuan', ['msyh.ttc', 'Deng.ttf', 'simsun.ttc']),
            ('ShijuanBold', ['msyhbd.ttc', 'Dengb.ttf', 'msyh.ttc', 'simsun.ttc']),
            ('ShijuanMath', ['cambria.ttc', 'seguisym.ttf'])]:
        for file in choices:
            path = root / file
            if path.is_file():
                font = TTFont(name, str(path), subfontIndex=int(file == 'cambria.ttc'))
                pdfmetrics.registerFont(font)
                fonts.append(font)
                break
    if len(fonts) < 2:
        raise ValueError('打印 PDF 需要安装中文字体，请安装微软雅黑或等线。')
    return fonts


def _pdf_text(text, bold):
    fonts = _fonts()
    main = fonts[int(bold)].face.charToGlyph
    markup = []
    fallback = False
    for ch in text:
        math = len(fonts) > 2 and ord(ch) not in main and ord(ch) in fonts[2].face.charToGlyph
        if fallback != math:
            markup.append('<font name="ShijuanMath">' if math else '</font>')
            fallback = math
        markup.append('<br/>' if ch == '\n' else '&#160;' if ch == ' ' else escape(ch))
    if fallback:
        markup.append('</font>')
    result = ''.join(markup)
    # English paragraphs need ordinary break opportunities between words.
    # Preserve runs of spaces used to align options and section labels.
    if not re.search(r'[\u3400-\u9fff]', text):
        result = re.sub(r'(?<!&#160;)&#160;(?!&#160;)', ' ', result)
    return result


def _pdf(blocks, title, dest):
    _fonts()
    doc = SimpleDocTemplate(str(dest), pagesize=A4, title=title, author='拾卷',
                            leftMargin=MARGIN, rightMargin=MARGIN,
                            topMargin=1.95 * cm, bottomMargin=1.9 * cm)

    def page(canvas, doc):
        canvas.saveState()
        x, y = MARGIN + 6, A4[1] - 41
        canvas.setFillColor(colors.HexColor('#' + TEAL))
        canvas.setFont('ShijuanBold', 10)
        canvas.drawString(x, y + 4, '拾卷    /    高考练习册')
        canvas.setStrokeColor(colors.HexColor('#96ABA9'))
        canvas.setLineWidth(.45)
        canvas.line(x, y - 5, x + WIDTH, y - 5)
        canvas.line(x, 45, x + WIDTH, 45)
        canvas.setFont('Shijuan', 9)
        canvas.setFillColor(colors.HexColor('#' + MUTED))
        canvas.drawString(x, 29, title[:24] + ('…' if len(title) > 24 else ''))
        canvas.drawRightString(x + WIDTH, 29, f'第 {doc.page} 页')
        canvas.restoreState()

    def paragraph(key, val):
        size, leading, color, bold, before, after = STYLES[key]
        style = ParagraphStyle(key, fontName='ShijuanBold' if bold else 'Shijuan',
                               fontSize=size, leading=leading, wordWrap='CJK' if re.search(r'[\u3400-\u9fff]',val) else None,
                               textColor=colors.HexColor('#' + color),
                               spaceBefore=before, spaceAfter=after)
        return Paragraph(_pdf_text(val, bold), style)

    story = []
    for block in blocks:
        rows = []
        for key, val in block:
            if key == 'new':
                story.append(PageBreak())
            elif key == 'blank':
                while val > 0:
                    rows.append(Spacer(1, min(cm, val)))
                    val -= cm
            elif key == 'image':
                rows.append(PdfImage(*val, hAlign='LEFT', lazy=2))
            elif key == 'illustrated':
                intro, sticker = val
                left = [paragraph(*line) for line in intro]
                rows.append(Table([[left, PdfImage(*sticker)]],
                                  colWidths=[WIDTH - STICKER_COLUMN, STICKER_COLUMN],
                                  minRowHeights=[STICKER_SIZE], hAlign='LEFT',
                                  style=[('LEFTPADDING', (0, 0), (0, 0), 0),
                                         ('ALIGN', (1, 0), (1, 0), 'CENTER'),
                                         ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                                         ('TOPPADDING', (0, 0), (-1, -1), 0),
                                         ('BOTTOMPADDING', (0, 0), (-1, -1), 0)]))
            else:
                rows.append(paragraph(key, val))
        story.append(KeepTogether(rows))
    doc.build(story, onFirstPage=page, onLaterPages=page)


def _docx(blocks, title, dest):
    from docx import Document
    from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Pt, RGBColor

    doc = Document()
    doc.core_properties.title = title
    doc.core_properties.author = '拾卷'
    for border in doc.styles['Title'].element.xpath('./w:pPr/w:pBdr/w:bottom'):
        border.set(qn('w:val'), 'nil')
    section = doc.sections[0]
    section.page_width, section.page_height = map(Pt, A4)
    section.left_margin = section.right_margin = Pt(MARGIN + 6)
    section.top_margin = section.bottom_margin = Pt(2.1 * cm)
    section.header_distance = section.footer_distance = Pt(1.05 * cm)

    def style(run, size, color, bold=False):
        run.font.name = 'Cambria Math'
        run.font.size = Pt(size)
        run.bold = bold
        run.font.color.rgb = RGBColor.from_string(color)
        run._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')

    def text(p, key, val):
        size, leading, color, bold, before, after = STYLES[key]
        if key in ('answer', 'step', 'note'):
            after = 1
            leading -= 1
        fmt = p.paragraph_format
        fmt.space_before = Pt(before)
        fmt.space_after = Pt(after)
        fmt.line_spacing = Pt(leading)
        style(p.add_run(val), size, color, bold)

    def illustrated(intro, sticker):
        # Keep the picture inline in its own column so edits cannot cover a question.
        # Some DOCX readers place a leading table after the first body paragraph.
        anchor = doc.add_paragraph().paragraph_format
        anchor.space_before = anchor.space_after = Pt(0)
        anchor.line_spacing = Pt(1)
        anchor.keep_with_next = True
        table = doc.add_table(rows=1, cols=2)
        table.autofit = False
        row = table.rows[0]
        row.height = Pt(STICKER_SIZE)
        left, right = row.cells
        for col, cell, width in zip(table.columns, (left, right), (WIDTH - STICKER_COLUMN, STICKER_COLUMN)):
            col.width = cell.width = Pt(width)
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        margin = OxmlElement('w:tcMar')
        edge = OxmlElement('w:left')
        edge.set(qn('w:w'), '0')
        edge.set(qn('w:type'), 'dxa')
        margin.append(edge)
        left._tc.get_or_add_tcPr().insert_element_before(margin, 'w:vAlign')
        heading = left.paragraphs[0]
        heading.style = 'Title'
        text(heading, *intro[0])
        summary = left.add_paragraph()
        text(summary, *intro[1])
        summary.paragraph_format.space_after = Pt(0)
        p = right.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.space_after = Pt(0)
        stream, w, h = sticker
        p.add_run().add_picture(stream, width=Pt(w), height=Pt(h))

    header = section.header.paragraphs[0]
    style(header.add_run('拾卷    /    高考练习册'), 10, TEAL, True)
    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    style(footer.add_run((title[:24] + ('…' if len(title) > 24 else '')) + '      第 '), 9, MUTED)
    field = OxmlElement('w:fldSimple')
    field.set(qn('w:instr'), 'PAGE')
    footer._p.append(field)
    style(footer.add_run(' 页'), 9, MUTED)
    for block in blocks:
        new_page = False
        for idx, (key, val) in enumerate(block):
            if key == 'new':
                new_page = True
                continue
            if key == 'illustrated':
                illustrated(*val)
                continue
            if key == 'blank':
                while val > 0:
                    p = doc.add_paragraph()
                    fmt = p.paragraph_format
                    fmt.space_before = fmt.space_after = Pt(0)
                    fmt.line_spacing = Pt(max(.5, min(val, cm)))
                    fmt.keep_with_next = val > cm
                    val -= cm
                continue
            p = doc.add_paragraph(style={'title': 'Title', 'heading': 'Heading 1'}.get(key))
            fmt = p.paragraph_format
            fmt.page_break_before = new_page
            new_page = False
            lengthy = isinstance(val, str) and (len(val) > 800 or val.count('\n') > 18)
            fmt.keep_with_next = idx + 1 < len(block) and not lengthy
            fmt.keep_together = not lengthy
            if key == 'image':
                path, w, h = val
                fmt.space_after = Pt(3)
                fmt.line_spacing = 1.0
                p.add_run().add_picture(path, width=Pt(w), height=Pt(h))
            else:
                text(p, key, val)
    doc.save(str(dest))


def build(items, title, dest, options=None):
    """Write a single-subject Word document or PDF, keeping ties in selection order."""
    items = list(items)
    subject = single_subject(_clean(q.get('subject')) for q in items)
    items.sort(key=sort_key)
    dest = Path(dest)
    title = ' '.join(_clean(title).split()) or '我的错题本'
    blocks = _blocks(items, title, options or {}, subject)
    if dest.suffix.lower() == '.pdf':
        # ReportLab uses a process-global TrueType font registry.
        with _lock:
            _pdf(blocks, title, dest)
    elif dest.suffix.lower() == '.docx':
        _docx(blocks, title, dest)
    else:
        raise ValueError('仅支持 PDF 和 Word 文档')
