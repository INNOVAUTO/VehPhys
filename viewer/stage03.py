"""Create standalone four-corner response viewer from checked records."""
from pathlib import Path
import json

data=json.loads(Path('reports/stage03.json').read_text())
assert [len(d["rows"]) for d in data["runs"]]==[120,120,120]
page="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>VehPhys 03 · Normal loads and tire forces</title>
<style>
*{box-sizing:border-box}body{font:16px/1.6 system-ui;background:#edf2f2;color:#16343a;margin:32px auto;padding:0 4%;max-width:1150px}
header,section{background:white;border-radius:14px;padding:16px}h1{font-size:clamp(23px,4vw,34px);margin:4px 0}
h2{font-size:17px;margin:0}main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,425px),1fr));gap:14px;margin:16px 0}
input{width:100%;accent-color:#125b63}select{padding:6px;font:inherit}svg{width:100%;display:block}
span{display:inline-block;margin-right:18px;font-weight:bold}output{font-variant-numeric:tabular-nums}text{fill:#34555e;font:14px system-ui}
</style><div class="vpbrand" style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:10px;padding:9px 14px;margin:0 0 20px;background:#fafdfe;color:#102e41;border-radius:16px;border:1px solid #d4e5e7;font:13px system-ui"><img width="169" height="45" alt="VehPhys" src="viewer/vehphys.svg"></div><small>VEHPHYS / 03 · Synthetic test</small>
<h1>Combined braking and steering, front left wheel over a 6 mm depression</h1>
<p>Initial speed 12 m/s. 100 ms brake request, 110 ms wheel torque applied. 200 to 320 ms front left wheel crosses the depression. Friction coefficient 0.8, sample interval 5 ms. </p>
<header><label>Integration step <select id="resolution"><option>1 ms</option><option>0.5 ms</option><option selected>0.25 ms</option></select></label>
<p id="legend"></p><input id="slider" type="range" aria-label="Sample time" min="0" max="119" value="52">
<output id="reading"></output></header>
<main></main><p>The first two plots show normal load and longitudinal tire force. Time increases to the right. Positive lateral force acts to the left of the wheel. Friction utilization equals resultant force divided by μFz, all wheels remain in contact. </p>
<p>The simulation uses a lumped brake temperature and constant energy recovery efficiency, without measured calibration. A short stop cannot validate thermal fade, see tests for details. </p>
<script>
const result=DATA,colors=['#007366','#bb480d','#5c47af','#93600a'],names=['Front left','Front right','Rear left','Rear right'];
const slider=document.querySelector('#slider'),sel=document.querySelector('select'),main=document.querySelector('main');
document.querySelector('#legend').innerHTML=names.map((n,k)=>'<span style="color:'+colors[k]+'">'+n+'</span>').join('');
let rows;
function render(){
 rows=result.runs[sel.selectedIndex].rows;
 main.innerHTML='';
 ['Normal load / N','Longitudinal force / N','Lateral force / N','Friction utilization / %'].forEach((title,j)=>{
 const val=rows.map(r=>names.map((_,k)=>j<3?r[1+j*4+k]:100*Math.hypot(r[k+5],r[k+9])/(.8*r[k+1])));
 const top=Math.max(...val.flat()),bottom=Math.min(...val.flat()),pad=(top-bottom)*.08||1,hi=top+pad,lo=bottom-pad;
 const Y=y=>220-200*(y-lo)/(hi-lo), X=i=>65+435*i/120;
 let g='<section><h2>'+title+'</h2><svg viewBox="0 0 530 265" role="img" aria-label="'+title+'">';
 for(let i=0;i<=4;i++){
  let y=20+50*i,x=X(i*30);
  g+='<path stroke="#dbe5e7" d="M65 '+y+'H500 M'+x+' 20V220"/><text text-anchor="end" x="58" y="'+(y+5)+'">'+(hi-(hi-lo)*i/4).toFixed(0)+'</text><text x="'+x+'" y="244" text-anchor="middle">'+(150*i)+'</text>';
 }
 g+='<text x="503" y="260" text-anchor="end">ms</text>';
 for(let k=0;k<4;k++)g+='<polyline stroke="'+colors[k]+'" stroke-width="2.4" fill="none" points="'+val.map((a,i)=>X(i)+','+Y(a[k])).join(' ')+'"/>';
 main.innerHTML+=g+'<line class="cursor" y1="20" y2="220" stroke="#23383f" stroke-dasharray="5 4"/></svg></section>';
 });show();
}
function show(){
 const i=Number(slider.value),row=rows[i],x=65+435*i/120;
 document.querySelectorAll('.cursor').forEach(c=>{c.setAttribute('x1',x);c.setAttribute('x2',x)});
 document.querySelector('#reading').textContent=(5*i)+' ms  Speed '+row[15].toFixed(3)+' m/s  FL load '+row[1].toFixed(1)+' N  FL torque '+row[14].toFixed(0)+' N·m';
}
sel.onchange=render;slider.oninput=show;render();
</script></html>"""
for d in data['runs']:
    assert all(min(r[1:5])>0 for r in d['rows'])
Path('stage03.html').write_text(page.replace("DATA",json.dumps(data,allow_nan=False)),encoding='utf8')
