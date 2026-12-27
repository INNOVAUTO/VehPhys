from pathlib import Path
import json

data=json.loads(Path("reports/special04.json").read_text())
html="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>VehPhys · 04 Swept path and load distribution</title><style>
*{box-sizing:border-box}body{font:16px/1.6 system-ui;background:#edf2f2;color:#17343d;margin:32px auto;padding:0 4%;max-width:1120px}
main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,420px),1fr));gap:16px}
section{background:white;border-radius:16px;padding:20px;margin:14px 0}h1{font-size:clamp(22px,4vw,36px);margin:4px 0}
h2{font-size:19px;margin:0 0 8px}select,input{accent-color:#076c65;font:inherit;max-width:100%}
input{width:100%}svg{width:100%;display:block}output{font-variant-numeric:tabular-nums}small{letter-spacing:1px}
.bar{display:flex;height:24px;border-radius:4px;background:#f0f5f6;overflow:hidden}.f{background:#13776f}.r{background:#c5561d}
</style><div class="vpbrand" style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:10px;padding:9px 14px;margin:0 0 20px;background:#fafdfe;color:#102e41;border-radius:16px;border:1px solid #d4e5e7;font:13px system-ui"><img width="169" height="45" alt="VehPhys" src="viewer/vehphys.svg"></div><small>VEHPHYS / 04 · Low-speed maneuvers</small><h1>Swept path and asymmetric loading</h1>
<p>Select a vehicle, then drag the time slider. The light shading shows the full 8 second sampled path, the dark outline marks the current position. Each case uses its own uniform scale. </p>
<section><select aria-label="Configuration" id="model"><option value="chain">Tractor with two trailers</option><option value="port">Six-axle port transporter</option><option value="mine">Mining haul truck</option><option value="farm">Front-steered tractor</option><option value="rocker">Six-wheel rover</option></select>
<svg id="path" viewBox="0 0 760 375" role="img" aria-label="Swept area"></svg>
<input id="frame" type="range" min="0" max="80" value="45" aria-label="Time"><output id="position"></output>
</section><main><section><h2>Haul truck · payload sensitivity</h2><p>Green indicates the front axle, orange the rear. Equivalent center of mass inferred from empty and rated axle load fractions. </p>
<div class="bar"><div class="f" id="front"></div><div class="r" id="rear"></div></div>
<input id="load" type="range" min="0" max="10" value="5" aria-label="Payload fraction"><output id="ratio"></output>
</section><section><h2>Port transporter · front left load offset</h2><p>Green indicates the left side, orange the right. Full bar width represents 220 kN. </p><div id="bars"></div></section></main>
<p>Vehicle details are illustrative. The examples use simplified body envelopes and static loads. The rectangles exclude attachments, couplers and safety margins, do not use them for clearance decisions. </p>
<script>const d=DATA, el=id=>document.getElementById(id);
// Illustrations use normalized envelope coordinates. Swept area uses the original polygons.
function silhouette(coords,type,body){
 const [a,b,c]=coords.split(' ').map(q=>q.split(',').map(Number));
 const w=Math.hypot(b[0]-a[0],b[1]-a[1]),h=Math.hypot(c[0]-b[0],c[1]-b[1]);
 let s='<g transform="translate('+a.join(' ')+') rotate('+Math.atan2(b[1]-a[1],b[0]-a[0])*180/Math.PI+') scale('+w/100+' '+(-h/60)+')">';
 const rect=(x,y,w,h,col,r=2)=>s+='<rect x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" rx="'+r+'" fill="'+col+'"/>';
 const dark='#10293a',metal='#b9d1d7',light='#f5fcfa',amber='#ffb548';
 const axles={chain:[18,75],trailer:[14,28],farm:[23,81],port:[9,25,42,58,75,91],mine:[26,73],rocker:[12,50,88]}[type];
 rect(4,19,92,22,dark,6);
 for(const i of axles){
   rect(i-2,6,4,48,metal);
   const R=type==='farm'&&i===23?19:type==='port'?6:10;
   for(const t of [1,47]){
     rect(i-R,t,2*R,12,dark,3);
     for(let n=-.6;n<=.7;n+=.4)rect(i+n*R,t+2,1,8,'#456075',0)
   }
 }
 if(type==='rocker'){
   rect(19,12,62,36,amber,5);rect(25,15,42,30,dark);
   for(let i=0;i<4;i++)rect(27+10*i,17,8,26,'#38618a',1);
   rect(72,24,17,12,light);rect(82,18,7,24,dark);
 }else if(type==='trailer'||type==='port'){
   rect(1,9,98,42,body,4);rect(4,12,92,36,light);
   for(let i=7;i<94;i+=6)rect(i,14,3,32,metal,1);
   if(type==='port')rect(91,12,6,36,amber)
 }else{
   const heavy=type==='mine',farm=type==='farm',paint=heavy?amber:farm?'#80c74b':body;
   if(heavy){rect(2,6,66,48,amber,4);rect(6,10,57,40,'#9e6019');rect(9,13,52,34,'#cb8732')}
   if(farm){rect(48,20,49,20,paint,6);rect(79,22,12,16,dark)}
   const x=farm?18:heavy?68:54,breadth=heavy?29:42;
   rect(x,12,breadth,36,paint,5);rect(x+3,15,breadth-6,30,dark,4);
   rect(x+6,17,breadth-16,26,light,3);
   rect(x+breadth-8,18,3,24,'#74c3d3',1);
   for(const y of [14,42])rect(x+breadth-3,y,3,4,light,1)
 }
 return s+'</g>'
}

function draw(){
 const c=d.cases[el("model").value], paths=[c.outlines,...(c.extra||[])],p=paths.flat(2);
 const xs=p.map(u=>u[0]),ys=p.map(u=>u[1]),a=Math.min(...xs),b=Math.max(...xs),e=Math.min(...ys),f=Math.max(...ys);
 const k=Math.min(704/(b-a),306/(f-e)),idx=+el("frame").value;
 const pts=r=>r.map(([x,y])=>(380+k*(x-(a+b)/2)).toFixed(3)+','+(173-k*(y-(e+f)/2)).toFixed(3)).join(' ');
 const colors=['#06776a','#bf541c','#59419c'];
 let html='';
 paths.forEach((r,i)=>{html+='<g fill="'+colors[i]+'" opacity=".16">'+r.map(t=>'<polygon points="'+pts(t)+'"/>').join('')+'</g>'});
 paths.forEach((r,i)=>{html+='<polygon stroke="'+colors[i]+'" stroke-width="2.5" fill="'+colors[i]+'" fill-opacity=".55" points="'+pts(r[idx])+'"/>'});
 paths.forEach((r,i)=>{html+=silhouette(pts(r[idx]),i?'trailer':el('model').value,colors[i])});
 const z=k>80?1:5;
 el('path').innerHTML=html+'<path d="M27 350h'+(k*z)+'" stroke="#193843" stroke-width="4"/><text x="'+(35+k*z)+'" y="356" font-size="18">'+z+' m</text>';
 el("position").textContent=(idx/10).toFixed(1)+' s  '+(c.angles?'Peak steer '+Math.max(...c.angles.map(Math.abs)).toFixed(2)+'°  Maximum displacement from the nearest sampled pose between frames '+c.bound.toFixed(3)+' m':'Green tractor, orange first trailer, purple second trailer. ');
}
function update(){
 let j=+el("load").value,v=d.mine[j],p=100*v.F[0]/(v.F[0]+v.R[0]);
 el("front").style.width=p+'%';el("rear").style.width=(100-p)+'%';
 el("ratio").textContent='Payload '+(36.3*j).toFixed(1)+' t  Front axle '+p.toFixed(2)+'%  Rear axle '+(100-p).toFixed(2)+'%';
}
el("bars").innerHTML=Object.entries(d.port).map(([a,[l,r]])=>a+'  '+(l/1000).toFixed(1)+' / '+(r/1000).toFixed(1)+' kN<div class="bar"><div class="f" style="width:'+l/2200+'%"></div><div class="r" style="width:'+r/2200+'%"></div></div>').join('');
el('model').onchange=draw;el('frame').oninput=draw;el('load').oninput=update;draw();update();
</script></html>"""
Path("stage04.html").write_text(html.replace("DATA",json.dumps(data,allow_nan=False)),encoding="utf8")
