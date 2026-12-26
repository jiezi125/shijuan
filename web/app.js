'use strict'
const $=s=>document.querySelector(s), $$=s=>[...document.querySelectorAll(s)]
const esc=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))
const demo=new URLSearchParams(location.search).get('demo')==='1', ns=demo?'demo':'own'
const kinds=['单选题','多选题','填空题','解答题','其他']
const dbKey='sj-book-'+ns
let state,all=[],current='home',pid='',qid='',pg=1,drawing='',draft,dirty=false,limit=40,selected=new Set(JSON.parse(localStorage.getItem(dbKey)||'[]'))
let filters={},title=localStorage.getItem(dbKey+'-title')||'数学 · 专项重练',noticeTimer,homeSub='',insSub='数学',reply,action='solve'
const paths={paper:'M5 3h10l4 4v14H5z M14 3v6h5 M9 13h6 M9 17h5',book:'M12 6Q7 2 2 5v14q5-3 10 1 5-4 10-1V5Q17 2 12 6v14',plus:'M5 12h14M12 5v14',chart:'M3 3v18h18M8 16v-5m5 5V5m5 11V8',mark:'M6 3h12v18l-6-4-6 4z M10 8l4 4m0-4-4 4',grid:'M3 3h7v7H3z M14 3h7v7h-7z M14 14h7v7h-7z M3 14h7v7H3z',right:'M4 12h15m-6-6 6 6-6 6',save:'M12 3v12M7 10l5 5 5-5M4 16v5h16v-5',folder:'M2 5h8l2 3h10v12H2zM2 11h20',check:'M4 12l5 5L20 6'}
const icon=k=>`<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" class="icon" aria-hidden="true"><path d="${paths[k]}"/></svg>`
const btn=(a,t,c='',v='')=>`<button type="button" data-act="${a}" data-val="${esc(v)}" class="${c}">${t}</button>`
const fld=(t,v)=>`<label class="field">${t}${v}</label>`
const input=(n,v='',type='text',more='')=>`<input name="${n}" type="${type}" value="${esc(v)}" ${more}>`
const area=(n,v='',rows=3,ph='')=>`<textarea name="${n}" rows="${rows}" placeholder="${esc(ph)}">${esc(v)}</textarea>`
const select=(n,opts,v,more='')=>`<select name="${n}" ${more}>${opts.map(t=>{const [a,b]=Array.isArray(t)?t:[t,t];return `<option value="${esc(a)}" ${a==v?'selected':''}>${esc(b)}</option>`}).join('')}</select>`
const tick=(n,t,on=true)=>`<label class="check"><input type="checkbox" name="${n}" value="1" ${on?'checked':''}>${t}</label>`
const tile=(i,c='')=>`<span class="tile ${c}">${icon(i)}</span>`
const empty=(i,h,t,b='')=>`<div class="empty">${tile(i)}<h3>${h}</h3><p>${t}</p>${b}</div>`
const head=(h,s,b='')=>`<div class="bar"><div><h1>${esc(h)}</h1><p class="sub">${esc(s)}</p></div><div class="row">${b}</div></div>`
const labels=q=>q.tags.map(t=>btn('tag',esc(t),'tag',t)).join(' ')
const formData=s=>Object.fromEntries(new FormData($(s)))
const paper=()=>state.papers.find(p=>p.id===pid), question=()=>all.find(q=>q.id===qid)
const wrong=q=>q.score!=null && q.score<q.max_score, done=q=>q.score!=null
const last=q=>q.attempts.at(-1)?.result, needs=q=>wrong(q)&&last(q)!=='独立做对'
const subjects=()=>[...new Set(state.papers.map(p=>p.subject))]
const sum=(arr,fn)=>Math.round(arr.reduce((n,q)=>n+fn(q),0)*100)/100
const status=q=>`<span class="stamp ${!done(q)?'gray':wrong(q)?'orange':''}">${!done(q)?'未批':q.score+'/'+q.max_score+' 分'}</span>`
const modal=$('#dialog')
function popup(h,body,wide=false){
 modal.className=wide?'wide':''
 modal.innerHTML=`<div class="bar"><h2>${esc(h)}</h2>${btn('close','关闭 ×','link')}</div>${body}`
 if(!modal.open)modal.showModal()
 modal.scrollTop=0
}
function toast(t){let n=$('#notice');clearTimeout(noticeTimer);n.hidden=false;n.textContent=t;noticeTimer=setTimeout(()=>n.hidden=true,3700)}
function endpoint(name,params={}){return '/api/'+name+'?'+new URLSearchParams({...params,demo:demo?1:0})}
async function api(name,data,blob=false){
 const opts=data?{method:'POST',headers:{'X-Shijuan':'1'},body:data instanceof FormData?data:JSON.stringify(data)}:{}
 const res=await fetch(endpoint(name),opts)
 if(!res.ok){let err;try{err=await res.json()}catch{}throw Error(err?.error||'处理失败，请检查文件，单次上传不超过 180 MB')}
 if(blob){
  const a=document.createElement('a'),url=URL.createObjectURL(await res.blob())
  a.href=url;a.download=decodeURIComponent(res.headers.get('Content-Disposition').split("''")[1]);a.click()
  setTimeout(()=>URL.revokeObjectURL(url),30000);return
 }
 return res.json()
}
async function busy(t,fn){
 const b=$('#busy');b.querySelector('span').textContent=t;b.hidden=false
 if(modal.open){modal.inert=true;modal.append(b)}
 try{return await fn()}finally{b.hidden=true;modal.inert=false;document.body.append(b)}
}
function fail(e){console.error(e);if(modal.open)alert(e.message);else toast(e.message)}
async function refresh(){
 state=await api('state')
 all=state.papers.flatMap(p=>p.questions.map(q=>({...q,p})))
 selected=new Set([...selected].filter(id=>all.some(q=>q.id===id)))
 persist()
}
function persist(){localStorage.setItem(dbKey,JSON.stringify([...selected]));localStorage.setItem(dbKey+'-title',title)}
function drawNavigation(){
 $('#top').innerHTML=`<a class="logo" href="${demo?'/?demo=1':'/'}"><svg viewBox="0 0 40 40"><rect width="40" height="40" rx="12" fill="#126853"/><path d="M11 11l16-3 3 21-16 3z" fill="#f6cc78"/><rect x="9" y="10" width="19" height="21" rx="2" fill="white"/><path d="M13 16h11m-11 5h7m-7 5h4" stroke="#176552" stroke-width="2"/></svg>拾卷</a>
 <nav>${[['home','试卷库'],['bank','题库'],['wrong','错题本'],['insight','学情分析'],['book','组卷台']].map(([a,t])=>btn('nav',t+(a==='book'&&selected.size?` <b>${selected.size}</b>`:''),current===a||a==='home'&&current==='review'?'active':'',a)).join('')}</nav>
 <div class="actions">${btn('help','使用说明','link')}${btn('backup',icon('save')+' 备份','small')}</div>`
}
function guard(){return !dirty||confirm('本题有未保存的修改，确定放弃吗？')}
function go(view,extra={}){
 if(!guard())return
 modal.close();dirty=false;drawing='';current=view;filters=extra;limit=40;render();scrollTo(0,0)
}
function render(){
 drawNavigation()
 $('#main').innerHTML=(demo?`<div class="banner split">演示空间 · 所有改动与个人档案分开保存。<a href="/">返回我的试卷库 →</a></div>`:'')+({home,review,bank,wrong:bank,insight,book}[current])()
 if(current==='review')wirePage()
}
function reviewAt(id,qi){
 if(!guard())return
 pid=id;qid=qi||paper().questions[0]?.id||'';pg=question()?.page||1;dirty=false;draft=null
 go('review')
}
function stat(i,c,n,t){return `<div class="stat">${tile(i,c)}<article><b>${n}</b><small>${t}</small></article></div>`}
function art(){
return `<svg class="art" viewBox="0 0 500 270" role="img" aria-label="带有椭圆和坐标轴的数学试卷">
<defs><pattern id="dots" width="17" height="17" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r="1" fill="#cae8d7" opacity=".29"/></pattern></defs>
<rect height="300" width="500" fill="url(#dots)"/><g fill="none" stroke="#72b198" opacity=".55"><circle r="205" cx="313" cy="153"/><circle r="160" cx="313" cy="153"/><path d="M47 251Q303 48 496 92"/></g>
<g transform="translate(136 20) rotate(-9 110 140)"><rect x="0" y="28" width="201" height="264" rx="8" fill="#90baa3"/><rect x="10" y="38" width="180" height="230" rx="5" fill="none" stroke="#46866d"/></g>
<g transform="translate(200 26) rotate(10 110 140)"><rect width="216" height="276" rx="8" fill="#f8f6e9"/><rect x="19" y="17" width="58" height="7" rx="3" fill="#285d50"/><path d="M19 35H196M19 193H196M19 205H154M19 218H183" stroke="#b9ccc0" stroke-width="3"/>
<g stroke="#345f54" fill="none"><path d="M23 112H193m-5-4 5 4-5 4M106 174V48m-4 5 4-5 4 5"/><ellipse cx="106" cy="112" rx="66" ry="45" stroke-width="2"/><path d="M58 112l76-41 20 41" stroke="#d19436" stroke-width="2"/></g><g fill="#275c50"><circle cx="58" cy="112" r="3"/><circle cx="154" cy="112" r="3"/><circle cx="134" cy="71" r="4"/><text x="140" y="65" font-family="Georgia" font-style="italic">P</text><text x="51" y="130">F₁</text><text x="146" y="130">F₂</text></g></g>
<g transform="translate(436 94) rotate(27)"><rect width="13" height="136" rx="4" fill="#f7c568"/><path d="M0 130h13l-6 24z" fill="#ffe6ac"/><path d="M4 145h6l-3 9z" fill="#243d34"/><path d="M0 17h13" stroke="#204b42" stroke-width="5"/></g></svg>`
}
function home(){
 let papers=state.papers.filter(p=>!homeSub||homeSub===p.subject)
 return `<section class="hero"><article><div class="over">高考备考　/　个人试卷库</div><h1>${all.length?'从失分的那一步，重新练起。':'从一张试卷，开始复盘。'}</h1><p>整卷归档，按考点找回原题。把失分题排成一份能打印的练习册。</p>
 <div class="row">${btn('upload',icon('plus')+' 导入试卷','gold')}${demo||all.length?btn('practice','生成专项练习','outline'):btn('demo','试用示例卷 '+icon('right'),'outline')}</div></article>${art()}</section>
 <section class="stats">${stat('folder','',state.papers.length,'已归档试卷')+stat('grid','blue',all.length,'收录题目')+stat('mark','rose',all.filter(wrong).length,'累计失分题')+stat('book','amber',all.filter(needs).length,'待独立复做')}</section>
 <div class="grid"><section class="card"><div class="bar"><h2>我的试卷</h2><div class="row">${select('homeSub',[['','全部学科'],...subjects()],homeSub)}${btn('manual','手动录入','small')}</div></div>
 ${papers.map(p=>paperRow(p)).join('')||empty('folder','这里将按日期排列你的试卷','支持多页 PDF、扫描图片和手机拍照。',btn('upload','选择第一份试卷','picked'))}
 ${state.archived.length?`<details class="separate"><summary>回收站（${state.archived.length}）</summary>${state.archived.map(p=>`<div class="line split">${esc(p.title)}${btn('restore','恢复','small',p.id)}</div>`).join('')}</details>`:''}</section>
 <aside class="stack"><section class="card quick"><div class="bar"><h2>快速组卷</h2><span class="stamp">本地筛题</span></div>
 ${area('phrase','把最近三个月的圆锥曲线错题生成练习册',2)}<p class="sub">按时间、知识点和题型查找，先预览再打印。</p><div class="row">${btn('phrase','筛选错题 '+icon('right'),'primary')}</div></section>
 <section class="card"><h2>补练新题</h2><p class="sub mb">圆锥曲线可离线生成新题，附高中方法分步解析。</p><div class="row">${btn('practice','生成专项练习','picked')}<a class="btn small" href="https://www.jyeoo.com/math2/ques/search?f=1" target="_blank" rel="noreferrer">查找真题 ↗</a></div></section>
 ${!demo&&all.length?'<a href="/?demo=1">打开独立演示空间 →</a>':''}</aside></div>`
}
function paperRow(p){
 let qs=p.questions,bad=qs.filter(wrong).length,c=qs.filter(done).length
 return `<div class="line listitem">${tile('paper',p.origin==='原卷'?'':'blue')}<article>${btn('review',esc(p.title),'list-title',p.id)}
 <div class="source">${esc(p.subject)}　·　${p.date}　·　${p.origin}　·　${qs.length} 题</div></article>
 <div class="status">${bad?`<span class="stamp orange">失分 ${bad} 题</span>`:`<span class="tag">已批 ${c} 题</span>`}</div>${btn('review','查看 '+icon('right'),'link small',p.id)}</div>`
}
function materials(adding=false){
 let fields=['答题卡','参考答案','教师批改'].map(a=>fld(a+'（可选）',input(a,'','file','multiple accept="image/*,.pdf"'))).join('')
 return `<form id="import" class="stack">${adding?input('id',pid,'hidden')+input('version',paper().version,'hidden'):`<div class="two tight">${fld('学科',input('subject','数学','text','required maxlength="18"'))+fld('考试日期',input('date',state.today,'date','required'))}</div>
 ${fld('试卷名称',input('title','','text','placeholder="例如  十二月市一模" required maxlength="80"'))}
 <div class="drop">${fld('原卷 · 优先使用清晰的空白卷',input('原卷','','file','multiple required accept=".pdf,image/*"'))}
 <p class="sub">PDF 或多张图片。可调整页序，合计上限 180 MB。</p><div id="files"></div></div>
 ${tick('ocr','扫描件使用本机文字识别，可能需要几分钟')}`}
 ${adding?fields:`<details><summary>添加答题卡、参考答案或教师批改</summary><section class="stack mt">${fields}</section></details>`}
 <p class="banner">附件仅归档，分数请按实际批改结果录入。请在校对时检查分式、图形和跨页题。</p>
 <button class="primary">${adding?'保存附件':'导入并识别'}</button></form>`
}
function practice(topic='圆锥曲线'){
 popup('生成专项练习',`<form id="practice" class="stack"><p class="sub">本机按数学模板生成，保留独立的新题记录。每道题带参考答案和解题步骤。</p>
 ${fld('专题',input('topic',topic,'text','list="suggest" required'))}<datalist id="suggest">${['圆锥曲线','椭圆','抛物线','双曲线','离心率','弦长','韦达定理','定点定值'].map(s=>`<option>${s}</option>`).join('')}</datalist>
 ${fld('题量',input('count',6,'number','min=1 max=100 required'))}<button class="primary">生成并查看练习册</button><p class="sub">此操作会新建一套练习并单独放入组卷台，原卷和历史成绩保留。</p></form>`)
}


function review(){
 const p=paper(),qs=p.questions
 if(!draft)draft=question()?{...question()}:blank()
 const q=draft, pages=p.pages.length
 return head(p.title,p.subject+'　/　'+p.date+'　/　'+qs.length+' 题，已批 '+qs.filter(done).length+' 题，失分 '+qs.filter(wrong).length+' 题',
 btn('nav','返回试卷库','', 'home')+btn('answers','批量填解析')+btn('scores','整卷登分','picked')+btn('addpaper','整卷加入组卷台','primary',pid))+
 `<div class="card mb"><div class="row">${p.files.map((f,i)=>`<a class="btn small" href="${endpoint('asset',{id:pid,file:i})}" title="${esc(f.name)}">${icon('save')}${f.role} ${i+1}</a>`).join('')}
 ${btn('attach','＋ 附件','small')}${p.source?btn('original','回到母题','small',p.source[1]):''}<span class="push source">${esc(p.folder)}</span>${btn('archive','移入回收站','link small danger')}</div>
 ${p.warnings.length?`<p class="banner warn mt">${esc(p.warnings.join('　'))}</p>`:''}
 <div class="row rail">${qs.map(t=>btn('q',esc(t.number),`${qid===t.id?'current':wrong(t)?'orange':done(t)?'picked':''}`,t.id)).join('')}${btn('newq','＋ 补题','small')}${p.removed?.length?btn('restoreq','撤销删题','link small'):''}</div></div>
 <div class="grid review"><section class="card">${pages?`<div class="split mb"><div class="row">${btn('prev','‹','small')}${select('pg',p.pages.map((_,i)=>[i+1,`第 ${i+1} / ${pages} 页`]),pg)}${btn('next','›','small')}</div>
 <div class="row">${btn('draw','重框本题',drawing==='main'?'primary small':'small','main')}${btn('draw','接续题框',drawing==='part'?'primary small':'small','part')}${btn('newbox','＋ 框新题','small picked')}</div></div>
 <p class="sub mb">${drawing?'在原卷上拖动鼠标框选题目，再点保存。再次点击框选按钮可以取消。':'点击题框定位。跨栏或跨页时，切到相应页后点「接续题框」。'}</p>
 <div class="viewer ${drawing?'draw':''}"><img src="${endpoint('asset',{id:pid,page:pg})}" alt="原卷第 ${pg} 页" draggable="false">${boxes()}</div>
 ${q.parts?.length?`<div class="row mt">已接续 ${q.parts.length} 段 ${btn('unpart','撤销末段','small')}</div>`:''}`:
 `<h2>题目预览</h2><p class="pre mt">${esc(q.text||'在右侧输入题干，保存后即可归档。')}</p>${qid?btn('redo','独立重做','mt picked',qid):''}`}</section>
 <section class="card"><div class="bar"><h2>${qid?'校对第 '+esc(q.number)+' 题':'添加题目'}</h2><div class="row">${qid?status(q)+btn('pick',selected.has(qid)?'移出组卷台':'加入组卷台','small',qid):''}</div></div>
 <form class="stack" id="edit">
 <div class="three tight">${fld('原题号',input('number',q.number,'text','required'))+fld('题型',select('kind',kinds,q.kind))+fld('难度',select('difficulty',[[1,'1 · 基础'],[2,'2 · 较易'],[3,'3 · 中等'],[4,'4 · 较难'],[5,'5 · 压轴']],q.difficulty))}</div>
 ${fld('知识点 · 可用逗号分隔多个标签',input('tags',q.tags.join('，'),'text','placeholder="椭圆，弦长，韦达定理"'))}
 <div class="three tight">${fld('满分',input('max_score',q.max_score,'number','required min=0.1 max=1000 step=any'))+fld('实得分',input('score',q.score,'number','min=0 step=any placeholder="未批"'))+fld('留白 cm（0 自动）',input('blank',q.blank,'number','min=0 max=22 step=any'))}</div>
 ${fld('错因 / 失分小问',input('cause',q.cause,'text','list="causes" placeholder="例如：第 2 问漏验判别式"'))}
 <datalist id="causes">${['概念不清','思路受阻','计算失误','条件遗漏','审题失误','时间不足','书写失分'].map(s=>`<option>${s}</option>`).join('')}</datalist>
 ${fld('题干 · 有题框时默认按原图打印',area('text',q.text,4,'请核对根号、分式、图形及题目边界'))}
 <details><summary>我的作答 ${q.student?'（已记录）':''}</summary>${area('student',q.student,3,'录入作答过程，方便诊断')}</details>
 ${fld('参考答案',area('answer',q.answer,2))+fld('分步解析',area('solution',q.solution,4,'可录入官方解析，或保存后使用解题助手'))}
 <div class="row"><button class="primary">保存本题</button><button class="picked" name="next" value="1">保存并下一题</button>${qid?btn('delete','删除','link danger push'):''}</div></form>
 ${qid?`<div class="separate row">${btn('assist','解题助手','small','solve')+btn('assist','分析作答','small','grade')+btn('assist','出变式','small','vary')+btn('redo','复做记录','small',qid)}</div>`:''}
 </section></div>`
}
function blank(){return {number:String(Math.max(0,...paper().questions.map(q=>parseInt(q.number)||0))+1),kind:'单选题',difficulty:2,tags:[],max_score:5,score:'',blank:0,parts:[]}}
function boxes(){
 return [...paper().questions.filter(q=>q.id!==qid),draft].map(q=>q.box?[q,...(q.parts||[])].filter(b=>b.page===pg).map(({box:[x,y,r,b]})=>`<div data-act="q" data-val="${q.id||''}" class="box ${q===draft?'sel':''}" style="left:${x*100}%;top:${y*100}%;width:${(r-x)*100}%;height:${(b-y)*100}%"><b>${esc(q.number)}</b></div>`).join(''):'').join('')
}
function wirePage(){
 const el=$('.viewer')
 if(!el)return
 let start,temp
 const point=e=>{const r=el.getBoundingClientRect();return [(e.clientX-r.left)/r.width,(e.clientY-r.top)/r.height].map(n=>Math.max(0,Math.min(1,n)))}
 const bounds=e=>{const [x,y]=point(e);return [Math.min(start[0],x),Math.min(start[1],y),Math.max(start[0],x),Math.max(start[1],y)]}
 el.onpointerdown=e=>{
  if(!drawing||e.button)return
  start=point(e);el.setPointerCapture(e.pointerId);temp=document.createElement('div');temp.className='box sel';el.append(temp)
 }
 el.onpointermove=e=>{if(!start)return
  const [x,y,r,b]=bounds(e);temp.style.cssText=`left:${x*100}%;top:${y*100}%;width:${(r-x)*100}%;height:${(b-y)*100}%`}
 el.onpointerup=e=>{
  if(!start)return
  const box=bounds(e);start=null;temp.remove()
  if(box[2]-box[0]<.012||box[3]-box[1]<.008)return
  if(drawing==='part'&&draft.box)draft.parts=[...(draft.parts||[]),{page:pg,box}]
  else Object.assign(draft,{page:pg,box})
  drawing='';dirty=true;render();toast('题框已更新，请保存本题')
 }
}
function answerSheet(){
 popup('按题号匹配参考答案',`<form id="answers" class="stack"><p>从参考答案中粘贴文字。每题另起一行，用「1. A」或「第1题 A」开头，解析从「解析」或「【解析】」开始，可跨行。也可以直接在表格里填。</p>
 ${area('paste','',4,'1. B 【解析】由定义可知……\n2. AC\n解析：分别核验每一项……')}
 <div class="row">${paper().files.some(f=>f.role==='参考答案'&&f.name.toLowerCase().endsWith('.pdf'))?btn('readkey','从答案 PDF 取文字'):''}${btn('match','匹配题号','picked')}<small id="matched">仅预填空白项，确认后才会保存。</small></div>
 ${paper().questions.map(q=>`<div class="line"><p class="mb">第 ${esc(q.number)} 题　<small>${esc(q.text.slice(0,45))}</small></p><div class="grid" style="grid-template-columns:1fr 2fr">
 ${fld('答案',area('a'+q.id,q.answer,2))+fld('解析',area('s'+q.id,q.solution,3))}</div></div>`).join('')}
 <button class="primary">核对后保存</button><p class="sub">留空不覆盖旧记录。清除旧答案请在单题校对页操作。</p></form>`,true)
}
function matchAnswers(){
 const parts=$('#answers [name=paste]').value.trim().split(/^\s*(?:第\s*)?(\d{1,3})(?:\s*题\s*[：:]?|[．.、：:](?!\d))\s*/gm)
 const seen=new Set(),miss=[]
 for(let i=1;i<parts.length;i+=2){
  const num=parts[i],qs=paper().questions.filter(q=>q.number===num)
  if(qs.length!==1||seen.has(num)){miss.push(num);continue}
  const q=qs[0]
  const [a,...s]=parts[i+1].split(/【解析】|(?:^|\n)\s*解析\s*[：:]?/)
  const fields=$('#answers').elements
  if(!fields['a'+q.id].value)fields['a'+q.id].value=a.replace(/^\s*(?:【答案】|答案[：:])/,'').trim()
  if(!fields['s'+q.id].value)fields['s'+q.id].value=s.join('\n').trim()
  seen.add(num)
 }
 $('#matched').textContent='匹配 '+seen.size+' 题，已保留非空内容。'+(miss.length?'请手动核对第 '+miss.join('、')+' 题。':'请逐题检查。')
}
function scores(){
 const qs=paper().questions
 popup('整卷登分',`<p class="sub mb">空白保留为未批。用 Tab 键快速跳到下一题，部分得分自动收进错题本。</p>
 <form id="scores"><div class="scroll"><table><thead><tr><th>题号</th><th>知识点</th><th>满分</th><th>实得分</th><th>快捷录入</th></tr></thead>
 <tbody>${qs.map(q=>`<tr><td>${esc(q.number)}</td><td>${esc(q.tags.join(' / '))}</td><td>${q.max_score}</td><td>${input(q.id,q.score,'number',`min="0" step="any" max="${q.max_score}" placeholder="未批"`)}</td><td><div class="row">${btn('score','满分','small picked',q.max_score)+btn('score','零分','small',0)}</div></td></tr>`).join('')}</tbody></table></div>
 <div class="row mt"><button class="primary">保存分数</button>${btn('full','未填项全部记满分')}</div></form>`,true)
 $$('#scores button[type=button]').forEach(b=>b.tabIndex=-1)
}
function redo(id){
 const q=all.find(q=>q.id===id)
 popup('复做第 '+q.number+' 题',`<div class="sub mb">${esc(q.p.title)}　·　请在纸上作答，再展开解析。</div>${bodyQ(q)}
 <details class="separate"><summary>核对答案与解析</summary><div class="pre mt">${esc(q.answer||'暂无答案')}\n${esc(q.solution||'暂无详细解析')}</div></details>
 <form class="stack separate" id="redo">${input('qid',id,'hidden')+fld('本次复做',select('result',[['','请选择结果'],'独立做对','提示后做对','仍然失分'],'','required'))+fld('卡在哪一步',input('note','','text','placeholder="选填"'))}<button class="primary">记录结果</button></form>
 <div class="separate"><div class="split"><h3>历史记录</h3>${q.attempts.length?btn('undo','撤销上一次','link',id):''}</div>
 ${q.attempts.map(t=>`<p class="line">${t.date}　${esc(t.result)}　${esc(t.note)}</p>`).join('')||'<p class="sub">尚未复做</p>'}</div>`)
}
function bodyQ(q){
 return q.box?`<img loading="lazy" class="snippet" src="${endpoint('asset',{id:q.p.id,qid:q.id,v:q.p.version})}" alt="第 ${esc(q.number)} 题截图">`:`<p class="pre">${esc(q.text)}</p>`
}
function filterQs(){
 const f=filters
 return all.filter(q=>(!f.sub||q.p.subject===f.sub)&&(!f.kind||q.kind===f.kind)&&(!f.start||q.p.date>=f.start)&&(!f.paper||q.p.id===f.paper)&&(!f.tag||q.tags.includes(f.tag)||(f.tag==='未标知识点'&&!q.tags.length))&&
 (current!=='wrong'||wrong(q))&&(!f.status||({todo:needs(q),again:last(q)==='独立做对',pending:!done(q),bad:wrong(q),good:done(q)&&!wrong(q),repeat:q.attempts.some(t=>t.result!=='独立做对')})[f.status])&&
 (!f.search||f.search.trim().split(/\s+/).every(s=>[q.p.title,q.text,q.cause,...q.tags].join(' ').toLowerCase().includes(s.toLowerCase()))))
}
function phrase(){
 let t=$('[name=phrase]').value.trim(),s=t, start='',d=new Date(state.today+'T12:00:00')
 const m=t.match(/(?:近|最近|过去)([一二两三四五六七八九十\d]+)(?:个)?(月|天|周|年)/)
 if(m){
  const n=Number(m[1])||'零一二三四五六七八九十'.indexOf(m[1].replace('两','二'))
  if(m[2]==='月'){const day=d.getDate();d.setDate(1);d.setMonth(d.getMonth()-n);d.setDate(Math.min(day,new Date(d.getFullYear(),d.getMonth()+1,0).getDate()))}
  else if(m[2]==='年')d.setFullYear(d.getFullYear()-n)
  else d.setDate(d.getDate()-n*(m[2]==='周'?7:1))
  start=[d.getFullYear(),String(d.getMonth()+1).padStart(2,'0'),String(d.getDate()).padStart(2,'0')].join('-')
  s=s.replace(m[0],'')
 }
 const sub=subjects().find(a=>t.includes(a))||'',kind=kinds.find(a=>t.includes(a))||''
 s=s.replace(sub,'').replace(kind,'').replace(/专项练习册|错题本|错题|失分题|练习册|生成|整理成|帮我|所有|全部|练习|一份|一本|导出|已经|已有|未掌握|待复做|数学|做错|关于|试卷|[的把将我请给出，。！ ]/g,'')
 const tag=all.some(q=>q.tags.includes(s))?s:''
 go('wrong',{sub,kind,start,tag,search:tag?'':s,status:/未掌握|待复做/.test(t)?'todo':''})
}
function bank(){
 const bad=current==='wrong',f=filters,qs=filterQs(),tags=[...new Set(all.flatMap(q=>q.tags.length?q.tags:['未标知识点']))]
 return head(bad?'错题本':'全部题目',bad?'包含部分失分，独立复做成功后仍保留初次记录。':'按试卷、题型或知识点检索，每一道题都保留出处。',btn('practice','生成专项练习')+btn('nav','组卷台（'+selected.size+'）','primary','book'))+
 `<form class="card mb" id="filter"><div class="row mb">${input('search',f.search,'search','class="grow" placeholder="题干、卷名、错因或考点"')+select('sub',[['','全部学科'],...subjects()],f.sub)+select('kind',[['','全部题型'],...kinds],f.kind)+select('tag',[['','全部知识点'],...tags],f.tag)}</div>
 <div class="row">${select('paper',[['','全部试卷'],...state.papers.map(p=>[p.id,p.title])],f.paper,'style="max-width:220px"')+select('status',[['','全部状态'],...(bad?[['todo','待独立复做'],['again','已独立做对'],['repeat','曾反复失分或用提示']]:[['pending','未批'],['bad','失分题'],['good','满分题']])],f.status)}
 起始日期 ${input('start',f.start,'date')}<button class="primary push">查询</button>${btn('clearfilter','重置','link')}</div></form>
 <div class="card"><div class="bar"><h2>共 ${qs.length} 题</h2><div class="row">${btn('selectall','全部加入','small')+btn('make','用结果组卷','small primary')}</div></div>
 ${qs.slice(0,limit).map(q=>qrow(q)).join('')||empty('book','没有匹配的题目','核对知识点和日期，并确认已填写实际得分。',btn('nav','查看试卷库','picked','home'))}
 ${qs.length>limit?btn('more','查看更多','mt'):''}</div>`
}
function qrow(q,bookmode=false,i=0){
 return `<div class="qrow line">${bookmode?`<b>${i+1}.</b>`:`<input type="checkbox" aria-label="选入第${esc(q.number)}题" data-check="${q.id}" ${selected.has(q.id)?'checked':''}>`}
 <article><div class="row">${status(q)}<small>${q.kind} · 难度 ${q.difficulty}　${esc(q.p.title)} · ${q.page?'第 '+q.page+' 页 · ':''}第 ${esc(q.number)} 题</small>
 ${last(q)?`<span class="stamp gray">${esc(last(q))}</span>`:''}</div>
 ${bookmode||!q.text?bodyQ(q):`<p class="qtext">${esc(q.text)}</p>`}
 <div class="row mt">${labels(q)}${!bookmode&&q.cause?`<small>错因　${esc(q.cause)}</small>`:''}
 ${bookmode?`<small>留白 ${q.blank?q.blank+' cm':'自动'} · ${q.solution?'有解析':'缺解析'}</small>`:''}
 <div class="row push">${btn('original','原题与解析','small',q.id)}${bookmode?btn('pick','移除','small',q.id):btn('redo','复做','small picked',q.id)}</div></div></article></div>`
}


function insight(){
 const sub=subjects().includes(insSub)?insSub:subjects()[0]||'数学'
 const qs=all.filter(q=>q.p.subject===sub&&done(q)),bad=qs.filter(wrong)
 const loss=qs=>sum(qs,q=>q.max_score-q.score)
 const recent=state.papers.filter(p=>p.subject===sub&&p.questions.some(done)).slice(0,3)
 const groups=new Map(), causes=new Map()
 for(const q of qs){
  for(const t of q.tags.length?q.tags:['未标知识点']){
   if(!groups.has(t))groups.set(t,[])
   groups.get(t).push(q)
  }
  if(wrong(q))causes.set(q.cause||'未填错因',(causes.get(q.cause||'未填错因')||0)+1)
 }
 let rows=[...groups].map(([t,items])=>{
  const b=items.filter(wrong),rep=b.filter(q=>q.attempts.some(a=>a.result!=='独立做对'))
  const fresh=items.filter(q=>['自编变式','AI 自编'].includes(q.p.origin)),r=items.filter(q=>recent.includes(q.p))
  return {t,items,b,rep,loss:loss(items),fresh,r,rate:Math.round(100*loss(items)/sum(items,q=>q.max_score))}
 }).sort((a,b)=>b.loss-a.loss||b.rep.length-a.rep.length)
 const target=rows.find(r=>r.loss&&r.t!=='未标知识点'&&r.t!=='圆锥曲线')||rows.find(r=>r.loss)
 const ratio=a=>a.length?a.filter(wrong).length+' / '+a.length:'—'
 return head('学情分析','只统计已登分题目，按初次失分从多到少排列。多标签题会出现在多行，不跨行相加。',select('insSub',subjects(),sub))+
 `<div class="stats">${stat('paper','',qs.length,'已批题数')+stat('chart','rose',loss(qs),'累计失分')+stat('mark','amber',bad.filter(needs).length,'待独立复做')+stat('check','blue',bad.filter(q=>last(q)==='独立做对').length,'原题独立做对')}</div>`+
 (!qs.length?`<div class="card">${empty('chart','还没有这科的得分记录','先给一张试卷登分，看看分数丢在哪些步骤。',btn('nav','去登分','picked','home'))}</div>`:
 `<div class="grid mb"><section class="card"><h2>${target?'建议先复盘 · '+esc(target.t):'已批题目暂未失分'}</h2>
 ${target?`<p class="mt">已批 ${target.items.length} 题，失分 ${target.b.length} 题，共丢 ${target.loss} 分。${target.rep.length} 题复做时仍失分或依赖提示。</p>
 <p class="sub">${target.items.length<3?'样本较少，先查看原题和错因。':'先重做原题，隔几天再用新题检验能否独立完成。'}</p>
 <div class="row mt">${btn('weak','查看失分题','primary',target.t)+btn('practice','出同类练习','',target.t)}</div>`:'<p class="sub">继续用新题验证掌握情况。</p>'}</section>
 <section class="card"><h2>失分原因</h2>${[...causes].sort((a,b)=>b[1]-a[1]).slice(0,5).map(([t,n])=>`<div class="line split"><span>${esc(t)}</span><small>${n} 题</small></div>`).join('')||'暂无'}</section></div>
 <div class="card"><h2>知识点明细</h2><p class="sub mb">“失分题”按题数计算，“失分率”按分值计算。最近三卷按考试日期选取，新题指生成练习的首次得分。</p>
 <div class="scroll"><table><thead><tr><th>考点</th><th>失分题 / 已批</th><th>失分值</th><th>失分率</th><th>最近三卷失分题</th><th>复做遇阻</th><th>新题失分题</th><th></th></tr></thead>
 <tbody>${rows.map(r=>`<tr><td>${esc(r.t)}</td><td>${ratio(r.items)}</td><td>${r.loss}</td><td>${r.rate}%<div class="meter"><i style="width:${r.rate}%"></i></div></td><td>${ratio(r.r)}</td><td>${r.rep.length}</td><td>${ratio(r.fresh)}</td><td>${r.b.length?btn('weak','重练','small',r.t):'—'}</td></tr>`).join('')}</tbody></table></div></div>`)
}
function ordered(){
 return all.filter(q=>selected.has(q.id)).sort((a,b)=>kinds.indexOf(a.kind)-kinds.indexOf(b.kind)||a.difficulty-b.difficulty)
}
function book(){
 const qs=ordered(),missing=qs.filter(q=>!q.solution).length
 return head('组卷台','按单选、多选、填空、解答分组，组内由易到难。题目只加入一次。',btn('nav','继续选题','','bank')+btn('practice','生成新题','picked'))+
 (!qs.length?`<section class="card">${empty('book','还没有选题','从错题本勾选题目，或直接生成一份圆锥曲线练习。',btn('nav','从错题本选题','primary','wrong'))}</section>`:
 `<div class="grid"><section class="card"><div class="bar"><h2>练习预览 · ${qs.length} 题</h2><div class="row">${btn('dedup','同题去重','small')+btn('clearbook','清空','link small')}</div></div>
 ${qs.map((q,i)=>(q.kind!==qs[i-1]?.kind?`<h3 class="steps">${q.kind}</h3>`:'')+qrow(q,true,i)).join('')}</section>
 <aside class="card sticky"><form id="export" class="stack"><h2>A4 打印设置</h2>
 ${fld('练习册名称',input('title',title,'text','required maxlength=60'))}
 ${tick('answers','卷末附答案与分步解析')+tick('sources','保留原卷与题号出处')+tick('text','优先用可编辑文字代替原图',false)}
 <p class="sub">默认保留原题截图。若有手写批注，请检查题面。文字模式可能丢失图形与公式，请先校对。</p>
 ${missing?`<p class="banner warn">${missing} 题缺少解析。可在原题中补录，或用解题助手生成后核对。</p>`:''}
 <p class="sub">解答题自动留白，可在原题里按厘米修改。下载 PDF 后可核对实际分页。</p>
 <div class="row"><button class="primary" value="pdf">${icon('save')} 下载 PDF</button><button value="docx">下载 Word</button></div></form></aside></div>`)
}
function setBook(qs,t){
 if(!qs.length)return toast('暂无符合条件的题目')
 selected=new Set(qs.map(q=>q.id));title=t;persist();go('book')
}
function dedup(){
 const seen=new Set();let remove=[]
 for(let q of ordered()){
  const k=q.text.normalize('NFKC').replace(/^\s*\d+[.、。]\s*/,'').replace(/\s+/g,'').replace(/([A-D])。/g,'$1.').replace(/\(\)/g,'(').replace(/_{2,}/g,'_').replace(/×轴/g,'x轴')
  if(k.length<10)continue
  if(seen.has(k))remove.push(q);else seen.add(k)
 }
 if(!remove.length)return toast('没有发现相同题干')
 if(confirm('以下题目可能与前题重复，请先核对公式和图片。仅移出组卷台，保留全部档案。\n'+remove.map(q=>q.p.title+' 第 '+q.number+' 题').join('\n'))){
  remove.forEach(q=>selected.delete(q.id));persist();render()
 }
}
function help(){
 popup('拾卷使用说明',`<div class="stack"><h3>1　导入空白卷，另存作答材料</h3><p>优先用文字版 PDF。照片需正对纸面，尽量裁掉桌面。答题卡、参考答案和教师批改作为附件随卷保存。</p>
 <h3>2　校对后集中登分</h3><p>先看题号和框。少题点「框新题」，跨页点「接续题框」。检查分值、题型、难度和知识点。整卷登分时可用 Tab 跳题。</p>
 <h3>3　按失分选题</h3><p>在首页输入“最近三个月圆锥曲线错题”，或在错题本按知识点筛选。组卷台可以输出 A4 文件。每道题的留白在原题中调整。</p>
 <h3>4　重练与补弱</h3><p>用纸笔作答，再点「复做」核对解析并记录结果。首次得分和复做分开。分析页从失分最多的考点中优先推荐具体知识点。</p>
 <h3>5　题目与隐私</h3><p>本机生成的圆锥曲线练习是自编题。可从<a href="https://www.jyeoo.com/math2/ques/search?f=1" target="_blank" rel="noreferrer">菁优网挑选真题 ↗</a>后自行导入。AI 需自行配置或复制提示词，发送前请去掉姓名和考号。</p>
 <p class="banner">本地数据保存在 gaokao/data。定期点「备份」，用法及恢复步骤见文件夹中的使用说明。演示数据独立保存。</p>
 <a class="btn" href="${demo?'/':'/?demo=1'}">${demo?'返回个人空间':'试用示例卷'}</a></div>`)
}
async function assist(a){
 if(dirty)return toast('请先保存题目和作答内容')
 action=a;reply=null
 const {prompt}=await api('action',{op:'prompt',id:pid,qid,action})
 popup(({solve:'解题助手',vary:'生成同考点变式',grade:'分析本题作答'})[a],`<div class="stack">
 <p class="banner">按中国高中课程要求解答。发给模型前，请先去除姓名和考号。模型可能读错公式或误判，请核对后使用。</p>
 <div class="row">${btn('copy','复制提示词','primary')}${question().box?`<a class="btn" download="原题.png" href="${endpoint('asset',{id:pid,qid})}">下载题图</a>`:''}
 ${state.ai?btn('ask','发送到已配置模型','picked'):'<small>当前未配置模型，可手动转贴。</small>'}</div>
 ${fld('复制给聊天助手，有图时另附脱敏题图',area('prompt',prompt,5))}
 ${fld('将助手返回的 JSON 粘贴到这里',area('raw','',5))}
 ${btn('parse','预览结果','primary')}<div id="reply"></div></div>`)
}
async function handleReply(op){
 if(op==='ask'&&!confirm('将把已保存的单题题干、题图、参考信息及相关作答发给配置的模型服务，可能产生费用。确认已脱敏并发送吗？'))return
 const d=await busy('正在处理…',()=>api('action',{op,id:pid,qid,action,raw:$('[name=raw]').value}))
 reply=d.result
 $('#reply').innerHTML=`<div class="steps pre">${esc(JSON.stringify(reply,null,2))}</div>${btn('useReply',action==='vary'?'保存为新练习':'填入校对表，暂不保存','mt picked')}`
 $('#reply').scrollIntoView()
}


async function act(data,p=paper()){
 const r=await api('action',{id:p?.id,version:p?.version,qid,...data})
 await refresh();return r
}
async function click(a,v,b){
 switch(a){
 case 'close':modal.close();break
 case 'nav':go(v);break
 case 'demo':location.href='/?demo=1';break
 case 'help':help();break
 case 'backup':await busy('打包本机试卷与记录…',()=>api('backup',{},true));break
 case 'upload':popup('导入试卷',materials());break
 case 'attach':popup('补充材料',materials(true));break
 case 'manual':popup('手动新建试卷',`<form id="manual" class="stack">${fld('学科',input('subject','数学','text','required'))+fld('卷名',input('title','','text','required'))+fld('考试日期',input('date',state.today,'date','required'))}<button class="primary">开始录题</button></form>`);break
 case 'move':{
  const el=$('[name=原卷]'),files=Array.from(el.files),i=Number(v)
  const dt=new DataTransfer();[files[i],files[i-1]]=[files[i-1],files[i]];files.forEach(f=>dt.items.add(f));el.files=dt.files;showFiles(el);break}
 case 'practice':practice(v||'圆锥曲线');break
 case 'phrase':phrase();break
 case 'review':reviewAt(v);break
 case 'original':{
  const q=all.find(q=>q.id===v);if(q)reviewAt(q.p.id,v);else toast('原卷已移至回收站');break}
 case 'q':if(v&&v!==qid)reviewAt(pid,v);break
 case 'pg':pg=+v;render();break
 case 'prev':case 'next':pg=Math.min(paper().pages.length,Math.max(1,pg+(a==='prev'?-1:1)));render();break
 case 'draw':drawing=drawing===v?'':v;render();break
 case 'newq':case 'newbox':if(guard()){qid='';dirty=false;draft=blank();drawing=a==='newbox'?'main':'';render()}break
 case 'unpart':draft.parts=draft.parts.slice(0,-1);dirty=true;render();break
 case 'restoreq':if(guard()){await act({op:'restoreq'});dirty=false;reviewAt(pid,qid)}break
 case 'delete':if(confirm('将移除本题。可用「撤销删题」恢复。')){await act({op:'delete'});dirty=false;reviewAt(pid)}break
 case 'archive':if(guard()&&confirm('整卷和成绩移到回收站，随时可在试卷库恢复。')){await act({op:a});dirty=false;go('home')}break
 case 'restore':await act({op:a},state.archived.find(p=>p.id===v));render();break
 case 'answers':if(!dirty)answerSheet();else toast('请先保存当前修改');break
 case 'readkey':{
  const r=await busy('读取参考答案…',()=>api('action',{op:'read_key',id:pid}))
  $('#answers [name=paste]').value=r.text;$('#matched').textContent='PDF 可能丢掉指数、根号和负号。请核对后再匹配题号。';break}
 case 'match':matchAnswers();break
 case 'scores':if(!dirty)scores();else toast('请先保存当前修改');break
 case 'score':b.closest('tr').querySelector('input').value=v;break
 case 'full':if(confirm('确认所有未填项均答对？'))$$('#scores input').forEach(e=>{if(!e.value)e.value=e.max});break
 case 'redo':if(dirty)return toast('请先保存当前修改');redo(v);break
 case 'undo':{const q=all.find(q=>q.id===v);await act({op:a,qid:v},q.p);draft=null;render();redo(v);break}
 case 'tag':go('bank',{tag:v});break
 case 'weak':go('wrong',{sub:$('[name=insSub]').value,tag:v});break
 case 'pick':if(selected.has(v))selected.delete(v);else selected.add(v);persist();render();break
 case 'selectall':filterQs().forEach(q=>selected.add(q.id));persist();render();toast('已加入组卷台');break
 case 'addpaper':if(!guard())return;dirty=false;paper().questions.forEach(q=>selected.add(q.id));title=paper().title;persist();go('book');break
 case 'make':setBook(filterQs(),(filters.tag||filters.search||filters.sub||'我的')+' · '+(current==='wrong'?'错题重练':'专题练习'));break
 case 'clearbook':if(confirm('清空本次选择？题库记录会保留。')){selected.clear();persist();render()}break
 case 'dedup':dedup();break
 case 'clearfilter':go(current);break
 case 'more':limit+=40;render();break
 case 'assist':await assist(v);break
 case 'copy':{const el=$('[name=prompt]');el.select();try{await navigator.clipboard.writeText(el.value);b.textContent='已复制'}catch{b.textContent='请按 Ctrl+C 复制'}break}
 case 'ask':case 'parse':await handleReply(a);break
 case 'useReply':
  if(action==='vary'){
   const r=await act({op:'variant',item:reply});reviewAt(r.id)
  }else{
   if(action==='solve'){
    for(const k of ['answer','solution','tags','difficulty'])if(reply[k]!=null)draft[k]=reply[k]
   }else{
    if(reply.score!=null)draft.score=reply.score
    draft.cause=[reply.cause,reply.feedback].filter(Boolean).join(' · ')
   }
   dirty=true;modal.close();render();toast('请核对后保存')
  }
  break
 }
}
function showFiles(el){
 $('#files').innerHTML=Array.from(el.files).map((f,i)=>`<div class="row line"><span>${i+1}　${esc(f.name)}</span>${i?btn('move','上移','small',i):''}</div>`).join('')
 if(!$('#import [name=title]').value&&el.files.length)$('#import [name=title]').value=el.files[0].name.replace(/\.[^.]+$/,'')
}
async function submit(e){
 const f=e.target,values=formData('#'+f.id)
 switch(f.id){
 case 'import':{
  const data=new FormData(f),adding=data.has('id')
  const r=await busy(adding?'保存材料…':'正在本机识别试卷，扫描件可能需要几分钟…',()=>api('upload',data))
  await refresh();modal.close()
  if(adding){render();toast('附件已保存')}else reviewAt(r.id)
  break}
 case 'manual':{const r=await act({...values,op:'manual'});reviewAt(r.id);break}
 case 'practice':{
  if(!guard())return
  const r=await act({...values,op:'practice'});dirty=false;const p=state.papers.find(p=>p.id===r.id)
  setBook(p.questions,p.title);break}
 case 'filter':filters=values;limit=40;render();break
 case 'edit':{
  const old=paper().questions.map(q=>q.id)
  const q={...draft,...values,reviewed:true};delete q.p
  await act({op:qid?'edit':'add',q})
  const qs=paper().questions
  qid=qid||qs.find(q=>!old.includes(q.id)).id
  const next=qs[qs.findIndex(q=>q.id===qid)+1]
  dirty=false;reviewAt(pid,e.submitter?.name==='next'&&next?next.id:qid);toast('已保存');break}
 case 'answers':{
  const answers=Object.fromEntries(paper().questions.map(q=>[q.id,{answer:values['a'+q.id],solution:values['s'+q.id]}]))
  await act({op:'answers',answers});draft=null;modal.close();render();toast('参考答案已更新');break}
 case 'scores':await act({op:'scores',scores:values});draft=null;modal.close();render();toast('得分已更新');break
 case 'redo':{const q=all.find(q=>q.id===values.qid)
  await act({op:'retry',...values},q.p);draft=null;modal.close();render();toast('已记录本次复做');break}
 case 'export':await busy('正在排版练习册…',()=>api('export',{...values,ids:ordered().map(q=>q.id),format:e.submitter.value},true));break
 }
}
document.addEventListener('click',e=>{
 const b=e.target.closest('[data-act]');if(!b)return
 e.preventDefault();click(b.dataset.act,b.dataset.val,b).catch(fail)
})
document.addEventListener('submit',e=>{
 e.preventDefault();if(e.target.dataset.wait)return
 e.target.dataset.wait='1';submit(e).catch(fail).finally(()=>delete e.target.dataset.wait)
})
document.addEventListener('input',e=>{
 const t=e.target
 if(t.closest('#edit')){draft[t.name]=t.name==='tags'?t.value.split(/[,，、;\s；]+/):t.value;dirty=true}
 if(t.closest('#export')&&t.name==='title'){title=t.value;persist()}
})
document.addEventListener('change',e=>{
 const t=e.target
 if(t.name==='原卷')showFiles(t)
 if(t.name==='pg'){pg=+t.value;render()}
 if(t.name==='homeSub'){homeSub=t.value;render()}
 if(t.name==='insSub'){insSub=t.value;render()}
 if(t.dataset.check){if(t.checked)selected.add(t.dataset.check);else selected.delete(t.dataset.check);persist();drawNavigation();const b=$('#main [data-act=nav][data-val=book]');if(b)b.textContent='组卷台（'+selected.size+'）'}
 if(t.closest('#filter')&&t.type!=='search'){filters=formData('#filter');limit=40;render()}
})
window.addEventListener('beforeunload',e=>{if(dirty){e.preventDefault();e.returnValue=''}})
refresh().then(render).catch(e=>{$('#main').textContent='打开失败，请确认启动窗口仍在运行。'+e.message;console.error(e)})
