"""Build the preliminary common-observable comparison from recorded data."""
import json
from pathlib import Path

data=json.loads(Path('reports/fidelity06.json').read_text())
def report(name):
    return json.loads(Path('reports',name+'.json').read_text(encoding='utf8'))

paths=report('matched06')['cases']
soils=report('soil06')
landing=[report('parking06')[0],*report('mass06')]
data['panels']=[
    dict(x='Time (s)',y='Lateral position (m)',title='Steering reversal · matched trajectories',
         note='Solid ST, dashed D01. The traces overlap at each speed, all lateral differences are below 10⁻¹⁵ m. ',
         lines=[[str(int(p['speed']))+' m/s · '+name,[[.01*(i+1),r[1]] for i,r in enumerate(p['traces'][name])]]
                for p in paths for name in ('ST','D01')]),
    dict(x='Prescribed penetration (mm)',y='Support force (N)',title='Wheel indentation · three grids',
         note='Prescribed wheel position, no rolling. 40 mm penetration, three SCM support forces exceed the ideal cylinder estimate by 4.24% to 7.84%, the difference is nonmonotonic. ',
         lines=[[label,[[1000*x,y] for x,y in zip(row['command_m'],row[key])]]
                for row,key,label in [(soils[0],'ideal_N','Ideal cylinder')]+[(r,'scm_N',str(int(r['grid_m']*1000))+' mm') for r in soils]]),
    dict(x='Time (s)',y='Chassis reference height (m)',title='Settling on rigid ground · sensitivity to fixed ground mass',
         note='Original ground mass 1 kg mean reaction error 0.338%. For a fixed ground mass of 230400 kg the error, is below 0.009%. Height shows motion only. ',
         lines=[[label,[[r[0],r[4]] for r in row['samples']]] for row,label in zip(landing,
                ['Original · 0.25 ms','Heavy ground · 0.25 ms','Heavy ground · 0.125 ms'])])]
html="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>VehPhys 06 · Yaw rate comparison</title>
<style>
body{margin:3% auto;padding:0 4%;max-width:1030px;font:16px/1.6 system-ui;background:#edf2f1;color:#15373c}
section{margin:16px 0;background:white;border-radius:18px;padding:18px}h1{font-size:clamp(22px,4vw,34px)}
label,select{font:inherit;margin-right:8px}label{display:inline-block;margin-bottom:8px}svg{width:100%}
span{display:inline-block;margin:0 10px 0 0}td,th{padding:5px;text-align:right}td:first-child,th:first-child{text-align:left}
table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums;font-size:clamp(12px,2.4vw,16px)}
tr{border-bottom:1px solid #d9e6e4}</style><div class="vpbrand" style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:10px;padding:9px 14px;margin:0 0 20px;background:#fafdfe;color:#102e41;border-radius:16px;border:1px solid #d4e5e7;font:13px system-ui"><img width="169" height="45" alt="VehPhys" src="viewer/vehphys.svg"></div>
<small>VEHPHYS / 06 · Synthetic baseline</small><h1>Yaw response to equal steering angles</h1>
<section><label>Speed <select id="speed"><option>5</option><option>15</option><option selected>25</option></select> m/s</label>
<label>Steer <select id="steer"><option>−0.04</option><option>0</option><option selected>+0.04</option></select> rad</label>
<label><input id="diff" type="checkbox">Show difference from ST  </label>
<p id="legend"></p><svg viewBox="0 0 760 325" role="img" aria-label="Yaw rate and model envelope"></svg>
<p>Time in s, yaw rate in rad/s. Gray shows the four-model range, not a confidence interval. CommonRoad ST provides the numerical reference, no measured data. </p></section>
<section><table><thead><tr><th>Model</th><th>1 s final</th><th>Max. error</th><th>Batch ms</th></tr></thead><tbody></tbody></table>
<p>The first two numeric columns use rad/s, final values always show raw yaw rate. Times are medians from one CPU process for 9 samples × 100 steps over three runs, no real-time guarantee. K02 starts in pure rolling, other models start at zero yaw rate. </p></section>
<section><h2>Independent tests</h2>
<select style="max-width:100%" aria-label="Test case" id="experiment"></select>
<p id="series"></p><div id="units"></div>
<svg id="comparison" role="img" aria-label="Test curves" viewBox="0 0 760 325"></svg>
<p id="observation"></p></section>
<script>
const d=DATA,el=id=>document.getElementById(id),keys=Object.keys(d.models),colors=['#a65318','#633caf','#12746b','#17528a','#172124'];
el('legend').innerHTML=keys.concat('ST').map((v,i)=>'<span style="color:'+colors[i]+'">● '+v+'</span>').join('');
function render(){
 const idx=3*el('speed').selectedIndex+el('steer').selectedIndex,r=d.cases[idx].reference;
 const raw=keys.map(k=>d.models[k].r[idx]),v=raw.concat([r]).map(a=>a.map((y,i)=>y-(el('diff').checked?r[i]:0)));
 let lo=Math.min(0,...v.flat()),hi=Math.max(0,...v.flat()),pad=Math.max(.001,(hi-lo)*.1);
 lo-=pad;hi+=pad;
 const x=i=>80+6.36*(i+1),y=z=>275-245*(z-lo)/(hi-lo),pts=a=>a.map((z,i)=>x(i)+','+y(z));
 let h='';
 for(let j=0;j<=4;j++){
  const l=80+159*j,t=275-245*j/4;
  h+='<path stroke="#d8e3e1" d="M80 '+t+'H716 M'+l+' 30V275"/><text x="'+l+'" y="303" text-anchor="middle">'+(j/4).toFixed(2)+'</text><text x="73" y="'+(t+5)+'" text-anchor="end">'+(lo+(hi-lo)*j/4).toFixed(3)+'</text>';
 }
 const envelope=fn=>pts(r.map((_,i)=>fn(...v.slice(0,4).map(a=>a[i]))));
 h+='<polygon fill="#8da4a1" opacity=".19" points="'+envelope(Math.min).concat(envelope(Math.max).reverse()).join(' ')+'"/>';
 v.forEach((a,k)=>h+='<polyline fill="none" stroke-width="'+[3,4,4,2,1.5][k]+'" stroke-dasharray="'+(k==4?'6 5':'none')+'" stroke="'+colors[k]+'" points="'+pts(a).join(' ')+'"/>');
 document.querySelector('svg').innerHTML=h;
 document.querySelector('tbody').innerHTML=keys.map((k,i)=>'<tr><td>'+k+'</td><td>'+raw[i][99].toFixed(5)+'</td><td>'+Math.max(...raw[i].map((z,j)=>Math.abs(z-r[j]))).toExponential(2)+'</td><td>'+d.costs[k].median_ms.toFixed(1)+'</td></tr>').join('');
}
document.querySelectorAll('#speed,#steer,#diff').forEach(s=>s.onchange=render);render();
d.panels.forEach(p=>el('experiment').add(new Option(p.title)));
function plot(){
 const index=el('experiment').selectedIndex,p=d.panels[index],pairs=p.lines.flatMap(l=>l[1]);
 const xs=pairs.map(q=>q[0]),ys=pairs.map(q=>q[1]);
 const a=Math.min(...xs),b=Math.max(...xs),c=Math.min(...ys),e=Math.max(...ys);
 const x=t=>80+636*(t-a)/(b-a),y=z=>275-240*(z-c)/(e-c);
 const palette=['#155b63','#e57f24','#194391','#ce4f77','#4d6726','#9c67c7'];
 let h='';
 for(let j=0;j<=4;j++){
  const t=a+(b-a)*j/4,z=c+(e-c)*j/4;
  h+='<path stroke="#d8e3e1" d="M80 '+y(z)+'H716 M'+x(t)+' 35V275"/><text x="'+x(t)+'" y="303" text-anchor="middle">'+t.toFixed(2)+'</text><text x="73" y="'+(y(z)+5)+'" text-anchor="end">'+z.toFixed(index===1?0:3)+'</text>';
 }
 el('series').innerHTML=p.lines.map(([label,rows],i)=>{
  const dash=index===0 && i%2===1;
  h+='<polyline fill="none" stroke="'+palette[i]+'" stroke-width="'+(dash?2:4)+'" stroke-dasharray="'+(dash?'7 5':'none')+'" points="'+rows.map(q=>x(q[0])+','+y(q[1])).join(' ')+'"/>';
  return '<span style="color:'+palette[i]+'">'+(dash?'┄ ':'━ ')+label+'</span>';
 }).join('');
 el('comparison').innerHTML=h;
 el('units').textContent='Horizontal '+p.x+'  Vertical '+p.y;
 el('observation').textContent=p.note;
}
el('experiment').onchange=plot;plot();
</script></html>"""
Path("stage06.html").write_text(html.replace("DATA",json.dumps(data,allow_nan=False)),encoding="utf8")
