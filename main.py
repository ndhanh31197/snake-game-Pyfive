"""Điểm khởi chạy chính của dự án Snake Game - Pyfive."""

import os

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass

from app import create_app


def main() -> None:
    app = create_app()
    host = os.getenv("FLASK_HOST", "127.0.0.1")
    port = int(os.getenv("FLASK_PORT", "5000"))
    debug = os.getenv("FLASK_DEBUG", "true").lower() == "true"
    app.run(host=host, port=port, debug=debug)


if __name__ == "__main__":
    main()
