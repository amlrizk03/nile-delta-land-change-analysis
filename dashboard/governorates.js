const provinceMetrics={
 agriculture_pct:['Tarım Alanı Oranı','cover','%'],
 built_share:['Yapılaşmış Alan Oranı','cover','%','built_pct'],
 agriculture_loss_km2:['Tarım Alanı Kaybı','change','km²'],
 built_pct:['Kentsel Büyüme Oranı','change','%'],
 agriculture_to_built_km2:['Tarımdan Yapılaşmaya Dönüşüm','change','km²'],
 pressure_pct:['Yüksek Kentsel Baskı Oranı','pressure','%'],
 conversion_pct:['Tarımdan Yapılaşmaya Dönüşüm Oranı','change','%'],
 agriculture_net_km2:['Net Tarım Alanı Değişimi','change','km²'],
 built_net_km2_per_year:['Yıllık Net Kentsel Büyüme','change','km²/yıl'],
 pressure_km2:['Yüksek ve Çok Yüksek Baskı Alanı','pressure','km²']
}
const provinceValue=(v,unit)=>v==null?'Veri yok':unit==='%'?pct(v):fmt(v)+' '+unit
const provinceTabs=['Genel Görünüm','İl Karşılaştırması','Sıralamalar']
let provinces
function provincePage(){
 return heading("Nil Deltası'nda İl Bazlı Arazi Analizi",
 'İstatistikler, illerin yalnızca Nil Deltası çalışma alanı içerisinde kalan bölümlerini kapsamaktadır.')+
 '<div id="prov">Veriler yükleniyor…</div>'
}
async function loadProvinces(){
 const root=$('#prov')
 try{
  provinces??=await (await fetch((D.pressurePath?'app/static/':'assets/')+'governorates.json')).json()
 }catch{root.textContent='İl verileri yüklenemedi.';return}
 if(!root.isConnected)return
 const all=Object.values(provinces), keys=Object.keys(provinceMetrics)
 const primary=provinces['EG-DK']||all[0]
 const secondary=provinces['EG-SHR']||all.find(p=>p!==primary)
 const state={tab:0,a:primary.id,b:secondary.id,year:last,ref:last,period:first+'–'+last,
  map:keys[0],rank:keys[4],zoom:1}
 const select=(key,label,choices,show=x=>x)=>`<label>${label}<select id="pv-${key}">${choices.map(x=>
  `<option value="${x}" ${state[key]==x?'selected':''}>${show(x)}</option>`).join('')}</select></label>`
 function render(){
  const s=state, a=provinces[s.a], b=provinces[s.b], compare=s.tab===1, rank=s.tab===2
  const choice=(key,label)=>select(key,label,Object.keys(provinces).filter(id=>
   !compare||id!==s[key==='a'?'b':'a']),id=>provinces[id].name)
  const metricSelect=(key,list)=>select(key,'Gösterge',list,k=>provinceMetrics[k][0])
  const control=rank?metricSelect('rank',[keys[4],...keys.slice(6,9),keys[5],keys[9],keys[2]]):
   choice('a','İl')+(compare?choice('b','İkinci il'):metricSelect('map',keys.slice(0,6)))
  const pressureOnly=rank&&provinceMetrics[s.rank][1]==='pressure'
  const period=select('period','Dönem',Object.keys(a.change))
  const reference=select('ref','Baskı yılı',years.slice(1))
  root.innerHTML=`<div class="pv-tabs">${provinceTabs.map((t,i)=>
   `<button aria-pressed="${s.tab===i}" data-tab="${i}">${t}</button>`).join('')}</div>
   <div class="filters">${control}${rank?'':select('year','Arazi yılı',years)}
   ${pressureOnly?'':period}${!rank||pressureOnly?reference:''}</div>
   ${rank?'':'<div class="pv-coverage" role="status">'+(compare?[a,b]:[a]).map(provinceCoverage).join('')+'</div>'}
   <div id="pv-body"></div>
   <p>Tüm yıllarda 2017 il sınırları kullanılmıştır. Alanlar ilin tamamını temsil etmeyebilir.
   Yüksek baskı, uygun tarım alanındaki yüksek ve çok yüksek sınıfların toplamıdır. Endeks gelecekteki dönüşüm olasılığı değildir.
   Sınırlar: geoBoundaries gbOpen · © OpenStreetMap katkıcıları / Wambacher · <a href="https://opendatacommons.org/licenses/odbl/1.0/">ODbL 1.0</a>.</p>`
  root.querySelectorAll('[data-tab]').forEach(el=>el.onclick=()=>{s.tab=+el.dataset.tab;render()})
  root.querySelectorAll('select').forEach(el=>el.onchange=()=>{
   s[el.id.slice(3)]=el.value
   if(s.a===s.b)s.b=all.find(p=>p.id!==s.a).id
   render()
   $('#'+el.id)?.focus({preventScroll:true})
  })
  const body=$('#pv-body')
  if(rank)return provinceRanking(body,all,s)
  if(compare)return provinceComparison(body,[a,b],s)
  const c=a.cover[s.year],p=a.pressure[s.ref],d=a.change[s.period]
  body.innerHTML=`<div class="metrics">
   ${metric(6,'Tarım Alanı',fmt(c.agriculture_km2),'km²',s.year)}
   ${metric(7,'Yapılaşmış Alan',fmt(c.built_km2),'km²',s.year)}
   ${metric(8,'Tarımdan Yapılaşmaya Dönüşüm',fmt(d.agriculture_to_built_km2),'km²',s.period)}
   ${metric(9,'Yüksek Kentsel Baskı Oranı',pct(p.pressure_pct),'',s.ref)}</div>
   <div class="split"><div id="pv-panel"></div>
   ${card(a.name,provinceBars(names,['agriculture','built','water','vegetation','bare','other']
    .map(k=>c[k+'_km2']),colors,c.valid_km2),'<small>'+s.year+' · km²</small>')}</div>
   ${provinceHistory([a])}<div class="pair">${provincePressure(a,s.ref)}
   ${card('Tarımdan Yapılaşmaya Dönüşüm',provinceBars(years.slice(1).map((y,i)=>years[i]+'–'+y),
    years.slice(1).map((y,i)=>a.change[years[i]+'–'+y].agriculture_to_built_km2),[colors[1]]),'<small>km²</small>')}</div>`
  provinceMap(all,s,render)
 }
 render()
}
function provinceCoverage(p){
 const partial=p.coverage_pct<99.999
 const status=p.coverage_pct<10?'Düşük kapsam':partial?'Kısmi kapsam':'Tam kapsam'
 return `<p><b>${p.name} · ${status}</b> · Çalışma alanındaki bölüm: ${fmt(p.area_km2)} km²
 · İl alanına oranı: ${pct(p.coverage_pct)}</p>`
}
function provinceBars(labels,values,palette,total){
 const max=total??Math.max(...values,1)
 return labels.map((label,i)=>`<div class="pv-bar">${label}<b>${fmt(values[i])}
 ${total?' · '+pct(100*values[i]/total):''}</b>
 <div><div style="width:${max?100*values[i]/max:0}%;background:${palette[i%palette.length]}"></div></div></div>`).join('')
}
function provincePressure(a,ref){
 const p=a.pressure[ref]
 return card(a.name+' · Baskı sınıfları',p.eligible_km2?provinceBars(levels,
 ['very_low','low','moderate','high','very_high'].map(k=>p[k+'_km2']),ramp,p.eligible_km2):
 'Uygun tarım alanı yok','<small>'+ref+' · km²</small>')
}
function provinceHistory(list){
 return '<div class="pair">'+['agriculture_km2','built_km2'].map((key,i)=>{
  const max=Math.max(1,...list.flatMap(a=>years.map(y=>a.cover[y][key])))
  const {body,y}=axis(0,Math.ceil(max*1.06))
  let plot=body+years.map(v=>text(yearX(v),232,v)).join(''),legend=''
  list.forEach((a,j)=>{
   const color=colors[list.length===1?i:j]
   const points=years.map(t=>[yearX(t),y(a.cover[t][key])])
   plot+=`<polyline fill="none" stroke="${color}" stroke-width="3" points="${points.join(' ')}"/>`+
    points.map(([x,h],n)=>`<circle cx="${x}" cy="${h}" r="5" fill="${color}" data-tip="${a.name} · ${years[n]} · ${fmt(a.cover[years[n]][key])} km²"/>`).join('')
   legend+=`<span><em style="background:${color}"></em>${a.name}</span>`
  })
  return card(names[i],svg(plot)+'<div class="legend">'+legend+'</div>','<small>km²</small>')
 }).join('')+'</div>'
}
function provinceMap(all,s,render){
 const [title,group,unit,key=s.map]=provinceMetrics[s.map]
 const time={cover:s.year,pressure:s.ref,change:s.period}[group]
 const value=a=>a[group][time][key]
 const max=Math.max(1,...all.flatMap(a=>Object.values(a[group]).map(r=>r[key]??0)))
 const diverge=s.map==='built_pct'
 const palette=diverge?['#286052','#96cabc','#eeeeda','#f9b474','#dc653a','#91341f']:
 s.map==='agriculture_pct'?['#e1f3d9','#acd9ad','#66b788','#308563','#104b40']:ramp.slice(0,5)
 const steps=diverge?[-10,0,50,100,200]:
  s.map==='agriculture_pct'?[25,50,70,80]:
  s.map==='built_share'?[5,10,20,30]:
  s.map==='pressure_pct'?[1,3,10,20]:[.05,.15,.35,.65].map(f=>Math.round(max*f))
 const paint=v=>v==null?'#abb5bc':palette[steps.filter(t=>v>=t).length]
 const a=provinces[s.a]
 const paths=[...all.filter(p=>p!==a),a].map(p=>
  `<path d="${p.path}" data-id="${p.id}" stroke="${p===a?'#122f28':'white'}" stroke-width="${p===a?2.5:1}"
   vector-effect="non-scaling-stroke" fill-rule="evenodd" fill="${paint(value(p))}"/>`).join('')
 const label=p=>p.name+' · '+provinceValue(value(p),unit)
 $('#pv-panel').innerHTML=card(title+' · '+time,`<svg id="pv-svg" viewBox="${D.left} ${-D.top} ${D.width} ${D.height}">${paths}</svg>
  <b id="pv-hover">${label(a)}</b><div class="legend">${[...palette,'#abb5bc'].map((c,i)=>
   `<span><em style="background:${c}"></em>${i===palette.length?'Veri yok':i===0?'< '+provinceValue(steps[0],unit):i===steps.length?'≥ '+provinceValue(steps[i-1],unit):provinceValue(steps[i-1],unit)+' – < '+provinceValue(steps[i],unit)}</span>`).join('')}</div>`,
  '<div class="pv-tabs"><button id="pv-plus" aria-label="Yakınlaştır">+</button><button id="pv-minus" aria-label="Uzaklaştır">−</button><button id="pv-reset">Sıfırla</button></div>')
 const map=$('#pv-svg')
 function zoom(z){
  s.zoom=Math.max(1,Math.min(z,12))
  const box=map.lastElementChild.getBBox(),w=D.width/s.zoom,h=D.height/s.zoom
  map.setAttribute('viewBox',s.zoom===1?[D.left,-D.top,w,h]:[box.x+(box.width-w)/2,box.y+(box.height-h)/2,w,h])
 }
 zoom(s.zoom)
 $('#pv-plus').onclick=()=>zoom(s.zoom*1.6)
 $('#pv-minus').onclick=()=>zoom(s.zoom/1.6)
 $('#pv-reset').onclick=()=>zoom(1)
 map.onpointerover=e=>$('#pv-hover').textContent=label(provinces[e.target.dataset.id]||a)
 map.onpointerleave=()=>$('#pv-hover').textContent=label(a)
 map.onclick=e=>{if(e.target.dataset.id){s.a=e.target.dataset.id;render()}}
}
function provinceComparison(body,list,s){
 const rows=[
  ['Tarım alanı','cover','agriculture_km2','km²'],
  ['Yapılaşmış alan','cover','built_km2','km²'],
  ['Tarım kaybı','change','agriculture_loss_km2','km²'],
  ['Tarım kazanımı','change','agriculture_gain_km2','km²'],
  ['Tarımdan yapılaşmaya dönüşüm','change','conversion_pct','%'],
  ['Net kentsel büyüme','change','built_net_km2_per_year','km²/yıl'],
  ['Yüksek baskı','pressure','pressure_pct','%']
 ]
 const times={cover:s.year,change:s.period,pressure:s.ref}
 const table=`<div class="scroll"><table><thead><tr><th>Gösterge</th>${list.map(p=>'<th>'+p.name+'</th>').join('')}</tr></thead>
 <tbody>${rows.map(([name,group,key,unit])=>`<tr><td>${name}<br><small>${times[group]}</small></td>
 ${list.map(p=>'<td>'+provinceValue(p[group][times[group]][key],unit)+'</td>').join('')}</tr>`).join('')}</tbody></table></div>`
 body.innerHTML=card('İl Karşılaştırması',table)+
 provinceHistory(list)+'<div class="pair">'+list.map(p=>provincePressure(p,s.ref)).join('')+'</div>'
}

function provinceRanks(all,key,time){
 const group=provinceMetrics[key][1]
 return all.map(p=>{
  const row=p[group][time],v=row[key]
  const base=key==='conversion_pct'?p.cover[row.start].agriculture_km2:
             key==='pressure_pct'?row.eligible_km2:Infinity
  const reason=v==null?'Veri yok':p.area_km2<10?'Küçük kesişim':base<10?'Küçük payda':''
  return {p,v,reason}
 }).sort((a,b)=>Number(!!a.reason)-Number(!!b.reason)||b.v-a.v)
}

function provinceRanking(body,all,s){
 const [title,group,unit]=provinceMetrics[s.rank]
 const time=group==='pressure'?s.ref:s.period
 const rows=provinceRanks(all,s.rank,time)
 const max=Math.max(...rows.map(r=>r.reason?0:Math.abs(r.v)),1)
 const csv=[['Sıra','İl','Dönem',title+' ('+unit+')','İl kapsamı (%)','Durum']]
 const content=rows.map(({p,v,reason},i)=>{
  const rank=reason?'':i+1
  const note=[reason,p.coverage_pct<10?'Düşük kapsam':''].filter(Boolean).join(' · ')
  csv.push([rank,p.name,time,v,p.coverage_pct,note])
  return `<tr><td>${rank||'—'}</td><td style="text-align:left">${p.name}
   <small>${note}</small></td><td style="width:38%">${reason?'':`<div style="height:12px;border-radius:3px;background:${v<0?colors[1]:'#287664'};width:${100*Math.abs(v)/max}%"></div>`}</td>
   <td>${provinceValue(v,unit)}</td><td>${pct(p.coverage_pct)}</td></tr>`
 }).join('')
 body.innerHTML=card(title+' · '+time,`<p>Kapsam, il yüzölçümünün çalışma alanında kalan payıdır. 10 km² altındaki kesişimler ve oranlarda 10 km² altındaki tarımsal paydalar sıralanmaz.
 İl kapsamı %10 altındaysa işaretlenir. Turuncu çubuklar azalışı gösterir.</p>
 <div class="scroll"><table><thead><tr><th>#</th><th style="text-align:left">İl</th><th></th><th>${unit}</th><th>Kapsam</th></tr></thead>
 <tbody>${content}</tbody></table></div>`,'<button id="pv-csv">'+icon(15)+' CSV indir</button>')
 $('#pv-csv').onclick=()=>{
  const link=document.createElement('a')
  link.href=URL.createObjectURL(new Blob(['\ufeff'+csv.map(r=>r.join(',')).join('\r\n')],{type:'text/csv;charset=utf-8'}))
  link.download='iller-'+s.rank+'-'+time+'.csv'
  link.click()
  setTimeout(()=>URL.revokeObjectURL(link.href),1000)
 }
}
