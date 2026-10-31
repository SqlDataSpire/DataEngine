from __future__ import annotations

import pandas as pd
from sqlalchemy import create_engine
from sqlalchemy.orm import scoped_session, sessionmaker
from ..base import BaseRdbmsConnectionObject


class DuckDbConnectionObject(BaseRdbmsConnectionObject):
    """DuckDB connection wrapper for high-performance in-process analytics.

    Supports both in-memory databases (':memory:') and persistent local files.
    Compatible with SQLAlchemy ORM/Core and pandas.
    """

    def __init__(self, **kwargs):
        name = kwargs["name"]
        self.database = kwargs.get("database", ":memory:") or ":memory:"
        read_only = kwargs.get("read_only", False)
        if isinstance(read_only, str):
            read_only = read_only.strip().lower() in ("yes", "true", "1")

        conx = (
            kwargs.get("connection")
            or kwargs.get("connection_string")
            or kwargs.get("url")
        )

        if not conx:
            db_target = self.database.replace("\\", "/")
            if db_target == ":memory:":
                conx = "duckdb:///:memory:"
            else:
                conx = f"duckdb:///{db_target}"
                if read_only:
                    conx = f"{conx}?read_only=true"
        elif not conx.startswith("duckdb:///"):
            if conx.startswith("duckdb://"):
                pass
            elif conx.startswith("duckdb:"):
                conx = f"duckdb:///{conx.split(':', 1)[1].lstrip('/')}"
            else:
                conx = f"duckdb:///{conx}"

        engine_kwargs = kwargs.get("engine_kwargs") or {}
        engine = kwargs.get("engine")
        if engine is None:
            try:
                engine = create_engine(conx, **engine_kwargs)
            except Exception as e:
                err_str = str(e).lower()
                if "duckdb" in err_str and ("plugin" in err_str or "module" in err_str):
                    raise ImportError(
                        "DuckDB support requires 'duckdb' and 'duckdb-engine'. "
                        "Install them with: pip install Python-DataEngine[duckdb]"
                    ) from e
                raise

        session = kwargs.get("session")
        if session is None:
            session = scoped_session(sessionmaker(bind=engine))

        super().__init__(name, conx, engine=engine, session=session)

    def __repr__(self):
        return f"{self.__class__.__name__}:{self.name} = {self.database}"

    def to_df(self, query_text: str) -> pd.DataFrame:
        """Convenience alias for getTable(), executing query and returning a DataFrame."""
        return self.getTable(query_text)

    def register(self, view_name: str, df: pd.DataFrame):
        """Registers a pandas DataFrame as a virtual DuckDB table/view.

        This allows direct SQL queries against the in-memory pandas DataFrame
        with zero-copy performance.
        """
        raw_conn = self.engine.raw_connection()
        driver_conn = getattr(raw_conn, "driver_connection", raw_conn)
        driver_conn.register(view_name, df)

    def unregister(self, view_name: str):
        """Unregisters a previously registered DataFrame view."""
        raw_conn = self.engine.raw_connection()
        driver_conn = getattr(raw_conn, "driver_connection", raw_conn)
        driver_conn.unregister(view_name)
