import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

import pymupdf
from PIL import Image, ImageDraw, ImageFont

import ingest
import curriculum


class ImportTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)

    def pdf(self, *sheets, subject='数学', ocr=True):
        dest = self.folder / '数学模拟卷.pdf'
        with pymupdf.open() as doc:
            for rows in sheets:
                p = doc.new_page(width=800, height=550)
                for x, y, text in rows:
                    p.insert_text((x, y), text, fontsize=11, fontname='china-s')
            doc.save(dest)
        with patch.object(ingest, "read_scan") as scan:
            result = ingest.extract([dest], self.folder, subject=subject, ocr=ocr)
            scan.assert_not_called()
        return result

    def test_six_subjects(self):
        cases = [
            ('语文', '请把文中画横线的句子翻译成现代汉语。', '翻译题', '文言文阅读'),
            ('数学', '若数列是等差数列，求公差。', '解答题', '数列'),
            ('英语', 'What is the main idea of the passage? A. Schools B. Sports', '单选题', '阅读理解'),
            ('物理', '求物体在匀加速运动中的位移。', '计算题', '运动学'),
            ('化学', '设计实验测定溶液的物质的量浓度。', '实验题', '化学实验'),
            ('生物', '简述DNA复制过程。', '简答题', 'DNA复制'),
        ]
        for subject, text, kind, topic in cases:
            with self.subTest(subject=subject):
                q = self.pdf([(30, 90, '1. ' + text)], subject=subject)['questions'][0]
                self.assertEqual(q['kind'], kind)
                self.assertIn(topic, q['tags'])
                self.assertTrue(set(q['tags']).issubset(curriculum.TOPICS[subject]))
        self.assertEqual([], curriculum.suggest('物理', '函数的导数与椭圆焦点'))
        self.assertEqual([], curriculum.suggest('历史', '直线运动'))
        self.assertNotIn('物质的量', curriculum.suggest('化学', 'NaCl溶液'))
        self.assertIn('遗传规律', curriculum.suggest('生物', '杂合子自交后代中显性性状的概率'))

    def test_shared_text_and_scores(self):
        result = self.pdf([
            (25, 35, '一、现代文阅读'),
            (25, 65, '阅读下面的文字，完成1—2题。'),
            (25, 100, '材料一：河边有一座木桥。'),
            (25, 150, '1. 下列说法正确的一项是（3分）'),
            (25, 180, 'A. 橡树 B. 松树'),
            (25, 215, '2. 请分析文中木桥的象征意义。（4分）'),
            (25, 265, '二、文言文阅读'),
            (25, 290, '阅读下面的文言文，完成3—4题。'),
            (25, 310, '学而时习之，不亦说乎？'),
            (25, 340, '3. 把文中画线的句子翻译成现代汉语。'),
            (25, 370, '4. 请概括本文主旨。'),
            (25, 400, '三、写作'),
            (25, 440, '5. 阅读材料，写一篇文章。（60分）')], subject='语文')
        a, b, c, d, e = result['questions']
        self.assertEqual([q['kind'] for q in (a,b,c,d,e)], ['单选题','阅读题','翻译题','阅读题','写作题'])
        self.assertEqual((a['max_score'],b['max_score'],e['max_score']), (3,4,60))
        self.assertEqual(a['materials'], b['materials'])
        self.assertIn('河边', b['text'])
        self.assertNotIn('橡树', b['text'])
        self.assertGreater(b['box'][1], a['box'][1])
        self.assertIn('学而时习之', d['text'])
        self.assertNotIn('木桥', c['text'])
        self.assertEqual(e['parts'], [])
        self.assertIn('文言文阅读', d['tags'])
        self.assertIn('写作', e['tags'])
        self.assertTrue(any('共用材料' in w for w in result['warnings']))

    def test_english_passages_across_pages(self):
        result = self.pdf(
            [(30, 50, '第二部分 阅读理解'), (200, 90, 'A'), (30, 120, 'Max lives here.')],
            [(30, 50, 'He is twelve.'), (30, 100, '21. (2.5分) Who is he?'),
             (30, 130, 'A. Max B. Tom'), (30, 185, '22. How old is he?'),
             (30, 210, 'A. Ten B. Twelve'), (230, 250, 'B'),
             (30, 280, 'Amy has a bird.'), (30, 330, '23. Who has a bird?'),
             (30, 350, 'A. Amy B. Sue')],
            subject='英语', ocr=False)
        a, b, c = result['questions']
        self.assertEqual(a['max_score'], 2.5)
        self.assertEqual([1,2], [p['page'] for p in a['materials']])
        self.assertEqual(2, a['page'])
        self.assertIn('Max lives', b['text'])
        self.assertIn('He is twelve', b['text'])
        self.assertNotIn('Tom', b['text'])
        self.assertNotIn('Max lives', c['text'])
        self.assertIn('Amy has', c['text'])
        self.assertIn('阅读理解', c['tags'])

    def test_keep_essay_instructions(self):
        q = self.pdf([(20, 60, '四、写作（60分）'), (20, 110, '23. 阅读下面的材料，根据要求写作。'),
                      (20, 150, '写作要求：字数不少于800字。')], subject='语文')['questions'][0]
        self.assertIn('800', q['text'])
        self.assertEqual(q['kind'], '写作题')

    def test_science_kinds(self):
        result = self.pdf([
            (30, 35, '一、单项选择题'), (30, 85, '1. 关于电源的电动势正确的是'),
            (30, 120, '二、非选择题'), (30, 160, '2.（8分）某实验小组测量电阻。'),
            (30, 190, '3.（10分）求物体的动能。'), (30, 230, '三、计算题'),
            (30, 260, '4. 质量为2 kg的小球做圆周运动。')], subject='物理')
        self.assertEqual(['单选题','实验题','计算题','计算题'], [q['kind'] for q in result['questions']])
        self.assertIn('功和能', result['questions'][2]['tags'])
        self.assertIn('电路', result['questions'][0]['tags'])

    def test_material_range_and_blank_page(self):
        result = self.pdf(
            [(30, 30, '阅读下面的文字，完成1—2题。'), (30, 90, '小船在水面漂流。')],
            [],
            [(30, 35, '1. 本文主要写了什么？'),
             (30, 105, '2. 请简要概括作者的感情。'),
             (30, 155, '3. 补写出下列句子中的空缺部分。')],
            subject='语文', ocr=False)
        a, b, c = result['questions']
        self.assertIn('小船', a['text'])
        self.assertIn('小船', b['text'])
        self.assertNotIn('小船', c['text'])
        self.assertEqual('默写题', c['kind'])
        self.assertEqual([], c['parts'])

    def test_section_kinds_and_tag_boundaries(self):
        for line, expected in [('第一节 完形填空', '完形填空'), ('第二节 语法填空', '语法填空'),
                               ('第四部分 写作', '写作题'), ('第二节 读后续写', '写作题')]:
            self.assertEqual(expected, ingest.heading(line, '英语'))
        self.assertIsNone(ingest.heading('第一节 完形填空', '化学'))
        self.assertIn('物质的量', curriculum.suggest('化学', '0.15 mol'))
        self.assertNotIn('圆锥曲线', curriculum.suggest('物理', '抛物线的焦点'))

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
