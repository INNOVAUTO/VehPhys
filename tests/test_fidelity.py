from pathlib import Path
import json
import pytest
from validation.fidelity import profile
from validation.lf_native import verify


def test_st_zero_longitudinal():
    trace,err=profile(14.,-.035,n=25)
    assert trace.shape==(25,7)
    assert trace[-1,3]<0 and max(err)<1e-9


def test_native_fixture():
    saved=json.loads(Path("reports/lf_native.json").read_text())
    text="".join(k+" "+" ".join(map(str,row))+"\n" for k,rows in saved["samples"].items() for row in rows)
    assert verify(text)==saved
    with pytest.raises(AssertionError):
        verify(text.replace("body -1.0 ","body -2.0 ",1))
