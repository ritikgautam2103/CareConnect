"""
CareConnect Local Host Runner (Offline Presentation Entry Point)
----------------------------------------------------------------
Run directly with Python:
    python host.py
Or bind to all interfaces for offline LAN / mobile hotspot presentation:
    python host.py --lan
"""

import argparse
import os
import socket
import threading
import time
import webbrowser
import uvicorn


def get_lan_ip() -> str:
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


def open_browser_later(url: str, delay: float = 1.4) -> None:
    def _open() -> None:
        time.sleep(delay)
        try:
            webbrowser.open(url)
        except Exception:
            pass

    threading.Thread(target=_open, daemon=True).start()


def main() -> None:
    parser = argparse.ArgumentParser(description="Host CareConnect locally for offline use & presentations.")
    parser.add_argument("--host", default=None, help="Bind address (default: 127.0.0.1, or 0.0.0.0 with --lan)")
    parser.add_argument("--port", type=int, default=int(os.environ.get("PORT", 8000)), help="Port (default: 8000)")
    parser.add_argument("--lan", action="store_true", help="Bind to 0.0.0.0 so nearby devices on offline Wi-Fi/hotspot can connect")
    parser.add_argument("--no-browser", action="store_true", help="Do not auto-open the web browser")
    args = parser.parse_args()

    bind_host = args.host or ("0.0.0.0" if args.lan else "127.0.0.1")
    local_url = f"http://localhost:{args.port}"

    print("=" * 60)
    print("  CareConnect — Local Host Server (100% Offline-Ready)")
    print("=" * 60)
    print(f"  Local URL   : {local_url}")
    print(f"  Custom Host : http://careconnect.local:{args.port} (via ./hosts)")
    print(f"  API Docs    : {local_url}/docs")
    if bind_host == "0.0.0.0":
        print(f"  LAN / Demo  : http://{get_lan_ip()}:{args.port}")
    print("  Admin Code  : CARECONNECT-ADMIN-2026 (Officials Only)")
    print("=" * 60)

    if not args.no_browser:
        open_browser_later(local_url)

    uvicorn.run("backend.main:app", host=bind_host, port=args.port, reload=False)


if __name__ == "__main__":
    main()
