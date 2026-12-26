"""试卷导入。题图以原页为准，文字识别只用于检索和初步分类。"""
from functools import lru_cache
from pathlib import Path
import re
import sys
from typing import NamedTuple
import unicodedata

import pymupdf as fitz
from PIL import Image, ImageOps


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


def heading(s):
    s = re.sub(r"\s", "", normalized(s))
    m = re.match(r"^(?:[一二三四五六七八九十]+[、.。:]?)?(单项?选择题|多项?选择题|多选题|单选题|选择题|填空题|解答题|证明题|计算题)", s)
    if not m:
        return None
    if "选" in m[1]:
        return "多选题" if "多" in m[1] or "多项符合" in s else "单选题"
    return "填空题" if "填" in m[1] else "解答题"


TOPICS = {
    "圆锥曲线": "椭圆|双曲线|抛物线|圆锥曲线|离心率|准线|焦点|渐近线",
    "椭圆": "椭圆", "双曲线": "双曲线", "抛物线": "抛物线",
    "直线与圆": "圆心|半径|圆的方程|直线与圆|圆的切线",
    "集合": "集合|子集|交集|并集|补集|∩|∪", "复数": "复数|虚部|实部|共轭",
    "逻辑用语": "命题|必要条件|充分条件|充要条件|全称量词",
    "导数": "导数|极值|切线方程|导函数|求导|[fg][′']\\(",
    "函数": "函数|定义域|值域|单调|零点|奇偶性|对数|指数",
    "三角函数": "三角函数|正弦|余弦|正切|sin|cos|tan",
    "解三角形": "解三角形|正弦定理|余弦定理|三角形.*内角|△ABC",
    "数列": "数列|公差|公比|通项|递推|前n项", "向量": "向量|数量积|夹角",
    "立体几何": "棱锥|棱柱|二面角|平面与平面|空间向量|正方体|球体|圆柱|四面体|异面直线|圆锥(?!曲线)",
    "概率统计": "概率|统计|随机|抽样|方差|分布列|正态分布|回归|频率|中位数|平均数",
    "排列组合": "排列|组合|不同的排法|不同的选法", "二项式定理": "二项式|展开式",
    "不等式": "不等式|恒成立|均值定理",
}


def classify(q):
    s = re.sub(r"\s", "", q["text"])
    q["tags"] = [k for k, pattern in TOPICS.items() if re.search(pattern, s, re.I)]
    if not q["kind"]:
        if re.search(r"多选|多项正确", s):
            q["kind"] = "多选题"
        elif re.search(r"[AＡ][.．、].*[BＢ][.．、]|[（(][）)]", s):
            q["kind"] = "单选题"
        elif re.search(r"_{2,}|＿{2,}", s):
            q["kind"] = "填空题"
        elif re.search("证明|求证|[（(]1[）)]|求|解答", s):
            q["kind"] = "解答题"
        else:
            q["kind"] = "其他"
    m = re.search(r"^[\d.、。第题]*(?:\(|【)(?:本题|本小题)?(?:满分)?([1-9]\d?)分", normalized(s))
    if m:
        q["max_score"] = int(m[1])
    q["difficulty"] = min(5, {"单选题": 1, "解答题": 3}.get(q["kind"], 2)
                            + int(len(s) > 85 or int(q["number"]) in (7, 8, 11, 14, 18, 19, 21, 22))
                            + int(bool(re.search("证明|恒成立|是否存在|讨论", s))))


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


def split_page(image, lines, page, questions, kind):
    # Keep the full column width so unrecognised formulae and figures survive.
    left = [l.x for l in lines if l.x < .3 and number(l.text)]
    right = [l.x for l in lines if .45 < l.x < .77 and number(l.text)]
    edges = [0, 1]
    if left and right:
        # Place the divider inside the gutter, clear of the right-hand headings.
        section_x = [l.x for l in lines if .44 <= l.x < .7 and heading(l.text)]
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
            title = heading(l.text)
            compact = re.sub(r"\s", "", l.text)
            if page == 1 and not markers and re.match("^(?:考生)?(?:注意事项|须知|答题说明)", compact):
                instructions = True
            if title:
                instructions = False
            elif instructions and any(heading(rest.text) for rest in column[i+1:]):
                continue
            if n and re.search("答题前|答卷前|答题卡|考试结束|考生务必|填涂|准考证号|填写姓名", compact[:35]):
                continue
            if n or title:
                markers.append((i, n, title))
        if questions and (not markers or markers[0][0] > 0):
            # Only attach a leading block when an option or a subquestion is visible.
            stop = markers[0][0] if markers else len(column)
            for j, l in enumerate(column[:stop]):
                if re.match(r"^(?:\([1-9]\)|[A-D][.、]|续上页)", normalized(l.text)):
                    markers.insert(0, (j, None, None))
                    break
        for k, (i, n, title) in enumerate(markers):
            if title:
                kind = title
                continue
            end = markers[k+1][0] if k+1 < len(markers) else len(column)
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
            if n:
                questions.append(dict(**block, number=n, kind=kind, text=text,
                                      answer="", solution="", parts=[]))
            elif questions:
                questions[-1]["parts"].append(block)
                questions[-1]["text"] += "\n"+text
    return kind


def extract(paths, out_dir, ocr=True):
    pages, questions, warnings = [], [], []
    kind = None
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
            kind = split_page(image, lines, p, questions, kind)
            if len(questions) == old:
                warnings.append(f"第 {p} 页未发现新题号，请核对续题或手动框选。")
    for q in questions:
        classify(q)
    if any(int(b["number"]) != int(a["number"])+1 for a,b in zip(questions, questions[1:])):
        warnings.append("题号有跳号或重复，请对照原卷补题或修正题号。")
    if any(q["parts"] for q in questions):
        warnings.append("已合并疑似跨页或跨栏的续题，请核对题框。")
    if used_ocr:
        warnings.append("已使用本机文字识别，公式与图形请以原题图为准。")
    return dict(pages=pages, questions=questions, warnings=warnings)
