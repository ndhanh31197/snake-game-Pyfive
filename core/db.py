"""Lớp kết nối MySQL dùng chung (PyMySQL + DictCursor).

Các tính năng chỉ cần import và gọi 3 hàm:
- query_all(sql, params)
- query_one(sql, params)
- execute(sql, params)
"""

from contextlib import contextmanager
import os
from typing import Any, Generator

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass


def _get_db_config() -> dict[str, Any]:
    return {
        "host": os.getenv("DB_HOST", "127.0.0.1"),
        "port": int(os.getenv("DB_PORT", "3306")),
        "database": os.getenv("DB_NAME", "snake_pyfive"),
        "user": os.getenv("DB_USER", "root"),
        "password": os.getenv("DB_PASSWORD", ""),
        "charset": "utf8mb4",
        "autocommit": False,
    }


@contextmanager
def get_connection() -> Generator[Any, None, None]:
    """Mở kết nối MySQL, tự động commit khi thành công và rollback khi có lỗi."""
    import pymysql
    from pymysql.cursors import DictCursor

    config = _get_db_config()
    conn = pymysql.connect(cursorclass=DictCursor, **config)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def query_all(sql: str, params: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
    """Chạy câu SELECT và trả về danh sách các dòng dạng dict."""
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(sql, params)
            rows = cursor.fetchall()
            return list(rows)


def query_one(sql: str, params: tuple[Any, ...] = ()) -> dict[str, Any] | None:
    """Chạy câu SELECT và trả về dòng đầu tiên dạng dict (hoặc None nếu không có)."""
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(sql, params)
            row = cursor.fetchone()
            return dict(row) if row is not None else None


def execute(sql: str, params: tuple[Any, ...] = ()) -> int:
    """Chạy INSERT / UPDATE / DELETE.

    Trả về lastrowid nếu là câu INSERT có AUTO_INCREMENT, ngược lại trả số dòng tác động.
    """
    with get_connection() as conn:
        with conn.cursor() as cursor:
            affected = cursor.execute(sql, params)
            if cursor.lastrowid:
                return int(cursor.lastrowid)
            return int(affected)
