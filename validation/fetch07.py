"""Fetch the pinned ReV-StED record to an ignored directory, never into dist."""
import csv
import hashlib
import json
from pathlib import Path
import re
import shutil
import time
import urllib.request

ROOT = Path('.local_refs/revsted')
RECORD = Path('reports/revsted07.json')


def check(path, entry):
    if path.stat().st_size != entry['size']:
        raise ValueError('size mismatch')
    with path.open('rb') as stream:
        md5 = hashlib.md5()
        sha = hashlib.sha256()
        for chunk in iter(lambda:stream.read(1024*1024),b''):
            md5.update(chunk)
            sha.update(chunk)
    if 'md5:'+md5.hexdigest() != entry['checksum']:
        raise ValueError('archive checksum mismatch')
    with path.open(encoding='utf-8-sig',newline='') as f:
        header = f.readline()
        sep = max([',',';','\t'], key=header.count)
        names = next(csv.reader([header],delimiter=sep))
        rows = sum(1 for line in f if line.strip())
    if len(names)<2 or not rows:
        raise ValueError('empty data')
    return dict(file=entry['key'], size=entry['size'], checksum=entry['checksum'],
                sha256=sha.hexdigest(), columns=names, delimiter=sep, lines=rows)


def fetch(entry):
    name = entry['key']
    if not re.fullmatch(r'Recording_[1-7]_ReVSTED\.csv',name):
        raise ValueError(name)
    final = ROOT/name
    if final.exists():
        return check(final,entry)
    tmp = final.with_suffix('.part')
    for url in ['https://zenodo.org/api/records/15270060/files/'+name+'/content',
                'https://zenodo.org/records/15270060/files/'+name+'?download=1']:
        try:
            with urllib.request.urlopen(url,timeout=60) as response,tmp.open('wb') as out:
                shutil.copyfileobj(response,out,1024*1024)
            result = check(tmp,entry)
            tmp.rename(final)
            return result
        except (OSError,ValueError) as exc:
            print(name,str(exc),flush=True)
            time.sleep(1)
    raise RuntimeError(name)


if __name__ == '__main__':
    ROOT.mkdir(parents=True,exist_ok=True)
    files = sorted(json.loads(RECORD.read_text(encoding='utf8'))['files'],key=lambda f:f['size'])
    saved = []
    for entry in files:
        try:
            row = fetch(entry)
        except (RuntimeError,OSError,ValueError) as err:
            print('failed',err,flush=True)
            continue
        print(row['file'],row['lines'],len(row['columns']),row['sha256'],flush=True)
        saved.append(row)
        path = Path('reports/revsted07_verified.json')
        tmp = path.with_suffix('.tmp')
        tmp.write_text(json.dumps(saved,indent=1),encoding='utf8')
        tmp.replace(path)
    if len(saved)!=7:
        raise SystemExit(1)
