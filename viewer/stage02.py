"""Offline trajectory, phase portrait and differences, generated from regression data."""
import json
from pathlib import Path

data = json.loads(Path("reports/stage02.json").read_text())
a,b = [data["runs"][name]["states"] for name in ("D03","W01")]
assert len(a)==len(b)==201
series = [a,b,[[u[0],(v[1]-u[1])*1000] for u,v in zip(a,b)]]
colors = ["#166579","#c9501f","#653eb1"]


def panel(title,i,j,indices):
    X = [p[i] for k in indices for p in series[k]]
    Y = [p[j] for k in indices for p in series[k]]
    def scale(x,values):
        return (x-min(values))/(max(values)-min(values))
    g = [f'<section><h2>{title}</h2><svg viewBox="0 0 650 300" role="img" aria-label="{title}">']
    for idx in range(5):
        x,y=70+idx*137,255-idx*56
        xv=min(X)+(max(X)-min(X))*idx/4
        yv=min(Y)+(max(Y)-min(Y))*idx/4
        g.append(f'<path stroke="#dae4e6" d="M{x} 31V255 M70 {y}H618"/>'
                 f'<text x="{x}" y="281" text-anchor="middle">{xv:.3g}</text>'
                 f'<text x="61" y="{y+5}" text-anchor="end">{yv:.3g}</text>')
    for k in indices:
        seq=[(70+548*scale(p[i],X),255-224*scale(p[j],Y)) for p in series[k]]
        points=" ".join(f"{x:.4f},{y:.4f}" for x,y in seq)
        dash="7 6" if k==1 else "none"
        g.append(f'<polyline fill="none" stroke="{colors[k]}" stroke-width="3" stroke-dasharray="{dash}" points="{points}"/>'
                 f'<circle data-k="{k}" cx="{seq[0][0]}" cy="{seq[0][1]}" r="{6-k}" fill="{colors[k]}"/>')
    return "".join(g)+"</svg></section>"


body = """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>VehPhys · Single-track and double-track dynamics</title>
<style>body{background:#eef3f4;color:#122e36;font:16px system-ui;margin:4% auto;padding:0 4%;max-width:1080px}
small{letter-spacing:2px}h1{font-size:clamp(24px,4vw,40px)}section,header{background:white;padding:16px;border-radius:14px}
article{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,420px),1fr));gap:15px;margin-top:16px}
svg{width:100%;fill:#415964}h2{font-size:17px;margin:4px}input{accent-color:#166579;width:100%}output{font-variant-numeric:tabular-nums}
b{color:#166579}strong{color:#c9501f}p{line-height:1.7}</style><div class="vpbrand" style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:10px;padding:9px 14px;margin:0 0 20px;background:#fafdfe;color:#102e41;border-radius:16px;border:1px solid #d4e5e7;font:13px system-ui"><img width="169" height="45" alt="VehPhys" src="viewer/vehphys.svg"></div>
<small>VEHPHYS / 02 · Handling tests</small><h1>One steering maneuver, what changes when the left and right tires are modeled separately?</h1>
<p>Initial speed 15 m/s, μ=0.8. One sinusoidal steering cycle over three seconds, amplitude 0.032 rad, then one second at zero steer. Fiala pure lateral slip, static normal loads. The path axes use different scales. </p>
<header><b>Solid D03 Single track</b>  <strong>Dashed W01 Double track</strong><p><output id="info"></output></p>
<input aria-label="Time" type="range" id="slider" value="75" min="0" max="200"></header><article>"""
body += panel("Plan view  X (m) × Y (m)",0,1,[0,1])
body += panel("Phase portrait  Lateral velocity (m/s) × yaw rate (rad/s)",4,5,[0,1])
body += panel("Difference  Single track X (m) × double track minus single track ΔY (mm)",0,1,[2])
body += "<section><h2>Undamped vertical natural frequencies / Hz</h2>"
for key,values in data["modes"].items():
    body+="<p>"+key+"<br>"+"  ".join(f"{v:.4f}" for v in values)+"</p>"
body += """For symmetric axle spacing, the full car in heave should reproduce both quarter-car frequencies. Both models use synthetic parameters. </section></article>
<p>If the paths overlap, inspect the difference in millimeters. The difference reflects modeling assumptions, not measured vehicle error. </p>
<script>const s=document.querySelector('#slider'),o=document.querySelector('#info'),data=DATA;
s.oninput=()=>{const i=Number(s.value);o.textContent=(i*.02).toFixed(2)+' s  Single track Y '+data[0][i][1].toFixed(5)+' m  Double track Y '+data[1][i][1].toFixed(5)+' m  ΔY '+data[2][i][1].toFixed(3)+' mm';
document.querySelectorAll('circle').forEach(c=>{let p=c.previousElementSibling.points.getItem(i);c.setAttribute('cx',p.x);c.setAttribute('cy',p.y)})};s.oninput()</script></html>""".replace("DATA",json.dumps(series))
Path("stage02.html").write_text(body,encoding="utf8")
