from __future__ import annotations

import urllib.parse
from sqlalchemy import create_engine
from sqlalchemy.orm import scoped_session, sessionmaker
from ..base import BaseRdbmsConnectionObject


class SupabaseConnectionObject(BaseRdbmsConnectionObject):
    """Supabase connection wrapper.

    Connects to Supabase's managed PostgreSQL database either via direct
    connection strings (copied from the Supabase dashboard) or structured
    parameters (project_ref, region pooler, password).

    Enforces psycopg2 driver and sslmode=require for secure cloud connectivity.
    """

    def __init__(self, **kwargs):
        name = kwargs["name"]
        raw_conx = (
            kwargs.get("connection")
            or kwargs.get("connection_string")
            or kwargs.get("url")
        )

        if raw_conx:
            conx = self._normalize_connection_string(raw_conx)
        else:
            conx = self._build_connection_string(kwargs)

        engine_kwargs = kwargs.get("engine_kwargs") or {}
        engine = kwargs.get("engine")
        if engine is None:
            engine = create_engine(
                conx,
                executemany_mode="values_plus_batch",
                insertmanyvalues_page_size=5000,
                executemany_batch_page_size=500,
                **engine_kwargs,
            )

        session = kwargs.get("session")
        if session is None:
            session = scoped_session(sessionmaker(bind=engine))

        super().__init__(name, conx, engine=engine, session=session)

    @staticmethod
    def _normalize_connection_string(conx: str) -> str:
        """Normalizes user-supplied URI to postgresql+psycopg2 and ensures sslmode=require."""
        # Normalize protocol
        if conx.startswith("postgresql://"):
            conx = "postgresql+psycopg2://" + conx[len("postgresql://"):]
        elif conx.startswith("postgres://"):
            conx = "postgresql+psycopg2://" + conx[len("postgres://"):]
        elif not conx.startswith("postgresql+psycopg2://"):
            conx = f"postgresql+psycopg2://{conx}"

        # Ensure sslmode=require
        if "sslmode=" not in conx:
            sep = "&" if "?" in conx else "?"
            conx = f"{conx}{sep}sslmode=require"

        return conx

    @classmethod
    def _build_connection_string(cls, kwargs: dict) -> str:
        project_ref = kwargs.get("project_ref") or ""
        region = kwargs.get("region") or ""
        server = kwargs.get("server") or ""
        port = kwargs.get("port")
        database = kwargs.get("database", "postgres") or "postgres"
        sslmode = kwargs.get("sslmode", "require") or "require"
        _un = kwargs.get("UN", "") or ""
        _pw = kwargs.get("PW", "") or ""

        # Determine server & default port
        if not server and project_ref:
            if region:
                region_prefix = region if region.startswith("aws-0-") else f"aws-0-{region}"
                server = f"{region_prefix}.pooler.supabase.com"
                if port is None:
                    port = 6543
            else:
                server = f"db.{project_ref}.supabase.co"
                if port is None:
                    port = 5432
        elif server and port is None:
            port = 6543 if "pooler.supabase.com" in server else 5432

        # Determine username
        if not _un:
            if project_ref and "pooler.supabase.com" in server:
                _un = f"postgres.{project_ref}"
            else:
                _un = "postgres"

        host_part = f"{server}:{port}" if port else server

        if _un and _pw:
            user_part = f"{urllib.parse.quote_plus(_un)}:{urllib.parse.quote_plus(_pw)}@"
        elif _un:
            user_part = f"{urllib.parse.quote_plus(_un)}@"
        else:
            user_part = ""

        return f"postgresql+psycopg2://{user_part}{host_part}/{database}?sslmode={sslmode}"

    def _format_procedure_sql(self, procedure_name: str) -> str:
        return f"call {procedure_name};"

    def interop(self, insert_command: str) -> int:
        con = self.engine.raw_connection()
        cur = con.cursor()
        cur.execute(insert_command)
        result = cur.fetchone()
        con.commit()
        return int(result[0]) if result else -1

    def interop_returnind_id(self, insert_command: str) -> int:
        """Backward-compatible alias for interop()."""
        return self.interop(insert_command)
