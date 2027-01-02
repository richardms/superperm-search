"""Bounded one-lane pilot and reproducible trial runner. No network."""
from pathlib import Path
import sys,os,hashlib,json,subprocess,time,importlib.util
spec=importlib.util.spec_from_file_location("second_check",Path(__file__).with_name("second_check.py"))
mod=importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
exe='./second.exe' if os.name=='nt' else './second'

def trial(plan):
    arg=" ".join(map(str,plan))+"\n"
    t=time.monotonic()
    out=subprocess.check_output([exe,"run"],input=arg,text=True,timeout=180)
    lines=out.splitlines()
    assert lines and lines[-1].startswith("S ")
    summary=list(map(int,lines[-1].split()[1:]))
    assert len(summary)==40 and summary[:3]==[plan[0],plan[1],plan[4]]
    found=[l for l in lines if l.startswith('W ')]
    for w in found:mod.verify(w.split()[-1],5904)
    assert found or summary[3]==plan[3]
    assert summary[9]==sum(l.startswith('U ') for l in lines)
    assert all(l.startswith(('W ','B ','U ','H ','T ','G ','A ')) for l in lines[:-1])
    return dict(plan=plan,summary=summary,events=lines[:-1],sha256=hashlib.sha256(out.encode()).hexdigest(),seconds=round(time.monotonic()-t,3))

def save(path,obj):
    tmp=path.with_suffix(".writing")
    tmp.write_text(json.dumps(obj,separators=(',',':')),encoding="utf8")
    assert json.loads(tmp.read_bytes())==obj
    os.replace(tmp,path)
