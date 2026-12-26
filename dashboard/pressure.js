const pressurePath=D.pressurePath||'assets/pressure/'
const levels=['Çok düşük','Düşük','Orta','Yüksek','Çok yüksek']
const ramp=['#fff3bd','#fec46b','#f47a44','#c33145','#650c42','#ccd4d0','#49576a']
const fields=['Maruziyet indeksi','Kentsel yakınlık','Geçmiş kentsel büyüme','Kentsel yoğunluk']
let report,previewYear,previewPromise

function pressurePage(){
 return heading('Tarım Alanlarının Kentsel Baskıya Maruziyeti','Nil Deltası · Tarım alanları arasındaki göreli baskı')+
 '<div id="pressure">Veriler yükleniyor…</div>'
}

async function loadPressure(){
 const root=$('#pressure')
 try{
  report??=await (await fetch(pressurePath+'report.json')).json()
  if(!root.isConnected)return
  root.innerHTML=`<div class="metrics"></div>
   <div class="filters"><label>Referans yılı <select id="year">${years.slice(1).reverse().map(y=>`<option>${y}</option>`).join('')}</select></label>
   <label>Katman <select id="factor">${fields.map(f=>`<option>${f}</option>`).join('')}</select></label>
   <label>Saydamlık <input type="range" id="alpha" value="0" min="0" max="100"><output>%0</output></label>
   <button id="pressureCsv">${icon(15)} CSV indir</button></div>
   <div class="split">${mapBox().replace('Arazi örtüsü','Katman')}
   ${card('Tarım alanı dağılımı','<div id="areas"></div><p id="status" role="status"></p>')}</div>
   ${validationPanel()}
   ${card('Yöntem',`<p>İndeks = 100 × (0,40 × yakınlık + 0,35 × büyüme + 0,25 × yoğunluk). Ağırlıklar sezgiseldir.
   Yakınlık, en yakın geçirimsiz yüzeye uzaklıkla üstel azalır (1 km). Büyüme, 1 km yarıçapta önceki gözlemden bu yana yeni geçirimsiz alanın yıllık payıdır. Yılda %1 ve üzeri tam puan alır. Yoğunluk, 500 m yarıçapta geçirimsiz alan payıdır. Yalnız geçerli gözlemler kullanılır.</p>
   <p>Tarım alanı her yılın kendi verisinden hesaplanır. Diğer sayfalarda yalnız beş yılda da geçerli pikseller kullanıldığı için toplamlar biraz farklı olabilir. Yollar da geçirimsiz yüzey sayılır.</p>
   <p>Bu indeks, tarım alanlarının kentsel baskıya göre göreli maruziyetini göstermektedir. Kesin bir gelecek tahmini veya dönüşüm olasılığı değildir.</p>`)}`
  $('#pressureCsv').onclick=downloadPressure
  startMap(6)
 }catch(error){root.textContent='Baskı verileri yüklenemedi.'}
}

function pressureLayer(year){
 if(year!==previewYear){
  previewYear=year
  previewPromise=(async()=>{
   const img=new Image()
   img.src=pressurePath+year+'.png'
   await img.decode()
   const canvas=document.createElement('canvas')
   canvas.width=img.width;canvas.height=img.height
   const ctx=canvas.getContext('2d')
   ctx.drawImage(img,0,0)
   const w=img.width/2,h=img.height
   return {w,h,a:ctx.getImageData(0,0,w,h).data,b:ctx.getImageData(w,0,w,h).data}
  })().catch(error=>{if(previewYear===year)previewYear=null;throw error})
 }
 return previewPromise
}

function factors(a,b,i){
 return [Math.exp(-(256*a[i+1]+a[i+2])/report.decay),
         Math.min(1,b[i+1]/2000/report.saturation),b[i+2]/250]
}

function paintPressure({a,b,w,h},field){
 const canvas=document.createElement('canvas')
 canvas.width=w;canvas.height=h
 const ctx=canvas.getContext('2d'),img=ctx.createImageData(w,h)
 const palette=ramp.map(s=>parseInt(s.slice(1),16))
 for(let i=0;i<a.length;i+=4){
  let id=a[i]
  if(!id)continue
  if(id<=5&&field)id=Math.min(5,1+Math.floor(5*factors(a,b,i)[field-1]))
  const rgb=palette[id-1]
  img.data[i]=rgb>>16;img.data[i+1]=(rgb>>8)&255;img.data[i+2]=rgb&255;img.data[i+3]=255
 }
 ctx.putImageData(img,0,0)
 return canvas
}

function inspectPressure({w,h,a,b},u,v){
 const x=Math.floor((u-D.left)*w/D.width),y=Math.floor((D.top-v)*h/D.height)
 if(x<0||x>=w||y<0||y>=h)return 'Çalışma alanı dışında'
 const i=4*(y*w+x),id=a[i]
 if(!id||id>5)return id===6?'Tarım dışı':id===7?'Veri yok':'Çalışma alanı dışında'
 const east=D.left+30*(.5+Math.floor((x+.5)*D.width/w/30))
 const north=D.top-30*(.5+Math.floor((y+.5)*D.height/h/30))
 const parts=factors(a,b,i).map((f,j)=>100*report.weights[j]*f)
 const labels=['Yakınlık','Büyüme','Yoğunluk']
 const bars=parts.map((value,j)=>pressureBar(labels[j],fmt(value,1),value*2.5,'#286052')).join('')
 const dominant=labels.filter((_,j)=>parts[j]===Math.max(...parts)).join(' / ')
 return `<div class="sample">
 <div>Kentsel Baskı Puanı <b>≈ ${fmt(b[i]/2,1)} / 100</b></div>
 <div>Baskı Seviyesi <b>${levels[id-1]}</b></div>
 <div>Yerleşim Alanına Uzaklık <b>${fmt(256*a[i+1]+a[i+2],0)} m</b></div>
 <div>Çevresel Yapılaşma Yoğunluğu <b>${pct(b[i+2]/2.5)}</b></div>
 <div>Geçmiş Yapılaşma Artışı <b>${pct(b[i+1]/20)}/yıl</b></div>
 <div>Örnek koordinatları (LAEA) <b>${east} / ${north} m</b></div>
 <div class="contributions">Puan katkıları · En yüksek katkı <b>${dominant}</b></div>
 ${bars}<small>Yaklaşık 180 m aralıkla örneklenir. Yuvarlama nedeniyle katkıların toplamı puandan farklı olabilir.</small></div>`
}

function pressureBar(label,value,width,color){
 return `<div class="pressureBar"><div>${label}<b>${value}</b></div><div><i style="background:${color};width:${width}%"></i></div></div>`
}

function pressureStats(year,field){
 const r=report.summary[year]
 $('#pressure .metrics').innerHTML=metric(6,'Toplam Tarım Alanı',fmt(r.total),'km²',year+' · Referans yılı')+
 metric(7,'Yüksek Baskı Altındaki Alan',fmt(r.area[3]),'km²','60 ≤ indeks < 80')+
 metric(8,'Çok Yüksek Baskı Altındaki Alan',fmt(r.area[4]),'km²','80 ≤ indeks ≤ 100')+
 metric(9,'Yüksek ve Çok Yüksek Baskı Oranı',pct(r.percent[3]+r.percent[4]),'','Puanlanan tarım alanı içinde')
 $('#areas').innerHTML=levels.map((l,k)=>pressureBar(l,fmt(r.area[k])+' km² · '+pct(r.percent[k]),r.percent[k],ramp[k])).join('')+
 `<p>Puanlanan alan · ${fmt(r.eligible)} km²</p><p>${field?'Harita seçilen faktörün 0–100 ölçeğindeki katkı öncesi puanını gösterir. Grafik indekse aittir.':'Alanlar 30 m çözünürlükte hesaplandı.'}</p>`
 $('#status').textContent='Harita yükleniyor…'
 $('.legend').innerHTML=`<b>${fields[field]} · 0–100</b>`+[...levels,'Tarım dışı','Veri yok'].map((l,i)=>`<span><em style="background:${ramp[i]}"></em>${l}${i<5?' '+20*i+(i===4?'–':'–<')+20*(i+1):''}</span>`).join('')
}

function validationPanel(){
 const periods=Object.entries(report.validation).map(([year,r])=>{
  const m=r.models.initial
  const bars=m.rates.map((v,k)=>pressureBar(levels[k],v==null?'—':pct(100*v),100*v,ramp[k])).join('')
  const models=['initial','distance','equal'].map((key,i)=>{
   const v=r.models[key]
   return pressureBar(['İndeks','Yakınlık','Eşit ağırlık'][i],fmt(v.ap,4),v.ap*100,'#286052')
  }).join('')
  return `<section><h2>${year}–${years[years.indexOf(+year)+1]}${+year===2015?' · Son test':''}</h2>
   <p>Uygun / değerlendirilen alan (km²)<br>${fmt(r.eligible,4)} / ${fmt(r.evaluated,4)}</p>
   <p>Dönüşüm · ${pct(100*m.prevalence)}</p>${bars}
   <h3>Ortalama kesinlik (AP)</h3>${models}
   <p>Dönüşümlerin en yüksek puanlı beşte bire düşen payı · ${pct(100*m.top20)} (${fmt(m.lift20)} kat).</p>
   <p>${m.ap>r.models.distance.ap?'İndeks yakınlıktan daha yüksek AP verdi.':'Yalnızca yakınlık kullanan modelin AP değeri en az indeks kadar yüksek.'}</p></section>`
 }).join('')
 return `<section><details><summary>Tarihsel Doğrulama</summary>
 <p>Geçmişteki tarım alanlarını o tarihe kadarki verilerle puanladık. Sonraki haritada hangi alanlar geçirimsiz yüzeye dönüştü? Renkli çubuklar her sınıftaki dönüşüm oranını gösterir. İlk iki dönem geliştirme, son dönem test için ayrıldı.</p>
 <p>AP, dönüşen alanların sıralamanın başında ne kadar yoğunlaştığını özetler. Yüksek değer daha iyidir. İlk %20 ölçüsü, tüm dönüşümlerin ne kadarının en yüksek puanlı beşte birlik alanda görüldüğünü belirtir. Katsayı, rastgele seçime göre kazançtır.</p>
 <div class="metrics three">${periods}</div>
 <details class="roc"><summary>ROC-AUC nasıl okunur?</summary>
 <p>ROC-AUC, dönüşen bir alanın dönüşmeyen bir alandan daha yüksek sıralanma eğilimini ölçer. Sınıflandırma doğruluğu değildir. 0,5 rastgele sıralamaya, 1 kusursuz ayrıma karşılık gelir.</p>
 ${Object.entries(report.validation).map(([y,r])=>`<p><b>${y}</b> · İndeks ${fmt(r.models.initial.roc,4)} · Yalnız yakınlık ${fmt(r.models.distance.roc,4)}</p>`).join('')}</details>
 <p>Aynı Landsat ürününün zamansal tutarlılık işlemleri ve komşu piksellerin benzerliği nedeniyle bu, geriye dönük iç doğrulamadır. Bağımsız saha doğrulaması değildir. 2022 sonrası gözlem yoktur.</p></details></section>`
}

function downloadPressure(){
 const y=$('#year').value,r=report.summary[y]
 const rows=levels.map((l,k)=>[y,l,r.area[k].toFixed(4),r.percent[k].toFixed(6),r.eligible.toFixed(4)].join(','))
 const a=document.createElement('a')
 a.href=URL.createObjectURL(new Blob(['\uFEFFYıl,Sınıf,Alan_km2,Oran_yüzde,Puanlanan_km2\n'+rows.join('\n')],{type:'text/csv;charset=utf-8'}))
 a.download='kentsel_baski_'+y+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1500)
}
