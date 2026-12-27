"""Use the authors' static data export. No deserialization of executable archives."""
import json
from pathlib import Path
import hashlib
import urllib.request
import pickletools
import numpy as np

ROOT=Path('.local_refs/cullinan')
REF='b554c3f2c43b365b2444fddbe59b4d1369c3ef25'
BLOBS={'plate_sinkage':'04692281cd54f31c2410589d4781411125ea8fcf','shear':'3ac34aba2b7e0994ca4b2b050793172fbefdcbb5'}


def read(key,fetch=False):
    filename=ROOT/(key+'.json')
    expected=BLOBS[key]
    if fetch and not filename.exists():
        ROOT.mkdir(parents=True,exist_ok=True)
        url='https://raw.githubusercontent.com/RayKruger/cullinan-sand-dataset/'+REF+'/web_dashboard/public/data/'+filename.name
        data=urllib.request.urlopen(url,timeout=35).read()
    else:
        data=filename.read_bytes()
    if hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()!=expected:
        raise ValueError('dataset revision mismatch')
    obj=json.loads(data)
    if fetch and not filename.exists():
        filename.write_bytes(data)
    return obj


ARCHIVES={
    'plate_sinkage':('All_Bevameter_plate_sinkage_tests_data.obj',8708692,'8f432232f4b8348e2ca294be4aba76bd'),
    'shear':('All_Bevameter_shear_test_data.obj',6775949,'daee8a77b8ad5d55f3b26556e4a7c0c2')}


def curves(key,fetch=False):
    """Read only the literal double arrays from this pinned export. Never unpickle."""
    name,size,expected=ARCHIVES[key]
    path=ROOT/name
    if fetch and not path.exists():
        url='https://zenodo.org/api/records/17584463/files/'+name+'/content'
        data=urllib.request.urlopen(url,timeout=90).read()
    else:
        data=path.read_bytes()
    if len(data)!=size or hashlib.md5(data).hexdigest()!=expected:
        raise ValueError('original data checksum mismatch')
    if fetch and not path.exists():
        path.write_bytes(data)
    tests=read(key)['tests']
    blocks=[np.frombuffer(v,dtype='<f8') for op,v,_ in pickletools.genops(data)
            if op.name=='BINBYTES' and len(v)>10000]
    if len(blocks)!=2*len(tests):
        raise ValueError('unexpected number of vectors')
    for i,test in enumerate(tests):
        x,y=blocks[2*i:2*i+2]
        if key=='shear':
            x,y=y,x
        if not (len(x)==len(y)==test['n_rows_full'] and np.isfinite(x).all() and np.isfinite(y).all()):
            raise ValueError('invalid raw curve')
        # Verify paired values, units and order against every displayed sample.
        offset=0
        for a,b in zip(*test['columns'].values(),strict=True):
            while offset<len(x) and (x[offset]!=a or y[offset]!=b):
                offset+=1
            if offset==len(x):
                raise ValueError('displayed curve disagrees with raw data')
            offset+=1
        yield test['test_id'],x/1000,y*1000


if __name__=='__main__':
    for key in BLOBS:
        obj=read(key,True)
        print(key,[(name,len(x)) for name,x,y in curves(key,True)])
