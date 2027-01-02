# Offline MSVC build in an isolated copy. Preserve assertions.
import os, sys, subprocess as sp
from pathlib import Path

os.chdir(Path(__file__).resolve().parent)
env = os.environ.copy()
win = os.name == "nt"
if win:
    vs = (
        Path(os.environ.get("ProgramFiles", r"C:\Program Files"))
        / "Microsoft Visual Studio"
        / "2022"
    )
    sd = (
        Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / "Windows Kits" / "10"
    )
    vc = next(
        p
        for p in sorted(vs.glob("*/VC/Tools/MSVC/*"), reverse=True)
        if (p / "bin/Hostx64/x64/cl.exe").exists()
    )
    ver = next(
        p.name
        for p in sorted((sd / "Include").glob("10.*"), reverse=True)
        if (sd / "Lib" / p.name / "um/x64/kernel32.lib").exists()
        and (sd / "Lib" / p.name / "ucrt/x64/ucrt.lib").exists()
    )
    env["INCLUDE"] = ";".join(
        map(
            str,
            [
                vc / "include",
                sd / "Include" / ver / "ucrt",
                sd / "Include" / ver / "shared",
                sd / "Include" / ver / "um",
            ],
        )
    )
    env["LIB"] = ";".join(
        map(str, [vc / "lib/x64", sd / "Lib" / ver / "ucrt/x64", sd / "Lib" / ver / "um/x64"])
    )
    env["PATH"] = str(vc / "bin/Hostx64/x64") + ";" + env["PATH"]
    cl = vc / "bin/Hostx64/x64/cl.exe"
    env["TMP"] = env["TEMP"] = str(Path.cwd())
    cxx = [str(cl), "/nologo", "/O2", "/MT", "/EHsc", "/std:c++17", "/DNOMINMAX"]
else:
    cxx = ["c++", "-std=c++17", "-O3"]
targets = {(): ("escape", "treefinish"), ("--splice",): ("splice",), ("--pool",): ("join_pool",)}
targets[("--paired",)] = ("paired_search",)
targets[("--bends",)] = ("bends",)
targets[("--trace",)] = ("paired_rank",)
targets[("--second",)] = ("second",)
targets[("--chains",)] = ("second_chains",)
targets[("--reserve",)] = ("second_reserve",)
targets[("--controls",)] = ("second_controls",)
targets[("--double",)] = ("double_edits",)
targets[("--extra",)] = ("double_chains",)
targets[("--coverage",)] = ("coverage_first",)
targets[("--long-joins",)] = ("coverage_long",)
targets[("--joint",)] = ("joint_fold",)
targets[("--bridge",)] = ("bridge_edit",)
targets[("--window",)] = ("bridge_window",)
targets[("--two",)] = ("two_regions",)
targets[("--tail-repair",)] = ("tail_repair",)
if tuple(sys.argv[1:]) not in targets:
    raise SystemExit("Use build.py with no option, --splice, --pool, --paired, --bends, --trace, --second, --chains, --reserve, --controls, --double, --extra, --coverage, --long-joins, --joint, --bridge, --window, --two or --tail-repair")
for target in targets[tuple(sys.argv[1:])]:
    name = target + (".exe" if win else "")
    args = ["/Fe:" + name, "/link", "/STACK:8388608"] if win else ["-o", name]
    sp.run(cxx + [target + ".cpp"] + args, env=env, check=True)
