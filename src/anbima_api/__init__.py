"""ANBIMA API - Flask API for fetching and analyzing ANBIMA market data."""

__version__ = "0.1.0"

from .api import create_app

__all__ = ["create_app"]


def main() -> None:
    """CLI entry point to run the development server."""
    import sys
    
    app = create_app()
    
    if "--serve" in sys.argv or len(sys.argv) == 1:
        print(f"Starting ANBIMA API v{__version__} on http://0.0.0.0:8000")
        app.run(host="0.0.0.0", port=8000, debug=False)
    else:
        print(f"ANBIMA API v{__version__}")
        print("Usage: anbima-api [--serve]")
        print("  --serve    Start the development server")

