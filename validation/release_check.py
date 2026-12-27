"""Verify the source, wheel and offline browser archives against a source checkout."""
import argparse
import hashlib
from pathlib import Path
from zipfile import ZipFile
from validation.offline import browser_document

ROOT = Path(__file__).resolve().parents[1]


def require(condition, item):
    if not condition:
        raise ValueError(f"Release verification failed for {item}")


def verify(folder):
    sums = {}
    for line in (folder / "SHA256SUMS").read_text(encoding="ascii").splitlines():
        digest, name = line.split()
        require(name not in sums, name)
        sums[name] = digest
    expected = {"VehPhys-Source-1.3.0.zip", "VehPhys-Web-1.3.0.zip",
                "vehphys_prototype-1.3.0-py3-none-any.whl"}
    require(set(sums) == expected, "manifest")
    for name, digest in sums.items():
        f = folder / name
        require(hashlib.sha256(f.read_bytes()).hexdigest() == digest, name)
        with ZipFile(f) as z:
            names = z.namelist()
            require(z.testzip() is None and len(names) == len(set(names)), name)
            if name.endswith(".whl"):
                files = {p.relative_to(ROOT).as_posix() for p in (ROOT / "vehphys").glob("*.py")}
                require(files == {n for n in names if n.startswith("vehphys/")}, name)
                for path in files:
                    require(z.read(path) == (ROOT / path).read_bytes(), path)
                require(any(n.endswith("/LICENSE") and z.read(n) == (ROOT / "LICENSE").read_bytes()
                            for n in names), "wheel license")
            else:
                for n in names:
                    require(n.startswith("VehPhys/") and "\\" not in n, n)
                    path = (ROOT / n.removeprefix("VehPhys/")).resolve()
                    require(path.is_relative_to(ROOT) and path.is_file(), n)
                    data = (browser_document(path) if "-Web-" in name and n.endswith(".md")
                            else path.read_bytes())
                    require(z.read(n) == data, n)
                require(all("VehPhys/" + p.name in names for p in ROOT.glob("*.html")), name)
                require("VehPhys/LICENSE" in names, name)
                if "-Web-" in name:
                    require(not any(Path(n).suffix in {".py",".dll",".exe",".whl"} for n in names), name)
            print(name, len(names), "files verified")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, nargs="?", default=ROOT.parent / "release")
    verify(parser.parse_args().folder)
