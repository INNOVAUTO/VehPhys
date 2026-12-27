import json
from pathlib import Path
from vehphys.world import Snapshot,simulate,tool

if __name__=='__main__':
    start=Snapshot()
    trunk=simulate(start,[0.]*100)
    results={}
    for a in [0.,.4,.8]:
        actions=[0.]*100+[a]*500
        seq=simulate(start,actions)
        assert seq==trunk[:-1]+simulate(trunk[-1],[a]*500)
        req=dict(op='report',model='downhill',actions=actions)
        report=tool(req)
        print(a,report)
        results[str(a)]=dict(report=report,trace=tool(dict(req,op='simulate')))
    Path('reports/world10.json').write_text(json.dumps(results,allow_nan=False))
