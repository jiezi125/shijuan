import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

import pymupdf
from PIL import Image, ImageDraw, ImageFont

import ingest


class ImportTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)

    def pdf(self, *sheets):
        dest = self.folder / '数学模拟卷.pdf'
        with pymupdf.open() as doc:
            for rows in sheets:
                p = doc.new_page(width=800, height=550)
                for x, y, text in rows:
                    p.insert_text((x, y), text, fontsize=11, fontname='china-s')
            doc.save(dest)
        with patch.object(ingest, "read_scan") as scan:
            result = ingest.extract([dest], self.folder)
            scan.assert_not_called()
        return result

    def test_double_column(self):
        result = self.pdf([
            (20, 25, '注意事项'), (25, 45, '1. 答题前请填写姓名'),
            (25, 60, '2. 请保持卷面整洁。'),
            (20, 80, '一、单项选择题'), (25, 120, '1. 设集合A和B。'),
            (25, 145, 'A. 12     B. 13   C. 14   D. 15'), (25, 240, '2. 椭圆的离心率是（）'),
            (440, 80, '二、多项选择题'), (450, 120, '3. 下列函数为偶函数的是（）'),
            (450, 240, '4. 复数的虚部为（）'), (460, 520, '数学试卷 第1页 共1页')])
        qs = result['questions']
        self.assertEqual(['1','2','3','4'], [q['number'] for q in qs])
        self.assertEqual(['单选题','单选题','多选题','多选题'], [q['kind'] for q in qs])
        self.assertIn('D. 15', qs[0]['text'])
        self.assertLessEqual(qs[1]['box'][2], qs[2]['box'][0])
        self.assertIn('圆锥曲线', qs[1]['tags'])
        self.assertIn('椭圆', qs[1]['tags'])
        self.assertNotIn('共1页', qs[-1]['text'])
        self.assertLess(qs[-1]['box'][3], .65)

    def test_continue(self):
        result = self.pdf(
            [(45, 410, '四、解答题'), (45, 450, '17．（本小题满分15分）已知数列。'),
             (45, 475, '（1）求前五项和。')],
            [(45, 55, '（2）证明该数列为等差数列。'), (45, 150, '18、求抛物线的焦点。')])
        q, other = result['questions']
        self.assertEqual('17', q['number'])
        self.assertEqual(15, q['max_score'])
        self.assertEqual([2], [part['page'] for part in q['parts']])
        self.assertIn('等差数列', q['text'])
        self.assertEqual('解答题', other['kind'])
        self.assertEqual(['page001.jpg','page002.jpg'], result['pages'])

    def test_no_number_no_question(self):
        for text in ['（1）已知', '3.141592', '第2页', '2026年高考', '①先求出边长']:
            self.assertIsNone(ingest.number(text), text)
        path = self.folder/'空白.png'
        Image.new('RGBA', (500, 750)).save(path)
        with patch.object(ingest, 'read_scan') as scan:
            result = ingest.extract([path], self.folder, ocr=False)
            scan.assert_not_called()
        self.assertFalse(result['questions'])
        self.assertTrue(result['warnings'])
        with Image.open(self.folder / result['pages'][0]) as page:
            self.assertEqual((255, 255, 255), page.getpixel((1, 1)))

    @unittest.skipUnless(Path('C:/Windows/Fonts/msyh.ttc').exists(), 'Requires Chinese font')
    def test_offline_scan(self):
        path = self.folder/'数学.png'
        img = Image.new('RGB', (1250, 1770), 'white')
        draw = ImageDraw.Draw(img)
        font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 36)
        lines = ['高考数学模拟题', '一、单项选择题', '1. 已知集合 A 和集合 B，以下说法正确的是',
                 'A. 一  B. 二  C. 三  D. 四', '2．已知椭圆的长轴长为 8，短轴长为 6，求离心率。',
                 '三、填空题', '3、双曲线的渐近线方程为______。', '四、解答题',
                 '4. 已知等差数列的首项为 3，公差为 2。', '（1）求该数列的通项公式。',
                 '（2）求该数列的前十项和。']
        for i, text in enumerate(lines):
            draw.text((80, 100+120*i), text, font=font, fill='black')
        img.save(path)
        result = ingest.extract([path], self.folder)
        qs = result['questions']
        self.assertEqual(['1','2','3','4'], [q['number'] for q in qs], result)
        self.assertEqual(['单选题','单选题','填空题','解答题'], [q['kind'] for q in qs])
        self.assertIn('椭圆', qs[1]['tags'])
        self.assertIn('双曲线', qs[2]['tags'])
        self.assertIn('数列', qs[-1]['tags'])


if __name__ == '__main__':
    unittest.main()
