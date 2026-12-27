"""Generate a fully offline chassis replay using the accepted fine-step traces."""
from pathlib import Path
import json
from .english import table

data=json.loads(Path('reports/chassis130.json').read_text())
data['scope']=table('model')
assert {k for k,r in data['scope'].items() if r['release']=='Step'}==set(data['layouts'])
template=Path('viewer/chassis.html').read_text(encoding='utf8')
Path('chassis.html').write_text(template.replace('__CHASSIS__',json.dumps(data,allow_nan=False).replace('<',r'\u003c')),encoding='utf8')
