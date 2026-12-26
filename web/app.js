'use strict'
const $=s=>document.querySelector(s), $$=s=>[...document.querySelectorAll(s)]
const esc=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))
const demo=new URLSearchParams(location.search).get('demo')==='1', ns=demo?'demo':'own'
let kinds=[], core=[]
const dbKey='sj-book-'+ns,booksKey=dbKey+'-by-subject'
const stickerKey=dbKey+'-stickers'
let state,all=[],current='home',pid='',qid='',pg=1,drawing='',draft,dirty=false,limit=40
let filters={},noticeTimer,homeSub='',insSub='',reply,action='solve'
let books=new Map(),bookSub='',questionById=new Map()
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
const head=(h,s,b='',sticker=false)=>`<div class="bar"><div class="page-title">${sticker?stickerButton():''}<div><h1>${esc(h)}</h1><p class="sub">${esc(s)}</p></div></div><div class="row">${b}</div></div>`
const labels=q=>q.tags.map(t=>btn('tag',esc(t),'tag',t)).join(' ')
const formData=s=>Object.fromEntries(new FormData($(s)))
const paper=()=>state.papers.find(p=>p.id===pid), question=()=>all.find(q=>q.id===qid)
const wrong=q=>q.score!=null && q.score<q.max_score, done=q=>q.score!=null
const last=q=>q.attempts.at(-1)?.result, needs=q=>wrong(q)&&last(q)!=='独立做对'
const subjects=()=>[...new Set([...core,...state.papers.map(p=>p.subject)])]
const profile=s=>Object.hasOwn(state.catalog,s)?state.catalog[s]:null
const scope=()=>current==='book'?bookSub:current==='insight'?insSub:current==='home'?homeSub:current==='review'?paper()?.subject||'':filters.sub||''
function subjectField(){
 const value=scope()||localStorage.getItem(dbKey+'-subject')||''
 return fld('学科',select('subject',[['','请选择学科'],...subjects(),['__custom','其他学科…']],value,'required'))+
 '<div hidden class="custom">'+fld('填写学科',input('customSubject','','text','maxlength="18" disabled'))+'</div>'
}
function chosenSubject(values){
 const sub=values.subject==='__custom'?values.customSubject.trim():values.subject
 if(!sub||sub==='__custom')throw Error('请选择学科或填写学科名称')
 return sub
}
const sum=(arr,fn)=>Math.round(arr.reduce((n,q)=>n+fn(q),0)*100)/100
const status=q=>`<span class="stamp ${!done(q)?'gray':wrong(q)?'orange':''}">${!done(q)?'未批':q.score+'/'+q.max_score+' 分'}</span>`
const modal=$('#dialog')
function popup(h,body,wide=false){
 modal.className=wide?'wide':''
 modal.setAttribute('aria-labelledby','dialog-title')
 modal.innerHTML=`<div class="bar"><h2 id="dialog-title">${esc(h)}</h2>${btn('close','关闭 ×','link')}</div>${body}`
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
 kinds=state.kinds;core=Object.keys(state.catalog)
 all=state.papers.flatMap(p=>p.questions.map(q=>({...q,p})))
 questionById=new Map(all.map(q=>[q.id,q]))
 loadBooks()
}
const freshBook=sub=>({ids:new Set(),title:sub+' · 专项重练',named:false,answers:true,sources:true,text:false})
function loadBooks(){
 const subs=subjects(),saved=JSON.parse(localStorage.getItem(booksKey)||'null')
 books=new Map(subs.map(sub=>[sub,freshBook(sub)]))
 if(saved){
  for(const [sub,data] of saved.books){
   if(!books.has(sub))continue
   const ids=new Set(data.ids.filter(id=>questionById.get(id)?.p.subject===sub))
   if(ids.size)books.set(sub,{...freshBook(sub),...data,ids})
  }
 }else{
  // 旧版只有一份选题。按题目真实归属拆分，原存储留给旧版使用。
  for(const id of JSON.parse(localStorage.getItem(dbKey)||'[]')){
   const q=questionById.get(id)
   if(q)books.get(q.p.subject).ids.add(id)
  }
  const title=localStorage.getItem(dbKey+'-title'),named=localStorage.getItem(dbKey+'-named')==='yes'
  const used=[...books].filter(([,b])=>b.ids.size)
  if(title&&(named||used.length===1&&!title.endsWith(' · 综合重练')))for(const [sub,b] of used){
   b.title=(used.length===1?title:sub+' · '+title).slice(0,60)
   b.named=named
  }
 }
 bookSub=books.has(saved?.active)?saved.active:subs.find(s=>books.get(s).ids.size)||subs[0]
 persist()
}
function persist(){
 // 新版可能先在空目录启动，等原档案复制过来再保存分科选题。
 if(!state.papers.length&&!state.archived.length)return
 const rows=[]
 for(const [sub,b] of books){
  if(b.ids.size)rows.push([sub,{...b,ids:[...b.ids]}])
  else books.set(sub,freshBook(sub))
 }
 localStorage.setItem(booksKey,JSON.stringify({active:bookSub,books:rows}))
}
// 贴纸选择独立于选题。清空练习册时仍保留，浏览器只存图片编号和打印偏好。
let stickerDraft,stickerSub=''
// 这里只存原作信息。贴纸图片始终从本机读取。
const castoria=[
 {id:'pixiv-93854804',name:'蓝帽微笑',artist:'SeNA'},
 {id:'pixiv-98895919',name:'踏浪',artist:'しょうぶ'},
 {id:'pixiv-84169156',name:'星光法杖',artist:'SunTail'},
 {id:'pixiv-106117942',name:'泡面计时',artist:'あすねこ'},
 {id:'pixiv-110375823',name:'夏日白帽',artist:'彩雲'},
 {id:'pixiv-83803953',name:'旅途启程',artist:'SunTail'},
 {id:'pixiv-133659281',name:'粉色礼裙',artist:'彩雲'}
]
function originalLink(work,label){
 return `<a href="https://www.pixiv.net/artworks/${work.id.slice(6)}" target="_blank" rel="noopener noreferrer" title="在 Pixiv 查看 ${esc(work.artist)} 的原作">${esc(label)} ↗</a>`
}
function stickerSettings(){
 return new Map(JSON.parse(localStorage.getItem(stickerKey)||'[]'))
}
function stickerFor(sub,settings=stickerSettings()){
 const {id,print}=settings.get(sub)??{id:'read',print:true}
 const find=key=>state.stickers?.find(s=>s.id===key)
 // 兼容旧版三款贴纸和各科的打印偏好，保留明确选择的「不使用」。
 const old=['read','cheer','magic'].indexOf(id)
 const item=old<0?find(id):find(castoria[old].id)||find(['cat','rabbit','fox'][old])
 return {item,print}
}
function stickerImage(item){
 return `<img alt="" src="${esc(endpoint('sticker',{id:item.id}))}" loading="lazy">`
}
function stickerSubject(){
 return scope()||(books.has(stickerSub)?stickerSub:bookSub)
}
function stickerButton(){
 const sub=stickerSubject(),{item}=stickerFor(sub)
 const label=scope()?(item?'换贴纸':'添加贴纸'):'分科贴纸'
 const desc=sub+' · '+(item?item.name:'无贴纸')+'，'+label
 return `<button type="button" class="sticker-open" data-act="stickers" aria-haspopup="dialog" aria-label="${esc(desc)}" title="${esc(desc)}">
 ${item?stickerImage(item):icon('plus')}<span>${label}</span></button>`
}
function stickerPrintControl(){
 const {item,print}=stickerFor(bookSub)
 return item?tick('printSticker','首页打印贴纸',print):''
}
function updateSticker(){
 // 保留用户在搜索框中尚未提交的文字。
 const button=$('#main .sticker-open'),control=$('#export .sticker-print')
 if(button)button.outerHTML=stickerButton()
 if(control)control.innerHTML=stickerPrintControl()
}
function openStickers(){
 stickerDraft=stickerSettings()
 const sub=stickerSubject()
 popup('错题本贴纸',`<form id="stickerPicker" class="stack">
 <div class="row">${scope()?input('stickerSub',sub,'hidden')+`<strong>${esc(sub)}</strong>`:select('stickerSub',subjects(),sub,'aria-label="设置贴纸的学科"')}<small>每科可以选不同的贴纸。</small></div>
 <div id="stickerGallery" role="group" aria-label="选择贴纸"></div>
 <div class="split"><label class="btn small sticker-upload">${icon('plus')}添加图片<input type="file" name="file" accept="image/png,image/jpeg,image/webp" aria-describedby="stickerHelp"></label>
 <small id="stickerHelp">PNG、JPG、WebP 静态图，<span>上限 8 MB、1600 万像素</span><br>选图即存入本机，保存设置后用于这一科。</small></div>
 <div class="split separate">${tick('stickerPrint','在练习册首页打印贴纸')}
 <button class="primary" type="submit">保存设置</button></div></form>`)
 drawStickers()
}
function drawStickers(){
 const form=$('#stickerPicker'),sub=form.elements.stickerSub.value
 const {item,print}=stickerFor(sub,stickerDraft),items=state.stickers||[]
 const card=({id,name,builtin,artist})=>`<div class="sticker-cell">
 <label><input type="radio" name="sticker" value="${esc(id)}" ${id===(item?.id||'')?'checked':''}>
 <span class="sticker-frame">${id?stickerImage({id}):'<span class="sticker-none"></span>'}<span title="${esc(name)}">${esc(name)}</span></span></label>
 ${artist?originalLink({id,artist},artist):''}
 ${builtin?'':`<button type="button" data-act="deleteSticker" data-val="${esc(id)}" aria-label="删除贴纸 ${esc(name)}" title="删除贴纸">×</button>`}</div>`
 const installed=castoria.filter(work=>items.some(s=>s.id===work.id))
 const mine=items.filter(s=>!s.builtin&&!installed.some(work=>work.id===s.id))
 const none={id:'',name:'不使用',builtin:true}
 const animals=items.filter(s=>s.builtin)
 const section=(title,group)=>group.length?`<h3>${title}</h3><div class="sticker-grid">${group.map(card).join('')}</div>`:''
 $('#stickerGallery').innerHTML=
  (installed.length?section('术呆 · 阿尔托莉雅·卡斯特 <small>点画师名看原作</small>',[...installed,none]):'')+
  (installed.length?`<details class="sticker-animals" ${item?.builtin?'open':''}><summary>小动物 · 小猫、小兔、狐狸</summary><div class="sticker-grid">${animals.map(card).join('')}</div></details>`:section('小动物',[...animals,none]))+
  section('我的贴纸',mine)+
  (installed.length===castoria.length?'':`<details class="sticker-sources"><summary>去 Pixiv 看术呆原作</summary>
  <p>可用「添加图片」导入你有权使用的作品。分享练习册前，请确认画师允许转载。</p>
  <div>${castoria.map(work=>originalLink(work,work.name+' · '+work.artist)).join('')}</div></details>`)
 form.elements.stickerPrint.checked=!!item&&print
 form.elements.stickerPrint.disabled=!item
}
async function uploadSticker(field){
 const file=field.files[0],form=field.form
 if(!file)return
 field.value=''
 if(file.size>8*1024*1024)throw Error('请选择不超过 8 MB 的图片')
 const data=new FormData()
 data.append('file',file)
 const item=await busy('正在添加贴纸…',()=>api('sticker',data))
 state.stickers=[item,...state.stickers.filter(s=>s.id!==item.id)]
 if(!modal.open||!form.isConnected)return
 const sub=form.elements.stickerSub.value
 stickerDraft.set(sub,{id:item.id,print:stickerFor(sub,stickerDraft).print})
 drawStickers()
 $('#stickerPicker input:checked[type=radio]').focus()
}
async function deleteSticker(id){
 const item=state.stickers.find(s=>s.id===id),form=$('#stickerPicker')
 if(!item||item.builtin||!confirm('删除“'+item.name+'”？所有选用它的学科会改为不使用贴纸，已导出的文件不受影响。'))return
 await busy('正在删除贴纸…',()=>api('sticker-delete',{id}))
 const saved=stickerSettings()
 for(const choices of [saved,stickerDraft]){
  for(const sub of new Set([...subjects(),...choices.keys()])){
   const choice=stickerFor(sub,choices)
   if(choice.item?.id===id)choices.set(sub,{id:'',print:choice.print})
  }
 }
 state.stickers=state.stickers.filter(s=>s.id!==id)
 localStorage.setItem(stickerKey,JSON.stringify([...saved]))
 updateSticker()
 if(modal.open&&form.isConnected){
  drawStickers()
  $('#stickerPicker input:checked[type=radio]').focus()
 }
}
function pickQuestion(id,checked){
 const sub=questionById.get(id).p.subject,b=books.get(sub)
 if(checked??!b.ids.has(id)){
  if(b.ids.size&&!b.named)b.title=freshBook(sub).title
  b.ids.add(id);bookSub=sub
 }
 else b.ids.delete(id)
 persist()
}
function bookCount(){
 const b=books.get(scope())
 if(b)return b.ids.size?b.ids.size+'题':''
 const n=[...books.values()].filter(b=>b.ids.size).length
 return n?n+'科':''
}
function bookLabel(){
 const count=bookCount()
 return '组卷台'+(count?'（'+count+'）':'')
}
function drawNavigation(){
 const count=bookCount()
 $('#top').innerHTML=`<a class="logo" href="${demo?'/?demo=1':'/'}"><svg viewBox="0 0 40 40"><rect width="40" height="40" rx="12" fill="#126853"/><path d="M11 11l16-3 3 21-16 3z" fill="#f6cc78"/><rect x="9" y="10" width="19" height="21" rx="2" fill="white"/><path d="M13 16h11m-11 5h7m-7 5h4" stroke="#176552" stroke-width="2"/></svg>拾卷</a>
 <nav>${[['home','试卷库'],['bank','题库'],['wrong','错题本'],['insight','学情分析'],['book','组卷台']].map(([a,t])=>btn('nav',t+(a==='book'&&count?` <b>${count}</b>`:''),current===a||a==='home'&&current==='review'?'active':'',a)).join('')}</nav>
 <div class="actions">${btn('help','使用说明','link')}${btn('backup',icon('save')+' 备份','small')}</div>`
}
function guard(){return !dirty||confirm('本题有未保存的修改，确定放弃吗？')}
function go(view,extra={}){
 if(!guard())return
 if(view==='book'&&books.has(extra.sub)){bookSub=extra.sub;persist()}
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
 return `<svg class="art" viewBox="0 0 430 220" aria-hidden="true">
 <g fill="none" stroke="#9ccfb9" opacity=".28"><circle cx="268" cy="145" r="192"/><circle cx="268" cy="145" r="149"/><circle cx="268" cy="145" r="106"/></g>
 <g transform="translate(78,45) rotate(-8 135 90)"><rect width="276" height="183" rx="9" fill="#90bfac"/><rect x="6" y="-6" width="263" height="178" rx="6" fill="#d1e2ce"/>
 <path d="M11 -12Q70 -18 137 5Q202 -16 265 -12V163Q201 157 137 175Q74 155 11 163Z" fill="#fffcef"/>
 <g stroke="#bed4c8" fill="none" stroke-width="2"><path d="M137 6V172M32 72H113M32 85H113M32 98H93M32 125H113M32 138H86M157 117H245M157 131H228"/></g>
 <text x="30" y="43" font-size="19" font-weight="bold" fill="#265a4e">复习笔记</text>
 <g transform="translate(201 52)" stroke="#2c7765" stroke-width="2" fill="none"><ellipse rx="48" ry="16"/><ellipse rx="48" ry="16" transform="rotate(60)"/><ellipse rx="48" ry="16" transform="rotate(-60)"/><circle r="5" fill="#e9ac4c" stroke="none"/></g>
 <path d="M149 -1L164 -5V40L156 33L149 41Z" fill="#eeae55"/></g>
 <g transform="translate(373 58) rotate(21)"><rect width="13" height="136" rx="4" fill="#f7c568"/><path d="M0 130h13l-6 24z" fill="#ffe6ac"/><path d="M4 145h6l-3 9z" fill="#243d34"/><path d="M0 17h13" stroke="#204b42" stroke-width="5"/></g></svg>`
}
function subjectBar(){
 return `<div class="subjects" role="group" aria-label="按学科查看试卷">${core.map((sub,i)=>{
  const papers=state.papers.filter(p=>p.subject===sub),n=papers.flatMap(p=>p.questions).filter(needs).length
  return `<button data-act="subject" data-val="${sub}" aria-pressed="${homeSub===sub}" class="subject s${i}"><span><strong>${sub}</strong><small>${papers.length} 份</small></span><span>${n?'待复做 '+n+' 题':papers.length?'暂无待复做':'还没导入'}</span></button>`
 }).join('')}</div>`
}
function home(){
 const papers=state.papers.filter(p=>!homeSub||homeSub===p.subject)
 const qs=all.filter(q=>!homeSub||q.p.subject===homeSub)
 const next=qs.filter(needs)
 const example=next.find(q=>q.tags.length)
 const phrase=example?`${example.p.subject} ${example.tags[0]} 待复做错题`:(homeSub||'全部')+'错题'
 return `<section class="hero"><article><div class="over">高考备考　/　语数英 · 物化生</div><h1>${homeSub?esc(homeSub)+'复习':all.length?'从失分的那一步，重新练起。':'六科试卷，分科练习。'}</h1>
 <p>${next.length?'还有 '+next.length+' 道失分题待独立复做。选出原题，或换一组新题试试。':'按考点找回不同卷子里的错题，每科单独整理成册。'}</p>
 <div class="row">${btn('upload',icon('plus')+' 导入试卷','gold')}${btn('practice','生成专项练习','outline')}${next.length?btn('todo','复做错题 '+icon('right'),'outline'):!demo?btn('demo','试用示例卷','outline'):''}</div></article>${art()}</section>
 ${subjectBar()}
 <div class="grid"><section class="card"><div class="bar"><h2>${esc(homeSub||'我的试卷')} <small>${papers.length} 份 · ${qs.length} 题</small></h2><div class="row">${select('homeSub',[['','全部学科'],...subjects()],homeSub,'aria-label="试卷学科"')}${btn('manual','手动录入','small')}</div></div>
 ${papers.map(p=>paperRow(p)).join('')||empty('folder','还没有'+esc(homeSub)+'试卷','导入 PDF、扫描图片或手机照片，按考试日期归档。',btn('upload','选择试卷','picked'))}
 ${state.archived.length?`<details class="separate"><summary>回收站（${state.archived.length}）</summary>${state.archived.map(p=>`<div class="line split">${esc(p.subject)} · ${esc(p.title)}${btn('restore','恢复','small',p.id)}</div>`).join('')}</details>`:''}</section>
 <aside class="stack"><section class="card quick"><div class="bar"><h2>快速组卷</h2><span class="stamp">本地筛题</span></div>
 ${area('phrase',phrase,2,'例如 最近三周物理电场错题')}<p class="sub">可输入时间、学科、考点和题型，筛选后再打印。</p><div class="row">${btn('phrase','筛选错题 '+icon('right'),'primary')}</div></section>
 <section class="card"><h2>${esc(homeSub||'六科')}复盘</h2><p class="sub mb">已批 ${qs.filter(done).length} 题，累计失分 ${qs.filter(wrong).length} 题。按考点看失分，或直接去补练。</p>
 <div class="row">${btn('analyze','查看学情','picked',homeSub)}${btn('practice','补练新题','small')}</div></section>
 ${!demo?'<a href="/?demo=1">打开六科演示空间 →</a>':''}</aside></div>`
}
function paperRow(p){
 let qs=p.questions,bad=qs.filter(wrong).length,c=qs.filter(done).length
 return `<div class="line listitem">${tile('paper',p.origin==='原卷'?'':'blue')}<article>${btn('review',esc(p.title),'list-title',p.id)}
 <div class="source">${esc(p.subject)}　·　${p.date}　·　${p.origin}　·　${qs.length} 题</div></article>
 <div class="status">${bad?`<span class="stamp orange">失分 ${bad} 题</span>`:`<span class="tag">已批 ${c} 题</span>`}</div>${btn('review','查看 '+icon('right'),'link small',p.id)}</div>`
}
function materials(adding=false){
 let fields=['答题卡','参考答案','教师批改'].map(a=>fld(a+'（可选）',input(a,'','file','multiple accept="image/*,.pdf"'))).join('')
 return `<form id="import" class="stack">${adding?input('id',pid,'hidden')+input('version',paper().version,'hidden'):`<div class="two tight">${subjectField()+fld('考试日期',input('date',state.today,'date','required'))}</div>
 ${fld('试卷名称',input('title','','text','placeholder="例如  十二月市一模" required maxlength="80"'))}
 <div class="drop">${fld('原卷 · 优先使用清晰的空白卷',input('原卷','','file','multiple required accept=".pdf,image/*"'))}
 <p class="sub">PDF 或多张图片。可调整页序，合计上限 180 MB。</p><div id="files"></div></div>
 ${tick('ocr','扫描件使用本机文字识别，可能需要几分钟')}`}
 ${adding?fields:`<details><summary>添加答题卡、参考答案或教师批改</summary><section class="stack mt">${fields}</section></details>`}
 <p class="banner">附件仅归档，分数请按实际批改结果录入。按所选学科识别考点。请核对题号、共用材料、实验图和跨页内容。</p>
 <button class="primary">${adding?'保存附件':'导入并识别'}</button></form>`
}
function practice(topic='',subject=scope()){
 const sub=profile(subject)?subject:''
 popup('生成专项练习',`<form id="practice" class="stack">
 ${fld('学科',select('subject',[['','请选择学科'],...core],sub,'required'))}
 <div id="options"></div>
 <div id="practiceTotal" hidden>${fld('总题数',input('count',5,'number','min=1 max=100 required'))}<p id="tip" class="sub"></p></div>
 <div id="placement" hidden></div>
 <p class="sub">新题附答案与解析，会单独存入本机试卷库。生成后只更新所选学科的练习册。</p>
 <button class="primary" disabled>生成并查看练习册</button></form>`)
 practiceOptions(sub,topic)
}
function practiceOptions(sub,topic=''){
 const p=profile(sub),panel=$('#options')
 const list=Object.keys(p?.practice||{})
 const selected=list.includes(topic)?[topic]:[]
 const unmatched=topic&&!selected.length
 const count=books.get(sub)?.ids.size||0
 $('#placement').hidden=!count
 $('#placement').innerHTML=count?fld('生成后',select('placement',[['append','追加到'+sub+'练习册，保留已选 '+count+' 题'],['replace','替换'+sub+'选题，只用本次新题']],'append')):''
 panel.innerHTML=p?`<p class="mb">选择一个或多个专题 <small>· 多选时均衡分配题量</small></p>
 ${unmatched?`<div class="banner warn">暂时没有「${esc(topic)}」的离线新题。可换个专题，或回原题用解题助手出变式。</div>`:''}
 <div class="topic-list">${list.map(t=>`<label><input type="checkbox" name="topics" value="${esc(t)}" ${selected.includes(t)?'checked':''}><span>${esc(t)}</span></label>`).join('')}</div>
 <p class="sub">${sub==='数学'?'圆锥曲线与它的细分专题只能选一项。':sub==='英语'||sub==='语文'?'从本地原创练习中抽题，每套卷内不重复。':'根据题目模板生成，题目参数或情境会变化。'}</p>`:''
 $('#practiceTotal').hidden=!p
 practiceCount()
}
function practiceCount(){
 const f=$('#practice'),values=new FormData(f),topics=values.getAll('topics'),sub=values.get('subject')
 const n=topics.length,max=Math.min(100,topics.reduce((s,t)=>s+profile(sub).practice[t],0)),el=f.elements.count
 f.querySelector('button.primary').disabled=!n
 el.disabled=!n
 if(n){el.min=n;el.max=max;el.value=Math.max(n,Math.min(max,+el.value||5))}
 $('#tip').textContent=n?`已选 ${n} 个专题，可出 ${n}–${max} 题。`:'请至少选择一个专题。'
}
function review(){
 const p=paper(),qs=p.questions
 if(!draft)draft=question()?{...question()}:blank()
 const q=draft, pages=p.pages.length, plan=profile(p.subject)
 return head(p.title,p.subject+'　/　'+p.date+'　/　'+qs.length+' 题，已批 '+qs.filter(done).length+' 题，失分 '+qs.filter(wrong).length+' 题',
 btn('nav','返回试卷库','', 'home')+btn('answers','批量填解析')+btn('scores','整卷登分','picked')+btn('addpaper','整卷加入组卷台','primary',pid))+
 `<div class="card mb"><div class="row">${p.files.map((f,i)=>`<a class="btn small" href="${endpoint('asset',{id:pid,file:i})}" title="${esc(f.name)}">${icon('save')}${f.role} ${i+1}</a>`).join('')}
 ${btn('attach','＋ 附件','small')}${p.source?btn('original','回到母题','small',p.source[1]):''}<span class="push source">${esc(p.folder)}</span>${btn('archive','移入回收站','link small danger')}</div>
 ${p.warnings.length?`<p class="banner warn mt">${esc(p.warnings.join('　'))}</p>`:''}
 <div class="row rail">${qs.map(t=>btn('q',esc(t.number),`${qid===t.id?'current':wrong(t)?'orange':done(t)?'picked':''}`,t.id)).join('')}${btn('newq','＋ 补题','small')}${p.removed?.length?btn('restoreq','撤销删题','link small'):''}</div></div>
 <div class="grid review"><section class="card">${pages?`<div class="split mb"><div class="row">${btn('prev','‹','small')}${select('pg',p.pages.map((_,i)=>[i+1,`第 ${i+1} / ${pages} 页`]),pg)}${btn('next','›','small')}</div>
 <div class="row">${btn('draw','重框本题',drawing==='main'?'primary small':'small','main')}${q.box?btn('draw','添加材料',drawing==='material'?'primary small':'small','material'):''}${btn('draw','接续题框',drawing==='part'?'primary small':'small','part')}${btn('newbox','＋ 框新题','small picked')}</div></div>
 <p class="sub mb">${drawing?'在原卷上拖动鼠标框选题目，再点保存。再次点击框选按钮可以取消。':'点击题框定位。跨栏或跨页时，切到相应页后点「接续题框」。'}</p>
 <div class="viewer ${drawing?'draw':''}"><img src="${endpoint('asset',{id:pid,page:pg})}" alt="原卷第 ${pg} 页" draggable="false">${boxes()}</div>
 ${q.materials?.length?`<div class="row mt">共用材料 ${q.materials.map((m,i)=>btn('pg','第 '+m.page+' 页 · 第 '+(i+1)+' 段','small',m.page)).join('')} ${btn('unmaterial','移除本题末段材料','small')}</div>`:''}
 ${q.parts?.length?`<div class="row mt">已接续 ${q.parts.length} 段 ${btn('unpart','撤销末段','small')}</div>`:''}`:
 `<h2>题目预览</h2><p class="pre mt">${esc(q.text||'在右侧输入题干，保存后即可归档。')}</p>${qid?btn('redo','独立重做','mt picked',qid):''}`}</section>
 <section class="card"><div class="bar"><h2>${qid?'校对第 '+esc(q.number)+' 题':'添加题目'}</h2><div class="row">${qid?status(q)+btn('pick',(books.get(p.subject).ids.has(qid)?'移出':'加入')+esc(p.subject)+'练习册','small',qid):''}</div></div>
 <form class="stack" id="edit">
 <div class="three tight">${fld('原题号',input('number',q.number,'text','required'))+fld('题型',select('kind',kinds,q.kind))+fld('难度',select('difficulty',[[1,'1 · 基础'],[2,'2 · 较易'],[3,'3 · 中等'],[4,'4 · 较难'],[5,'5 · 压轴']],q.difficulty))}</div>
 ${fld('知识点 · 可用逗号分隔多个标签',input('tags',q.tags.join('，'),'text','placeholder="选择下方推荐考点或手动输入"'))}
 ${plan?`<details class="tagpicker"><summary>选择${esc(p.subject)}考点</summary><div class="row mt">${plan.tags.map(t=>btn('addtag',esc(t),'small',t)).join('')}</div></details>
 <div class="row">${btn('suggest','按题干补充考点','small')}<small id="suggested">只添加建议，可手动删除。</small></div>`:''}
 <div class="three tight">${fld('满分',input('max_score',q.max_score,'number','required min=0.1 max=1000 step=any'))+fld('实得分',input('score',q.score,'number','min=0 step=any placeholder="未批"'))+fld('留白 cm（0 自动）',input('blank',q.blank,'number','min=0 max=22 step=any'))}</div>
 ${fld('错因 / 失分小问',input('cause',q.cause,'text','list="causes" placeholder="记录卡住的步骤或失分小问"'))}
 <datalist id="causes">${[...(plan?.causes||[]),'概念不清','条件遗漏','审题失误','时间不足','书写失分'].map(s=>`<option>${s}</option>`).join('')}</datalist>
 ${fld('题干 · 有题框时默认按原图打印',area('text',q.text,4,'请对照原页检查材料、图形、符号与题目边界'))}
 <details><summary>我的作答 ${q.student?'（已记录）':''}</summary>${area('student',q.student,3,'录入作答过程，方便诊断')}</details>
 ${fld('参考答案',area('answer',q.answer,2))+fld('分步解析',area('solution',q.solution,4,'可录入官方解析，或保存后使用解题助手'))}
 <div class="row"><button class="primary">保存本题</button><button class="picked" name="next" value="1">保存并下一题</button>${qid?btn('delete','删除','link danger push'):''}</div></form>
 ${qid?`<div class="separate row">${btn('assist','解题助手','small','solve')+btn('assist','分析作答','small','grade')+btn('assist','出变式','small','vary')+btn('redo','复做记录','small',qid)}</div>`:''}
 </section></div>`
}
function blank(){return {number:String(Math.max(0,...paper().questions.map(q=>parseInt(q.number)||0))+1),kind:'单选题',difficulty:2,tags:[],max_score:profile(paper().subject)?.scores['单选题']??5,score:'',blank:0,parts:[]}}
function boxes(){
 return [...paper().questions.filter(q=>q.id!==qid),draft].map(q=>q.box?[...(q.materials||[]),q,...(q.parts||[])].filter(b=>b.page===pg).map(({box:[x,y,r,b]})=>`<div data-act="q" data-val="${q.id||''}" class="box ${q===draft?'sel':''}" style="left:${x*100}%;top:${y*100}%;width:${(r-x)*100}%;height:${(b-y)*100}%"><b>${esc(q.number)}</b></div>`).join(''):'').join('')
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
  if(drawing==='material'&&draft.box)draft.materials=[...(draft.materials||[]),{page:pg,box}]
  else if(drawing==='part'&&draft.box)draft.parts=[...(draft.parts||[]),{page:pg,box}]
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
function periodNumber(text){
 if(/^\d+$/.test(text))return Number(text)
 const digits='零一二三四五六七八九'
 const m=text.replaceAll('两','二').match(/^([一二三四五六七八九]?十)?([一二三四五六七八九])?$/)
 if(!m)return 0
 return (m[1]?10*(m[1]==='十'?1:digits.indexOf(m[1][0])):0)+(m[2]?digits.indexOf(m[2]):0)
}
function phrase(){
 let t=$('[name=phrase]').value.trim(),s=t, start='',d=new Date(state.today+'T12:00:00')
 const m=t.match(/(?:近|最近|过去)([零一二两三四五六七八九十百千\d]+)(?:个)?(月|天|周|年)/)
 if(m){
  const n=periodNumber(m[1])
  if(!Number.isSafeInteger(n)||n<1)return toast('请填写有效时长，例如“最近十四天”或“最近100天”。')
  if(m[2]==='月'){const day=d.getDate();d.setDate(1);d.setMonth(d.getMonth()-n);d.setDate(Math.min(day,new Date(d.getFullYear(),d.getMonth()+1,0).getDate()))}
  else if(m[2]==='年')d.setFullYear(d.getFullYear()-n)
  else d.setDate(d.getDate()-n*(m[2]==='周'?7:1))
  if(!Number.isFinite(d.getTime())||d.getFullYear()<1)return toast('时间范围太长，请缩短后重试。')
  start=[String(d.getFullYear()).padStart(4,'0'),String(d.getMonth()+1).padStart(2,'0'),String(d.getDate()).padStart(2,'0')].join('-')
  s=s.replace(m[0],'')
 }
 let sub=subjects().sort((a,b)=>b.length-a.length).find(a=>s.includes(a))||''
 if(!sub&&!t.includes('全部学科'))sub=homeSub
 s=s.replace('全部学科','').replace(/专项练习册|错题本|错题|失分题|练习册|生成|整理成|帮我|所有|全部|练习|一份|一本|导出|已经|已有|未掌握|待复做|做错|关于|试卷|[把将我请给，。！ ]/g,'').replace(/^的|的$/g,'')
 const candidates=all.filter(q=>!sub||q.p.subject===sub)
 const labels=[...new Set(candidates.flatMap(q=>q.tags))].sort((a,b)=>b.length-a.length)
 const tag=labels.find(x=>s===x||s===sub+x||s===sub+'的'+x||kinds.some(k=>s===sub+x+k||s===x+k))||''
 if(tag)s=s.replace(tag,'')
 s=s.replace(sub,'').replace(/^的|的$/g,'')
 const kind=kinds.find(k=>s.includes(k))||''
 s=s.replace(kind,'').replace(/^的|的$/g,'')
 go('wrong',{sub,kind,start,tag,search:tag?'':s,status:/未掌握|待复做/.test(t)?'todo':''})
}
function bank(){
 const bad=current==='wrong',f=filters,qs=filterQs(),papers=state.papers.filter(p=>!f.sub||p.subject===f.sub),tags=[...new Set(all.filter(q=>!f.sub||q.p.subject===f.sub).flatMap(q=>q.tags.length?q.tags:['未标知识点']))]
 const multi=qs.some(q=>q.p.subject!==qs[0].p.subject)
 return head(bad?'错题本':'全部题目',bad?'包含部分失分，独立复做成功后仍保留初次记录。':'按试卷、题型或知识点检索，每一道题都保留出处。',btn('practice','生成专项练习')+btn('nav',bookLabel(),'primary','book'),bad)+
 `<form class="card mb" id="filter"><div class="row mb">${input('search',f.search,'search','class="grow" placeholder="题干、卷名、错因或考点"')+select('sub',[['','全部学科'],...subjects()],f.sub)+select('kind',[['','全部题型'],...kinds],f.kind)+select('tag',[['','全部知识点'],...tags],f.tag)}</div>
 <div class="row">${select('paper',[['','全部试卷'],...papers.map(p=>[p.id,p.subject+' · '+p.title])],f.paper,'style="max-width:220px"')+select('status',[['','全部状态'],...(bad?[['todo','待独立复做'],['again','已独立做对'],['repeat','曾反复失分或用提示']]:[['pending','未批'],['bad','失分题'],['good','满分题']])],f.status)}
 起始日期 ${input('start',f.start,'date')}<button class="primary push">查询</button>${btn('clearfilter','重置','link')}</div></form>
 <div class="card"><div class="bar"><div><h2>共 ${qs.length} 题</h2>${multi?'<small>勾选的题会分别加入各科练习册。要替换某科选题，请先筛选学科。</small>':''}</div><div class="row">${btn('selectall',multi?'按科全部加入':'全部加入','small')+(multi?'':btn('make','用结果组卷','small primary'))}</div></div>
 ${qs.slice(0,limit).map(q=>qrow(q)).join('')||empty('book','没有匹配的题目','核对知识点和日期，并确认已填写实际得分。',btn('nav','查看试卷库','picked','home'))}
 ${qs.length>limit?btn('more','查看更多','mt'):''}</div>`
}
function qrow(q,bookmode=false,i=0){
 return `<div class="qrow line" data-subject="${esc(q.p.subject)}">${bookmode?`<b>${i+1}.</b>`:`<input type="checkbox" aria-label="选入${esc(q.p.subject)}第${esc(q.number)}题" data-check="${q.id}" ${books.get(q.p.subject).ids.has(q.id)?'checked':''}>`}
 <article><div class="row">${status(q)}<small>${esc(q.p.subject)} · ${q.kind} · 难度 ${q.difficulty}　${esc(q.p.title)} · ${q.page?'第 '+q.page+' 页 · ':''}第 ${esc(q.number)} 题</small>
 ${last(q)?`<span class="stamp gray">${esc(last(q))}</span>`:''}</div>
 ${bookmode||!q.text?bodyQ(q):`<p class="qtext">${esc(q.text)}</p>`}
 <div class="row mt">${labels(q)}${!bookmode&&q.cause?`<small>错因　${esc(q.cause)}</small>`:''}
 ${bookmode?`<small>留白 ${q.blank?q.blank+' cm':(state.spaces[q.kind]+' cm（自动）')} · ${q.solution?'有解析':'缺解析'}</small>`:''}
 <div class="row push">${btn('original','原题与解析','small',q.id)}${bookmode?btn('pick','移除','small',q.id):btn('redo','复做','small picked',q.id)}</div></div></article></div>`
}


function suggestedTopic(questions){
 const losses=new Map()
 for(const q of questions.filter(needs)){
  for(const tag of q.tags)losses.set(tag,(losses.get(tag)||0)+q.max_score-q.score)
 }
 return [...losses.entries()].sort((a,b)=>b[1]-a[1])[0]
}
function overview(){
 const graded=all.filter(done),bad=graded.filter(wrong)
 return head('六科学情','只统计已登分的题目。各科按已批分值计算得分率，未批题不计入分母。',select('insSub',[['','全部学科'],...subjects()],'','aria-label="分析学科"'))+
 `<div class="stats">${stat('paper','',graded.length,'已批题数')+stat('mark','rose',bad.length,'累计失分题')+stat('book','amber',bad.filter(needs).length,'待独立复做')+stat('check','blue',bad.filter(q=>last(q)==='独立做对').length,'已独立做对')}</div>
 <div class="three overview">${subjects().map(sub=>{
  const qs=graded.filter(q=>q.p.subject===sub),todo=qs.filter(needs)
  const rate=qs.length?Math.round(100*sum(qs,q=>q.score)/sum(qs,q=>q.max_score)):0
  const weak=suggestedTopic(qs)
  return `<section class="card"><div class="split"><h2>${esc(sub)}</h2><small>${qs.length?'得分率 '+rate+'%':'暂无得分'}</small></div>
  <div class="meter"><i style="width:${rate}%"></i></div>
  <p>已批 ${qs.length} 题　·　待复做 ${todo.length} 题</p>
  <p class="sub">${weak?'优先复习 '+esc(weak[0])+' · 待复做题共丢 '+Number(weak[1].toFixed(2))+' 分':todo.length?'给失分题补上考点，便于定位薄弱处。':qs.length?'已批题暂时没有待复做项。':'给试卷登分后再看考点分布。'}</p>
  <div class="row mt">${btn('analyze','学科明细','small picked',sub)}${todo.length?btn('todo','复做错题','small',sub):''}${profile(sub)?btn('subjectPractice','专项练习','small',sub):''}</div></section>`
 }).join('')}</div>
 <p class="sub mt">优先复习按待复做题在各考点的失分值排序。多标签的题可同时出现在多个考点下，整体题数只计算一次。样本较少时请结合原题判断。</p>`
}
function insight(){
 const sub=subjects().includes(insSub)?insSub:''
 if(!sub)return overview()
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
  const fresh=items.filter(q=>['自编变式','AI 自编','专项练习'].includes(q.p.origin)),r=items.filter(q=>recent.includes(q.p))
  return {t,items,b,rep,loss:loss(items),fresh,r,rate:Math.round(100*loss(items)/sum(items,q=>q.max_score))}
 }).sort((a,b)=>b.loss-a.loss||b.rep.length-a.rep.length)
 const focus=suggestedTopic(qs)
 const target=rows.find(r=>r.t===focus?.[0])||rows.find(r=>r.b.some(needs))
 const offline=profile(sub)?.practice
 const related=target&&offline&&(Object.hasOwn(offline,target.t)?target.t:target.b.filter(needs).flatMap(q=>q.tags).find(t=>Object.hasOwn(offline,t)))
 const ratio=a=>a.length?a.filter(wrong).length+' / '+a.length:'—'
 return head('学情分析','只统计已登分题目，按初次失分从多到少排列。多标签题会出现在多行，不跨行相加。',select('insSub',[['','全部学科'],...subjects()],sub,'aria-label="分析学科"'))+
 `<div class="stats">${stat('paper','',qs.length,'已批题数')+stat('chart','rose',loss(qs),'累计失分')+stat('mark','amber',bad.filter(needs).length,'待独立复做')+stat('check','blue',bad.filter(q=>last(q)==='独立做对').length,'原题独立做对')}</div>`+
 (!qs.length?`<div class="card">${empty('chart','还没有这科的得分记录','先给一张试卷登分，看看分数丢在哪些步骤。',btn('subjectHome','去登分','picked',sub))}</div>`:
 `<div class="grid mb"><section class="card"><h2>${target?'建议先复盘 · '+esc(target.t):'暂无待复做题目'}</h2>
 ${target?`<p class="mt">已批 ${target.items.length} 题，失分 ${target.b.length} 题，共丢 ${target.loss} 分。${target.rep.length} 题复做时仍失分或依赖提示。</p>
 <p class="sub">${target.items.length<3?'样本较少，先查看原题和错因。':'先重做原题，隔几天再用新题检验能否独立完成。'}</p>
 <div class="row mt">${btn('weak','查看失分题','primary',target.t)+btn('weakbook','待复做题组卷','',target.t)+(related?btn('practice','补练 '+esc(related),'',related):'')}</div>`:'<p class="sub">继续用新题验证掌握情况。</p>'}</section>
 <section class="card"><h2>失分原因</h2>${[...causes].sort((a,b)=>b[1]-a[1]).slice(0,5).map(([t,n])=>`<div class="line split"><span>${esc(t)}</span><small>${n} 题</small></div>`).join('')||'暂无'}</section></div>
 <div class="card"><h2>知识点明细</h2><p class="sub mb">“失分题”按题数计算，“失分率”按分值计算。最近三卷按考试日期选取，新题指生成练习的首次得分。</p>
 <div class="scroll"><table><thead><tr><th>考点</th><th>失分题 / 已批</th><th>失分值</th><th>失分率</th><th>最近三卷失分题</th><th>复做遇阻</th><th>新题失分题</th><th></th></tr></thead>
 <tbody>${rows.map(r=>`<tr><td>${esc(r.t)}</td><td>${ratio(r.items)}</td><td>${r.loss}</td><td>${r.rate}%<div class="meter"><i style="width:${r.rate}%"></i></div></td><td>${ratio(r.r)}</td><td>${r.rep.length}</td><td>${ratio(r.fresh)}</td><td>${r.b.length?btn('weak','重练','small',r.t):'—'}</td></tr>`).join('')}</tbody></table></div></div>`)
}
function ordered(){
 return [...books.get(bookSub).ids].map(id=>questionById.get(id))
  .filter(q=>q?.p.subject===bookSub)
  .sort((a,b)=>kinds.indexOf(a.kind)-kinds.indexOf(b.kind)||a.difficulty-b.difficulty)
}
function book(){
 const b=books.get(bookSub),qs=ordered(),missing=qs.filter(q=>!q.solution).length
 const tabs=`<div class="subjects book-tabs" role="group" aria-label="切换学科练习册">${subjects().map((sub,i)=>
  `<button type="button" data-act="bookSub" data-val="${esc(sub)}" class="subject s${i}" aria-pressed="${sub===bookSub}"><span><strong>${esc(sub)}</strong><small>${books.get(sub).ids.size} 题</small></span></button>`
 ).join('')}</div>`
 return head('分科组卷台','每科单独选题、命名和导出。切换学科会保留其他科的练习。',btn('nav','继续选题','','bank')+(profile(bookSub)?btn('practice','生成新题','picked'):''),true)+tabs+
 (!qs.length?`<section class="card">${empty('book',esc(bookSub)+'练习册还没有题','从这科的题库或错题本里选题，选好后可以下载 PDF 或 Word。',btn('nav','从错题本选题','primary','wrong'))}</section>`:
 `<div class="grid"><section class="card"><div class="bar"><h2>${esc(bookSub)}练习 · ${qs.length} 题</h2><div class="row">${btn('dedup','同题去重','small')+btn('clearbook','清空本学科','link small')}</div></div>
 ${qs.map((q,i)=>(q.kind!==qs[i-1]?.kind?`<h3 class="steps">${q.kind}</h3>`:'')+qrow(q,true,i)).join('')}</section>
 <aside class="card sticky"><form id="export" class="stack"><h2>${esc(bookSub)} · A4 打印设置</h2>
 ${fld('练习册名称',input('title',b.title,'text','required maxlength=60'))}
 ${tick('answers','卷末附答案与分步解析',b.answers)+tick('sources','保留原卷与题号出处',b.sources)+tick('text','优先用可编辑文字代替原图',b.text)}
 <div class="sticker-print">${stickerPrintControl()}</div>
 <p class="sub">默认保留原题截图。若有手写批注，请检查题面。文字模式可能丢失图形与公式，请先校对。</p>
 ${missing?`<p class="banner warn">${missing} 题缺少解析。可在原题中补录，或用解题助手生成后核对。</p>`:''}
 <p class="sub">只导出当前学科。先客观题后主观题，同题型由易到难。留白可在原题里按厘米修改。</p>
 <div class="row"><button class="primary" value="pdf">${icon('save')} 下载 PDF</button><button value="docx">下载 Word</button></div></form></aside></div>`)
}
function setBook(qs,t,append=false){
 if(!qs.length)return toast('暂无符合条件的题目')
 const sub=questionById.get(qs[0].id).p.subject
 if(qs.some(q=>questionById.get(q.id).p.subject!==sub))return toast('请先选择一个学科，再用结果组卷。')
 const b=books.get(sub)
 if(!append||!b.ids.size){
  b.ids.clear()
  b.title=(t.startsWith(sub)?t:sub+' · '+t).slice(0,60)
  b.named=false
 }else if(!b.named)b.title=freshBook(sub).title
 qs.forEach(q=>b.ids.add(q.id))
 go('book',{sub})
}
function dedup(){
 const seen=new Set();let remove=[]
 for(let q of ordered()){
  const k=q.text.normalize('NFKC').replace(/^\s*\d+[.、。]\s*/,'').replace(/\s+/g,'').replace(/([A-D])。/g,'$1.').replace(/\(\)/g,'(').replace(/_{2,}/g,'_').replace(/×轴/g,'x轴')
  if(k.length<10)continue
  const key=JSON.stringify([q.p.subject,k]);if(seen.has(key))remove.push(q);else seen.add(key)
 }
 if(!remove.length)return toast('没有发现相同题干')
 if(confirm('以下题目可能与前题重复，请先核对公式和图片。仅移出组卷台，保留全部档案。\n'+remove.map(q=>q.p.title+' 第 '+q.number+' 题').join('\n'))){
  remove.forEach(q=>books.get(bookSub).ids.delete(q.id));persist();render()
 }
}
function help(){
 popup('拾卷使用说明',`<div class="stack"><h3>1　导入空白卷，另存作答材料</h3><p>优先用文字版 PDF。照片需正对纸面，尽量裁掉桌面。答题卡、参考答案和教师批改作为附件随卷保存。</p>
 <h3>2　校对后集中登分</h3><p>先看题号和框。少题点「框新题」，跨页点「接续题框」。检查分值、题型、难度和知识点。整卷登分时可用 Tab 跳题。</p>
 <h3>3　分科组卷</h3><p>在首页输入“最近三周物理电场错题”，或在错题本按考点筛选。每科都有自己的练习册，可选多个专题。组卷台顶部切换学科，分别下载 PDF 或 Word。</p>
 <p>点错题本或组卷台标题旁的贴纸，可以换一款、添加自己的图片或选「不使用」。想把贴纸留在屏幕上，取消勾选「首页打印贴纸」。</p>
 <h3>4　重练与补弱</h3><p>用纸笔作答，再点「复做」核对解析并记录结果。首次得分和复做分开。分析页先看各科，再点进学科明细，查看失分和待复做的考点。</p>
 <h3>5　题目与隐私</h3><p>六科都能选一个或多个专题离线练习。可从<a href="https://www.jyeoo.com/" target="_blank" rel="noreferrer">菁优网挑选真题 ↗</a>后自行导入。AI 需自行配置或复制提示词，发送前请去掉姓名和考号。</p>
 <p class="banner">本地数据保存在程序目录下的 data 文件夹。定期点「备份」，用法及恢复步骤见文件夹中的使用说明。演示数据独立保存。</p>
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
 case 'nav':{
  const sub=scope()
  if(v==='insight')insSub=sub
  go(v,['bank','wrong','book'].includes(v)&&sub?{sub}:{})
  break}
 case 'bookSub':go('book',{sub:v});break
 case 'stickers':openStickers();break
 case 'deleteSticker':await deleteSticker(v);break
 case 'subject':homeSub=homeSub===v?'':v;render();break
 case 'subjectHome':homeSub=v;go('home');break
 case 'analyze':insSub=v;go('insight');break
 case 'todo':go('wrong',{sub:v||scope(),status:'todo'});break
 case 'subjectPractice':practice('',v);break
 case 'weakbook':setBook(all.filter(q=>q.p.subject===insSub&&needs(q)&&(q.tags.includes(v)||(v==='未标知识点'&&!q.tags.length))),insSub+' · '+v+'重练');break
 case 'addtag':case 'suggest':{
  const f=$('#edit'),tags=f.elements.tags
  const list=a==='addtag'?[v]:(await api('action',{op:'suggest',id:pid,text:f.elements.text.value})).tags
  if(!f.isConnected)return
  const updated=[...new Set([...tags.value.split(/[,，、;；\s]+/).filter(Boolean),...list])]
  if(updated.length>30)return toast('每题最多可保留 30 个考点')
  if(updated.join('，')!==tags.value){tags.value=updated.join('，');draft.tags=updated;dirty=true}
  $('#suggested').textContent=list.length?'已合并，请核对并保存。':'未匹配到考点，请手动选择。'
  break}
 case 'demo':location.href='/?demo=1';break
 case 'help':help();break
 case 'backup':await busy('打包本机试卷与记录…',()=>api('backup',{},true));break
 case 'upload':popup('导入试卷',materials());break
 case 'attach':popup('补充材料',materials(true));break
 case 'manual':popup('手动新建试卷',`<form id="manual" class="stack">${subjectField()+fld('卷名',input('title','','text','required'))+fld('考试日期',input('date',state.today,'date','required'))}<button class="primary">开始录题</button></form>`);break
 case 'move':{
  const el=$('[name=原卷]'),files=Array.from(el.files),i=Number(v)
  const dt=new DataTransfer();[files[i],files[i-1]]=[files[i-1],files[i]];files.forEach(f=>dt.items.add(f));el.files=dt.files;showFiles(el);break}
 case 'practice':practice(v||filters.tag||'');break
 case 'phrase':phrase();break
 case 'review':reviewAt(v);break
 case 'original':{
  const q=all.find(q=>q.id===v);if(q)reviewAt(q.p.id,v);else toast('原卷已移至回收站');break}
 case 'q':if(v&&v!==qid)reviewAt(pid,v);break
 case 'pg':pg=+v;render();break
 case 'prev':case 'next':pg=Math.min(paper().pages.length,Math.max(1,pg+(a==='prev'?-1:1)));render();break
 case 'draw':drawing=drawing===v?'':v;render();break
 case 'newq':case 'newbox':if(guard()){qid='';dirty=false;draft=blank();drawing=a==='newbox'?'main':'';render()}break
 case 'unmaterial':draft.materials=draft.materials.slice(0,-1);dirty=true;render();break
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
 case 'tag':go('bank',{tag:v,sub:b.closest('.qrow').dataset.subject});break
 case 'weak':go('wrong',{sub:$('[name=insSub]').value,tag:v});break
 case 'pick':pickQuestion(v);render();break
 case 'selectall':{
  const qs=filterQs(),subs=new Set(qs.map(q=>q.p.subject))
  if(!qs.length)return toast('暂无符合条件的题目')
  for(const sub of subs){
   const b=books.get(sub)
   if(!b.named)b.title=freshBook(sub).title
  }
  for(const q of qs)books.get(q.p.subject).ids.add(q.id)
  if(!subs.has(bookSub))bookSub=qs[0].p.subject
  persist();render()
  toast(subs.size===1?'已加入'+bookSub+'练习册':'已分别加入 '+subs.size+' 科练习册')
  break}
 case 'addpaper':if(!paper().questions.length)return toast('请先录入题目');if(!guard())return;dirty=false;setBook(paper().questions,paper().title,true);break
 case 'make':setBook(filterQs(),[filters.tag||filters.search,current==='wrong'?'错题重练':'专题练习'].filter(Boolean).join(' · '));break
 case 'clearbook':if(confirm('清空'+bookSub+'练习册的选题？其他学科和题库记录都会保留。')){books.get(bookSub).ids.clear();persist();render()}break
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
 const f=e.target,values=Object.fromEntries(new FormData(f))
 switch(f.getAttribute('id')){
 case 'import':{
  const data=new FormData(f),adding=data.has('id')
  if(!adding)data.set('subject',chosenSubject(values))
  const r=await busy(adding?'保存材料…':'正在本机识别试卷，扫描件可能需要几分钟…',()=>api('upload',data))
  await refresh();modal.close()
  if(adding){render();toast('附件已保存')}else {homeSub=data.get('subject');localStorage.setItem(dbKey+'-subject',homeSub);reviewAt(r.id)}
  break}
 case 'manual':{const sub=chosenSubject(values);const r=await act({...values,subject:sub,op:'manual'})
  homeSub=sub;localStorage.setItem(dbKey+'-subject',sub);reviewAt(r.id);break}
 case 'practice':{
  if(!guard())return
  const topics=new FormData(f).getAll('topics')
  const r=await act({...values,topics,op:'practice'});dirty=false;const p=state.papers.find(p=>p.id===r.id)
  setBook(p.questions,p.title,values.placement==='append');break}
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
 case 'stickerPicker':{
  localStorage.setItem(stickerKey,JSON.stringify([...stickerDraft]))
  stickerSub=values.stickerSub
  modal.close();updateSticker();$('#main .sticker-open').focus();toast('贴纸设置已保存')
  break}
 case 'export':{
  const {printSticker,...options}=values,{item}=stickerFor(bookSub)
  if(printSticker&&item)options.sticker=item.id
  await busy('正在排版'+bookSub+'练习册…',()=>api('export',{...options,subject:bookSub,ids:ordered().map(q=>q.id),format:e.submitter.value},true))
  break}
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
 if(t.closest('#edit')&&t.name==='kind'&&!qid&&!draft.score){
  const defaults=profile(paper().subject)?.scores
  if(defaults&&Number(draft.max_score)===defaults[draft.kind]){
   draft.max_score=defaults[t.value];t.form.elements.max_score.value=draft.max_score
  }
 }
 if(t.closest('#edit')){draft[t.name]=t.name==='tags'?t.value.split(/[,，、;\s；]+/):t.value;dirty=true}
 if(t.closest('#export')&&t.name==='title'){const b=books.get(bookSub);b.title=t.value;b.named=true;persist()}
})
document.addEventListener('change',e=>{
 const t=e.target
 if(t.closest('#stickerPicker')){
  const fields=t.form.elements
  if(t.name==='stickerSub')drawStickers()
  else if(t.name==='file')uploadSticker(t).catch(fail)
  else{
   const sub=fields.stickerSub.value,id=fields.sticker.value
   const print=t.name==='stickerPrint'?t.checked:stickerFor(sub,stickerDraft).print
   fields.stickerPrint.disabled=!id
   fields.stickerPrint.checked=!!id&&print
   stickerDraft.set(sub,{id,print})
  }
  return
 }
 if(t.name==='subject'){
  if(t.form.getAttribute('id')==='practice')practiceOptions(t.value)
  else if(t.form.elements.customSubject){
   const custom=t.form.elements.customSubject,on=t.value==='__custom'
   custom.closest('.custom').hidden=!on;custom.disabled=!on;custom.required=on
   if(on)custom.focus()
  }
 }
 if(t.name==='topics'){
  if(t.checked&&state.curves.includes(t.value)){
   $$('#practice [name=topics]').forEach(el=>{if(el!==t&&state.curves.includes(el.value))el.checked=false})
  }
  practiceCount()
 }
 if(t.name==='原卷')showFiles(t)
 if(t.name==='pg'){pg=+t.value;render()}
 if(t.name==='homeSub'){homeSub=t.value;render()}
 if(t.name==='insSub'){insSub=t.value;render()}
 if(t.closest('#export')&&t.name==='printSticker'){
  const saved=stickerSettings()
  saved.set(bookSub,{id:stickerFor(bookSub,saved).item?.id||'',print:t.checked})
  localStorage.setItem(stickerKey,JSON.stringify([...saved]))
 }else if(t.closest('#export')&&t.type==='checkbox'){books.get(bookSub)[t.name]=t.checked;persist()}
 if(t.dataset.check){pickQuestion(t.dataset.check,t.checked);drawNavigation();const b=$('#main [data-act=nav][data-val=book]');if(b)b.textContent=bookLabel()}
 if(t.closest('#filter')&&t.type!=='search'){filters=formData('#filter');if(t.name==='sub'){filters.tag='';filters.paper=''}limit=40;render()}
})
window.addEventListener('beforeunload',e=>{if(dirty){e.preventDefault();e.returnValue=''}})
refresh().then(render).catch(e=>{$('#main').textContent='打开失败，请确认启动窗口仍在运行。'+e.message;console.error(e)})
