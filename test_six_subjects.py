"""六科归档、混练、导出与旧档案的集成测试。所有用例使用独立目录。"""
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import pymupdf
from docx import Document
from aiohttp import FormData
from aiohttp.test_utils import AioHTTPTestCase

import library_db as db
import practice
import school
import server
import tutor


class CatalogTests(TestCase):
    def test_mixed_practice(self):
        catalog = school.catalog()
        self.assertEqual(list(catalog), list(school.SUBJECTS))
        for subject, profile in catalog.items():
            topics = list(profile['practice'])[:5]
            with self.subTest(subject=subject):
                rows = practice.generate(subject, topics, 8, 7)
                self.assertEqual(rows, practice.generate(subject, topics, 8, 7))
                self.assertEqual(len({q['text'] for q in rows}), 8)
                self.assertTrue(all(t in profile['tags'] for t in topics))
                self.assertEqual(set(topics), {q['tags'][0] for q in rows})
                self.assertTrue(all(q['kind'] in school.KINDS for q in rows))
                self.assertIn(school.GUIDE[subject], tutor.prompt(dict(rows[0],subject=subject), 'solve'))
                self.assertTrue(all(q['solution'] and q['answer'] for q in rows))
        for topics,count in [(['词汇运用'],6),(['语法填空','完形填空'],1),(['函数'],2),([],1)]:
            with self.assertRaises(ValueError):
                practice.generate('英语', topics, count, 3)
        self.assertIn('弦长', practice.generate('数学',['椭圆弦长'],1,1)[0]['tags'])
        self.assertEqual(db.tags('抛物线运动', '物理'), ['抛物线运动'])

    def test_existing_demo_is_preserved(self):
        with TemporaryDirectory() as temp, patch.object(db,'ROOT',Path(temp)):
            lib = db.Library(True)
            try:
                p = lib.all()[0]
                saved = lib.change(dict(op='archive',id=p['id'],version=p['version']))
            finally:
                lib.db.close()
            lib = db.Library(True)
            try:
                self.assertEqual(len(lib.all(True)), 6)
                self.assertEqual(lib.get(p['id']),saved)
            finally:
                lib.db.close()


class ApiTests(AioHTTPTestCase):
    async def get_application(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        for module in (db,server):
            scope = patch.object(module, 'ROOT', Path(tmp.name))
            scope.start()
            self.addCleanup(scope.stop)
        return server.create()

    async def post(self, path, **kw):
        response = await self.client.post('/api/'+path,headers={'X-Shijuan':'1'},**kw)
        if response.status != 200:
            self.fail(await response.text())
        return response

    async def state(self):
        r = await self.client.get('/api/state')
        return await r.json()

    async def test_practice_scores_and_print(self):
        self.assertFalse((await self.state())['papers'])
        chosen = []
        for sub in reversed(school.SUBJECTS):
            topics = list(practice.limits(sub))[:2]
            await self.post('action',json=dict(op='practice',subject=sub,topics=topics,count=3))
            p = (await self.state())['papers'][0]
            self.assertEqual(p['subject'],sub)
            self.assertIn('/'+sub+'/',p['folder'])
            q = p['questions'][0]
            chosen.append(q['id'])
            await self.post('action',json=dict(op='scores',id=p['id'],version=p['version'],scores={q['id']:0}))
            await self.post('action',json=dict(op='retry',id=p['id'],version=p['version']+1,qid=q['id'],result='独立做对'))
            revised = (await self.state())['papers'][0]['questions'][0]
            self.assertEqual(revised['score'],0)
            self.assertEqual(len(revised['attempts']),1)
        for fmt in ['pdf','docx']:
            r = await self.post('export',json=dict(ids=chosen+chosen,title='六科复习',format=fmt,answers=True,sources=True))
            content = await r.read()
            if fmt=='pdf':
                with pymupdf.open(stream=content,filetype='pdf') as pdf:
                    text = ''.join(page.get_text() for page in pdf)
            else:
                text = '\n'.join(para.text for para in Document(BytesIO(content)).paragraphs)
            questions,answers = text.split('参考答案与解析')
            for part in [questions,answers]:
                positions = [part.index(s) for s in school.SUBJECTS]
                self.assertEqual(positions,sorted(positions))
            self.assertNotIn('第 7 题', text)
            self.assertNotIn('待补', text)

    async def test_uploaded_passage_and_attachment(self):
        with pymupdf.open() as pdf:
            for rows in [['阅读理解','A','Mina arrived at the lake.'],['21. What did Mina see?', 'A. A boat. B. A house.']]:
                page = pdf.new_page()
                for i,line in enumerate(rows):
                    page.insert_text((50,50+i*48),line,fontname='china-s')
            data = pdf.tobytes()
        form = FormData()
        form.add_field('subject','英语')
        form.add_field('title','阅读周练')
        form.add_field('原卷',data,filename='paper.pdf')
        await self.post('upload',data=form)
        p = (await self.state())['papers'][0]
        q = p['questions'][0]
        self.assertEqual(q['page'],2)
        self.assertEqual(q['materials'][0]['page'],1)
        self.assertIn('Mina',q['text'])
        self.assertIn('阅读理解',q['tags'])
        crop = await self.client.get('/api/asset',params={'id':p['id'],'qid':q['id']})
        self.assertEqual(crop.content_type,'image/png')
        await crop.read()
        attachment = FormData()
        attachment.add_field('id',p['id'])
        attachment.add_field('version',str(p['version']))
        attachment.add_field('参考答案',data,filename='key.pdf')
        await self.post('upload',data=attachment)
        updated = (await self.state())['papers'][0]
        self.assertEqual(len(updated['files']),2)
        self.assertEqual(updated['questions'],p['questions'])
