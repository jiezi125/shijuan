"""All fixtures use generated content and temporary storage."""
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

import pymupdf
from docx import Document
from PIL import Image

import exporter


class ExportTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.q = dict(number='18', page=2, paper='测试卷', kind='解答题',
                      text='已知 x₁ ∈ ℝ 且 x₁ > 0，求 √9 的值。', answer='三',
                      solution='示例过程', tags=['实数'], cause='测试错因')

    def render(self, items, title='专项练习', **options):
        pdf, docx = self.root / 'book.pdf', self.root / 'book.docx'
        for dest in (pdf, docx):
            exporter.build(items, title, dest, options)
        with pymupdf.open(pdf) as f:
            self.pages = [p.get_text() for p in f]
            self.images = [im for p in f for im in p.get_image_info()]
            self.assertTrue(all(abs(p.rect.height - 841.89) < .1 for p in f))
        self.doc = Document(docx)
        with ZipFile(docx) as z:
            self.assertIn(b'PAGE', z.read('word/footer1.xml'))
        return ''.join(self.pages), '\n'.join(p.text for p in self.doc.paragraphs)

    def test_sections_and_solution_page(self):
        first = dict(self.q, kind='单选题', text='第一题 & <题干>', answer='', solution='')
        second = dict(self.q, parts=[{'page': 2}, {'page': 3}])
        for text in self.render([first, second]):
            self.assertLess(text.index('一、单选题'), text.index('二、解答题'))
            self.assertLess(text.index('二、解答题'), text.index('参考答案与解析'))
            self.assertIn('第一题 & <题干>', text)
            self.assertIn('第 2、3 页', text)
            self.assertIn('原题 18', text)
            self.assertIn(self.q['text'], text)
            self.assertEqual(text.count('待补'), 2)
            self.assertIn('测试错因', text)
            self.assertIn('示例过程', text)
        self.assertNotIn('示例过程', self.pages[0])
        self.assertIn('参考答案与解析', self.pages[-1])
        self.assertTrue(next(p for p in self.doc.paragraphs
                             if p.text == '参考答案与解析').paragraph_format.page_break_before)

    def test_english_wraps_between_words(self):
        text = ' '.join(['experiment', 'observation', 'explanation'] * 12)
        q = dict(self.q, subject='英语', kind='阅读题', text=text)
        pdf, _ = self.render([q], sources=False, answers=False)
        self.assertIn(text, ' '.join(pdf.split()))

    def test_hidden_sources_and_solutions(self):
        for text in self.render([self.q], answers=False, sources=False):
            self.assertIn('第 1 题', text)
            for private in ('原题', '测试卷', '三', '示例过程', '测试错因', '实数', '解析'):
                self.assertNotIn(private, text)

    def test_crops_and_editable_text(self):
        qs = []
        for i, size in enumerate(((1200, 120), (100, 1200))):
            path = self.root / f'题图{i}.png'
            Image.new('RGB', size, 'white').save(path)
            qs.append(dict(self.q, image=path, blank=1.25))
        for text in self.render(qs, answers=False):
            self.assertNotIn('√9', text)
        self.assertEqual(len(self.images), 2)
        self.assertEqual(len(self.doc.inline_shapes), 2)
        for pic, shape, ratio in zip(self.images, self.doc.inline_shapes, (10, 1/12)):
            r = pymupdf.Rect(pic['bbox'])
            self.assertAlmostEqual(r.width / r.height, ratio, places=4)
            self.assertAlmostEqual(shape.width / shape.height, ratio, places=4)
            self.assertTrue(r.x0 >= 50 and r.y0 >= 50 and r.x1 < 550 and r.y1 < 800)
        for text in self.render(qs, answers=False, mode='text'):
            self.assertEqual(text.count('√9'), 2)
        self.assertFalse(self.images)
        self.assertFalse(self.doc.inline_shapes)

    def test_sticker_in_first_heading_only(self):
        sticker = self.root / '贴纸.png'
        for w, h in ((100, 100), (90, 360), (240, 60)):
            with self.subTest(width=w, height=h):
                Image.new('RGBA', (w, h), (36, 136, 190, 145)).save(sticker)
                title = '高考专题复习' * (1 if w == h else 10)
                data = sticker if w == h else sticker.read_bytes()
                self.render([self.q], title=title, mode='text', sticker=data)
                self.assertEqual(len(self.pages), 2)
                self.assertIn('参考答案与解析', self.pages[1])
                self.assertEqual(len(self.images), 1)
                with pymupdf.open(self.root / 'book.pdf') as pdf:
                    page = pdf[0]
                    box = pymupdf.Rect(page.get_image_info()[0]['bbox'])
                    self.assertAlmostEqual(box.width / box.height, w / h, places=4)
                    self.assertAlmostEqual(max(box.width, box.height), exporter.STICKER_SIZE, places=3)
                    self.assertGreater(box.x0, 440)
                    self.assertGreater(box.y0, 50)
                    self.assertLess(box.x1, 540)
                    self.assertLess(box.y1, page.search_for('解答题')[0].y0)
                    self.assertFalse(page.get_textbox(box).strip())
                    self.assertIn(title, page.get_text().replace('\n', ''))
                self.assertEqual(len(self.doc.inline_shapes), 1)
                shape = self.doc.inline_shapes[0]
                self.assertAlmostEqual(shape.width / shape.height, w / h, places=4)
                self.assertAlmostEqual(max(shape.width, shape.height).cm, 2.4, places=3)
                left, right = self.doc.tables[0].rows[0].cells
                self.assertIn(title, left.text)
                self.assertIn('共 1 题', left.text)
                self.assertEqual(len(right._tc.xpath('.//wp:inline')), 1)

    def test_sticker_with_question_image(self):
        qpic, sticker = self.root / 'crop.png', self.root / 'sticker.png'
        Image.new('RGB', (360, 120), 'white').save(qpic)
        Image.new('RGBA', (140, 140), 'blue').save(sticker)
        q = dict(self.q, image=qpic)
        self.render([q], answers=False, sticker=sticker)
        self.assertEqual(len(self.pages), 1)
        self.assertEqual(len(self.images), 2)
        self.assertLess(self.images[0]['bbox'][3], self.images[1]['bbox'][1])
        self.assertEqual(len(self.doc.inline_shapes), 2)
        self.render([q], answers=False, sticker=None)
        self.assertEqual(len(self.images), 1)
        self.assertEqual(len(self.doc.inline_shapes), 1)
        self.assertFalse(self.doc.tables)

    def test_sticker_unavailable(self):
        for invalid in ('unresolved-id', self.root / 'missing.png', b'bad-image'):
            with self.assertRaisesRegex(ValueError, '贴纸'):
                self.render([self.q], sticker=invalid)

    def test_long_text_without_orphan_title(self):
        q = dict(self.q, text='题干测试。\n' * 120 + '题干结束',
                 solution='步骤测试。\n' * 125 + '解析结束')
        for text in self.render([q]):
            self.assertEqual(text.count('题干测试'), 120)
            self.assertEqual(text.count('步骤测试'), 125)
            self.assertIn('题干结束', text)
            self.assertIn('解析结束', text)
        self.assertIn('题干测试', self.pages[0])
        self.assertIn('解析结束', self.pages[-1])

    def test_empty_or_unavailable_inputs(self):
        with self.assertRaises(ValueError):
            exporter.build([], '', self.root / 'empty.pdf')
        with self.assertRaises(ValueError):
            exporter.build([self.q], '', self.root / 'wrong.ext')
        for text in self.render([dict(self.q, text='', image=self.root / 'gone.png')]):
            self.assertIn('题干待补', text)

    def test_reject_cross_subject_before_render(self):
        for fmt in ('pdf', 'docx'):
            dest = self.root / ('invalid.' + fmt)
            with self.assertRaisesRegex(ValueError, '分科导出'):
                exporter.build([dict(self.q, subject='数学'), dict(self.q, subject='物理')], '', dest)
            self.assertFalse(dest.exists())

    def test_one_subject_multiple_papers(self):
        q = dict(self.q, subject='数学')
        items = [dict(q, paper='甲卷', text='导数题', difficulty=5),
                 dict(q, paper='乙卷', text='数列题', difficulty=2),
                 dict(q, paper='乙卷', text='集合题', kind='单选题', difficulty=3)]
        for text in self.render(items):
            questions, answers = text.split('参考答案与解析')
            self.assertIn('甲卷', questions)
            self.assertIn('乙卷', questions)
            self.assertLess(questions.index('集合题'), questions.index('数列题'))
            self.assertLess(questions.index('数列题'), questions.index('导数题'))
            self.assertEqual(questions.count('解答题'), 1)
            self.assertEqual(answers.count('数学'), 3)


if __name__ == '__main__':
    unittest.main()
