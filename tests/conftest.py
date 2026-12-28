"""Hạ tầng kiểm thử nghiệm thu qua HTTP và biên kết nối MySQL."""

import sqlite3

import pymysql
import pytest


class DatabaseCursor:
    """Cầu nối SQL MySQL thông dụng sang SQLite cho cơ sở dữ liệu tạm."""

    def __init__(self, connection):
        self.cursor = connection.cursor()

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        self.cursor.close()

    def execute(self, statement, params=()):
        statement = statement.replace("%s", "?")
        marker = "ON DUPLICATE KEY UPDATE"
        if marker in statement.upper():
            index = statement.upper().index(marker)
            insert = statement[:index].rstrip()
            columns = insert.split("(", 1)[1].split(")", 1)[0].split(",")
            columns = [column.strip().strip("`") for column in columns]
            updates = ", ".join(
                f"{column}=excluded.{column}" for column in columns if column != "user_id"
            )
            statement = f"{insert} ON CONFLICT(user_id) DO UPDATE SET {updates}"
        return self.cursor.execute(statement, params).rowcount

    def fetchone(self):
        row = self.cursor.fetchone()
        return dict(row) if row is not None else None

    def fetchall(self):
        return [dict(row) for row in self.cursor.fetchall()]

    @property
    def lastrowid(self):
        return self.cursor.lastrowid


class DatabaseConnection:
    def __init__(self, path):
        self.connection = sqlite3.connect(path)
        self.connection.row_factory = sqlite3.Row

    def cursor(self):
        return DatabaseCursor(self.connection)

    def commit(self):
        self.connection.commit()

    def rollback(self):
        self.connection.rollback()

    def close(self):
        self.connection.close()


@pytest.fixture
def settings_database(tmp_path, monkeypatch):
    path = tmp_path / "settings.sqlite3"
    with sqlite3.connect(path) as connection:
        connection.execute(
            "CREATE TABLE settings (id INTEGER PRIMARY KEY AUTOINCREMENT, "
            "user_id INTEGER NOT NULL UNIQUE, theme TEXT NOT NULL DEFAULT 'light', "
            "grid_size INTEGER NOT NULL DEFAULT 20, show_grid INTEGER NOT NULL DEFAULT 1, "
            "sound_on INTEGER NOT NULL DEFAULT 1, updated_at TEXT)"
        )
    monkeypatch.setattr(pymysql, "connect", lambda **_kwargs: DatabaseConnection(path))
    return path


@pytest.fixture
def settings_app(settings_database):
    from app import create_app

    app = create_app()
    app.config.update(TESTING=True)
    return app


@pytest.fixture
def settings_client(settings_app):
    return settings_app.test_client()
