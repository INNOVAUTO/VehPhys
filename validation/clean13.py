"""Fresh virtualenv and extracted-source test with already provisioned dependencies."""
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import venv
from zipfile import ZipFile
import hashlib

root=Path(__file__).resolve().parents[1]
wheel=root/'dist/vehphys_prototype-1.3.0-py3-none-any.whl'
archive=root/'dist/VehPhys-1.3.0.zip'
env=dict(os.environ,PYTEST_DISABLE_PLUGIN_AUTOLOAD='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',
         OPENBLAS_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1',PYTHONNOUSERSITE='1')
env.pop('PYTHONPATH',None)


def run(args,cwd):
    subprocess.run(args,cwd=cwd,check=True,env=env)


if __name__=='__main__':
    (root/'build').mkdir(exist_ok=True)
    with TemporaryDirectory(dir=root/'build') as tmp:
        path=Path(tmp)
        if '--source' in sys.argv:
            digest=hashlib.sha256(archive.read_bytes()).hexdigest()
            assert digest==archive.with_suffix('.zip.sha256').read_text().split()[0]
            with ZipFile(archive) as z:
                assert all((path/p).resolve().is_relative_to(path) for p in z.namelist())
                z.extractall(path)
            src=path/'VehPhys-1.3.0'
            assert not (src/'.local_refs').exists()
            run([sys.executable,'-m','pytest','-q','-rs','-p','no:cacheprovider'],src)
            print('archive verified',digest)
        else:
            target=path/'env'
            venv.EnvBuilder(system_site_packages=True,with_pip=False).create(target)
            py=target/('Scripts/python.exe' if os.name=='nt' else 'bin/python')
            run([sys.executable,'-m','pip','--python',str(py),'install','--no-deps','--no-index',
                 '--ignore-installed',str(wheel)],path)
            run([py,'-I','-B','-c',"""
from pathlib import Path
import sys,torch,vehphys
assert len(vehphys.MODEL_IDS)==34
m=vehphys.get_model('W04')
z=torch.tensor([0,0,.55,0,0,0,10,0,0,0,0,0]+[31.25]*4,dtype=torch.double)
assert m.step(z,torch.zeros(8,dtype=z.dtype),dt=.001).valid
from vehphys.world import tool
from vehphys.driving import environment
from vehphys.calibration import revsted_command
from vehphys.heavy import multi_axle,integrate,fleet
from vehphys.wheels import rolling, WheelGroup
wx=torch.tensor([0.,0.,0.,5.,0.,0.,10.,10.,10.,10.])
assert rolling(wx,torch.zeros(8),vehicle=fleet('farm'),wheel=WheelGroup(.5,60,10000)).valid
from vehphys.terrain_ext import tracked
from vehphys.parking import implicit_lateral
state=torch.tensor([0.,0.,0.,3.,0.,0.])
assert integrate(multi_axle,state,torch.zeros(24),vehicle=fleet('port')).valid
assert tracked(state,torch.tensor([3.,3.])).valid
assert implicit_lateral(state[:2],torch.tensor([.01,.1])).valid
assert Path(vehphys.__file__).resolve().is_relative_to(Path(sys.prefix))
assert vehphys.__version__=='1.3.0' and len(vehphys.LAYOUT)==23
a=torch.tensor(.1,requires_grad=True)
out=vehphys.step('D01',torch.zeros(2),revsted_command(a,torch.tensor(12.)))
assert out.valid and torch.autograd.grad(out.x.sum(),a)[0].isfinite()
assert tool({'op':'models'})==['downhill']
print('isolated wheel with shared dependencies',sys.version.split()[0],torch.__version__)
"""],path)
