"""Create a static browser bundle. No executable code outside the web pages."""
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile
from html.parser import HTMLParser
import hashlib
import posixpath
import re


def browser_document(name):
    """Keep source file references readable without shipping Python code."""
    text = Path(name).read_text(encoding="utf8")
    return re.sub(r"\[([^\]]+)\]\(((?:\.\./)*[^)]+?\.py)\)",
                  r"\1 (source archive, \2)", text).encode("utf8")


def add_references(files):
    pending = [name for name in files if name.endswith(".md")]
    while pending:
        name = pending.pop()
        for link in re.findall(r"\]\(([^)#]+)", browser_document(name).decode("utf8")):
            if ":" in link:
                continue
            path = posixpath.normpath(posixpath.join(posixpath.dirname(name), link))
            if path in files:
                continue
            if (not Path(path).resolve().is_relative_to(Path.cwd())
                    or Path(path).suffix not in {".md", ".txt", ".json", ".csv", ".html", ".svg", ".png"}):
                raise ValueError(path)
            files.add(path)
            if path.endswith(".md"):
                pending.append(path)



class References(HTMLParser):
    def handle_starttag(self, tag, attrs):
        for k, path in attrs:
            if k in ('src','href') and path and not path.startswith(('https:', 'http:', '#', 'mailto:')):
                assert path in files, path


if __name__=='__main__':
    archive=Path('dist/VehPhys-Web-1.3.0.zip')
    archive.parent.mkdir(exist_ok=True)
    files={'chassis.html','reports/chassis130.json','docs/toolkit.md','docs/backlog.csv','index.html','lab.html','audit.html','explorer.html','viewer/vehphys.svg','reports/car1.png',
           'LICENSE','COPYRIGHT.md','AUDIT.md','docs/measurements.md','third_party/README.md',
           'reports/yaw_baseline.json','reports/benchmarks.json','docs/model_scope.csv','docs/scenario_scope.csv'}
    files.update(f'stage{i:02d}.html' for i in range(2,7))
    if Path('second_study.html').is_file():
        files.update({'second_study.html','docs/second_study.md','reports/yaw_residual.json',
                      'reports/shear_transfer.json','reports/density.json','reports/capacity.json'})
    if Path('research.html').is_file():
        files.update({'research.html','docs/research.md','reports/multifidelity.json',
                      'reports/contact_fit.json','reports/thermal_world.json'})
    add_references(files)
    with ZipFile(archive,'w',compression=ZIP_DEFLATED) as z:
        for f in sorted(files):
            if f.endswith('.html'):
                html = Path(f).read_text(encoding='utf8')
                References().feed(html)
                assert 'lang="en"' in html
            if f.endswith('.md'):
                z.writestr('VehPhys/'+f, browser_document(f))
            else:
                z.write(f,'VehPhys/'+f)
    with ZipFile(archive) as z:
        assert not z.testzip()
        assert len(z.namelist())==len(files)
        assert all(not f.endswith(('.py','.exe','.whl','.dll')) for f in z.namelist())
    digest=hashlib.sha256(archive.read_bytes()).hexdigest()
    archive.with_suffix('.zip.sha256').write_text(digest+'  '+archive.name+'\n')
    print('Verified',archive,len(files),digest)
