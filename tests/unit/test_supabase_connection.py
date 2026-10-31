import pytest
from unittest.mock import MagicMock

from DataEngine.supabase.supabaseconnectionobject import SupabaseConnectionObject


class TestSupabaseConnectionObject:
    def _make(self, mocker, **overrides):
        mock_engine = mocker.MagicMock()
        mock_engine.url.host = overrides.get("server", "db.xyz.supabase.co")
        mock_engine.url.database = overrides.get("database", "postgres")
        mocker.patch("DataEngine.supabase.supabaseconnectionobject.create_engine", return_value=mock_engine)
        mocker.patch("DataEngine.supabase.supabaseconnectionobject.scoped_session")
        mocker.patch("DataEngine.supabase.supabaseconnectionobject.sessionmaker")
        kwargs = dict(name="sb", project_ref="xyz", PW="secret_pass")
        kwargs.update(overrides)
        return SupabaseConnectionObject(**kwargs), mock_engine

    def test_direct_connection_from_project_ref(self, mocker):
        obj, _ = self._make(mocker, project_ref="myproj", PW="mypassword")
        assert obj.connection == "postgresql+psycopg2://postgres:mypassword@db.myproj.supabase.co:5432/postgres?sslmode=require"

    def test_pooler_connection_with_region(self, mocker):
        obj, _ = self._make(mocker, project_ref="myproj", region="us-east-1", PW="mypassword")
        assert obj.connection == "postgresql+psycopg2://postgres.myproj:mypassword@aws-0-us-east-1.pooler.supabase.com:6543/postgres?sslmode=require"

    def test_pooler_connection_with_aws_prefixed_region(self, mocker):
        obj, _ = self._make(mocker, project_ref="myproj", region="aws-0-eu-west-1", PW="mypassword")
        assert "aws-0-eu-west-1.pooler.supabase.com:6543" in obj.connection

    def test_server_pooler_infers_port_and_user(self, mocker):
        obj, _ = self._make(
            mocker,
            server="aws-0-us-west-1.pooler.supabase.com",
            project_ref="proj123",
            PW="mypassword",
        )
        assert obj.connection == "postgresql+psycopg2://postgres.proj123:mypassword@aws-0-us-west-1.pooler.supabase.com:6543/postgres?sslmode=require"

    def test_normalize_raw_connection_string(self, mocker):
        raw = "postgresql://postgres.ref:pw@aws-0-us-east-1.pooler.supabase.com:6543/postgres"
        obj, _ = self._make(mocker, connection=raw)
        assert obj.connection == "postgresql+psycopg2://postgres.ref:pw@aws-0-us-east-1.pooler.supabase.com:6543/postgres?sslmode=require"

    def test_normalize_existing_sslmode_preserves_query(self, mocker):
        raw = "postgresql+psycopg2://postgres.ref:pw@aws-0-us-east-1.pooler.supabase.com:6543/postgres?sslmode=verify-full"
        obj, _ = self._make(mocker, connection=raw)
        assert obj.connection == raw

    def test_password_url_encoded(self, mocker):
        obj, _ = self._make(mocker, project_ref="myproj", PW="p@ss#word/123")
        assert "p%40ss%23word%2F123" in obj.connection

    def test_interop(self, mocker):
        obj, mock_engine = self._make(mocker)
        mock_raw = MagicMock()
        mock_cur = MagicMock()
        mock_raw.cursor.return_value = mock_cur
        mock_cur.fetchone.return_value = (42,)
        mock_engine.raw_connection.return_value = mock_raw

        ret_id = obj.interop("INSERT INTO table (val) VALUES (1) RETURNING id;")
        assert ret_id == 42
        mock_cur.execute.assert_called_once_with("INSERT INTO table (val) VALUES (1) RETURNING id;")
        mock_raw.commit.assert_called_once()
