import logging

from localplayer.cli.app import app

def main() -> None:
    try:
        app()
    except Exception:
        logging.getLogger("localplayer").exception("Unhandled application error")
        raise

if __name__ == "__main__":
    main()