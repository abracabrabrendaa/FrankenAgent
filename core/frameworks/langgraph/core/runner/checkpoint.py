#!/usr/bin/env python3
from __future__ import annotations


class CheckpointerProvider:
    """
    Thin provider to abstract AsyncSqliteSaver setup.
    """

    def __init__(self, conn_str: str):
        if conn_str == ":memory:":
            raise ValueError("Use a file-backed SQLite path for persistence.")
        self._conn = conn_str

    def open(self):
        from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
        return AsyncSqliteSaver.from_conn_string(self._conn)


