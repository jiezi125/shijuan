"""练习册贴纸。内置图片随应用发布，个人图片随当前档案一起备份。"""
from io import BytesIO

from PIL import Image, ImageOps

from library_db import BASE, uid

BUILTINS = {'read': '读书', 'cheer': '加油', 'magic': '施法'}
MAX_BYTES = 8 * 1024 * 1024
MAX_PIXELS = 16_000_000
MISSING = '这张贴纸不存在或已删除，请刷新后重新选择。'


def initialize(conn):
    conn.execute('CREATE TABLE IF NOT EXISTS stickers('
                 'id TEXT PRIMARY KEY, name TEXT NOT NULL, png BLOB NOT NULL)')


def catalog(conn):
    items = [dict(id=key, name=name, builtin=True) for key, name in BUILTINS.items()]
    rows = conn.execute('SELECT id, name FROM stickers ORDER BY rowid DESC')
    items.extend(dict(id=key, name=name, builtin=False) for key, name in rows)
    return items


def normalize(raw):
    """只保留校正朝向后的静态像素，去掉 EXIF 等原始元数据。"""
    if len(raw) > MAX_BYTES:
        raise ValueError('每张贴纸不能超过 8 MB。')
    try:
        with Image.open(BytesIO(raw), formats=['PNG', 'JPEG', 'WEBP']) as src:
            if src.width * src.height > MAX_PIXELS:
                raise ValueError('贴纸不能超过 1600 万像素，请先缩小图片。')
            if getattr(src, 'is_animated', False):
                raise ValueError('请选择静态图片，暂不支持动图。')
            image = ImageOps.exif_transpose(src).convert('RGBA')
            image.thumbnail((768, 768), Image.Resampling.LANCZOS)
            image.info.clear()
            out = BytesIO()
            image.save(out, 'PNG')
            return out.getvalue()
    except Image.DecompressionBombError as exc:
        raise ValueError('贴纸不能超过 1600 万像素，请先缩小图片。') from exc
    except (OSError, SyntaxError, EOFError) as exc:
        raise ValueError('无法读取这张图片，请选择完整的 PNG、JPEG 或 WebP 文件。') from exc


def add(conn, name, png):
    name = ' '.join(name.split())[:24] or '我的贴纸'
    key = uid()
    with conn:
        conn.execute('INSERT INTO stickers VALUES (?, ?, ?)', (key, name, png))
    return dict(id=key, name=name, builtin=False)


def read(conn, key):
    if not isinstance(key, str):
        raise ValueError(MISSING)
    if key in BUILTINS:
        try:
            return (BASE / 'web' / 'stickers' / (key + '.png')).read_bytes()
        except OSError as exc:
            raise ValueError('内置贴纸读取失败，请检查程序是否已完整解压。') from exc
    row = conn.execute('SELECT png FROM stickers WHERE id=?', (key,)).fetchone()
    if not row:
        raise ValueError(MISSING)
    return row[0]


def delete(conn, key):
    if not isinstance(key, str):
        raise ValueError(MISSING)
    if key in BUILTINS:
        raise ValueError('内置贴纸不能删除。')
    with conn:
        if not conn.execute('DELETE FROM stickers WHERE id=?', (key,)).rowcount:
            raise ValueError(MISSING)
