"""Local control trials, export and analysis."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from paired.plan import arguments
from paired.worker import run


def main():
    args, dest, stop = arguments()
    if stop():
        return
    assert args.mode in {"preview", "local", "prepare"}
    if args.mode == "prepare":
        from paired.plan import main as prepare

        prepare()
        return
    if not (dest / "parents.txt").exists():
        raise SystemExit("Prepare this directory with --mode prepare before generation.")
    run(dest, args.phase, 1, args.mode == "preview", stop)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    main()
