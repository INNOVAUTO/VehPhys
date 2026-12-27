from pathlib import Path
import json

data=json.loads(Path("reports/terrain05.json").read_text())
page="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>VehPhys 05 · Terrain history</title><style>
*{box-sizing:border-box}body{background:#edf2f2;color:#16343a;font:16px/1.65 system-ui;margin:30px auto;padding:0 4%;max-width:1060px}
section{background:white;margin:16px 0;padding:20px;border-radius:14px}h1{font-size:clamp(22px,4vw,36px)}h2{font-size:19px}
input,select{font:inherit;max-width:100%;accent-color:#09665e}input,canvas{width:100%}
canvas{image-rendering:pixelated;display:block;margin:16px 0}output{font-variant-numeric:tabular-nums}svg{width:100%}b{color:#00776b}strong{color:#b7511d}
</style><div class="vpbrand" style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:10px;padding:9px 14px;margin:0 0 20px;background:#fafdfe;color:#102e41;border-radius:16px;border:1px solid #d4e5e7;font:13px system-ui"><img width="169" height="45" alt="VehPhys" src="viewer/vehphys.svg"></div><small>VEHPHYS / 05 · Synthetic terrain</small><h1>Repeated passes, one wheel track</h1>
<section><h2>Surface grid · 0.1 m spacing</h2>
<select id="case" aria-label="Terrain history"><option>First unloading</option><option>Same load</option><option selected>Heavier offset load</option><option>Restore first pass</option><option>Thaw settlement proxy</option><option>Ice and snow friction proxy</option><option>Wet patch</option></select>
<canvas width="121" height="41" aria-label="Depth map"></canvas>
<label>Longitudinal slice <input type="range" min="0" max="120" value="60" id="slice"></label>
<output id="stats"></output><p id="desc"></p>
</section><section><h2>Split-friction braking on a 3% grade</h2>
<b>Wet left</b>  <strong>Wet right</strong>  Gray indicates dry pavement. Time 0–0.4 s, yaw rate rad/s. 
<svg viewBox="0 0 700 260" aria-label="Yaw rate"></svg><output id="yaw"></output>
<p>Wet patches use world coordinates, all wheels receive equal braking torque. Mirroring the wet area should reverse yaw rate. This model excludes hydrodynamic lift and hydroplaning. </p></section>
<script>const d=DATA, el=id=>document.getElementById(id);
function draw(){
 let k=el("case").selectedIndex,i=+el("slice").value;
 const m=[...d.depth_mm,d.thaw_mm,d.climate_mu,d.wet][k],max=k<5?60:1;
 const ctx=document.querySelector("canvas").getContext("2d");
 m.forEach((row,y)=>row.forEach((v,x)=>{
 let a=Math.min(1,v/max);ctx.fillStyle='rgb('+[236-223*a,245-148*a,239-131*a].join(',')+')';ctx.fillRect(x,40-y,1,1)
 }));
 ctx.fillStyle='rgba(192,74,12,.65)';ctx.fillRect(i,0,1,41);
 let col=m.map(r=>r[i]);
 el('stats').textContent='x = '+(-2+i*.1).toFixed(1)+' m  Slice range '+Math.min(...col).toFixed(3)+' – '+Math.max(...col).toFixed(3)+(k<5?' mm':'')+'  Color scale maximum '+max;
 el('desc').textContent=['24 kPa pressure pass, residual depth after unloading. ','Repeat the 24 kPa load. The peak pressure model predicts no further sinkage. ','Branch from the first pass, shift left 0.2 m and increase to 36 kPa. ','Restore the first unloading state. The original branch excludes the heavier load. ','Temperature increases to the right, maximum settlement 40 mm. ','Prescribed ice and snow coverage and slip speed, bounded friction estimate. ','Wetness input, 0 dry, 1 wet. '][k]+' Left is at the top, lateral extent −2 to 2 m. ';
}
el('slice').oninput=draw;el('case').onchange=draw;draw();
const lim=Math.max(...d.yaw.flat().map(Math.abs))*1.08;
let html='';
for(let j=0;j<=4;j++){
 const x=70+150*j,y=20+50*j;
 html+='<path stroke="#cdd" d="M70 '+y+'H670 M'+x+' 20V220"/><text x="'+x+'" y="244" text-anchor="middle">'+(j/10).toFixed(1)+'</text><text x="65" y="'+(y+5)+'" text-anchor="end">'+(lim*(1-j/2)).toFixed(3)+'</text>';
}
d.yaw.forEach((a,k)=>html+='<polyline fill="none" stroke="'+['#00776b','#b7511d','#819395'][k]+'" stroke-width="3" points="'+a.map((v,i)=>(70+i*15)+','+(120-v/lim*100)).join(' ')+'"/>');
document.querySelector('svg').innerHTML=html;el('yaw').textContent='Final values  '+d.yaw.map(a=>a[40].toFixed(5)).join(' / ')+' rad/s';
</script></html>"""
Path("stage05.html").write_text(page.replace('DATA',json.dumps(data,allow_nan=False)),encoding="utf8")
