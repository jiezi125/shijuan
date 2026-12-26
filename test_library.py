import tempfile, unittest, zipfile
from pathlib import Path
from unittest.mock import patch
import library_db as db

class LibraryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.patch = patch.object(db,'ROOT',self.root)
        self.patch.start()
        self.addCleanup(self.patch.stop)
        self.lib=db.Library()
        self.addCleanup(self.lib.db.close)
        self.p=self.lib.add_set([dict(text='测试',tags=['椭圆','韦达定理','椭圆'],kind='解答题')],'首测')
        self.q=self.p['questions'][0]

    def change(self,op,**kw):
        self.p=self.lib.change(dict(id=self.p['id'],version=self.p['version'],qid=self.q['id'],op=op,**kw))
        if self.p['questions']: self.q=self.p['questions'][0]

    def test_review(self):
        self.assertIsNone(self.q['score'])
        self.assertEqual(self.q['tags'],['圆锥曲线','椭圆','韦达定理'])
        self.change('scores',scores={self.q['id']:'7.5'})
        self.change('retry',result='独立做对')
        self.change('edit',q={**self.q,'tags':'椭圆，弦长','solution':'分步解析'})
        self.assertEqual(self.q['score'],7.5)
        self.assertEqual(self.q['attempts'][0]['result'],'独立做对')
        self.assertEqual(self.q['tags'],['圆锥曲线','椭圆','弦长'])
        self.change('answers',answers={self.q['id']:{'answer':'6','solution':''}})
        self.assertEqual(self.q['solution'],'分步解析')
        self.change('undo')
        self.assertFalse(self.q['attempts'])
        self.change('delete')
        self.assertEqual(len(self.p['removed']),1)

    def test_reject_bad_score(self):
        with self.assertRaises(ValueError): self.change('scores',scores={self.q['id']:'12.1'})
        self.assertIsNone(self.lib.all()[0]['questions'][0]['score'])
        with self.assertRaises(ValueError): self.lib.change(dict(id=self.p['id'],version=0,op='archive'))

    def test_demo_and_backup(self):
        demo=db.Library(True)
        self.addCleanup(demo.db.close)
        self.assertNotEqual(demo.all()[0]['id'], self.p['id'])
        p=demo.all()[0]
        self.assertTrue(Path(db.crop(p,p['questions'][1])).is_file())
        self.assertEqual(len(self.lib.all()),1)
        self.change('archive')
        self.assertFalse(self.lib.all())
        self.change('restore')
        self.assertTrue(self.lib.all())
        self.lib.backup(self.root/'a.zip')
        with zipfile.ZipFile(self.root/'a.zip') as z:
            self.assertIsNone(z.testzip())
            self.assertEqual(z.namelist(),['试卷/档案.sqlite'])
if __name__=='__main__': unittest.main()
