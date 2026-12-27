"""Test independent specimen metadata without using any held-out shear response."""
from pathlib import Path
from math import exp,log,sqrt,expm1
import json
from validation.benchmarks import compare

# Recorded bulk densities from the pinned Cullinan shear export, kg/m^3.
# No density value is inferred from the test curve or preparation method.
DENSITY={'Method 5_sn93_test1':1538.,'Method 4_sn93_test2':1511.,
         'Method 2_sn93_test3':None,'Method 3_sn93_test4':1390.}


def solve(train, weights):
    # Eliminate the linear strength parameter, then minimize over log length.
    def loss(q):
        k=exp(q)
        top=bottom=constant=0.
        for r,w in zip(train,weights):
            for j,t in zip(r['displacement_mm'],r['measured_kPa']):
                f=-expm1(-j/k)
                top+=w*t*f
                bottom+=w*f*f
                constant+=w*t*t
        return constant-top*top/bottom,top/bottom,k
    a,b=log(.05),log(100.)
    for _ in range(55):
        i,j=(2*a+b)/3,(2*b+a)/3
        if loss(i)[0]<loss(j)[0]:
            b=j
        else:
            a=i
    return loss((a+b)/2)[1:]


def main():
    rows=json.loads(Path('reports/sand.json').read_text())['shear']
    file=Path('.local_refs/cullinan/shear.json')
    if file.exists():
        raw=json.loads(file.read_text(encoding='utf8'))
        assert {v['test_id']:v['scalars']['Density'] for v in raw['tests']}==DENSITY
    output=[]
    for i,r in enumerate(rows):
        train=rows[:i]+rows[i+1:]
        rho=DENSITY[r['test']]
        other=[DENSITY[v['test']] for v in train]
        def rmse(s,k):
            e=[-s*expm1(-j/k)-y for j,y in zip(r['displacement_mm'],r['measured_kPa'])]
            return sqrt(sum(t*t for t in e)/len(e))
        base=rmse(*solve(train,[1.]*3))
        assert abs(base-r['rmse_kPa'])<.001
        for bandwidth in (.05,.025,.10):
            weights=[1.]*len(train)
            if rho is not None:
                weights=[exp(-.5*(log(d/rho)/bandwidth)**2) if d is not None else 0. for d in other]
            s,k=solve(train,weights)
            result=compare(r['test'],base,rmse(s,k),'kPa')
            result.update(density=rho,training_density=other,training_ids=r['train'],bandwidth=bandwidth,
                          weights=weights,strength_kPa=s,length_mm=k)
            output.append(result)
            if bandwidth==.05:
                print(r['test'],rho,result['reduction_percent'])
    Path('reports/density.json').write_text(json.dumps(output,indent=2,allow_nan=False))


if __name__=='__main__':
    main()
