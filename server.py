"""拾卷 · 只监听本机的学习档案。"""
import sys, os, asyncio, traceback, webbrowser, argparse, time, shutil, threading
from pathlib import Path
from datetime import date
from urllib.parse import quote, unquote
sys.path.insert(0,str(Path(__file__).resolve().parent/'vendor'))
from aiohttp import web
from library_db import Library, BASE, ROOT, KINDS, safe, uid, question, crop
import tutor, school, practice, stickers

DATABASES = web.AppKey('databases',dict)

def disposition(name):
    return "attachment; filename*=UTF-8''"+quote(name)

@web.middleware
async def local_only(req,handler):
    if req.host.split(':')[0] not in ('127.0.0.1','localhost'):
        raise web.HTTPForbidden()
    if req.headers.get('Sec-Fetch-Site')=='cross-site' and req.path.startswith('/api'): raise web.HTTPForbidden()
    if req.method=='POST' and (req.headers.get('X-Shijuan')!='1' or req.headers.get('Origin','http://'+req.host)!='http://'+req.host):
        raise web.HTTPForbidden()
    try:
        res = await handler(req)
    except web.HTTPException: raise
    except Exception as exc:
        traceback.print_exc()
        return web.json_response({'error':str(exc)[:500] or '操作失败，请核对文件和输入'},status=400)
    res.headers.update({'X-Content-Type-Options':'nosniff','Cache-Control':'no-store',
                        'Content-Security-Policy':"default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'"})
    return res

def lib(req):
    demo = req.query.get('demo')=='1'
    if demo not in req.app[DATABASES]:
        db = Library(demo)
        stickers.initialize(db.db)
        req.app[DATABASES][demo] = db
    return req.app[DATABASES][demo]

async def index(req):
    return web.FileResponse(BASE/'web'/(req.match_info.get('file') or 'index.html'))

async def state(req):
    db = lib(req)
    items = db.all(True)
    return web.json_response(dict(papers=[p for p in items if not p['deleted']],
         archived=[{k:p[k] for k in ('id','subject','title','date','version')} for p in items if p['deleted']],
         today=date.today().isoformat(), demo=db.demo, ai=tutor.configured(), stickers=stickers.catalog(db.db),
         catalog=school.catalog(), kinds=KINDS, spaces=school.SPACE, curves=practice.CONICS))

async def sticker(req):
    png = stickers.read(lib(req).db, req.query.get('id'))
    return web.Response(body=png, content_type='image/png')

async def add_sticker(req):
    if req.content_type != 'multipart/form-data':
        raise ValueError('请选择一张图片。')
    form = await req.multipart()
    fields = {}
    default_name = ''
    async for part in form:
        key = part.name
        if key not in ('file', 'name') or key in fields:
            raise ValueError('一次只能添加一张贴纸。')
        if key == 'file' and part.filename:
            default_name = Path(unquote(part.filename)).stem
        fields[key] = data = bytearray()
        while chunk := await part.read_chunk():
            data.extend(chunk)
            if key == 'name' and len(data) > 1024:
                raise ValueError('贴纸名称过长。')
            if len(data) > stickers.MAX_BYTES:
                raise ValueError('每张贴纸不能超过 8 MB。')
    if not fields.get('file'):
        raise ValueError('请选择一张图片。')
    name = fields.get('name', b'').decode('utf8').strip() or default_name
    png = await asyncio.to_thread(stickers.normalize, fields['file'])
    return web.json_response(stickers.add(lib(req).db, name, png))

async def delete_sticker(req):
    key = (await req.json()).get('id')
    stickers.delete(lib(req).db, key)
    return web.json_response({'id':key})

def find(p,qid):
    q = next((q for q in p['questions'] if q['id']==qid),None)
    if q is None: raise ValueError('未找到该题')
    return q

async def asset(req):
    p = lib(req).get(req.query['id'])
    root = ROOT/p['folder']
    if 'page' in req.query:
        return web.FileResponse(root/p['pages'][int(req.query['page'])-1])
    if 'qid' in req.query:
        q = find(p,req.query['qid'])
        return web.FileResponse(crop(p,q))
    f = p['files'][int(req.query['file'])]
    return web.FileResponse(root/f['name'],headers={'Content-Disposition':disposition(f['name'])})

pdf_lock = threading.Lock()

def read_key(p):
    import pymupdf
    parts = []
    with pdf_lock:
        for f in p['files']:
            if f['role']!='参考答案' or not f['name'].lower().endswith('.pdf'): continue
            with pymupdf.open(ROOT/p['folder']/f['name']) as pdf:
                for page in pdf:
                    parts.append(page.get_text(sort=True))
    s = '\n'.join(parts).strip()
    if not s: raise ValueError('未提取到文字，请确认已附文字版参考答案 PDF。扫描版可手动填写。')
    return s[:300000]

def dataflow(paths,root,ocr,subject):
    import ingest
    with pdf_lock:
        return ingest.extract(paths,root,ocr=ocr,subject=subject)

async def upload(req):
    db = lib(req)
    data = await req.post()
    adding = 'id' in data
    roles = ('原卷','答题卡','参考答案','教师批改')
    if adding:
        p = db.get(data['id'])
        if int(data['version'])!=p['version']: raise ValueError('请刷新后再添加附件')
    else:
        subject = data.get('subject','数学').strip()[:18]
        title = data.get('title','').strip()[:80]
        if not subject or not title: raise ValueError('请填写科目与卷名')
        p = db.new(subject,title,data.get('date') or date.today().isoformat())
    root = ROOT/p['folder']
    paths = []
    files = []
    try:
        for role in roles:
            if adding and role=='原卷': continue
            for f in data.getall(role,[]):
                if not getattr(f,'filename',''): continue
                ext = Path(f.filename).suffix.lower()
                if ext not in ('.pdf','.png','.jpeg','.jpg','.webp','.bmp','.tif','.tiff'):
                    raise ValueError('请使用 PDF、JPG、PNG、WEBP、BMP 或 TIFF 文件')
                name = f"{role}_{len(p['files'])+1:03}_{safe(Path(f.filename).stem)[:38]}{ext}"
                path = root/name
                if path.exists(): raise ValueError('附件已存在，请刷新')
                with path.open('xb') as dest: shutil.copyfileobj(f.file,dest)
                files.append(path)
                p['files'].append(dict(role=role,name=name))
                if role=='原卷': paths.append(path)
        if not files: raise ValueError('请选择文件')
        if not adding:
            if not paths: raise ValueError('请选择原卷')
            res = await asyncio.to_thread(dataflow,paths,root,data.get('ocr')=='1',subject)
            p['pages'] = res['pages']
            if not p['pages']: raise ValueError('未找到可读取的页面，请检查文件')
            p['warnings'] = res.get('warnings',[])
            for v in res['questions']:
                try: p['questions'].append(question(v,p))
                except ValueError: p['warnings'].append('有题框无法识别，请核对题号并补框。')
        db.save(p)
    except Exception:
        if not adding: shutil.rmtree(root,ignore_errors=True)
        else:
            for file in files: file.unlink(missing_ok=True)
        raise
    return web.json_response({'id':p['id']})

def prepare(db,d):
    qs = {q['id']:(p,q) for p in db.all() for q in p['questions']}
    pairs = []
    for i in dict.fromkeys(d['ids']):
        if i not in qs: raise ValueError('选中题目发生变化，请刷新')
        pairs.append(qs[i])
    subject = school.single_subject(p['subject'] for p,q in pairs)
    if 'subject' in d and d['subject'] != subject:
        raise ValueError('选中题目的学科与当前练习册不一致，请刷新后重新选题。')
    return [dict(q, paper=p['title'], subject=subject, image=crop(p,q) or '', page=q.get('page'))
            for p,q in pairs]

async def download(req):
    db = lib(req)
    out = ROOT/'cache'/'输出'
    out.mkdir(parents=True,exist_ok=True)
    for cached in out.iterdir():
        try:
            if cached.is_file() and cached.stat().st_mtime < time.time()-86400: cached.unlink()
        except OSError: pass
    if req.path.endswith('backup'):
        name = '拾卷备份_'+date.today().isoformat()+'.zip'
        file = out/(uid()+'.zip')
        db.backup(file)
    else:
        import exporter
        d = await req.json()
        png = stickers.read(db.db,d['sticker']) if d.get('sticker') not in (None,'') else None
        items = prepare(db,d)
        ext = '.docx' if d.get('format')=='docx' else '.pdf'
        title = str(d.get('title') or '').strip()[:60] or items[0]['subject']+' · 错题本'
        name = safe(title)+ext
        file = out/(uid()+ext)
        opts = dict(answers=bool(d.get('answers')),sources=bool(d.get('sources')), mode='text' if d.get('text') else 'auto')
        if png:
            opts['sticker'] = png
        await asyncio.to_thread(exporter.build,items,title,file,opts)
    return web.FileResponse(file,headers={'Content-Disposition':disposition(name)})

async def action(req):
    db = lib(req)
    d = await req.json()
    op = d.get('op')
    if op=='read_key':
        return web.json_response({'text':await asyncio.to_thread(read_key,db.get(d['id']))})
    elif op=='practice':
        subject = d.get('subject', '数学')
        topics = d.get('topics') or [d.get('topic', '')]
        if isinstance(topics, str):
            topics = [topics]
        count = d.get('count')
        if isinstance(count, str) and count.isdecimal():
            count = int(count)
        data = practice.generate(subject, topics, count, int(uid(),16))
        label = '、'.join(dict.fromkeys(t.strip() for t in topics))
        p = db.add_set(data, subject+' · '+label+' · 专项练习', '专项练习', subject)
    elif op=='suggest':
        from curriculum import suggest
        subject = db.get(d['id'])['subject']
        return web.json_response({'tags':suggest(subject, str(d.get('text') or '')[:40000])})
    elif op=='manual':
        title = d['title'].strip()
        if not title: raise ValueError('请填写卷名')
        p = db.new(d.get('subject','数学').strip() or '数学',title,d.get('date') or date.today().isoformat(),'手动录入')
        db.save(p)
    elif op=='restoreq':
        p = db.get(d['id'])
        if p['version']!=d['version'] or not p.get('removed'): raise ValueError('无法撤销，请刷新')
        p['questions'].append(p['removed'].pop())
        db.save(p)
    elif op in ['prompt','ask','parse']:
        p = db.get(d['id'])
        q = find(p,d['qid'])
        item = dict(q,subject=p['subject'],image=crop(p,q) or '')
        a = d['action']
        if op=='prompt': return web.json_response({'prompt':tutor.prompt(item,a)})
        if op=='ask': result = await asyncio.to_thread(tutor.ask,item,a)
        else: result = tutor.parse_reply(d['raw'],a,item.get('max_score'))
        return web.json_response({'result':result})
    elif op=='variant':
        p = db.get(d['id'])
        v = d['item']
        find(p,d['qid'])
        new = db.add_set([v],p['title']+' · 第'+str(find(p,d['qid'])['number'])+'题变式','AI 自编',p['subject'])
        new['source'] = [p['id'],d['qid']]
        p = db.save(new)
    else: p = db.change(d)
    return web.json_response({'id':p['id']})

def create():
    app = web.Application(middlewares=[local_only], client_max_size=180*1024*1024)
    app[DATABASES] = {}
    app.router.add_get('/',index)
    app.router.add_get('/{file:app.js|style.css|index.html}',index)
    app.router.add_get('/api/state',state)
    app.router.add_get('/api/asset',asset)
    app.router.add_get('/api/sticker',sticker)
    app.router.add_post('/api/sticker',add_sticker)
    app.router.add_post('/api/sticker-delete',delete_sticker)
    app.router.add_post('/api/action',action)
    app.router.add_post('/api/upload',upload)
    app.router.add_post('/api/export',download)
    app.router.add_post('/api/backup',download)
    async def close(app):
        for db in app[DATABASES].values(): db.db.close()
    app.on_cleanup.append(close)
    return app

if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--port',type=int,default=18763)
    parser.add_argument('--open',action='store_true')
    args = parser.parse_args()
    url = f'http://127.0.0.1:{args.port}/'
    if args.open:
        import urllib.request, threading
        try:
            with urllib.request.urlopen(url,timeout=1) as r:
                if '拾卷' in r.read().decode('utf8'):
                    webbrowser.open(url)
                    sys.exit()
        except OSError: pass
        threading.Timer(1,webbrowser.open,[url]).start()
    print('拾卷  '+url+'  保持此窗口打开。退出请按 Ctrl+C。',flush=True)
    web.run_app(create(),host='127.0.0.1',port=args.port,access_log=None)
