"""试卷导入。题图以原页为准，文字识别只用于检索和初步分类。"""
from functools import lru_cache
from pathlib import Path
import re
import sys
from typing import NamedTuple
import unicodedata

import pymupdf as fitz
from PIL import Image, ImageOps

from curriculum import suggest


class Line(NamedTuple):
    x: float
    y: float
    right: float
    bottom: float
    text: str


def normalized(s):
    return unicodedata.normalize("NFKC", s).strip()


def number(s):
    match = re.match(
        r"^(?:第\s*([1-9]\d?)\s*题|([1-9]\d?)\s*(?:[.、。](?!\d)"
        r"|(?=\((?:本小?题)?(?:满分)?\d+分\))"
        r"|(?=已知|设|若|如图|在|下列|函数|数列|集合|复数|椭圆|双曲线|抛物线|求)))",
        normalized(s))
    return (match[1] or match[2]) if match else None


def heading(s, subject="数学"):
    s = re.sub(r"\s", "", normalized(s))
    s = re.sub(r"^(?:第[一二三四五六七八九十\d]+(?:部分|节)|\([一二三四五六七八九十]+\)|[一二三四五六七八九十]+)[、.。:]?", "", s)
    if re.match(r"^(?:多项?选择题|多选题)", s):
        return "多选题"
    if re.match(r"^(?:单项?选择题|单选题|选择题)", s):
        return "多选题" if "多项符合" in s else "单选题"
    if subject in ("语文", "英语"):
        titles = {
            "阅读题": r"(?:现代文|文学类文本|信息类文本|古代诗文|文言文|古诗文|古诗词|古代诗歌)阅读|阅读理解|古代诗歌鉴赏|阅读(?:$|\()|readingcomprehension",
            "默写题": "名篇名句默写|古诗文默写|默写题",
            "写作题": r"(?:写作|作文|读后续写|书面表达|应用文写作|writing)(?=$|[（(【:：]|共|满分)",
            "完形填空": "完[形型]填空|cloze",
            "语法填空": "语法填空",
            "翻译题": "翻译题|英汉互译",
            "其他": "语言文字运用|语言运用|听力|语言知识运用",
        }
        for kind, pattern in titles.items():
            if re.match(pattern, s, re.I):
                return kind
    m = re.match(r"(填空题|解答题|证明题|计算题|简答题|实验(?:探究)?题|非选择题|综合题)", s)
    if m:
        return {"证明题": "解答题", "实验探究题": "实验题", "非选择题": "其他", "综合题": "解答题"}.get(m[1], m[1])


def classify(q, subject="数学"):
    """题型以原卷分栏标题为先，阅读、非选择等大类再根据题干分辨。"""
    s = re.sub(r"\s", "", normalized(q["text"]))
    q["tags"] = suggest(subject, s)
    section = q.get("kind")
    if section in (None, "", "阅读题", "其他"):
        kind = section or "其他"
        if subject in ("语文", "英语") and re.search("写一篇|写一封|写一则|读后续写|续写两段|假[如定]你是|自拟标题|不少于800字", s):
            kind = "写作题"
        elif subject == "语文" and re.search("默写|补写出下列句子中的空缺部分", s):
            kind = "默写题"
        elif re.search(r"多选|多项正确|多项符合", s):
            kind = "多选题"
        elif re.search(r"A[.、].*B[.、]|\(\)|的一项是|选出.*一项", s):
            kind = "单选题"
        elif subject in ("语文", "英语") and re.search("翻译成|译成|翻译下列", s):
            kind = "翻译题"
        elif subject in ("物理", "化学", "生物") and re.search("实验|测定|探究|对照组|仪器", s):
            kind = "实验题"
        elif subject == "英语" and "语法填空" in q["tags"]:
            kind = "语法填空"
        elif subject == "英语" and "完形填空" in q["tags"]:
            kind = "完形填空"
        elif re.search(r"_{2,}", s):
            kind = "填空题"
        elif subject in ("物理", "化学") and re.search("求|计算", s):
            kind = "计算题"
        elif subject in ("语文", "英语") and any("阅读" in t or "鉴赏" in t for t in q["tags"]):
            kind = "阅读题"
        elif re.search("简述|简要|请分析|说明原因|回答下列", s) and kind != "阅读题":
            kind = "简答题"
        elif re.search(r"证明|求证|\(1\)|求|解答", s) and kind != "阅读题":
            kind = "解答题"
        q["kind"] = kind
    m = re.search(r"^[\d.、。第题]*(?:\(|【)(?:本题|本小题)?(?:满分)?([1-9]\d?(?:\.\d+)?)分", s)
    if not m:
        first = re.sub(r"\s", "", normalized(q["text"].partition("\n")[0]))
        suffix = r"[\(【]([1-9]\d?(?:\.\d+)?)分[\)】][。.]?$"
        m = re.search(suffix, first)
        if not m and "(1)" not in s:
            m = re.search(suffix, s)
    if m:
        q["max_score"] = float(m[1])
    base = {"单选题": 1, "解答题": 3, "计算题": 3, "实验题": 3, "写作题": 4}.get(q["kind"], 2)
    q["difficulty"] = min(5, base + int(len(s) > (230 if subject == "英语" else 85))
                          + int(bool(re.search("证明|恒成立|是否存在|讨论|设计实验|结合全文|推断", s))))


@lru_cache(maxsize=1)
def engine():
    vendor = str(Path(__file__).resolve().parent / "vendor")
    if vendor not in sys.path:
        sys.path.insert(0, vendor)
    from rapidocr_onnxruntime import RapidOCR
    return RapidOCR(intra_op_num_threads=3, inter_op_num_threads=1, det_limit_side_len=1152)


def read_scan(image):
    results, _ = engine()(image)
    lines = []
    for quad, text, score in results or []:
        xs, ys = zip(*quad)
        if text.strip():
            lines.append(Line(min(xs)/image.width, min(ys)/image.height,
                              max(xs)/image.width, max(ys)/image.height, text.strip()))
    return lines


def pdf_page(page):
    w, h = page.rect.width, page.rect.height
    zoom = min(3, 2800/max(w, h))
    pix = page.get_pixmap(matrix=fitz.Matrix(zoom, zoom), colorspace=fitz.csRGB, alpha=False)
    image = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
    lines = []
    for block in page.get_text("dict", flags=fitz.TEXTFLAGS_TEXT)["blocks"]:
        for line in block.get("lines", []):
            text = "".join(s["text"] for s in line["spans"]).strip()
            r = fitz.Rect(line["bbox"]) * page.rotation_matrix
            if text and not r.is_empty and r.intersects(page.rect):
                lines.append(Line(r.x0/w, r.y0/h, r.x1/w, r.y1/h, text))
    return image, lines


def load(path):
    if path.suffix.lower() == ".pdf":
        with fitz.open(path) as document:
            if not document.is_pdf or document.needs_pass:
                raise ValueError("请使用可以直接打开的未加密 PDF。")
            for page in document:
                yield pdf_page(page)
    else:
        with Image.open(path) as src:
            for frame in range(getattr(src, "n_frames", 1)):
                src.seek(frame)
                if src.width * src.height > 60_000_000:
                    raise ValueError("单张图片超过 6000 万像素，请缩小后导入。")
                im = ImageOps.exif_transpose(src)
                im.thumbnail((2800, 2800))
                if "A" in im.getbands() or "transparency" in im.info:
                    layer = im.convert("RGBA")
                    im = Image.new("RGB", im.size, "white")
                    im.paste(layer, mask=layer.getchannel("A"))
                yield im.convert("RGB"), []


def reading_order(lines):
    # OCR may report the stem a few pixels above the number on the same row.
    # Group by vertical overlap after splitting into columns, then sort by x.
    groups = []
    for l in sorted(lines, key=lambda t:(t.y+t.bottom,t.x)):
        if groups:
            row = groups[-1]
            r = row[0]
            overlap = min(l.bottom,r.bottom)-max(l.y,r.y)
            if overlap >= .45*min(l.bottom-l.y,r.bottom-r.y):
                row.append(l)
                continue
        groups.append([l])
    result=[]
    for group in groups:
        group.sort(key=lambda t:t.x)
        result.append(Line(group[0].x,min(t.y for t in group),max(t.right for t in group),
                           max(t.bottom for t in group),' '.join(t.text for t in group)))
    return result


def passage_start(text, subject):
    """识别材料起点。单独的英文字母表示新篇章，A.、B. 等仍是选项。"""
    if subject not in ("语文", "英语"):
        return False
    s = re.sub(r"\s", "", normalized(text))
    return bool(re.match(r"^(?:阅读(?:下面|下列|以下|下文)|请阅读(?:下面|下列|以下)|根据下列材料)", s)
                or (subject == "英语" and re.fullmatch(r"(?:Passage)?[A-D]", s, re.I)))


def attach_context(q, shared, subject):
    """分类使用小题原文，公共材料只影响考点，不干扰小题分值、选项和难度。"""
    classify(q, subject)
    if shared.get("label"):
        q["tags"] = list(dict.fromkeys(suggest(subject, shared["label"]) + q["tags"]))
    blocks = shared.get("blocks")
    if not blocks:
        return
    q["text"] = "\n".join([*(b["text"] for b in blocks), q["text"]])
    q["materials"] = [dict(page=b["page"], box=b["box"]) for b in blocks]


def split_page(image, lines, page, questions, kind, subject="数学", shared=None):
    if shared is None:
        shared = {}
    # Keep the full column width so unrecognised formulae and figures survive.
    left = [l.x for l in lines if l.x < .3 and number(l.text)]
    right = [l.x for l in lines if .45 < l.x < .77 and number(l.text)]
    edges = [0, 1]
    if left and right:
        # Place the divider inside the gutter, clear of the right-hand headings.
        section_x = [l.x for l in lines if .44 <= l.x < .7 and heading(l.text, subject)]
        divider = min(right + section_x) - min(.05, max(.01, min(left)/2))
        edges.insert(1, max(.4, min(.6, divider)))
    gray = image.convert("L")
    table = [255 if i < 160 else 0 for i in range(256)]
    for a, b in zip(edges, edges[1:]):
        column = reading_order(l for l in lines if a <= l.x < b)
        markers = []
        limit = 1
        instructions = False
        for i, l in enumerate(column):
            if l.y > .85 and re.search(r"第\s*\d+\s*页|共\s*\d+\s*页|^[-—\s]*\d+[-—\s]*$", l.text):
                limit = min(limit, l.y - .005)
                continue
            n = number(l.text) if l.x < a + .36*(b-a) else None
            title = heading(l.text, subject)
            if passage_start(l.text, subject):
                title = "材料"
            compact = re.sub(r"\s", "", l.text)
            if page == 1 and not markers and re.match("^(?:考生)?(?:注意事项|须知|答题说明)", compact):
                instructions = True
            if title:
                instructions = False
            elif instructions and any(heading(rest.text, subject) for rest in column[i+1:]):
                continue
            if n and re.search("答题前|答卷前|答题卡|考试结束|考生务必|填涂|准考证号|填写姓名", compact[:35]):
                continue
            if n or title:
                markers.append((i, n, title))
        if column and shared.get("pending") and (not markers or markers[0][0] > 0):
            markers.insert(0, (0, None, "材料续页"))
        elif questions and (not markers or markers[0][0] > 0):
            # Only attach a leading block when an option or a subquestion is visible.
            stop = markers[0][0] if markers else len(column)
            for j, l in enumerate(column[:stop]):
                if re.match(r"^(?:\([1-9]\)|[A-D][.、]|续上页)", normalized(l.text)):
                    markers.insert(0, (j, None, None))
                    break
        for k, (i, n, title) in enumerate(markers):
            end = markers[k+1][0] if k+1 < len(markers) else len(column)
            if title and title not in ("材料", "材料续页"):
                kind = title
                shared.clear()
                if subject in ("语文", "英语"):
                    shared["section"] = column[i].text
                    shared["label"] = column[i].text
                if title not in ("阅读题", "语法填空", "完形填空") or end <= i + 1:
                    continue
            if title and title != "材料续页":
                if title == "材料":
                    # A new passage ends any implied or explicit question range.
                    if kind not in ("完形填空", "语法填空", "写作题", "其他"):
                        kind = "阅读题"
                label = column[i].text
                limits = re.search(r"(\d{1,2})\s*[-—~至～]\s*(\d{1,2})\s*(?:小?题)", normalized(label))
                shared.update(label=shared.get("section", "") + label, blocks=[], pending=True,
                              end=int(limits[2]) if limits else None)
            y = max(0, column[i].y-.006)
            bottom = min(limit, column[end].y-.005 if end < len(column) else 1)
            if bottom - y < .003:
                continue
            crop = gray.crop((round((a+.005)*gray.width), round(y*gray.height),
                              round((b-.005)*gray.width), round(bottom*gray.height)))
            ink = crop.point(table).getbbox()
            if ink:
                bottom = min(bottom, max(y+.003, y + ink[3]/gray.height + .009))
            text = "\n".join(l.text for l in column[i:end] if l.y < limit)
            block = dict(page=page, box=[a, y, b, bottom])
            if title:
                if text:
                    shared.setdefault("blocks", []).append(dict(**block, text=text))
            elif n:
                if shared.get("end") and int(n) > shared["end"]:
                    shared.clear()
                    kind = None
                shared["pending"] = False
                questions.append(dict(**block, number=n, kind=kind, text=text,
                                      answer="", solution="", parts=[]))
                if shared.get("label") or shared.get("blocks"):
                    questions[-1]["_context"] = dict(shared)
            elif questions:
                questions[-1]["parts"].append(block)
                questions[-1]["text"] += "\n"+text
    return kind


def extract(paths, out_dir, ocr=True, subject="数学"):
    pages, questions, warnings = [], [], []
    kind = None
    shared = {}
    used_ocr = False
    for path in map(Path, paths):
        for image, lines in load(path):
            p = len(pages) + 1
            if p > 60:
                raise ValueError("一套试卷最多导入 60 页，请分开导入。")
            name = f"page{p:03}.jpg"
            image.save(Path(out_dir)/name, quality=94)
            pages.append(name)
            if ocr and not any(number(l.text) for l in lines):
                try:
                    scanned = read_scan(image)
                    if any(number(l.text) for l in scanned) or not lines:
                        lines = scanned
                        used_ocr = True
                except Exception as e:
                    warnings.append(f"第 {p} 页离线识别失败（{type(e).__name__}），原页已保留。")
            old = len(questions)
            kind = split_page(image, lines, p, questions, kind, subject, shared)
            if len(questions) == old:
                warnings.append(f"第 {p} 页未发现新题号，请核对续题或手动框选。")
    has_parts = any(q["parts"] for q in questions)
    has_material = any(q.get("_context", {}).get("blocks") for q in questions)
    for q in questions:
        attach_context(q, q.pop("_context", {}), subject)
    if any(int(b["number"]) != int(a["number"])+1 for a,b in zip(questions, questions[1:])):
        warnings.append("题号有跳号或重复，请对照原卷补题或修正题号。")
    if has_parts:
        warnings.append("已合并疑似跨页或跨栏的续题，请核对题框。")
    if subject in ("语文", "英语"):
        warnings.append("无单独题号的作文、语法填空或完形填空可能漏题，请对照原卷补框。")
        if has_material:
            warnings.append("已为部分小题附上共用材料。请核对每篇的起止、题号和分值，缺段可用「添加材料」补齐。")
        else:
            warnings.append("请核对阅读材料，可用「添加材料」给本题补框。")
    if used_ocr:
        warnings.append("已使用本机文字识别，公式与图形请以原题图为准。")
    return dict(pages=pages, questions=questions, warnings=warnings)
