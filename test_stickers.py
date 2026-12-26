"""贴纸的本机导入、备份和组卷测试。只操作临时档案。"""
from io import BytesIO
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from zipfile import ZipFile

from aiohttp import FormData
from aiohttp.test_utils import AioHTTPTestCase
from docx import Document
from PIL import Image
import pymupdf

import library_db
import server
import stickers


def picture(fmt='PNG', size=(60, 40), **options):
    img = Image.new('RGBA', size, (24, 44, 156, 85))
    if fmt == 'JPEG':
        img = img.convert('RGB')
    buf = BytesIO()
    img.save(buf, fmt, **options)
    return buf.getvalue()


class ImageTests(TestCase):
    def test_resize_rotate_and_strip_metadata(self):
        exif = Image.Exif()
        exif[274] = 6
        exif[270] = 'Private'
        for fmt in ['PNG', 'JPEG', 'WEBP']:
            with self.subTest(fmt=fmt):
                png = stickers.normalize(picture(fmt, (900, 450), exif=exif))
                with Image.open(BytesIO(png)) as img:
                    self.assertEqual(img.format, 'PNG')
                    self.assertEqual(img.size, (384, 768))
                    self.assertEqual(img.getpixel((0, 0))[3], 255 if fmt == 'JPEG' else 85)
                    self.assertFalse(img.getexif())

    def test_reject_animation_and_excess_pixels(self):
        png = picture(save_all=True, append_images=[Image.new('RGBA', (60, 40))])
        with self.assertRaisesRegex(ValueError, '动图'):
            stickers.normalize(png)
        with patch.object(stickers, 'MAX_PIXELS', 2399), self.assertRaisesRegex(ValueError, '像素'):
            stickers.normalize(picture())


class StickerTests(AioHTTPTestCase):
    async def get_application(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        for module in (library_db, server):
            scope = patch.object(module, 'ROOT', Path(tmp.name))
            scope.start()
            self.addCleanup(scope.stop)
        return server.create()

    async def post(self, path, **kw):
        return await self.client.post('/api/' + path, headers={'X-Shijuan': '1'}, **kw)

    async def catalog(self, demo=False):
        res = await self.client.get('/api/state', params={'demo': int(demo)})
        return (await res.json())['stickers']

    async def upload(self, raw, name=''):
        form = FormData()
        form.add_field('file', raw, filename='我的收藏.png', content_type='image/png')
        if name:
            form.add_field('name', name)
        return await self.post('sticker', data=form)

    async def test_builtins(self):
        items = await self.catalog()
        self.assertEqual([item['id'] for item in items], ['read', 'cheer', 'magic'])
        for item in items:
            self.assertTrue(item['builtin'])
            res = await self.client.get('/api/sticker', params={'id': item['id']})
            self.assertEqual(res.content_type, 'image/png')
            with Image.open(BytesIO(await res.read())) as img:
                self.assertEqual(img.format, 'PNG')
                img.verify()
        with patch.object(server.traceback, 'print_exc'):
            res = await self.post('sticker-delete', json={'id': 'read'})
            self.assertEqual(res.status, 400)
            self.assertIn('内置', (await res.json())['error'])

    async def test_local_backup_and_delete(self):
        builtins = await self.catalog()
        item = await (await self.upload(picture(), '  我的   贴纸 ')).json()
        self.assertEqual(item, {'name': '我的 贴纸', 'id': item['id'], 'builtin': False})
        self.assertEqual(await self.catalog(), builtins + [item])
        self.assertEqual(await self.catalog(demo=True), builtins)
        key = {'id': item['id']}
        res = await self.client.get('/api/sticker', params=key)
        image = await res.read()
        with Image.open(BytesIO(image)) as img:
            self.assertEqual(img.size, (60, 40))
        with patch.object(server.traceback, 'print_exc'):
            res = await self.client.get('/api/sticker?demo=1', params=key)
            self.assertEqual(res.status, 400)
            self.assertEqual((await self.post('sticker-delete?demo=1', json=key)).status, 400)
        backup = await self.post('backup')
        with ZipFile(BytesIO(await backup.read())) as z:
            restored = z.extract('试卷/档案.sqlite', server.ROOT / '恢复')
        self.assertEqual((await self.post('sticker-delete', json=key)).status, 200)
        self.assertEqual(await self.catalog(), builtins)
        conn = sqlite3.connect(restored)
        self.addCleanup(conn.close)
        self.assertEqual(stickers.read(conn, item['id']), image)
        self.assertEqual(stickers.catalog(conn), builtins + [item])

    @patch.object(server.traceback, 'print_exc')
    async def test_reject_invalid_input(self, _):
        before = await self.catalog()
        for raw in (b'', b'not an image', picture('GIF')):
            res = await self.upload(raw)
            self.assertEqual(res.status, 400)
            self.assertTrue((await res.json())['error'])
        with patch.object(stickers, 'MAX_BYTES', 100):
            res = await self.upload(picture())
            self.assertEqual(res.status, 400)
            self.assertIn('8 MB', (await res.json())['error'])
        self.assertEqual(await self.catalog(), before)

    async def test_export_uses_selected_sticker(self):
        item = await (await self.upload(picture())).json()
        self.assertEqual(item['name'], '我的收藏')
        lib = self.app[server.DATABASES][False]
        p = lib.add_set([dict(kind='填空题', text='电场题')], '电场', subject='物理')
        ids = [p['questions'][0]['id']]
        for fmt in ['pdf', 'docx']:
            response = await self.post('export', json=dict(ids=ids, format=fmt, sticker=item['id']))
            self.assertEqual(response.status, 200)
            content = await response.read()
            if fmt == 'pdf':
                with pymupdf.open(stream=content, filetype='pdf') as pdf:
                    self.assertEqual(len(pdf[0].get_images()), 1)
            else:
                self.assertEqual(len(Document(BytesIO(content)).inline_shapes), 1)
        await self.post('sticker-delete', json={'id': item['id']})
        with patch.object(server.traceback, 'print_exc'):
            for invalid in [item['id'], 'web/stickers/read.png', ['read']]:
                res = await self.post('export', json=dict(ids=ids, sticker=invalid))
                self.assertEqual(res.status, 400)
                self.assertIn('贴纸', (await res.json())['error'])
