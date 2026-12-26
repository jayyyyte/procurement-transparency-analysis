const $ = id => document.getElementById(id)
const paths = {
 bank:'M2 9L12 3L22 9Z M3 21H21 M5 18V12 M10 18V12 M14 18V12 M19 18V12',
 grid:'M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z',
 file:'M5 2h9l5 5v15H5z M14 2v6h5 M9 12h6 M9 16h6',
 layers:'M2 7l10-5 10 5-10 5z M2 12l10 5 10-5 M2 17l10 5 10-5',
 calendar:'M3 5h18v16H3z M3 10h18 M8 3v4 M16 3v4',
 reset:'M4 4v6h6 M4 10a8.5 8.5 0 1 1 1 7',
 search:'M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0 M15 15l6 6',
 flag:'M5 22V3q4-2 8 0t7 0v11q-3 2-7 0t-8 0',
 users:'M14 8a4 4 0 1 1-8 0 4 4 0 1 1 8 0 M3 21v-2q0-5 7-5t7 5v2 M17 5q6 3 0 6 M19 15q3 1 3 5',
 user:'M16 8a4 4 0 1 1-8 0 4 4 0 1 1 8 0 M4 21q0-7 8-7t8 7',
 percent:'M5 19L19 5 M10 7a3 3 0 1 1-6 0 3 3 0 1 1 6 0 M20 17a3 3 0 1 1-6 0 3 3 0 1 1 6 0'
}
const icon = name => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round"><path d="${paths[name]}"/></svg>`
document.querySelectorAll('i').forEach(i=>i.innerHTML=icon(i.dataset.icon))
const fmt = (n,d=0)=>n==null?'—':n.toLocaleString('en-US',{maximumFractionDigits:d,minimumFractionDigits:d})
const pct = n=>n==null?'—':fmt(n,2)+'%'
const esc = s=>String(s??'—').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;')
const colors=['#286ef0','#0ab29b','#f5a524','#8964ed','#f27376']
let months=[], page=0
const requests={}
async function fetchData(route,params,render){
 requests[route]?.abort()
 const controller=requests[route]=new AbortController()
 try{
  const res=await fetch('/'+route+'?'+new URLSearchParams(params),{signal:controller.signal})
  if(!res.ok) throw Error(route)
  render(await res.json())
 }catch(e){
  if(e.name!=='AbortError' && route==='detail') $('info').textContent='Could not load package.'
  if(e.name!=='AbortError'){console.error(e);$('error').textContent='Could not load '+route+'. Check the inputs or refresh.'}
 }
}
function line(values,x,y,color,id,bottom){
 const points=values.map((v,i)=>[x(i),y(v)])
 let path='M'+points[0]
 for(let i=1;i<points.length;i++){
  const [a,b]=points[i-1], [c,d]=points[i], mid=(a+c)/2
  path+=' C'+mid+' '+b+' '+mid+' '+d+' '+c+' '+d
 }
 return `<defs><linearGradient id="${id}" x2="0" y2="1"><stop stop-color="${color}" stop-opacity=".22"/><stop offset="1" stop-color="${color}" stop-opacity=".015"/></linearGradient></defs>
 <path d="${path} V${bottom} H${x(0)} Z" fill="url(#${id})"/><path d="${path}" fill="none" stroke="${color}" stroke-width="2.4" vector-effect="non-scaling-stroke"/>`
}
function trend(){
 const w=$('trend').clientWidth
 if(!w||!months.length){$('trend').innerHTML='';return}
 const bins={}
 for(const row of months){
  const [year,m]=row.m.split('-')
  const k=($('period').selectedIndex?'Q'+Math.ceil(+m/3):m)+'/'+year.slice(2)
  const bin=bins[k]??={n:0,competitive:0}
  bin.n+=row.n
  bin.competitive+=row.competitive
 }
 const labels=Object.keys(bins), data=Object.values(bins)
 const step=Math.ceil(Math.max(...data.map(r=>r.n))/4000)*1000
 const x=i=>42+(w-62)*i/Math.max(1,data.length-1), y=v=>12+172*(1-v/(step*4))
 let svg=''
 for(let i=0;i<=4;i++){
  const h=y(i*step)
  svg+=`<path d="M42 ${h}H${w-14}" stroke="#dfe6ef" stroke-dasharray="4 4"/><text x="32" y="${h+4}" text-anchor="end">${i?i*step/1000+'k':0}</text>`
 }
 const stride=Math.ceil(labels.length*54/(w-52))
 labels.forEach((k,i)=>{
  if(i%stride===0)svg+=`<text x="${x(i)}" y="207" text-anchor="middle">${k}</text>`
 })
 ;['n','competitive'].forEach((key,i)=>svg+=line(data.map(r=>r[key]),x,y,colors[i],'area'+i,184))
 $('trend').innerHTML=`<svg width="100%" height="215" font-size="11" fill="#65768e">${svg}<path id="guide" stroke="#91a6bf" stroke-dasharray="3 3"/></svg><div id="tip" hidden></div>`
 $('trend').onpointermove=e=>{
  const i=Math.min(labels.length-1,Math.max(0,Math.round((e.clientX-$('trend').getBoundingClientRect().left-42)/(x(1)-42))))
  $('guide').setAttribute('d','M'+x(i)+' 10V184')
  $('tip').hidden=false
  $('tip').style.left=Math.min(w-155,x(i)+6)+'px'
  $('tip').innerHTML=labels[i]+'<br>Total '+fmt(data[i].n)+'<br>Competitive '+fmt(data[i].competitive)
 }
 $('trend').onpointerleave=()=>{$('tip').hidden=true;$('guide').removeAttribute('d')}
}
function stats({total,months:series,sectors,groups}){
 renderMarkets(total,groups)
 if(!total.n){
  $('cards').innerHTML='<p>No matches. Try a broader selection.</p>'
  $('trend').innerHTML=$('distribution').innerHTML=''
  months=[]
  return
 }
 months=series
 const rate=r=>r.known?100*r.single_count/r.known:null
 $('cards').innerHTML=[
  ['file','Total packages',r=>r.n,fmt,''],
  ['users','Competitive',r=>r.competitive,fmt,pct(100*total.competitive/total.n)+' of packages'],
  ['user','Single-bidder rate',rate,pct,fmt(total.single_count)+' / '+fmt(total.known)+' eligible'],
  ['percent','Median savings',r=>r.savings,pct,'Competitive packages']
 ].map(([symbol,title,get,format,note],i)=>{
  const values=months.map(get).filter(v=>v!=null)
  const min=Math.min(...values),range=Math.max(...values)-min||1
  const spark=values.length>1?line(values,j=>j*100/(values.length-1),v=>31-27*(v-min)/range,colors[i],'spark'+i,38):''
  return `<div class="card" style="--c:${colors[i]}"><div><i>${icon(symbol)}</i>${title}</div><b>${format(get(total))}</b><small>${note}</small><svg class="spark" viewBox="0 0 100 38" preserveAspectRatio="none">${spark}</svg></div>`
 }).join('')
 let start=0
 const stops=sectors.map((r,i)=>{
  const end=start+100*r.n/total.n
  const s=colors[i]+' '+start+'% '+(end-.15)+'%, white '+end+'%'
  start=end
  return s
 })
 $('distribution').innerHTML=`<div class="ring" style="background:conic-gradient(${stops})"><div><b>${fmt(total.n)}</b><small>Packages</small></div></div><div class="keys">${sectors.map((r,i)=>`<button class="key" style="--c:${colors[i]}">${esc(translate(r.sector))}<b>${fmt(100*r.n/total.n,1)}%</b></button>`).join('')}</div>`
 document.querySelectorAll('.key').forEach((btn,i)=>btn.onclick=()=>{$('sector').value=sectors.length===1?'':sectors[i].sector;refresh()})
 trend()
}
const readFields=ids=>Object.fromEntries(ids.map(id=>[id,$(id).value.trim()]))
const common=['y','province','sector']
const reviewFields=['method','flags','bids','low','high','maxSaving','field','q','sort']
let scope={},scopeLabel='',timer
const scales=[[1e12,'trillion'],[1e9,'billion'],[1e6,'million'],[1,'']]
function money(n){
 if(n==null)return '—'
 const [scale,unit]=scales.find(([scale])=>Math.abs(n)>=scale)??[1,'']
 const value=(n/scale).toLocaleString('en-US',{maximumFractionDigits:2})
 return value+' '+(unit?unit+' ':'')+'VND'
}
// Group whole dong for display while keeping plain digits for DuckDB and the model.
function amount(input){
 const digits=input.value.replaceAll(',','')
 if(!digits)return ''
 if(!/^\d+$/.test(digits))return null
 const raw=BigInt(digits).toString()
 const grouped=BigInt(raw).toLocaleString('en-US')
 if(input.value!==grouped){
  const right=input.value.slice(input.selectionStart).replaceAll(',','').length
  input.value=grouped
  let pos=grouped.length
  for(let i=0;i<right&&pos;i++)while(pos&&grouped[--pos]===','){}
  input.setSelectionRange(pos,pos)
 }
 return raw
}
document.querySelectorAll('[data-vnd]').forEach(input=>{
 input.addEventListener('paste',event=>{
  const text=event.clipboardData.getData('text').trim()
  if(!/^\d{1,3}([., ])\d{3}(?:\1\d{3})*$/.test(text))return
  event.preventDefault()
  input.setRangeText(text.replace(/\D/g,''),input.selectionStart,input.selectionEnd,'end')
  input.dispatchEvent(new Event('input',{bubbles:true}))
 })
 input.addEventListener('beforeinput',event=>{
  const pos=input.selectionStart
  if(pos!==input.selectionEnd)return
  if(event.inputType==='deleteContentBackward'&&input.value[pos-1]===',')input.setSelectionRange(pos-1,pos-1)
  if(event.inputType==='deleteContentForward'&&input.value[pos]===',')input.setSelectionRange(pos+1,pos+1)
  if(event.inputType==='insertText'&&/\D/.test(event.data))event.preventDefault()
 })
 input.addEventListener('input',()=>amount(input))
})
const percentage=n=>n==null?'—':ratio(n)
const scoreKeys={rule:'score_rule',forest:'score_iforest',lof:'score_lof'}
const ribbon=n=>n==null?'<small>Unscored</small>':`<span class="flag flag${n}">${n} / 3</span>`
function tiles(data){
 return data.map(([title,value,note,symbol],i)=>`<div class="card" style="--c:${colors[i]}"><div><i>${icon(symbol)}</i>${title}</div><b>${value}</b><small>${note}</small></div>`).join('')
}
function list(p=0){
 page=p
 const params={...readFields([...common,...reviewFields]),...scope,page}
 params.low=amount($('low'))
 params.high=amount($('high'))
 if(params.low===null||params.high===null||params.high&&+params.low>+params.high){
  requests.list?.abort()
  $('error').textContent='Enter whole VND amounts with minimum budget at or below maximum.'
  $('packages').setAttribute('aria-busy','false')
  $('items').innerHTML=$('totals').innerHTML=$('page').textContent=''
  $('prev').disabled=$('next').disabled=true
  return
 }
 $('error').textContent=''
 $('scope').hidden=!scopeLabel
 $('scope').innerHTML=scopeLabel?'<button id="clearScope">'+esc(scopeLabel)+' ×</button>':''
 if(scopeLabel)$('clearScope').onclick=()=>{scope={};scopeLabel='';list()}
 const preset=Object.keys(presets).find(k=>['flags','method','low','high','maxSaving','bids'].every(f=>params[f]===(presets[k][f]??'')))
 document.querySelectorAll('[data-preset]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.preset===preset))
 $('packages').setAttribute('aria-busy','true')
 $('prev').disabled=$('next').disabled=true
 fetchData('list',params,({total:t,items})=>{
  $('packages').setAttribute('aria-busy','false')
  $('totals').innerHTML=tiles([
   ['Matching packages',fmt(t.n),'<span class="outof">of '+fmt(t.all)+' packages</span>','file'],
   ['Award value',money(t.awarded),'','bank'],
   ['Single bidder',fmt(t.singles||0),'Competitive packages','user'],
   ['Multiple flags',fmt(t.consensus||0),'2+ methods','flag']
  ])
  const scoreKey=scoreKeys[params.sort]
  $('scoreLabel').textContent=scoreKey?$('sort').selectedOptions[0].text:'Flags'
  $('items').innerHTML=items.map(r=>`<tr tabindex="0"><td><b>${esc(r.id)}</b><span>${esc(r.title)}</span></td>
  <td>${esc(r.province)}<small>${esc(translate(r.sector))}</small></td>
  <td>${fmt(r.price)}<small>${esc(translate(r.method))}</small></td>
  <td>${percentage(r.saving)}</td><td>${fmt(r.bidders)}</td>
  <td>${scoreKey?score(r[scoreKey]):ribbon(r.flags)}</td><td>${saveButton(r.id)}</td></tr>`).join('')||'<tr><td colspan="7">No packages match these filters. Try Reset or remove a condition.</td></tr>'
  document.querySelectorAll('#items tr[tabindex]').forEach((tr,i)=>{
   tr.onclick=()=>detail(items[i].id)
   tr.onkeydown=e=>{if(e.key==='Enter'&&e.target===tr)tr.click()}
   tr.querySelector('button').onclick=e=>{e.stopPropagation();toggle(items[i]);list(page)}
  })
  $('page').textContent=t.n?fmt(15*p+1)+' – '+fmt(15*p+items.length)+' of '+fmt(t.n):'0'
  $('prev').disabled=!p
  $('next').disabled=15*(p+1)>=t.n
 })
}
const presets={all:{},agree:{flags:'2'},single:{method:'Cạnh tranh',bids:'one'},tight:{maxSaving:'1'},big:{low:'10000000000'}}
function advanced(open){
 $('extra').hidden=!open
 $('advanced').setAttribute('aria-expanded',open)
 const count=['bids','low','high','maxSaving'].filter(id=>$(id).value).length
 $('advanced').textContent=open?'Fewer filters':'More filters'+(count?' ('+count+')':'')
}
function preset(key){
 for(const id of ['method','bids','flags','low','high','maxSaving'])$(id).value=presets[key][id]??''
 advanced(['single','tight','big'].includes(key))
}
function clearReview(){
 preset('all')
 scope={};scopeLabel=''
 $('q').value=''
 $('field').value='title'
 $('q').placeholder='Search notice ID or title…'
 $('sort').value='priority'
}
function openReview(filters,label='',keep=false){
 document.querySelector('dialog').close()
 clearReview()
 if(!keep)common.forEach(k=>$(k).value='')
 for(const [key,value] of Object.entries(filters)){
  if([...common,...reviewFields].includes(key))$(key).value=value
  else scope[key]=value
 }
 scopeLabel=label
 if(filters.bids||filters.low||filters.high)advanced(true)
 if(location.hash==='#review'){refresh();window.scrollTo(0,0)}
 else location.hash='review'
}
function renderMarkets(t,groups){
 $('gap').textContent='Median savings by participation · One bidder '+pct(t.one_bid)+'  /  Two or more '+pct(t.multi)
 $('ranking').innerHTML=groups.length?table(['Group','Packages','Awarded (VND)','Eligible','Single bidder','Median savings'],groups.map(r=>[
  '<button class="marketlink">'+esc(translate(r.display_name))+' ↗</button>',fmt(r.n),fmt(r.awarded),fmt(r.eligible),percentage(r.single_rate),percentage(r.savings)
 ])):'<p>No groups meet this minimum.</p>'
 document.querySelectorAll('.marketlink').forEach((b,i)=>b.onclick=()=>{
  const key=$('group').value
  const r=groups[i]
  openReview({[key==='buyer'?'buyer_id':key]:r.category},key==='buyer'?r.display_name:'',true)
 })
}
function detail(id){
 $('info').textContent='Loading package…'
 const dialog=document.querySelector('dialog')
 if(!dialog.open)dialog.showModal()
 fetchData('detail',{id},r=>{
  if(!r){$('info').textContent='Package unavailable.';return}
  const peer=r.peers, rel=r.relationship, ranks=r.ranks
  const data={
   Buyer:r.buyer,Winner:r.winner,
   ...(r.winner&&rel.awards?{'Wins with this buyer':fmt(rel.wins)+' of '+fmt(rel.awards)+' awards'}:{}),
   'Budget (VND)':fmt(r.budget),'Award (VND)':fmt(r.price),
   Method:translate(r.selection),Province:r.province,'Result posted':r.published
  }
  const share=rank=>{const v=100*rank/ranks.n;return v<.1?'Top <0.1%':'Top '+fmt(v,1)+'%'}
  // Peer comparison gives context. It does not explain Isolation Forest or LOF scores.
  const comparison=table(['','This package','Similar packages'],[
   ['Bidders','<b>'+fmt(r.bidders)+'</b>',r.method==='Cạnh tranh'&&peer.single_rate!=null?fmt(100*peer.single_rate,1)+'% had one bidder':'—'],
   ['Savings','<b>'+percentage(r.saving)+'</b>',peer.typical==null?'—':percentage(peer.typical)+' median']])
  const detectors=ranks?'<h3>Flagged by '+r.flags+' of 3 methods</h3>'+table(['Method','Most unusual','Result'],
   [['Rules',ranks.rule_rank],['Isolation Forest',ranks.forest_rank],['Local Outlier Factor',ranks.lof_rank]].map(
    ([name,rank])=>[name,share(rank),rank<=ranks.k?'<b>Flagged</b>':'Not flagged'])):'<h3>'+(r.flags==null?'Not scored':'Flagged by '+r.flags+' of 3 methods')+'</h3>'
  const canPlan=r.method==='Cạnh tranh'&&['DTRR','CHCT','DTHC'].includes(r.kind)&&r.province&&r.budget>0
  $('info').innerHTML=`<small>${esc(id)} · ${esc(translate(r.sector))}</small><h2>${esc(r.title)}</h2>
   <div class="actions">${saveButton(id)}${canPlan?'<button id="simulate">Use in planner</button>':''}</div>
   <div class="context"><h3>${r.flags?'Why look at this package?':'Compared with similar packages'}</h3>${comparison}
   <small>${fmt(peer.n)} similar packages · ${r.y}, same sector and method, 0.5–2× budget</small></div>
   ${detectors}<dl>${Object.entries(data).map(([k,v])=>'<dt>'+k+'</dt><dd>'+esc(v)+'</dd>').join('')}</dl>
   <div class="actions">${r.buyer_id?'<button id="byBuyer">All buyer packages ↗</button>':''}${r.winner?'<button id="byWinner">All winner packages ↗</button>':''}</div>
   <small>A flag is not proof of wrongdoing. Check the source documents.</small>`
  dialog.scrollTop=0
  $('info').querySelector('.bookmark').onclick=e=>{toggle(r);e.currentTarget.textContent=saved[id]?'★ Saved':'☆ Save';if(active()==='saved')renderSaved();if(active()==='review')list(page)}
  if(r.buyer_id)$('byBuyer').onclick=()=>openReview({buyer_id:r.buyer_id},r.buyer)
  if(r.winner)$('byWinner').onclick=()=>openReview({winner:r.winner},r.winner)
  if(canPlan)$('simulate').onclick=()=>{dialog.close();fromPackage(r)}
 })
}
function active(){
 const key=location.hash.slice(1)
 return Object.hasOwn(pages,key)&&key!=='packages'?key:'home'
}
function refresh(){
 const tab=active()
 document.querySelectorAll('nav a').forEach(a=>a.classList.toggle('active',a.hash==='#'+(steps.includes(tab)?'models':tab)))
 $('error').textContent=''
 $('filters').hidden=!['overview','review'].includes(tab)
 for(const key of ['home','overview','review','planner','saved','study'])$(key).hidden=key!==(steps.includes(tab)||tab==='glossary'?'study':tab)
 document.querySelector('h1').textContent=pages[tab][0]
 $('subtitle').textContent=pages[tab][1]
 if(tab==='review')list()
 else if(tab==='home')fetchData('list',{},({total})=>{if(active()==='home')$('subtitle').textContent=fmt(total.all)+' public tender packages in Vietnam. No one can read them all.'})
 else if(tab==='overview')fetchData('stats',readFields([...common,'group','rank','minimum']),stats)
 else if(tab==='planner'){recalculate();evaluatePlan()}
 else if(tab==='saved')renderSaved()
 else showStudy(tab)
}
for(const [id,values] of Object.entries({sector:sectors,method:methods})){
 for(const [value,label] of Object.entries(values))$(id).add(new Option(label,value))
}
$('prev').onclick=()=>list(page-1)
$('next').onclick=()=>list(page+1)
$('period').onchange=trend
for(const id of [...common,'group','rank','minimum'])$(id).onchange=refresh
for(const id of reviewFields){
 const control=$(id)
 if(control.tagName==='INPUT')control.oninput=()=>{clearTimeout(timer);timer=setTimeout(()=>list(),330)}
 else control.onchange=()=>{
  $('q').placeholder='Search ID or '+$('field').value+'…'
  list()
 }
}
$('advanced').onclick=()=>advanced($('extra').hidden)
document.querySelectorAll('[data-preset]').forEach(b=>b.onclick=()=>{
 if(scope.kind){scope={};scopeLabel=''}
 preset(b.dataset.preset)
 list()
})
$('reset').onclick=()=>{
 for(const id of [...common,'period','minimum','group','rank'])$(id).selectedIndex=0
 clearReview()
 refresh()
}
window.onresize=trend
window.onhashchange=()=>{refresh();window.scrollTo(0,0)}
initWorkspace()
refresh()
