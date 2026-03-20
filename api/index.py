"""Vercel serverless entrypoint for the ANBIMA API."""

from pathlib import Path
import sys

# Ensure src/ is importable when running inside Vercel's api/ runtime
ROOT_DIR = Path(__file__).resolve().parent.parent
SRC_DIR = ROOT_DIR / "src"
# The line `if str(SRC_DIR) not in sys.path:` is checking if the path to the `src` directory is
# already in the list of directories where Python looks for modules to import (`sys.path`). If the
# path is not already in `sys.path`, it inserts the path to the `src` directory at the beginning of
# the list so that Python can find and import modules from that directory when needed. This is a
# common technique used to ensure that custom modules or packages in a specific directory are
# accessible to the Python script.
# The line `if str(SRC_DIR) not in sys.path:` is checking if the path to the `src` directory is
# already in the list of directories where Python looks for modules to import (`sys.path`). If the
# path is not already in `sys.path`, it inserts the path to the `src` directory at the beginning of
# the list so that Python can find and import modules from that directory when needed. This is a
# common technique used to ensure that custom modules or packages in a specific directory are
# accessible to the Python script.
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from anbima_api import create_app

app = create_app()

