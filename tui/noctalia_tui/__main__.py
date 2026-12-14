from __future__ import annotations

import argparse
import subprocess
import sys

from . import __version__
from .app import run
from .backend import BackendError, Store


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="noctalia-tui",
        description="Configura o Noctalia e o Umbriel por uma TUI.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument(
        "--status",
        action="store_true",
        help="mostra o status (Noctalia/Umbriel) e sai",
    )
    parser.add_argument(
        "--validate",
        action="store_true",
        help="valida os configs do Umbriel e do Noctalia e sai",
    )
    args = parser.parse_args()

    store = Store()

    if args.status:
        print(store.status_line())
        for label, value in store.environment():
            print(f"{label:<18} {value}")
        return 0

    if args.validate:
        status = 0
        try:
            print("Umbriel:", store.umbriel.validate())
        except BackendError as exc:
            print("Umbriel:", exc, file=sys.stderr)
            status = 1
        noctalia = subprocess.run(
            ["noctalia", "config", "validate"], capture_output=True, text=True
        )
        text = (noctalia.stdout or noctalia.stderr).strip()
        print("Noctalia:", text or "ok")
        return status or noctalia.returncode

    run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
