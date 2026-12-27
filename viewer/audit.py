"""Build the English offline report using only aggregate or synthetic records."""
import csv
import json
from pathlib import Path


def build():
    data={}
    for k in ['model_scope','scenario_scope']:
        with Path('docs',k+'.csv').open(encoding='utf8') as f:
            data[k]=list(csv.DictReader(f,delimiter=';'))
    for k in ['field_runs','measured','extension_grad','audit_v1','sand','influence']:
        data[k]=json.loads(Path('reports',k+'.json').read_text())
    page=Path('viewer/audit.html').read_text(encoding='utf8')
    Path('audit.html').write_text(page.replace('__RESULTS__',json.dumps(data,allow_nan=False)),encoding='utf8')


if __name__=='__main__':
    build()
