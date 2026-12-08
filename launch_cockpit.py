"""UTF-8 & Chinese-path-safe launcher for AI-BIM V2 Flagship Digital Twin Cockpit."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from webapp.server import run_server


if __name__ == "__main__":
    if "--check" in sys.argv:
        print(f"[CHECK PASS] Python={sys.executable} | Root={ROOT} | App={run_server.__name__}")
        sys.exit(0)
    no_browser = "--no-browser" in sys.argv
    port = 8765
    for arg in sys.argv[1:]:
        if arg.startswith("--port="):
            port = int(arg.split("=", 1)[1])
    print("========================================================================")
    print("  AI-BIM Digital Twin Cockpit V2 Flagship (M1-M5)")
    print(f"  Workspace : {ROOT}")
    print(f"  Server URL: http://127.0.0.1:{port}")
    print("========================================================================")
    run_server(port=port, open_browser=not no_browser)
