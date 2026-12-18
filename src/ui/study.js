const sectors={'Tư vấn':'Consulting','Hàng hóa':'Goods','Xây lắp':'Works','Phi tư vấn':'Non-consulting','Hỗn hợp':'Mixed'}
const methods={'Cạnh tranh':'Competitive','Chỉ định thầu':'Direct award','Khác':'Other'}
const terms={
 ...sectors,...methods,'Chào hàng cạnh tranh':'Competitive quotation','Tự thực hiện':'Self-performance',
 'Chào hàng cạnh tranh rút gọn':'Simplified competitive quotation','Đấu thầu hạn chế':'Restricted bidding',
 'Đấu thầu rộng rãi':'Open bidding','Mua sắm trực tiếp':'Direct procurement',
 'Tham gia thực hiện của cộng đồng':'Community participation','Chào giá trực tuyến':'Online quotation',
 'Chỉ định thầu rút gọn':'Simplified direct award','Đàm phán giá':'Price negotiation',
 'Lựa chọn nhà thầu trường hợp đặc biệt':'Special selection','Chào giá trực tuyến rút gọn':'Simplified online quotation',
 'Lớp đa số (tham chiếu)':'Majority','Chỉ lịch sử bên mời thầu (tham chiếu)':'Buyer history',
 'Gói thầu':'Package','Thông báo mời thầu (TBMT)':'Tender notice','Kế hoạch lựa chọn nhà thầu (KHLCNT)':'Procurement plan',
 'Kết quả lựa chọn nhà thầu (KQLCNT)':'Award result','Bên mời thầu':'Buyer','Nhà thầu':'Bidder','Nhà thầu trúng':'Winner',
 'Giá gói thầu':'Package budget','Giá trúng thầu':'Award price','Tỷ lệ tiết kiệm':'Savings rate',
 'Chỉ một nhà thầu tham dự':'Single bidder','Mẫu số':'Denominator','Trung vị':'Median','Điểm phần trăm':'Percentage point',
 'Khoảng tin cậy':'Confidence interval','Kiểm định dấu':'Sign test','Mốc tham chiếu':'Baseline',
 'Kiểm định chéo theo thời gian':'Temporal cross-validation','Rò rỉ dữ liệu':'Data leakage','Thử bỏ nhóm đặc trưng':'Ablation',
 'Tỷ lệ dự đoán dương đúng trong số dự đoán dương':'Precision','Tỷ lệ phát hiện trong số ca dương thực tế':'Recall',
 'Diện tích dưới đường cong ROC':'ROC AUC','Trung bình điều hòa của precision và recall':'F1',
 'Điểm bất thường':'Anomaly score','Mức đồng thuận':'Agreement','Giao chia hợp':'Jaccard index',
 'Phân cụm':'Clustering','Cộng đồng':'Community','Gắn cờ để rà soát':'Flag for review'
}
const translate=s=>terms[s]??s
const steps=['data','competition','savings','models','anomalies','extensions']
const labels=['Data quality','Competition','Savings','Prediction','Anomalies','Extensions']
const pages={
 review:['Package review','Find awards to investigate and save evidence for follow-up.'],
 saved:['Saved packages','Compare awards, record review notes and export your shortlist. Saved in this browser only.'],
 planner:['Tender planner','Estimate single-bidder risk before opening. Change any input to recalculate.'],
 overview:['Market benchmarks','27 Feb 2024 – 2 Oct 2026 · National e-procurement records'],
 packages:['Package explorer','Select a row to inspect the award. Titles and names retain their original Vietnamese spelling.'],
 data:['What does one row represent?','Follow a tender from collection to a unique package.'],
 competition:['How common is a single bidder?','The answer depends on which competitive packages we count.'],
 savings:['Do savings differ by bidder count?','Savings = 100 × (1 − award price / package budget). Each package carries equal weight.'],
 models:['Can we predict a single bidder?','Before opening · Rank competitive tenders using information available when posted.'],
 anomalies:['Does one bidder trigger a flag?','After award · Compare three screening methods and inspect individual records.'],
 extensions:['What other patterns emerge?','Exploratory analysis of package types and buyer–winner relationships.'],
 glossary:['English–Vietnamese glossary','Procurement terms, model evaluation and statistical concepts.']
}
function table(headers,body){
 if(!body.length)return '<p>No saved rows available.</p>'
 return '<div class="scroll"><table><thead><tr>'+headers.map(h=>'<th>'+h+'</th>').join('')+'</tr></thead><tbody>'+
 body.map(row=>'<tr>'+row.map(v=>'<td>'+v+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>'
}
const panel=(title,body)=>'<article><h2>'+title+'</h2>'+body+'</article>'
const note=s=>'<p class="note">'+s+'</p>'
const more=(title,s)=>'<details><summary>'+title+'</summary>'+s+'</details>'
const pair=(a,b)=>'<div class="pair">'+a+b+'</div>'
const score=v=>fmt(v,4)
const ratio=v=>pct(100*v)
const bars=(list,max=Math.max(...list.map(r=>r[1])))=>list.map(([name,value,label],i)=>
 `<div class="metric"><div class="bar"><span>${esc(name)}</span><b>${label??fmt(value)}</b></div><div class="track"><div style="width:${100*value/max}%;background:${colors[i%5]}"></div></div></div>`).join('')
const record=id=>'<button class="record" data-id="'+esc(id)+'">'+esc(id)+' ↗</button>'
const unavailable='<p>Saved results unavailable. Check the files in reports/tables.</p>'
function dataPage({data:[r],quality:q,missing}){
 const fields={gia_trung_thau:'Award price',ten_du_an:'Project title',tinh_thanh:'Province',nha_thau_trung_thau:'Winner',so_nha_thau_tham_du:'Bidder count',thoi_gian_thuc_hien_hop_dong:'Contract duration'}
 return note(fmt(r.packages)+' rows · '+fmt(r.unique_ids)+' distinct notice IDs. '+(r.packages===r.unique_ids?'Each package appears once.':'Check duplicate or missing IDs.'))+
 pair(panel('From public records to packages',
 '<p>The crawler collects tender notices, award results and procurement plans from muasamcong.mof.gov.vn. The pipeline parses compressed batches, resolves duplicate notice IDs and joins plans by plan ID.</p>'+
 '<h3>December 2026 quality report</h3>'+
 table(['Processing stage','Records'],[['Raw notices and results','1,593,673'],['Repeat IDs removed','−35,650'],['Outside the plan-type scope','−167,618'],['Packages retained','1,390,405']])+
 '<p>98.4% matched a plan. Plan type approximates public funding, so coverage is imperfect.</p>'),
 panel('What is missing?',
 bars([['With an award price',q.awarded,ratio(q.awarded/r.packages)],['Without an award price',r.packages-q.awarded,ratio(1-q.awarded/r.packages)]],r.packages)+
 '<p>'+fmt(q.extreme)+' price ratios fall outside 0.30–1.20. See Savings for a sensitivity check.</p>'+
 table(['Field · saved report','Missing','With award¹'],missing.filter(x=>fields[x.field]).map(x=>[fields[x.field],pct(x.missing_pct),pct(x.missing_pct_with_result)]))+
 '<small>¹ Missing among awarded packages. Recent notices have had less time to receive results.</small>'))+
 more('Reproduce the pipeline and view software credits',`<p>Run from the project root. The fixture uses separate synthetic data. The final command queries the real dataset.</p><pre>python scripts/generate_fixture.py
python run_pipeline.py all --data fixture
python -m pytest
python scripts/demo_duckdb.py --all</pre>
 <p>Collection uses requests and PyYAML. Processing uses pandas, NumPy and PyArrow. DuckDB runs the queries. SciPy, scikit-learn, LightGBM and NetworkX support analysis. Matplotlib produces report figures. Tests use pytest.</p>`)
}
function competitionPage({data:[r],methods,places}){
 const n=r.total-r.missing-r.below_one
 const budgets=methods.reduce((a,b)=>a+b.budget,0)
 return note(fmt(r.single)+' packages recorded exactly one bidder. Excluding unknown and nonpositive counts changes the denominator.')+
 pair(panel('Same numerator, two rates',bars([
  ['All '+fmt(r.total)+' competitive packages with savings',r.pct_all,pct(r.pct_all)],
  [fmt(n)+' with a positive bidder count',r.pct_known_positive,pct(r.pct_known_positive)]
 ],100)+'<p>'+fmt(r.missing)+' counts are missing and '+fmt(r.below_one)+' are below one. The overview and the savings comparison use the second group.</p>'),
 panel('Top five provinces by package count',bars(places.map(r=>[r.place,r.n]))))+
 panel('Procurement methods across the full dataset',table(['Method','Packages','Share of budget','Median savings'],methods.map(r=>[translate(r.method),fmt(r.n),ratio(r.budget/budgets),pct(r.savings)]))+
 '<p>Direct awards account for many small packages. Only competitive methods enter the single-bidder analysis.</p>')
}
function savingsPage({data,groups}){
 const [a,b]=data
 if(!a||!b)return '<p>Both groups are needed to compare savings.</p>'
 return note('Median savings differ by '+fmt(b.median_pct-a.median_pct,2)+' percentage points. Sector, size and buyer characteristics could influence both measures. The gap is descriptive.')+
 pair(panel('Median savings by participation',bars(data.map(r=>[r.bidders+' bidder'+(r===a?'':'s')+' · '+fmt(r.packages)+' packages',r.median_pct,pct(r.median_pct)]))+
 '<h3>Exclude extreme price ratios</h3><p>Keeping awards between 30% and 120% of budget gives '+pct(a.filtered_pct)+' versus '+pct(b.filtered_pct)+'.</p>'+
 '<h3>Uncertainty · December 2026 inference report</h3><p>Resampling buyers 1,999 times gives a 95% interval of <b>6.34–7.07 percentage points</b> for the overall gap. Among buyers with both groups and no tie, 81.06% have a positive gap (two-sided sign test, p &lt; 0.0001).</p>'),
 panel('Do the groups differ within each segment?',table(['Year or sector','1 bidder','2+ bidders','Gap (pp)'],groups.map(r=>[translate(r.category),pct(r.one_bid),pct(r.multi),r.multi==null||r.one_bid==null?'—':fmt(r.multi-r.one_bid,2)]))+'<small>Publication year and sector are separate breakdowns. The first and last years are partial.</small>'))
}
function predictionPage({data,metrics:m,ablation,importance,deciles}){
 if(!data.length)return unavailable
 const best=data[0], baseline=data.find(r=>r.method==='Buyer history')
 const headline=note(esc(best.method)+' led five-fold temporal cross-validation (ROC AUC '+score(best.cv_auc)+'). Its later test AUC was '+score(best.test_auc)+(baseline?' versus '+score(baseline.test_auc)+' for buyer history alone.':'.'))
 const leaderboard=panel('Saved experiments · ranked by validation AUC',
 table(['Model','Mean CV AUC','Test AUC','Test F1'],data.map(r=>[esc(r.method),score(r.cv_auc),score(r.test_auc),score(r.test_f1)]))+
 '<p>ROC AUC measures ranking across thresholds. F1 balances precision and recall at a chosen threshold. Selecting by the later test scores would bias the evaluation.</p>')
 if(!m?.comparison)return headline+leaderboard+unavailable
 const c=m.confusion_best
 const features={lich_su_ty_le_1nt:'Buyer single-bid rate',tinh_thanh:'Province',linh_vuc:'Sector',lich_su_log_so_goi:'Buyer volume (log)',log_gia_goi:'Budget (log)'}
 return headline+pair(leaderboard,panel('Which packages enter the model?',
 '<p>Predict one bidder versus two or more. The '+fmt(m.rows)+' competitive records have a positive budget, buyer ID, posting date and a positive bidder count. Savings can be missing.</p>'+
 table(['Time split','Packages'],[['Training',fmt(m.train_rows)],['Labels unavailable at cutoff',fmt(m.rows-m.train_rows-m.test_rows)],['Test after '+esc(m.test_after),fmt(m.test_rows)]])+
 '<p>Buyer history uses only bids opened before each posting. Current bidder count, award price and savings are excluded from inputs. The test set covers the last six months.</p>'))+
 pair(panel('Which inputs help?',table(['Feature set','Inputs','Test AUC'],ablation.map((r,i)=>[['Package details','+ Buyer history','+ Volume and budget share','+ Bidding window'][i],r.so_dac_trung,score(r.ROC_AUC)]))+
 '<p>The main model uses 13 features. Extensions to the submission deadline could leak future information, so the bidding window is a sensitivity check only.</p>'),
 panel('Largest AUC drops after shuffling',bars(importance.slice(0,5).map(r=>[features[r.feature]??r.feature,Object.values(r).at(-1),score(Object.values(r).at(-1))]))+'<small>Permutation importance measures reliance on each input.</small>'))+
 more('Test metrics, errors and calibration',table(['Model','PR AUC','Accuracy','Precision','Recall','F1','Brier ↓','CV AUC SD'],m.comparison.map(r=>[esc(translate(r.model)),...[r.test_PR_AUC,r.test_accuracy,r.test_precision,r.test_recall,r.test_F1,r.test_brier,r.cv_ROC_AUC_std].map(score)]))+
 pair(panel(esc(m.best_model)+' at threshold 0.50',table(['Actual','Predicted 1','Predicted 2+'],[['1 bidder',fmt(c.tp),fmt(c.fn)],['2+ bidders',fmt(c.fp),fmt(c.tn)]])+
 '<p>'+fmt(c.fp)+' false alarms and '+fmt(c.fn)+' missed single bids. Set any operational threshold using review capacity and the cost of missed cases.</p><p>Test AUC with buyer history was '+score(m.auc_with_history)+' versus '+score(m.auc_without_history)+' for buyers without history.</p>'),
 panel('Predicted and observed single bids',table(['Decile','Packages','Predicted','Observed'],deciles.map(r=>[r.nhom,fmt(r.so_goi),ratio(r.xac_suat_du_doan_tb),ratio(r.ty_le_1nt_thuc_te)])))))
}
function anomaliesPage({data,summary:s,cases}){
 const r=data[0]
 const example=r?panel('Live package check',record(r.ma_tbmt)+'<p>'+fmt(r.bidders)+' bidder · '+pct(r.savings_pct)+' savings · <b>'+r.flags_out_of_three+' of 3 flags</b></p><p>Single participation alone does not guarantee a flag. Select the notice ID to inspect all three scores.</p>'):panel('Live package check','Example or scores unavailable.')
 if(!s?.agreement)return example+unavailable
 return note('Each method flags its top '+ratio(s.contamination)+' ('+fmt(s.k_flagged_per_method)+' of '+fmt(s.rows)+' scored awards). There are no verified violation labels. Flags prioritize review and cannot establish misconduct.')+
 pair(example,panel('How many methods agree?',bars(Object.entries(s.consensus_counts).map(([k,n])=>[k+' of 3 methods',n,fmt(n)]),s.rows)))+
 pair(panel('Three ways to screen awards',
 '<p>Include direct awards and competitive packages with a usable price ratio, buyer and winner.</p><p><b>Rules</b> weight a competitive single bid at 40%, proximity to budget at 30% (95–99% ramp) and repeat wins with the buyer in 180 days at 30% (capped at six).</p><p><b>Isolation Forest</b> finds records that random splits isolate quickly. <b>Local Outlier Factor (LOF)</b> compares local density with nearby packages.</p>'),
 panel('Overlap between methods',table(['Pair','Jaccard','Spearman'],s.agreement.map(a=>[esc(a.cap),score(a.jaccard_flagged),score(a.spearman_score)]))+
 '<p>Jaccard divides shared flags by all distinct flags in a pair. Spearman compares score rankings. Low overlap means the methods surface different cases.</p>'))+
 panel('Review queue · saved examples',table(['Notice ID','Bidders','Award / budget','Wins in 180 days','Rule','Isolation Forest','LOF','Flags'],cases.map(x=>[record(x.ma_tbmt),fmt(x.so_nha_thau_tham_du),ratio(x.ty_le_trung_thau),fmt(x.wins_in_window),score(x.score_rule),score(x.score_iforest),score(x.score_lof),x.n_methods_flagged])))
}
function extensionsPage({clusters,silhouette,network}){
 return panel('K-means · package profiles',table(['Cluster','Packages','Main sector','Median budget (VND)','Median savings','Mean bidders','Direct awards'],clusters.map(r=>[r.cluster,fmt(r.so_goi),translate(r.linh_vuc_chinh),fmt(r.gia_goi_trung_vi_ty*1e9),ratio(r.tiet_kiem_trung_vi),fmt(r.so_nha_thau_tb,2),ratio(r.ty_le_chi_dinh)]))+
 '<p>Clusters use price, savings, participation and procurement method. Higher silhouette scores indicate better separation.</p>')+
 pair(panel('Choosing the number of clusters',bars(silhouette.map(r=>['K = '+r.k,r.silhouette,score(r.silhouette)]),1)),
 panel('Louvain · buyer and winner communities','<p>Links count awards between buyers and winners. Internal share measures how often winners receive awards inside their community. Specialization or geography could also explain concentration.</p>'+
 table(['Group','Buyers','Winners','Internal wins','Share'],network.map(r=>[r.community,r.so_ben_moi_thau,r.so_nha_thau,r.so_goi,ratio(r.ty_le_khep_kin)]))))
}
function showStudy(tab){
 const host=$('study')
 requests.study?.abort()
 if(tab==='glossary'){
  host.innerHTML=panel('Reference · '+Object.keys(terms).length+' terms','<input type="search" id="lookup" placeholder="Find a term in either language…" aria-label="Search glossary"><div id="matches"></div>')
  const entries=Object.entries(terms).sort((a,b)=>a[1].localeCompare(b[1]))
  const normalize=s=>s.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replaceAll('đ','d')
  $('lookup').oninput=()=>{
   const hits=entries.filter(row=>normalize(row.join(' ')).includes(normalize($('lookup').value)))
   $('matches').innerHTML=hits.length?table(['English','Tiếng Việt'],hits.map(([vn,en])=>[en,vn])):'<p>No matching terms.</p>'
  }
  $('lookup').oninput()
  return
 }
 const i=steps.indexOf(tab)
 const step=i===5?'extensions':String(i+1)
 host.innerHTML='<div class="steps">'+steps.map((key,j)=>`<a href="#${key}" class="${j===i?'current':''}">${labels[j]}</a>`).join('')+'</div><div id="result">Loading study results…</div>'
 fetchData('study',{step},r=>{
  const render=[dataPage,competitionPage,savingsPage,predictionPage,anomaliesPage,extensionsPage][i]
  const source=i===5?'Saved experiments':i===3?'DuckDB · Saved experiments':'DuckDB · Full dataset'
  const query=r.sql?'<button id="sql" aria-expanded="false">View SQL</button>':''
  $('result').innerHTML='<div class="bar studybar"><small>'+source+' · Full research sample</small>'+query+'</div>'+
   '<pre id="statement" hidden>'+esc(r.sql)+'</pre>'+render(r)
  if(r.sql)$('sql').onclick=()=>{
   const open=$('statement').hidden
   $('statement').hidden=!open
   $('sql').setAttribute('aria-expanded',open)
   $('sql').textContent=open?'Hide SQL':'View SQL'
  }
  host.querySelectorAll('.record').forEach(btn=>btn.onclick=()=>detail(btn.dataset.id))
 })
}

