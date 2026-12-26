const storageKey='procurement:reviews:v1'
let saved=JSON.parse(localStorage.getItem(storageKey)||'{}')
function saveButton(id){
 return '<button class="bookmark" aria-label="Save or remove '+esc(id)+'">'+(saved[id]?'★ Saved':'☆ Save')+'</button>'
}
function persist(){
 localStorage.setItem(storageKey,JSON.stringify(saved))
 $('savedCount').textContent=Object.keys(saved).length
}
function toggle(r){
 if(saved[r.id])delete saved[r.id]
 else saved[r.id]={...r,status:'To review',notes:''}
 persist()
}
const exportFields=['id','title','buyer','winner','province','sector','method','budget','price','bidders','saving','flags','score_rule','score_iforest','score_lof','status','notes']
function exportCSV(){
 const encode=v=>{
  let s=String(v??'')
  if(typeof v==='string'&&/^\s*[=+@-]/.test(s))s="'"+s
  return '"'+s.replaceAll('"','""')+'"'
 }
 const lines=[exportFields.join(','),...Object.values(saved).map(r=>exportFields.map(key=>encode(r[key])).join(','))]
 const link=document.createElement('a')
 link.href=URL.createObjectURL(new Blob(['\ufeff'+lines.join('\r\n')],{type:'text/csv;charset=utf-8'}))
 link.download='procurement-review.csv'
 link.click()
 setTimeout(()=>URL.revokeObjectURL(link.href),1000)
}
function bindRecords(host){
 host.querySelectorAll('.record').forEach(b=>b.onclick=()=>detail(b.dataset.id))
}
function renderSaved(){
 const entries=Object.values(saved)
 if(!entries.length){
  $('saved').innerHTML=panel('Nothing saved yet','<a class="primary" href="#review">Find packages →</a>')
  return
 }
 $('saved').innerHTML=`<article><div class="bar"><h2>${entries.length} saved · ${fmt(entries.reduce((a,r)=>a+(r.price||0),0))} VND awarded</h2><button id="export">Download CSV</button></div>
 ${table(['Notice','Award (VND)','Savings','Bidders','Flags','Status','Notes',''],entries.map(r=>[
 record(r.id),fmt(r.price),percentage(r.saving),fmt(r.bidders),ribbon(r.flags),
 '<select aria-label="Review status"><option>To review</option><option>In review</option><option>Reviewed</option></select>',
 '<textarea rows="2" aria-label="Notes" placeholder="Add a note…"></textarea>','<button class="remove">Remove</button>']))}</article>`
 bindRecords($('saved'))
 $('export').onclick=exportCSV
 $('saved').querySelectorAll('tbody tr').forEach((tr,i)=>{
  const r=entries[i],select=tr.querySelector('select'),notes=tr.querySelector('textarea')
  select.value=r.status
  notes.value=r.notes
  select.onchange=()=>{r.status=select.value;persist()}
  notes.oninput=()=>{r.notes=notes.value;persist()}
  tr.querySelector('.remove').onclick=()=>{if(!r.notes||confirm('Remove this package and its notes?')){toggle(r);renderSaved()}}
 })
}
let form,fields,chosenBuyer,baseline,modelTimer,evalTimer,searchTimer,inputTimer
let errorGroup='fp'
function selectBuyer(b){
 chosenBuyer=b
 $('buyerSearch').value=''
 $('suggest').innerHTML=''
 $('buyerLabel').textContent='Loading buyer history…'
 requests.predict?.abort()
 $('prediction').textContent='Loading buyer history…'
 fetchData('history',{buyer_id:b.buyer_id,month:fields.month.value},r=>{
  for(const k of ['history','singles','recent'])fields[k].value=r[k]
  $('buyerLabel').textContent=b.buyer
  recalculate()
 })
}
function manual(){
 requests.history?.abort()
 chosenBuyer=null
 $('buyerLabel').textContent=''
}
function fromPackage(r){
 form.reset()
 $('sourcePlan').hidden=false
 $('sourcePlan').textContent='Based on '+r.id+' · simulated for 2026'
 for(const k of ['province','sector','kind','budget','procedure','funding','online']){
  const input=fields[k]
  if(input.tagName!=='SELECT'||Array.from(input.options).some(o=>o.value===String(r[k])))input.value=r[k]
 }
 fields.plan.value=r.plan>=r.budget?r.plan:''
 fields.month.value='10'
 if(r.buyer_id)selectBuyer(r)
 else manual()
 location.hash='planner'
}
function initWorkspace(){
 $('savedCount').textContent=Object.keys(saved).length
 form=$('scenario')
 fields=form.elements
 for(const [value,label] of Object.entries(sectors))fields.sector.add(new Option(label,value,label==='Goods',label==='Goods'))
 for(let i=4;i<=10;i++)fields.month.add(new Option(['April','May','June','July','August','September','October'][i-4],i,i===10,i===10))
 fetchData('options',{},names=>{
  for(const name of names){
   $('province').add(new Option(name,name))
   fields.province.add(new Option(name,name,name==='Hà Nội',name==='Hà Nội'))
  }
  if(active()==='planner')recalculate()
 })
 manual()
 form.onsubmit=e=>e.preventDefault()
 form.oninput=e=>{
  const k=e.target.name
  if(!k)return
  if(k==='month'&&chosenBuyer){selectBuyer(chosenBuyer);return}
  if(['history','recent','singles'].includes(k))manual()
  clearTimeout(inputTimer)
  inputTimer=setTimeout(recalculate,180)
 }
 $('buyerSearch').oninput=e=>{
  clearTimeout(searchTimer)
  requests.buyers?.abort()
  $('suggest').innerHTML=''
  const q=e.target.value.trim()
  if(q.length<2)return
  searchTimer=setTimeout(()=>fetchData('buyers',{q},rows=>{
   $('suggest').innerHTML=rows.length?rows.map(b=>'<button type="button">'+esc(b.buyer)+' · '+fmt(b.n)+'</button>').join(''):'No matching buyers.'
   $('suggest').querySelectorAll('button').forEach((btn,i)=>btn.onclick=()=>selectBuyer(rows[i]))
  }),250)
 }
 $('clearPlan').onclick=()=>{
  baseline=null;form.reset();manual();$('sourcePlan').hidden=true;$('suggest').innerHTML='';recalculate()
 }
 $('threshold').oninput=()=>{
  $('cutValue').textContent=$('threshold').value+'%'
  evaluatePlan()
  updateDecision()
 }
}
let currentProbability,peerRate
function explainPrediction(values){
 const names={
  linh_vuc:'Sector',tinh_thanh:'Province',hinh_thuc_raw:'Method',plan_type:'Plan type',
  phuong_thuc:'Procedure',log_gia_goi:'Budget',nam:'Year',thang_trong_nam:'Month',
  qua_mang:'Online submission',lich_su_ty_le_1nt:'Buyer single-bid rate',
  lich_su_log_so_goi:'Prior openings',log_so_goi_30_ngay:'Recent postings',
  ty_trong_gia_kh:'Share of plan budget'
 }
 const top=Object.entries(values??{}).sort((a,b)=>Math.abs(b[1])-Math.abs(a[1])).slice(0,4)
 if(!top.length)return ''
 return '<h3>What drives this estimate?</h3>'+top.map(([key,v])=>
  `<div class="driver"><span>${names[key]??esc(key)}</span><div><i style="width:${Math.abs(v)*48/(Math.abs(top[0][1])||1)}%;${v<0?'right:50%;background:#099983':'left:50%'}"></i></div><b>${v>0?'Raises':'Lowers'} risk</b></div>`
 ).join('')
}
function updateDecision(){
 if(!$('decision'))return
 const cut=$('threshold').value
 const high=currentProbability>=Number(cut)/100
 $('decision').className=high?'alert high':'alert'
 $('decision').textContent=high?'High risk of a single bidder. Review the requirements before posting.':'Below the '+cut+'% review threshold.'
 $('benchmark').textContent=peerRate==null?'—':fmt(100*peerRate,1)+'%'
}
function recalculate(){
 clearTimeout(modelTimer)
 requests.predict?.abort()
 requests.peers?.abort()
 peerRate=null
 if(!fields.province.value)return
 const p=Object.fromEntries(new FormData(form))
 p.budget=amount(fields.budget)
 p.plan=amount(fields.plan)
 const problem=!form.checkValidity()||!+p.budget||+p.budget>1e18||p.plan===null?'Enter valid positive VND amounts and whole, nonnegative counts.':
  +p.singles>+p.history?'Single bids cannot exceed prior openings.':
  p.plan&&+p.plan<+p.budget?'Plan total must cover the package budget.':''
 $('budgetHint').textContent=problem?'':'Budget · '+money(+p.budget)+(p.plan?' · '+ratio(p.budget/p.plan)+' of plan':'')
 if(problem){
  $('prediction').textContent=problem
  $('similar').innerHTML=''
  return
 }
 fetchData('predict',p,r=>{
  if(r.state!=='ready'){
   $('prediction').textContent=r.state==='training'?'Training the model locally. Results will appear automatically…':'Model unavailable. Check server logs.'
   if(r.state==='training'&&active()==='planner')modelTimer=setTimeout(recalculate,2000)
   return
  }
  currentProbability=r.probability
  const changes=baseline?Object.keys(p).filter(k=>baseline.p[k]!==p[k]).map(k=>({kind:'method',singles:'single bids',history:'prior openings',recent:'30-day volume'}[k]||k)):[]
  const diff=baseline?(r.probability-baseline.probability)*100:0
  $('prediction').innerHTML=`<h2>Chance of a single bidder</h2>
  <div class="versus"><div>This tender<div class="prob">${fmt(100*r.probability,1)}%</div></div><div>Similar tenders<div class="prob" id="benchmark">—</div></div></div>
  <p id="decision"></p>
  ${explainPrediction(r.contributions)}
  ${baseline?`<div class="context">Pinned <b>${fmt(100*baseline.probability,1)}%</b> · change <b>${diff>0?'+':''}${fmt(diff,1)} pp</b><p>${changes.length?'Changed inputs · '+changes.join(', '):'Edit an input to compare scenarios.'}</p></div>`:''}
  <div class="actions"><button class="primary" id="pin">${baseline?'Replace baseline':'Pin for comparison'}</button>${baseline?'<button id="restore">Restore inputs</button>':''}</div>
  <small>Estimated from past tenders. Changing an input does not prove cause.</small>`
  updateDecision()
  $('pin').onclick=()=>{baseline={p,probability:r.probability,buyer:chosenBuyer};recalculate()}
  if(baseline)$('restore').onclick=()=>{
   for(const k in baseline.p)fields[k].value=baseline.p[k]
   if(baseline.buyer)selectBuyer(baseline.buyer)
   else {manual();recalculate()}
  }
 })
 fetchData('peers',p,r=>{
  peerRate=r.n?r.singles/r.n:null
  updateDecision()
  $('similar').innerHTML=`<h2>Similar tenders</h2><p>${fmt(r.n)} tenders · same province, sector and method, 0.5–2× budget</p>`+
   (r.n?'<p><b>'+ratio(r.singles/r.n)+'</b> had one bidder · '+percentage(r.savings)+' median savings</p>'+
    table(['Notice ID','Budget (VND)','Bidders'],r.items.map(x=>[record(x.id),fmt(x.budget),fmt(x.bidders)]))+
    '<button id="openPeers">Review similar tenders ↗</button>':'<small>No matches. Try another province or budget.</small>')
  bindRecords($('similar'))
  if(r.n)$('openPeers').onclick=()=>openReview({province:p.province,sector:p.sector,kind:p.kind,method:'Cạnh tranh',bids:'positive',low:Math.ceil(+p.budget/2),high:+p.budget*2},fields.kind.selectedOptions[0].text+' · similar tenders')
 })
}
function evaluatePlan(){
 clearTimeout(evalTimer)
 fetchData('evaluate',{threshold:$('threshold').value,group:errorGroup},r=>{
  if(r.state!=='ready'){
   $('evaluation').textContent=r.state==='training'?'Preparing holdout results…':'Holdout unavailable.'
   if(r.state==='training'&&active()==='planner')evalTimer=setTimeout(evaluatePlan,2000)
   return
  }
  const {tp,fp,tn,fn}=r.counts
  const precision=tp+fp?tp/(tp+fp):null
  $('evaluation').innerHTML=`<p><b>${fmt(tp+fp)} of ${fmt(r.count)}</b> later tenders flagged · Precision <b>${percentage(precision)}</b> · Recall <b>${percentage(tp/(tp+fn))}</b></p>
  <div class="matrix">${Object.entries({tp:'Single bids caught',fp:'False alarms',fn:'Single bids missed',tn:'Correctly cleared'}).map(([k,label])=>`<button aria-pressed="${k===errorGroup}" data-group="${k}">${label}<b>${fmt(r.counts[k])}</b></button>`).join('')}</div>
  <h3>Example cases</h3><div class="actions">${r.examples.map(x=>record(x.id)+' '+ratio(x.score)).join(' ')||'No cases at this threshold.'}</div>
  <small>${esc(r.model)}, tested on notices posted after ${esc(r.cutoff)}.</small>`
  $('evaluation').querySelectorAll('[data-group]').forEach(b=>b.onclick=()=>{errorGroup=b.dataset.group;evaluatePlan()})
  bindRecords($('evaluation'))
 })
}
