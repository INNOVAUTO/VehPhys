"""Render the research comparisons without a web server or external scripts."""
import html
import json
from pathlib import Path


def report(key):
    return json.loads(Path('reports',key+'.json').read_text(encoding='utf8'))


def table(rows):
    t = '<div><table><thead><tr><th>Comparison</th><th>Unit</th><th>Reference</th><th>Candidate</th><th>Reduction</th><th>Decision</th></tr></thead><tbody>'
    for r in rows:
        b,c = r['baseline_rmse'],r['candidate_rmse']
        assert r['passed'] == (c < .95*b)
        label = 'Pass' if r['passed'] else 'Below threshold'
        t += (f'<tr><td>{html.escape(r["comparison"])}</td><td>{r["unit"]}</td>'
              f'<td>{b:.7g}</td><td>{c:.7g}</td><td>{r["reduction_percent"]:+.5g}%</td>'
              f'<td class="ok{int(r["passed"])}">{label}</td></tr>')
    return t+'</tbody></table></div>'


def build():
    yaw=report('multifidelity')
    soil=report('contact_fit')
    world=report('thermal_world')
    assert len(yaw['tests'])==2 and len(soil)==4 and world['branches']==36
    content="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>VehPhys · Research experiments</title>
<style>body{margin:auto;max-width:1060px;padding:4vw;font:16px/1.55 system-ui;background:#eef4f3;color:#102e41}header{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center}section{background:white;border-radius:18px;padding:2vw 3vw;margin:18px 0}table{width:100%;font-size:14px;border-collapse:collapse;font-variant-numeric:tabular-nums}td,th{text-align:right;padding:9px;white-space:nowrap;border-bottom:1px solid #ddd}td:first-child,th:first-child{text-align:left}div{overflow:auto}.ok1,a{color:#007467}.ok0{color:#a03a18}h1,h2{line-height:1.15}</style>
<header><img src="viewer/vehphys.svg" width="175" alt="VehPhys"><a href="index.html">Offline workspace</a></header>
<h1>Research experiments</h1><p>Experimental additions after 1.2.0. All errors are RMSE. Each reduction must exceed 5% before rounding. Compare like units within a row. Scroll tables horizontally on small screens.</p>
<section><h2>01 · Conditional yaw rate</h2><p>Measured passenger vehicle speed and steering. The blended model runs both predictors. The selected dynamic model uses validation-file stiffness selection. The nominal model is an ablation.</p>"""
    for row in yaw['tests']:
        content+=f"<h3>Recording {row['file']} · {row['windows']} windows</h3>"+table(row['comparisons'])
    content+='</section><section><h2>02 · Sand shear stress</h2><p>Four held-out laboratory curves at 93 kPa. The candidate adds a peak term to the fitted exponential reference. No whole-vehicle traction measurements are available.</p>'+table(soil)+'</section>'
    content+='<section><h2>03 · Downhill braking</h2><p>Synthetic trajectories with 12 seeds and three interventions per seed. Direct state regression is compared with a learned force constrained by momentum and heat balance. This is a simulation study.</p>'+table(world['comparisons'])+'</section>'
    content+='<a href="docs/research.md">Equations and protocols</a> · <a href="docs/measurements.md">Data attribution</a></html>'
    Path('research.html').write_text(content,encoding='utf8')


if __name__=='__main__':
    build()
