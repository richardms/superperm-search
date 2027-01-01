"""Run the closed-chain audit on a numbered slice. Inputs in second_seeds.txt."""
import subprocess,sys,os,json,hashlib,importlib.util
from pathlib import Path

def probe(first,size,depth,cap):
    paths=Path("second_seeds.txt" if depth else "derived.txt").read_text().splitlines()[first:first+size]
    assert len(paths)==size
    exe="./second_chains.exe" if os.name=="nt" else "./second_chains"
    data=''.join(f'{z} {depth} {cap}\n' for z in paths)
    ans=subprocess.check_output([exe],input=data,text=True,timeout=180)
    lines=ans.splitlines()
    assert len(lines)==size
    for line in lines:
        if line.startswith("W "):
            spec=importlib.util.spec_from_file_location("verify_letters",Path("second_check.py"))
            mod=importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            mod.verify(line.split()[-1],5904)
    return dict(first=first,size=size,rows=depth,cap=cap,lines=lines,sha256=hashlib.sha256(ans.encode()).hexdigest())

def main():
    r=probe(*(map(int,sys.argv[1:5])))
    if any(l.startswith('W ') for l in r['lines']):
        Path('record.json').write_text(json.dumps(r))
    if len(sys.argv)>5:
        path=Path(sys.argv[5])
        if path.exists():assert json.loads(path.read_bytes())==r
        else:path.write_text(json.dumps(r))
    print(r['sha256'],r['lines'][:3])

if __name__=='__main__':main()
