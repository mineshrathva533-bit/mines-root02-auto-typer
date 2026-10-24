"""
Mines.Root02 - Desktop Auto Typer Application for Windows
Entry point for launching the desktop application.
"""

import argparse
import logging
import os
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent))

from app.settings_manager import get_default_data_dir
from app.ui import AutoTyperApp, HAS_CTK


def configure_logging(data_dir: Path, debug: bool = False):
    log_file = data_dir / "mines_root02.log"
    level = logging.DEBUG if debug else logging.INFO

    handlers = [logging.StreamHandler(sys.stdout)]
    try:
        handlers.append(logging.FileHandler(log_file, encoding="utf-8"))
    except Exception:
        pass

    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=handlers,
    )


def main():
    parser = argparse.ArgumentParser(description="Mines.Root02 - Desktop Auto Typer Application for Windows")
    parser.add_argument("--dev", action="store_true", help="Run in development mode with verbose logging")
    parser.add_argument("--data-dir", type=str, default="", help="Custom user data directory path")
    parser.add_argument("--test-mode", action="store_true", help="Initialize without launching GUI loop")
    args = parser.parse_args()

    data_dir = Path(args.data_dir) if args.data_dir else get_default_data_dir()
    configure_logging(data_dir, debug=args.dev)

    logging.info("Starting Mines.Root02 v1.0.0 (Data directory: %s)", data_dir)

    if not HAS_CTK and not args.test_mode:
        print("\n[Notice] CustomTkinter is not installed in this environment.")
        print("To run the native GUI on Windows, run:")
        print("    pip install -r requirements.txt")
        print("    python main.py\n")
        sys.exit(0)

    app = AutoTyperApp(data_dir=data_dir)

    if not args.test_mode and HAS_CTK:
        app.run()
    else:
        logging.info("Test mode initialized successfully. Exiting.")


if __name__ == "__main__":
    main()
