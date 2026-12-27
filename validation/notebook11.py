from pathlib import Path
import os
root=Path('build/jupyter').resolve()
for key in ('IPYTHONDIR','JUPYTER_CONFIG_DIR','JUPYTER_DATA_DIR','JUPYTER_RUNTIME_DIR'):
    os.environ[key]=str(root/key)
    (root/key).mkdir(exist_ok=True,parents=True)
import nbformat as nb
from nbclient import NotebookClient
book=nb.v4.new_notebook(cells=[nb.v4.new_markdown_cell('# VehPhys · Offline replay / Offline review'),
    nb.v4.new_code_cell("""from pathlib import Path
import json
from IPython.display import IFrame, display
base=Path('.') if Path('lab.html').exists() else Path('..')
rows=json.loads((base/'reports/replay11.json').read_text())
assert len(rows)==201 and rows[-1]['t']==4
print(rows[137]['x'])
display(IFrame(str(base/'lab.html'),width='100%',height=720))""")])
nb.write(book,'Replay.ipynb')
result=NotebookClient(book,kernel_name='python3',timeout=35).execute()
assert 'iframe' in result.cells[1].outputs[-1].data['text/html']
print(result.cells[1].outputs[0].text,'iframe output passed')
