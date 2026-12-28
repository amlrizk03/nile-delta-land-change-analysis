const $ = s=>document.querySelector(s), years=D.years, first=years[0], last=years.at(-1)
const colors=['#509c62','#c65d3b','#397db7','#0d4647','#d9bc88','#a5aab0']
const names=['Tarım alanları','Yapılaşmış alanlar','Su alanları','Doğal bitki örtüsü','Çıplak arazi','Diğer']
const pages=['Genel Bakış','Harita Gezgini','Yıl Karşılaştırması','Değişim Analizi','Mekânsal Analiz','Metodoloji','Kentsel Baskı Analizi','İl Bazlı Analiz']
const paths=[
'M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z',
'M3 5l6-2 6 2 6-2v16l-6 2-6-2-6 2z M9 3v16 M15 5v16',
'M12 2v20 M8 5H3v14h5 M16 5h5v14h-5',
'M3 3v18h18 M7 16l5-6 3 3 6-8 M16 5h5v5',
'M12 2l10 5-10 5L2 7z M2 12l10 5 10-5 M2 17l10 5 10-5',
'M3 4q5-2 9 1 4-3 9-1v15q-5-2-9 1-4-3-9-1z M12 5v15',
'M4 20L16 8 M6 18Q0 5 20 3Q22 22 6 18Z',
'M2 21h20 M4 20V4h10v16 M14 9h6v11 M8 8h2 M8 12h2 M8 16h2',
'M3 7h17l-4-4 M21 17H4l4 4',
'M3 18l7-8 4 4 7-9 M14 5h7v7',
'M12 5v14 M5 12h14','M5 12h14',
'M3 12a9 9 0 1 1 3 7 M3 5v7h7',
'M4 10V4h6 M14 4h6v6 M4 14v6h6 M14 20h6v-6',
'M5 3v4 M19 3v4 M3 10h18 M3 5h18v16H3z',
'M12 3v12 M7 10l5 5 5-5 M4 16v5h16v-5',
'M3 6h18 M3 12h18 M3 18h18','M5 5l14 14 M19 5L5 19']
const icon=i=>`<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${paths[i]}"/></svg>`
const fmt=(v,d=2)=>v==null?'Veri yok':v.toLocaleString('tr-TR',{minimumFractionDigits:d,maximumFractionDigits:d})
const sign=v=>(v>0?'+':v<0?'−':'')+fmt(Math.abs(v))
const pct=v=>v==null?'Veri yok':(v<0?'−':'')+'%'+fmt(Math.abs(v))
const sum=a=>a.reduce((t,v)=>t+v,0)
const yearSelect=(id,y,label='Yıl')=>`<select aria-label="${label}" id="${id}">${years.map(v=>`<option ${y==v?'selected':''}>${v}</option>`).join('')}</select>`
function heading(title,sub,tools=''){
 return `<header><div><h1>${title}</h1><p>${sub}</p></div>${tools}</header>`
}
function card(title,content,extra='',cls=''){
 return `<section class="${cls}"><div class="head"><h2>${title}</h2>${extra}</div>${content}</section>`
}
function metric(i,title,value,unit,note){
 return `<section class="metric"><div><i>${icon(i)}</i>${title}</div><strong>${value} <small>${unit}</small></strong><span>${note}</span></section>`
}
function kpis(){
 const r=D.periods.find(p=>p.start==first&&p.end==last), v=D.values[last]
 return `<div class="metrics">
 ${metric(6,'2022 Tarım Alanı',fmt(v[0]),'km²',pct(r.agriculture_pct)+' artış · 1985’e göre')}
 ${metric(7,'2022 Yapılaşmış Alan',fmt(v[1]),'km²',sign(r.built_net_km2)+' km² · 1985’e göre')}
 ${metric(8,'Tarımdan Yapılaşmaya Dönüşüm',fmt(r.agriculture_to_built_km2),'km²','1985–2022 döneminde')}
 ${metric(9,'Yapılaşmış Alan Artışı',pct(r.built_pct),'','1985–2022 net değişim')}</div>`
}
function distribution(y,detail=false){
 const vals=D.values[y],total=sum(vals)
 let angle=0
 const stops=vals.map((v,i)=>{const a=angle;angle+=360*v/total;return `${colors[i]} ${a}deg ${angle}deg`})
 return `<div class="distribution"><div class="ring" style="background:conic-gradient(${stops.join(',')})"><div>Toplam alan<b>${fmt(total)}</b>km²</div></div>
 <div class="list">${vals.map((v,i)=>`<div title="${fmt(v)} km²"><em style="background:${colors[i]}"></em>${names[i]}<span>${detail?fmt(v)+' km² · ':''}${pct(100*v/total)}</span></div>`).join('')}</div></div>`
}
function overview(){
 return heading("Nil Deltası'nda Arazi Değişimi","1985–2022 döneminde tarım alanları ve kentsel büyümenin mekânsal analizi.",
 `<span class="date">${icon(14)} 1985 – 2022</span>`)+kpis()+
 `<div class="split">${card("Arazi Örtüsü Haritası",mapBox(),yearSelect("year",last),'mapcard')}
 ${card("Arazi Sınıflarının Dağılımı",distribution(last),'<b id="stamp">2022</b>','dist')}</div>`+trends()
}
function explorer(){
 return heading(pages[1],'Yıl ve sınıf seçerek arazi örtüsünü inceleyin.',yearSelect('year',last))+
 `<div class="filters"><select aria-label="Arazi sınıfı" id="filter"><option value="0">Tüm sınıflar</option>${names.map((n,i)=>`<option value="${i+1}">${n}</option>`).join('')}</select>
 <label>Saydamlık <input id="alpha" type="range" min="0" max="100" value="0"><output>%0</output></label></div>
 <div class="split large">${card('Arazi Örtüsü',mapBox(),'','mapcard')}${card('Alan ve Pay',distribution(last,true),'<b id="stamp">2022</b>','dist')}</div>`
}
function comparison(){
 return heading(pages[2],'Ayırıcıyı sürükleyin. Değişimler sol yıldan sağ yıla doğru hesaplanır.')+
 `<div class="filters"><label>Sol ${yearSelect('left',first,'Sol yıl')}</label><label>Sağ ${yearSelect('right',last,'Sağ yıl')}</label></div>`+
 mapBox('compare')+'<div class="metrics three" id="diff"></div>'
}
function differences(a,b){
 const v=D.values[a],w=D.values[b],conv=D.conversions[a+'-'+b]
 return [0,1].map(i=>metric(6+i,names[i]+' · net değişim',sign(w[i]-v[i]),'km²',pct(100*(w[i]-v[i])/v[i])+' · '+a+' → '+b)).join('')+
 metric(8,'Tarımdan yapılaşmaya',fmt(conv),'km²',pct(100*conv/v[0])+' · '+a+' tarım alanının payı')
}
let stopMap=()=>{}
function show(index){
 stopMap()
 tip.hidden=true
 document.body.classList.remove('open')
 $('aside').innerHTML=`<div class="brand"><svg width="40" height="40" viewBox="0 0 40 40"><path d="M20 2L39 35H1Z" fill="#98d8ae"/><path d="M20 36Q23 26 17 22T15 10M19 25Q20 18 28 14M17 22L8 19" fill="none" stroke="#123d36" stroke-width="3"/></svg><div>NileDelta<small>Arazi Değişim Analizi</small></div></div>
 <nav>${pages.map((p,i)=>`<button class="${index==i?'active':''}" onclick="show(${i})">${icon(i)}${p}</button>`).join('')}</nav>
 <footer>${icon(4)}<div>GLC_FCS30D · 30 m<small>1985–2022</small></div></footer>`
 $('main').innerHTML=`<button class="menu" onclick="document.body.classList.toggle('open')">${icon(16)} NileDelta</button>`+
 [overview,explorer,comparison,charts,spatial,method,pressurePage,provincePage][index]()
 if(index===7) loadProvinces()
 if(index===6) loadPressure()
 if($('#geo')) startMap(index)
 if(index===3) setupCharts()
 window.scrollTo(0,0)
}

