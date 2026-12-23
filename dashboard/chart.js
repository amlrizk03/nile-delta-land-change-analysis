const svg=body=>`<svg class="plot" viewBox="0 0 510 243" role="img">${body}</svg>`
const text=(x,y,v,anchor='middle')=>`<text x="${x}" y="${y}" text-anchor="${anchor}">${v}</text>`
const line=(y,stroke='#e2e8e5')=>`<path d="M65 ${y}H485" stroke="${stroke}"/>`
function axis(min,max){
 const y=v=>205-(v-min)*184/(max-min)
 let body=''
 for(let i=0;i<=4;i++){
  const v=min+(max-min)*i/4
  body+=line(y(v))+text(55,y(v)+5,fmt(v,0),'end')
 }
 return {y,body}
}
const yearX=v=>78+(v-first)*390/(last-first)
function trend(i){
 const values=years.map(y=>D.values[y][i])
 const low=i?0:Math.floor(Math.min(...values)/500)*500
 const {y,body}=axis(low,Math.ceil(Math.max(...values)/1000)*1000)
 const points=years.map((year,j)=>[yearX(year),y(values[j])])
 return svg(body+`<polyline points="${points.join(' ')}" fill="none" stroke="${colors[i]}" stroke-width="3.5"/>`+
 points.map(([x,h],j)=>text(x,232,years[j])+`<circle cx="${x}" cy="${h}" r="6" stroke="white" stroke-width="2" fill="${colors[i]}" data-tip="${years[j]} · ${fmt(values[j])} km²"/>`).join(''))
}
function trends(){
 return `<div class="pair">${[0,1].map(i=>card(['Tarım Alanlarının Değişimi','Yapılaşmış Alanların Değişimi'][i],trend(i),'<small>km²</small>')).join('')}</div>`
}
function composition(){
 const {body,y}=axis(0,100)
 return svg(body+years.map(year=>{
  const x=yearX(year),v=D.values[year]
  let bottom=0
  return text(x,232,year)+v.map((n,i)=>{
   const share=100*n/sum(v)
   bottom+=share
   return `<rect x="${x-21}" y="${y(bottom)}" width="42" height="${share*1.84}" fill="${colors[i]}" data-tip="${year} · ${names[i]} · ${pct(share)}"/>`
  }).join('')
 }).join(''))+`<div class="legend">${names.map((n,i)=>`<span><em style="background:${colors[i]}"></em>${n}</span>`).join('')}</div>`
}
function bars(rate){
 const periods=D.periods.filter(p=>p.years<last-first)
 const data=periods.map(p=>rate?[p.conversion_km2_per_year]:[p.agriculture_gain_km2,-p.agriculture_loss_km2])
 const step=rate?20:200
 const {body,y}=axis(Math.floor(Math.min(0,...data.flat())/step)*step,Math.ceil(Math.max(...data.flat())/step)*step)
 return svg(body+line(y(0),'#718c80')+periods.map((p,j)=>{
  const x=yearX((p.start+p.end)/2),period=p.start+'–'+p.end
  return `<text x="${x}" y="232" text-anchor="middle" style="font-size:13px">${period}</text>`+data[j].map(v=>`<rect x="${x-24}" y="${y(Math.max(0,v))}" width="48" height="${Math.abs(y(v)-y(0))}" fill="${colors[rate||v<0?1:0]}" data-tip="${period} · ${fmt(v)} ${rate?'km²/yıl':'km²'}"/>`).join('')
 }).join(''))+(rate?'':'<p>Yeşil: kazanım · Turuncu: kayıp</p>')
}
function matrix(unit){
 const m=D.matrix[unit],max=Math.max(...m.flat())
 return `<div class="scroll"><table class="matrix"><thead><tr><th>1985 ↓ / 2022 →</th>${names.map(n=>`<th>${n}</th>`).join('')}</tr></thead><tbody>${m.map((row,i)=>`<tr><th>${names[i]}</th>${row.map((v,j)=>{
  const t=Math.pow(v/max,.35)
  return `<td style="background:rgba(10,88,67,${.05+.95*t});color:${t>.58?'white':'#163d34'}" data-tip="${names[i]} → ${names[j]} · ${fmt(m[i][j],4)} ${unit==='km2'?'km²':'%'}">${unit==='km2'?fmt(v):pct(v)}</td>`
 }).join('')}</tr>`).join('')}</tbody></table></div><p>Satırlar 1985, sütunlar 2022 sınıflarıdır. Yüzdeler satır toplamına göredir.</p>`
}
function charts(){
 const downloads=['Arazi örtüsü','Dönem değişimleri','Geçişler (km²)','Geçişler (%)','Tüm hücreler','İlk 10 hücre']
 const keys=['land_cover_statistics','change_statistics','transition_1985_2022_km2','transition_1985_2022_row_percent','grid_5km','top10_5km']
 return heading(pages[3],'1985–2022 · Beş gözlem yılı, dört dönem')+
 `<div class="filters"><select aria-label="İstatistik dosyası" id="csv">${keys.map((k,i)=>`<option value="${k}">${downloads[i]}</option>`).join('')}</select><button id="download">${icon(15)} CSV indir</button></div>`+
 trends()+`<div class="pair">${card('Arazi Örtüsü Dağılımı',composition(),'<small>%</small>')}
 ${card('Tarımsal Kazanım ve Kayıp',bars(false),'<small>km²</small>')}</div>`+
 card('Tarımdan Yapılaşmaya Yıllık Ortalama Dönüşüm','<div style="max-width:700px;margin:auto">'+bars(true)+'</div>','<small>km²/yıl</small>')+
 card('Arazi Örtüsü Geçiş Matrisi','<div id="matrix">'+matrix('km2')+'</div>','<select id="unit" aria-label="Matris birimi"><option value="km2">km²</option><option value="row_percent">Satır yüzdesi</option></select>')
}
function setupCharts(){
 $('#unit').onchange=e=>$('#matrix').innerHTML=matrix(e.target.value)
 $('#download').onclick=()=>{
  const k=$('#csv').value,a=document.createElement('a')
  a.href=URL.createObjectURL(new Blob(['\uFEFF',D.csv[k]],{type:'text/csv;charset=utf-8'}))
  a.download=k+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1500)
 }
}
const tip=document.createElement('div')
tip.className='tip';tip.hidden=true;document.body.append(tip)
document.addEventListener('pointermove',e=>{
 const value=e.target.dataset?.tip
 tip.hidden=!value
 if(value){
  tip.textContent=value;tip.style.left=Math.max(5,Math.min(innerWidth-tip.offsetWidth-8,e.clientX+12))+'px'
  tip.style.top=Math.max(5,e.clientY-tip.offsetHeight-10)+'px'
 }
})
window.addEventListener('scroll',()=>tip.hidden=true)
function spatial(){
 const rows=[...D.cells].sort((a,b)=>a.rank-b.rank).slice(0,10)
 return heading(pages[4],'1985–2022 · Tarımdan yapılaşmaya dönüşen alan. Ayrıntılar için bir hücre seçin.')+
 `<div class="split large">${card('Dönüşüm Yoğunluğu',mapBox('grid'),'<small>5 × 5 km</small>','mapcard')}
 ${card('En Fazla Dönüşen 10 Hücre',`<table><thead><tr><th>Sıra</th><th>Hücre</th><th>km²</th><th>Pay</th></tr></thead><tbody>${rows.map(p=>`<tr><td>${p.rank}</td><td>${p.cell_id}</td><td>${fmt(p.converted_km2)}</td><td>${pct(p.conversion_pct)}</td></tr>`).join('')}</tbody></table><p>Pay, 1985 tarım alanına göredir. Sıralama istatistiksel anlamlılık göstermez.</p>`)}</div>`
}
function method(){
 const items=[
 ['Amaç ve çalışma alanı','Nil Deltası’nda kentsel büyüme ile tarım alanı değişimi, <a href="https://zenodo.org/records/18371394" target="_blank" rel="noopener">Bennett vd. (2026)</a> sınırında incelendi. Beş yılda ortak geçerli alan '+fmt(sum(D.values[last]))+' km²’dir.'],
 ['Veri kaynağı','<a href="https://zenodo.org/records/15063683" target="_blank" rel="noopener">GLC_FCS30D</a> Landsat tabanlı 30 m arazi örtüsü verisidir. 1985 ve 1995 için beş yıllık serinin 1 ve 3. bantları, diğer yıllar için yıllık serinin 6, 16 ve 23. bantları kullanıldı.'],
 ['Raster ön işleme','Üç karo birleştirilip sınırla kırpıldı. En yakın komşu yöntemiyle aynı 30 m ızgaraya hizalandı. Eksik pikseller tüm yıllardan çıkarıldı. Haritalar yaklaşık 120 m ön izlemelerdir. Soluk çevre katmanı 2022 referansıdır. Şehir merkezleri: <a href="https://www.geonames.org/" target="_blank" rel="noopener">GeoNames</a> (CC BY 4.0, Türkçe adlar). Karşılaştırmada dönüşüm soldan sağa okunur.'],
 ['Alan hesabı','Merkezi 31° K ve 31° D olan WGS84 Lambert Azimutal Eş Alan (LAEA) projeksiyonunda piksel sayısı 900 m² ile çarpıldı. 5 km hücre kenarlarındaki pikseller kesişim alanıyla ağırlıklandırıldı.'],
 ['Sınıflandırma sonrası karşılaştırma','Aynı pikseldeki altı arazi sınıfı karşılaştırıldı. Tarım kodları 10, 11, 12 ve 20’dir. Yapılaşma göstergesi geçirimsiz yüzeylerdir (190). Sulak alanlar diğer sınıfındadır. Geçiş matrisi başlangıç sınıfından bitiş sınıfına geçen alanı ve satır payını verir.'],
 ['Net değişim ve dönüşüm','Net tarım değişimi tüm kazanımlar ile kayıpların farkıdır. Tarımdan yapılaşmaya dönüşüm yalnızca ilk tarihte tarım, son tarihte geçirimsiz olan pikselleri kapsar. Ara tarihlerdeki geçici değişimler iki uç yıldan belirlenemez.'],
 ['Bilimsel sınırlamalar','1995–2005 dönemindeki yüksek ve 2015–2022 dönemindeki düşük yapılaşma artışı sınıflandırma belirsizliği içerebilir. Geçirimsiz yüzeyler yolları da içerir. Bu ölçümler bağımsız arazi doğrulamasının yerini tutmaz.']]
 return heading('Metodoloji','Veri kaynakları, hesaplama yöntemleri ve sınırlamalar')+'<div class="pair methods">'+items.map(([t,p])=>card(t,'<p>'+p+'</p>')).join('')+'</div>'
}

