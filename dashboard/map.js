const densityColors=['#fff5db','#fbd38a','#f99c50','#e35a32','#b02d25','#751a27']
const densityBins=[0,0.25,1,3,6]
const density=v=>v==null?'#a3afb2':densityColors[densityBins.filter(t=>v>t).length]
function mapBox(mode='normal'){
 const items=mode==='grid'?['0','0–0,25','0,25–1','1–3','3–6','>6 km²','Veri yok']:names
 const palette=mode==='grid'?[...densityColors,'#a3afb2']:colors
 return `<div class="mapwrap"><div class="map"><canvas id="geo" aria-label="Etkileşimli Nil Deltası haritası"></canvas>
 <div class="tools">${['Yakınlaştır','Uzaklaştır','Başlangıca dön','Genişlet / daralt'].map((t,i)=>`<button title="${t}" aria-label="${t}">${icon(i+10)}</button>`).join('')}</div>
 <div class="scale"></div><span class="north">K</span><div id="info" hidden></div><div id="coords"></div>
 ${mode==='compare'?'<b class="tag l"></b><b class="tag r"></b><div id="divider"><button aria-label="Yıl ayırıcısı" title="Karşılaştırmak için sürükleyin">↔</button></div>':''}</div>
 <div class="switches"><label><input type="checkbox" id="visible" checked>${mode==='grid'?'Yoğunluk':'Arazi örtüsü'}</label>
 <label><input type="checkbox" id="places">Şehir adları</label></div>
 <div class="legend">${items.map((n,i)=>`<span><em style="background:${palette[i]}"></em>${n}</span>`).join('')}</div></div>`
}
const decoded=new Map()
function decode(key){
 if(!decoded.has(key) && decoded.size>=4){
  const oldest=[...decoded.keys()].find(k=>k!=='context')
  decoded.delete(oldest)
 }
 if(!decoded.has(key)) decoded.set(key,(async()=>{
  const image=new Image()
  image.src=key==='context'?D.context:D.images[key]
  await image.decode()
  const canvas=document.createElement('canvas')
  canvas.width=image.width;canvas.height=image.height
  const ctx=canvas.getContext('2d'),pal=key==='context'?['#f4f1e8','#c7e3ed','#e2ded1','#e4e8d7']:['#000000',...colors]
  ctx.drawImage(image,0,0)
  const pixels=ctx.getImageData(0,0,image.width,image.height)
  const ids=new Uint8Array(image.width*image.height)
  const rgb=pal.map(c=>parseInt(c.slice(1),16))
  for(let j=0;j<ids.length;j++){
   let p=j*4,id=pixels.data[p],v=rgb[id]
   ids[j]=id
   pixels.data[p]=v>>16;pixels.data[p+1]=(v>>8)&255;pixels.data[p+2]=v&255
   if(!id&&key!=='context') pixels.data[p+3]=0
  }
  ctx.putImageData(pixels,0,0)
  return {canvas,ids}
 })())
 return decoded.get(key)
}
function filterLayer(layer,id){
 if(!id)return layer.canvas
 const c=document.createElement('canvas')
 c.width=layer.canvas.width;c.height=layer.canvas.height
 const ctx=c.getContext('2d')
 ctx.drawImage(layer.canvas,0,0)
 const img=ctx.getImageData(0,0,c.width,c.height)
 layer.ids.forEach((v,i)=>{if(v!==id)img.data[i*4+3]=0})
 ctx.putImageData(img,0,0)
 return c
}
function startMap(page){
 const canvas=$('#geo'),ctx=canvas.getContext('2d'),wrap=$('.mapwrap'),box=$('.map')
 const pressure=page===6,grid=page===4,swipe=page===2
 let w,h,s,x,y,background,layer,other,original,request=0,zoom=1,dx=0,dy=0,alpha=1,split=.5,drag,selected
 const info=$('#info'),scale=$('.scale'),divider=$('#divider')
 const places=$('#places'),visible=$('#visible')
 places.checked=pressure || page===0 || page===1
 function drawCities(){
  ctx.save()
  ctx.font='600 '+(w<530?11:13)+'px "Segoe UI", sans-serif'
  ctx.lineJoin='round';ctx.lineWidth=3;ctx.strokeStyle='white';ctx.fillStyle='#142f3a'
  for(const city of D.cities){
   const cx=x+(city.x-D.left)*s,cy=y+(D.top-city.y)*s
   if(cx<0||cy<0||cx>w||cy>h)continue
   const left=city.name==='Tanta'||city.name==='İskenderiye'
   const tw=ctx.measureText(city.name).width
   const margin=cy<180&&w>=550?60:8
   const tx=(left&&cx>tw+margin+7)||cx+tw+10>w?cx-tw-7:cx+7
   const ty=Math.max(14,Math.min(h-5,cy+(city.name==='Dimyat'?-5:4)))
   ctx.beginPath();ctx.arc(cx,cy,3.3,0,2*Math.PI);ctx.stroke();ctx.fill()
   ctx.strokeText(city.name,tx,ty);ctx.fillText(city.name,tx,ty)
  }
  ctx.restore()
 }
 places.onchange=draw
 visible.onchange=()=>{
  info.hidden=true
  if(swipe)divider.hidden=!visible.checked
  draw()
 }
 function draw(){
  if(!background||!w||!h)return
  const availableWidth=w>=550?w-80:w
  s=Math.min(availableWidth/D.width,(h-(w<550?88:0))/D.height)*.94*zoom
  x=(w-D.width*s)/2+dx;y=(h-D.height*s)/2+dy
  ctx.fillStyle='#f4f1e8';ctx.fillRect(0,0,w,h)
  ctx.imageSmoothingEnabled=true
  ctx.drawImage(background,x-D.width*s/2,y-D.height*s/4,D.width*s*2,D.height*s*1.5)
  ctx.imageSmoothingEnabled=!pressure&&zoom<3
  if(grid&&visible.checked){
   for(const p of D.cells){
    const a=x+(p.x_m-2500-D.left)*s,b=y+(D.top-p.y_m-2500)*s
    ctx.fillStyle=density(p.converted_km2)
    ctx.fillRect(a,b,s*5000,s*5000)
    ctx.strokeStyle='#ffffffaa';ctx.lineWidth=.5;ctx.strokeRect(a,b,s*5000,s*5000)
   }
   if(selected){
    ctx.lineWidth=2;ctx.strokeStyle='#132d29'
    ctx.strokeRect(x+(selected.x_m-2500-D.left)*s,y+(D.top-selected.y_m-2500)*s,5000*s,5000*s)
   }
  }else if(layer&&visible.checked){
   ctx.globalAlpha=alpha
   ctx.drawImage(layer,x,y,D.width*s,D.height*s)
   if(swipe){
    ctx.save();ctx.beginPath();ctx.rect(split*w,0,w,h);ctx.clip()
    ctx.drawImage(background,x-D.width*s/2,y-D.height*s/4,D.width*s*2,D.height*s*1.5)
    ctx.drawImage(other,x,y,D.width*s,D.height*s);ctx.restore()
    divider.style.left=split*100+'%'
   }
   ctx.globalAlpha=1
  }
  if(places.checked)drawCities()
  const km=[100,50,25,10,5,2,1].find(k=>k*1000*s<105)||1
  scale.textContent=km+' km';scale.style.width=km*1000*s+'px'
 }
 function resize(){
  const dpr=Math.min(devicePixelRatio,2)
  w=box.clientWidth;h=box.clientHeight
  canvas.width=w*dpr;canvas.height=h*dpr;ctx.setTransform(dpr,0,0,dpr,0,0);draw()
 }
 function zoomAt(f,a=w/2,b=h/2){
  const next=Math.min(16,Math.max(1,zoom*f))
  dx=(a-w/2)*(1-next/zoom)+dx*next/zoom
  dy=(b-h/2)*(1-next/zoom)+dy*next/zoom
  zoom=next
  if(zoom===1)dx=dy=0
  draw()
 }
 async function update(){
  const token=++request
  const a=swipe?$('#left').value:$('#year')?.value,b=$('#right')?.value
  if(pressure){
   info.hidden=true
   original=layer=null
   draw()
   const field=$('#factor').selectedIndex
   pressureStats(a,field)
   try{
    const [bg,data]=await Promise.all([decode('context'),pressureLayer(a)])
    if(token!==request)return
    background=bg.canvas
    original=data
    layer=paintPressure(data,field)
    $('#status').textContent='Yaklaşık 180 m örnekleme · Bilgi için haritaya tıklayın.'
    draw()
   }catch(error){
    if(token===request){
     $('#status').innerHTML='Harita yüklenemedi. <button>Yeniden dene</button>'
     $('#status button').onclick=update
    }
   }
   return
  }
  if(swipe){
   for(const [id,except] of [['left',b],['right',a]])
    for(const option of $('#'+id).options)option.disabled=option.value===except
   $('.tag.l').textContent=a;$('.tag.r').textContent=b
   $('#diff').innerHTML=differences(a,b)
  }else if(!grid){
   $('.distribution').outerHTML=distribution(a,page===1);$('#stamp').textContent=a
  }
  const [bg,one,two]=await Promise.all([decode('context'),a&&decode(a),b&&decode(b)])
  if(token!==request)return
  background=bg.canvas;original=one
  if(one)layer=filterLayer(one,Number($('#filter')?.value||0))
  if(two)other=two.canvas
  draw()
 }
 for(const id of ['year','left','right','filter','factor'])if($('#'+id))$('#'+id).onchange=update
 if($('#alpha'))$('#alpha').oninput=e=>{alpha=1-e.target.value/100;if(pressure&&!alpha)info.hidden=true;$('output').textContent='%'+e.target.value;draw()}
 const controls=document.querySelectorAll('.tools button')
 controls[0].onclick=()=>zoomAt(1.5);controls[1].onclick=()=>zoomAt(1/1.5)
 controls[2].onclick=()=>{dx=dy=0;zoom=1;split=.5;selected=null;info.hidden=true;draw()}
 controls[3].onclick=()=>wrap.classList.toggle('full')
 canvas.onwheel=e=>{e.preventDefault();zoomAt(e.deltaY<0?1.2:1/1.2,e.offsetX,e.offsetY)}
 canvas.onpointerdown=e=>{canvas.setPointerCapture(e.pointerId);drag=[e.clientX,e.clientY,dx,dy]}
 function position(e){
  return [D.left+(e.offsetX-x)/s,D.top-(e.offsetY-y)/s]
 }
 canvas.onpointermove=e=>{
  if(drag){
   dx=drag[2]+e.clientX-drag[0];dy=drag[3]+e.clientY-drag[1];draw()
  }
  if(!s)return
  const [u,v]=position(e)
  let label=''
  if(!pressure&&visible.checked&&alpha>0&&!grid&&original&&!swipe){
   const a=Math.floor((u-D.left)/D.width*original.canvas.width),b=Math.floor((D.top-v)/D.height*original.canvas.height)
   if(a>=0&&a<original.canvas.width){
    const id=original.ids[b*original.canvas.width+a]
    const filter=Number($('#filter')?.value||0)
    if(!filter||filter===id)label=names[id-1]||''
   }
  }
  $('#coords').textContent=(label?label+' · ':'')+'LAEA  '+fmt(u,0)+' / '+fmt(v,0)+' m'
 }
 canvas.onpointerleave=()=>$('#coords').textContent=''
 canvas.onpointercancel=()=>drag=null
 canvas.onpointerup=e=>{
  const click=drag&&Math.hypot(e.clientX-drag[0],e.clientY-drag[1])<5
  drag=null
  if(pressure&&click&&original&&visible.checked&&alpha>0){
   info.innerHTML=inspectPressure(original,...position(e))
   info.hidden=false
   return
  }
  if(!grid||!click||!visible.checked)return
  if(!s)return
  const [u,v]=position(e)
  selected=D.cells.find(p=>Math.abs(p.x_m-u)<=2500&&Math.abs(p.y_m-v)<=2500)
  const p=selected
  info.innerHTML=p?`<b>${p.cell_id}</b> · ${fmt(p.converted_km2,4)} km²<br>Dönüşüm: ${pct(p.conversion_pct)}<br>Merkez: ${fmt(p.latitude,5)}° K, ${fmt(p.longitude,5)}° D`:'Analiz verisi yok'
  info.hidden=false;draw()
 }
 info.onclick=()=>info.hidden=true
 if(divider){
  divider.onpointerdown=e=>{divider.setPointerCapture(e.pointerId)}
  divider.onpointermove=e=>{if(divider.hasPointerCapture(e.pointerId)){
   split=Math.max(.04,Math.min(.96,(e.clientX-box.getBoundingClientRect().left)/w));draw()
  }}
  divider.onkeydown=e=>{if(['ArrowLeft','ArrowRight'].includes(e.key)){split=Math.max(.04,Math.min(.96,split+(e.key==='ArrowLeft'?-.05:.05)));draw()}}
 }
 const observer=new ResizeObserver(resize);observer.observe(box)
 document.onkeydown=e=>{if(e.key==='Escape')wrap.classList.remove('full')}
 stopMap=()=>{observer.disconnect();request++;document.onkeydown=null}
 resize();update()
}

