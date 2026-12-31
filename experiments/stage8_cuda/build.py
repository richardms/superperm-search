# Build only. This helper never starts a GPU task or runs a search.
import os,sys,subprocess as sp
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
env=os.environ.copy()
win=os.name=="nt"
if win:
    vs=Path(os.environ.get('ProgramFiles',r'C:\Program Files'))/'Microsoft Visual Studio'/'2022'
    sd=Path(os.environ.get('ProgramFiles(x86)',r'C:\Program Files (x86)'))/'Windows Kits'/'10'
    vc=next(p for p in sorted(vs.glob('*/VC/Tools/MSVC/*'),reverse=True) if (p/'bin/Hostx64/x64/cl.exe').exists())
    ver=next(p.name for p in sorted((sd/'Include').glob('10.*'),reverse=True) if (sd/'Lib'/p.name/'um/x64/kernel32.lib').exists() and (sd/'Lib'/p.name/'ucrt/x64/ucrt.lib').exists())
    env['INCLUDE']=';'.join(map(str,[vc/'include',sd/'Include'/ver/'ucrt',sd/'Include'/ver/'shared',sd/'Include'/ver/'um']))
    env['LIB']=';'.join(map(str,[vc/'lib/x64',sd/'Lib'/ver/'ucrt/x64',sd/'Lib'/ver/'um/x64']))
    env['PATH']=str(vc/'bin/Hostx64/x64')+';'+env['PATH']
    cl=vc/'bin/Hostx64/x64/cl.exe'
    cu=Path(os.environ['ProgramFiles'])/'NVIDIA GPU Computing Toolkit'/'CUDA'/'v13.3'
    env['PATH']=str(cu/'bin')+';'+env['PATH']
    env['CUDA_PATH']=str(cu)
    env["TMP"]=env["TEMP"]=str(Path.cwd())
    cxx=[str(cl),'/nologo','/O2','/MT','/EHsc','/std:c++17','/DNOMINMAX']
    nvcc=[str(cu/'bin'/'nvcc.exe'),'-ccbin',str(cl.parent),'--use-local-env','-Xcompiler=/EHsc,/MT,/O2','-DNOMINMAX']
else:
    cxx=['g++','-std=c++17','-O3','-march=native','-pthread']
    nvcc=['nvcc']
arch=env.get('STAGE8_ARCH','86')
if not arch.isdecimal():raise ValueError('expected SM number')
nvcc+=['-std=c++17','-arch=sm_'+arch,'-O3','-Xptxas=-v','--cudart=static']
obj='kernel.obj' if win else 'kernel.o'
program='Stage8Cuda.exe' if win else 'Stage8Cuda'
def call(args):
    sp.run(args,check=True,env=env)
target=sys.argv[1] if len(sys.argv)>1 else 'all'
if target in ('all','kernel'):
    call(nvcc+['-c','kernel.cu','-o',obj])
if target in ('all','link'):
    call(cxx+(['main.cpp','/c','/Fomain.obj'] if win else ['main.cpp','-c','-o','main.o']))
    call(nvcc+(['-Xlinker=/STACK:8388608','main.obj'] if win else ['main.o'])+[obj,'-o',program])
if target=='host':
    call(cxx+(['/DS8_HOST_ONLY','main.cpp','/Fe:CheckPack.exe','/link','/STACK:8388608'] if win else ['-DS8_HOST_ONLY','main.cpp','-o','CheckPack']))
if target=='seal':
    import hashlib,json
    if not win:raise RuntimeError('The build lock is used only by the Windows launcher')
    proof=Path('control-replay.log').read_text(encoding='utf-8-sig')
    if 'CPU CONTROL PASS 24 windows' not in proof or 'CHECKPOINT CONTROL PASS' not in proof:
        raise RuntimeError('Incomplete host control')
    names=['state.hpp','reference.hpp','main.cpp','kernel.cu','build.py','compare.py','benchmark.py',
           'Start-CudaBenchmark.ps1','cpu-manifest.json','Stage8Cuda.exe','control-replay.log']
    if min(Path(x).stat().st_mtime for x in [program,'CheckPack.exe']) < max(Path(x).stat().st_mtime for x in names[:4]):
        raise RuntimeError('Rebuild stale binaries and repeat the host test')
    if Path('control-replay.log').stat().st_mtime < Path('CheckPack.exe').stat().st_mtime:
        raise RuntimeError('Repeat the CPU control for this build')
    manifest=json.loads(Path('cpu-manifest.json').read_bytes())
    if hashlib.sha256(Path('runs/cpu-reference/initial.bin').read_bytes()).hexdigest()!=manifest['initial']['sha256']:
        raise RuntimeError('Wrong initial frontier')
    inventory={name:hashlib.sha256(Path(name).read_bytes()).hexdigest() for name in names}
    Path('build-lock.json').write_text(json.dumps(inventory,indent=2)+'\n',encoding='utf-8')
if target not in ('all','kernel','link','host','seal'):raise ValueError(target)
