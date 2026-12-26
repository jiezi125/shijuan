"""Local archive. Store one atomic snapshot per paper and immutable originals."""
import json, re, uuid, sqlite3, os, math, shutil, zipfile
from datetime import date, datetime
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

BASE = Path(__file__).resolve().parent
ROOT = Path(os.environ.get('SHIJUAN_DATA', BASE / 'data')).resolve()
KINDS = ['单选题', '多选题', '填空题', '解答题', '其他']
def uid():
    return uuid.uuid4().hex[:12]

def safe(s):
    s = re.sub(r'[<>:"/\\|?*\x00-\x1f]', '_', str(s)).strip(' .')[:60].rstrip(' .')
    if not s or re.fullmatch(r'(?i)(con|prn|aux|nul|com\d|lpt\d)(\..*)?',s):
        return '未命名'
    return s

def tags(v):
    if isinstance(v,str):
        v = re.split(r'[,，、;；\s]+',v)
    result = list(dict.fromkeys(str(t).strip() for t in v if str(t).strip()))
    if any(k in t for k in ['椭圆','双曲线','抛物线'] for t in result) and '圆锥曲线' not in result:
        result.insert(0,'圆锥曲线')
    return result[:30]

def bounded(n,lo,hi):
    x = float(n)
    if not math.isfinite(x) or x<lo or x>hi:
        raise ValueError(f'数值应在 {lo} 到 {hi} 之间')
    return x

def rect(block,pages):
    box = [round(bounded(v,0,1),6) for v in block['box']]
    if len(box)!=4 or box[2]-box[0]<.002 or box[3]-box[1]<.002:
        raise ValueError('请重新框选题目')
    return {'page':int(bounded(block['page'],1,len(pages))),'box':box}

def question(v,p,old=None):
    q = {'id':old['id'] if old else uid(), 'attempts':old['attempts'] if old else []}
    for key in ('number','text','answer','solution','cause','student'):
        q[key] = str(v.get(key) or '').strip()[:40000]
    if not q['number']: raise ValueError('请填写原题号')
    q['kind'] = v.get('kind') if v.get('kind') in KINDS else '其他'
    q['difficulty'] = int(bounded(v.get('difficulty') or 3,1,5))
    q['tags'] = tags(v.get('tags') or [])
    q['max_score'] = bounded(v.get('max_score') or (12 if q['kind']=='解答题' else 6 if q['kind']=='多选题' else 5),.1,1000)
    q['score'] = None if v.get('score') in ('',None) else bounded(v['score'],0,q['max_score'])
    q['blank'] = bounded(v.get('blank') or 0,0,22)
    if v.get('box') and p['pages']:
        q.update(rect(v,p['pages']))
        q['parts'] = [rect(b,p['pages']) for b in v.get('parts',[])]
    elif not q['text']:
        raise ValueError('请框选原题或输入题干')
    q['reviewed'] = bool(v.get('reviewed'))
    return q

def ordered(q):
    return tuple((0,int(t)) if t.isdigit() else (1,t) for t in re.split(r'(\d+)',q['number']) if t)

def crop(p,q):
    if not q.get('box'): return None
    dest = ROOT/'cache'/p['id']/(q['id']+'.png')
    dest.parent.mkdir(parents=True,exist_ok=True)
    pieces = []
    for b in [q,*q.get('parts',[])]:
        with Image.open(ROOT/p['folder']/p['pages'][b['page']-1]) as im:
            box = tuple(round(x*(im.width if i%2==0 else im.height)) for i,x in enumerate(b['box']))
            pieces.append(im.convert('RGB').crop(box))
    out = Image.new('RGB',(max(i.width for i in pieces),sum(i.height+8 for i in pieces)),'white')
    y = 0
    for im in pieces:
        out.paste(im,(0,y))
        y += im.height+8
    out.save(dest)
    return str(dest)

class Library:
    def __init__(self,demo=False):
        self.demo = demo
        self.root = ROOT/('演示' if demo else '试卷')
        self.root.mkdir(parents=True,exist_ok=True)
        self.db = sqlite3.connect(self.root/'档案.sqlite')
        self.db.execute('CREATE TABLE IF NOT EXISTS papers(id TEXT PRIMARY KEY, data TEXT NOT NULL)')
        if demo and not self.all(True):
            self.example()

    def new(self,subject,title,day,origin='原卷'):
        d = date.fromisoformat(day).isoformat()
        i = uid()
        folder = self.root/safe(subject)/(d+'_'+safe(title)+'_'+i[:6])
        folder.mkdir(parents=True)
        return dict(id=i,subject=subject, title=title, date=d, origin=origin,folder=folder.relative_to(ROOT).as_posix(),
                    pages=[],files=[],questions=[],warnings=[],version=0,deleted=False)

    def all(self,include=False):
        rows = [json.loads(r[0]) for r in self.db.execute('SELECT data FROM papers ORDER BY rowid DESC')]
        return sorted([p for p in rows if include or not p['deleted']],key=lambda p:p['date'],reverse=True)

    def get(self,i):
        r = self.db.execute('SELECT data FROM papers WHERE id=?',(i,)).fetchone()
        if not r: raise ValueError('未找到试卷，请刷新')
        return json.loads(r[0])

    def save(self,p):
        p['version']+=1
        p['questions'].sort(key=ordered)
        with self.db:
            self.db.execute('INSERT OR REPLACE INTO papers VALUES(?,?)',(p['id'],json.dumps(p,ensure_ascii=False)))
        return p

    def add_set(self,items,title,origin='自编变式',subject='数学'):
        p = self.new(subject,title,date.today().isoformat(),origin)
        for idx,item in enumerate(items):
            p['questions'].append(question(dict(item,number=str(idx+1)),p))
        return self.save(p)

    def change(self,d):
        p = self.get(d['id'])
        if p['version']!=d['version']:
            raise ValueError('试卷已在其他页面更改，请刷新后再操作')
        op = d['op']
        if op in ('archive','restore'):
            p['deleted'] = op=='archive'
        elif op=='answers':
            for q in p['questions']:
                v = d['answers'].get(q['id'])
                if not v: continue
                for k in ('answer','solution'):
                    if v.get(k,'').strip():
                        q[k] = v[k].strip()[:40000]
        elif op=='scores':
            for q in p['questions']:
                if q['id'] in d['scores']:
                    v = d['scores'][q['id']]
                    q['score'] = None if v in (None,'') else bounded(v,0,q['max_score'])
        elif op=='add':
            p['questions'].append(question(d['q'],p))
        else:
            q = next((q for q in p['questions'] if q['id']==d['qid']),None)
            if q is None: raise ValueError('未找到题目')
            if op=='delete':
                p.setdefault('removed',[]).append(q)
                p['questions'].remove(q)
            elif op=='edit':
                p['questions'][p['questions'].index(q)] = question(d['q'],p,q)
            elif op=='retry':
                outcome = d['result']
                if outcome not in ['独立做对','提示后做对','仍然失分']: raise ValueError('请选复做结果')
                q['attempts'].append({'date':date.today().isoformat(),'result':outcome,'note':d.get('note','')[:1000]})
            elif op=='undo' and q['attempts']:
                q['attempts'].pop()
            else: raise ValueError('无法执行操作')
        return self.save(p)

    def backup(self,dest):
        with zipfile.ZipFile(dest,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=1) as z:
            for file in self.root.rglob('*'):
                if file.is_file() and not file.name.endswith('-journal'):
                    z.write(file,file.relative_to(ROOT))

    def example(self):
        import tutor
        data = tutor.practice('圆锥曲线',6,73)
        data.sort(key=lambda q:(KINDS.index(q['kind']),q['difficulty']))
        p = self.new('数学','圆锥曲线 · 周末小测', date.today().isoformat(),'示例卷')
        root = ROOT/p['folder']
        font = lambda n:ImageFont.truetype('msyh.ttc',n)
        for n in range(2):
            im = Image.new('RGB',(1260,1782),'white')
            pen = ImageDraw.Draw(im)
            pen.text((80,65),'数学   /   圆锥曲线 · 周末小测',font=font(44),fill='#182c2a')
            pen.line((80,152,1180,152),fill='#526d6c',width=2)
            pen.text((80,168),'拾卷原创示例     ·     第 '+str(n+1)+' 页',font=font(23),fill='#526d6c')
            name = f'page{n+1:03}.jpg'
            p['pages'].append(name)
            for j,item in enumerate(data[n*3:n*3+3]):
                i = n*3+j
                y = 244+490*j
                line = ''
                f = font(31)
                y1 = y
                for ch in str(i+1)+'．'+item['text']+'\n':
                    if ch=='\n' or pen.textlength(line+ch,font=f)>1080:
                        pen.text((85,y1),line,font=f,fill='black')
                        y1+=49
                        line = ''
                    if ch!='\n': line+=ch
                maxscore = 12 if item['kind']=='解答题' else 6 if item['kind']=='多选题' else 5
                v = dict(item,number=str(i+1),page=n+1,box=[.055,(y-12)/1782,.95,(y1+15)/1782],max_score=maxscore,reviewed=True)
                if i<5 or item['kind']=='解答题':
                    v['score'] = (0 if i in [1,3] else maxscore//2 if i==5 else maxscore)
                    if v['score']<maxscore: v['cause']='计算失误' if i==1 else '条件遗漏'
                q = question(v,p)
                if i==1: q['attempts']=[dict(date=p['date'],result='提示后做对',note='先列已知条件')]
                p['questions'].append(q)
            im.save(root/name,quality=95)
            p['files'].append(dict(role='原卷',name=name))
        self.save(p)
