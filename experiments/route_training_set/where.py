"""Folders the build scripts read. They write to the current folder, so run them from an empty scratch folder with
PYTHONPATH set to this one.  ROUTES_SHARED = the project's shared superperm folder (search logs, main-path lists)."""
import os
from pathlib import Path

REPO = str(Path(__file__).resolve().parents[2])
SHARED = os.environ.get("ROUTES_SHARED", "/mnt/project-files/superperm")
