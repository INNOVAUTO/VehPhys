"""Build standalone HTML tables with unrounded acceptance decisions."""
from pathlib import Path
import json
import math
from html import escape
from validation.benchmarks import compare


def read(key):
    return json.loads(Path('reports',key+'.json').read_text(encoding='utf8'))


def section(title,notes,rows):
    assert rows
    passed = sum(row['passed'] for label,row in rows)
    body = ''.join(line(label,row) for label,row in rows)
    return f"""<section><h2>{title}</h2><p>{notes}</p><b>{passed} of {len(rows)} comparisons above 5%</b>
    <div class="scroll"><table><thead><tr><th>Case and reference</th><th>Unit</th><th>Reference</th><th>Candidate</th><th>Reduction</th><th>Result</th></tr></thead><tbody>{body}</tbody></table></div></section>"""


def line(label,r):
    b,c = r['baseline_rmse'],r['candidate_rmse']
    check=compare('verify',b,c,r['unit'])
    assert check['passed']==r['passed'] and math.isclose(check['reduction_percent'],r['reduction_percent'],abs_tol=1e-9)
    display = 'Pass' if r['passed'] else 'Below threshold'
    return f"""<tr><td>{escape(label)}</td><td>{r['unit']}</td><td>{b:.6g}</td><td>{c:.6g}</td>
    <td>{r['reduction_percent']:+.3f}%</td><td class="p{int(r['passed'])}">{display}</td></tr>"""


def build():
    yaw,soil,world=[read(k) for k in ('yaw_residual','shear_transfer','capacity')]
    assert len(yaw['tests'])==2 and len(soil)==4 and len(world['comparisons'])==12
    html="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>VehPhys | Model comparison</title><style>
body{margin:auto;max-width:1080px;padding:4vw;color:#10344a;background:#edf4f3;font:16px/1.55 system-ui}
header{display:flex;align-items:center;justify-content:space-between;gap:1rem;flex-wrap:wrap}
a,.p1{color:#007369}.p0{color:#ac4219}h1,h2{line-height:1.18}h1{font-size:clamp(28px,4vw,46px);max-width:800px}
section{padding:clamp(14px,2.5vw,30px);background:white;border-radius:16px;margin:18px 0}
h2{margin:0}.scroll{overflow:auto}table{font-variant-numeric:tabular-nums;border-collapse:collapse;width:100%;font-size:14px;margin-top:12px}
td,th{white-space:nowrap;text-align:right;border-bottom:1px solid #dce5e7;padding:10px 8px}td:first-child,th:first-child{text-align:left}
</style><header><img src="viewer/vehphys.svg" alt="VehPhys" width="175"><a href="index.html">Offline workspace</a></header>
<h1>Transfer and calibration under changing conditions</h1>
<p>Second study · These retrospective experiments use previously inspected data. Each error is RMSE. Passing requires more than 5% relative error reduction before rounding. The rows are related comparisons, not independent replications.</p>"""
    labels={'selected':'Fitted dynamic model','kinematic':'Fitted kinematics','blend':'Convex blend'}
    for row in yaw['tests']:
        lo,hi=row['block_interval']
        notes=(f"Selected feature set: {escape(yaw['best'])}. The candidate beat the fitted dynamic model in "
               f"{row['wins']} of {row['windows']} windows. The within-record block interval for relative reduction was "
               f"{lo:.2f}% to {hi:.2f}%. Both predictors receive measured speed.")
        ablation=100*(1-row['errors'][yaw['best']]/row['errors']['memory'])
        notes+=f" Removing only the kinematic term gives an incremental benefit of {ablation:.2f}% for the full model."
        html+=section('Measured yaw · file '+str(row['file']),notes,
                      [(labels[r['comparison']],r) for r in row['comparisons']])
    html+=section('Sand · no measurements from the new specimen',
            'Generalized versus fitted exponential law over the full displacement range. This is the original zero-observation task.',
            [(r['test'],r['zero']) for r in soil])
    density=[r for r in read('density') if r['bandwidth']==.05]
    html+=section('Sand · density as independent metadata',
            'No shear data from the new specimen. Weights depend on the measured density. Missing density uses the pooled model unchanged.',
            [(r['comparison']+' · '+(str(int(r['density']))+' kg/m³' if r['density'] else 'missing'),r) for r in density])
    for split in (10,5,15,20):
        rows=[]
        for r in soil:
            record=next(v for v in r['prefix'] if v['mm']==split)
            rows.extend((r['test']+' · '+c['comparison'],c) for c in record['comparisons'])
        panel=section(f'Sand · first {split} mm observed',
           f'Only the suffix from {split} to 40 mm is scored. The candidate combines information from other specimens and the observed prefix. These results cannot establish zero-observation transfer.',rows)
        html+=panel if split==10 else f'<details><summary>Prefix sensitivity · {split} mm</summary>{panel}</details>'
    for delta in (0,-20,20):
        rows=[(r['comparison'].split(',')[0],r) for r in world['comparisons'] if r['comparison'].endswith(f'shift {delta} C')]
        html+=section('Brake fade · '+('nominal teacher' if not delta else f'onset shifted by {delta:+} °C'),
              'The reference is the previous constrained regression. The candidate identifies the active linear capacity branch. Exact recovery of the nominal synthetic law does not establish predictive performance on real brakes.',rows)
    html+='<p><a href="docs/second_study.md">Derivation and protocol</a> · <a href="research.html">First study</a></p></html>'
    Path('second_study.html').write_text(html,encoding='utf8')


if __name__=='__main__':
    build()
