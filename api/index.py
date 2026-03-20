"""Vercel serverless entrypoint for the ANBIMA API."""

from pathlib import Path
import sys

# Ensure src/ is importable when running inside Vercel's api/ runtime
ROOT_DIR = Path(__file__).resolve().parent.parent
SRC_DIR = ROOT_DIR / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from anbima_api import create_app

app = create_app()

