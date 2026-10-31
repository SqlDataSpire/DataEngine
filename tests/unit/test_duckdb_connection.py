import pytest
from unittest.mock import MagicMock
import pandas as pd

from DataEngine.duckdb.duckdbconnectionobject import DuckDbConnectionObject


class TestDuckDbConnectionObject:
    def _make(self, mocker, **overrides):
        mock_engine = mocker.MagicMock()
        mock_engine.url.host = ""
        mock_engine.url.database = overrides.get("database", ":memory:")
        mocker.patch("DataEngine.duckdb.duckdbconnectionobject.create_engine", return_value=mock_engine)
        mocker.patch("DataEngine.duckdb.duckdbconnectionobject.scoped_session")
        mocker.patch("DataEngine.duckdb.duckdbconnectionobject.sessionmaker")
        kwargs = dict(name="duck", database=":memory:")
        kwargs.update(overrides)
        return DuckDbConnectionObject(**kwargs), mock_engine

    def test_default_is_memory(self, mocker):
        obj, _ = self._make(mocker)
        assert obj.connection == "duckdb:///:memory:"
        assert obj.database == ":memory:"

    def test_file_path_database(self, mocker):
        obj, _ = self._make(mocker, database="data/analytics.duckdb")
        assert obj.connection == "duckdb:///data/analytics.duckdb"
        assert obj.database == "data/analytics.duckdb"

    def test_windows_backslashes_normalized(self, mocker):
        obj, _ = self._make(mocker, database=r"C:\data\analytics.duckdb")
        assert obj.connection == "duckdb:///C:/data/analytics.duckdb"

    def test_read_only_appends_parameter(self, mocker):
        obj, _ = self._make(mocker, database="data/analytics.duckdb", read_only=True)
        assert obj.connection == "duckdb:///data/analytics.duckdb?read_only=true"

    def test_read_only_string_yes(self, mocker):
        obj, _ = self._make(mocker, database="data/analytics.duckdb", read_only="yes")
        assert obj.connection == "duckdb:///data/analytics.duckdb?read_only=true"

    def test_explicit_connection_string_preserved(self, mocker):
        obj, _ = self._make(mocker, connection="duckdb:///custom/path.db")
        assert obj.connection == "duckdb:///custom/path.db"

    def test_repr(self, mocker):
        obj, _ = self._make(mocker, name="lake", database="lake.duckdb")
        assert repr(obj) == "DuckDbConnectionObject:lake = lake.duckdb"

    def test_to_df_alias(self, mocker):
        obj, _ = self._make(mocker)
        mock_df = pd.DataFrame({"a": [1, 2]})
        mocker.patch.object(obj, "getTable", return_value=mock_df)

        result = obj.to_df("SELECT * FROM tbl")
        obj.getTable.assert_called_once_with("SELECT * FROM tbl")
        assert result.equals(mock_df)

    def test_register_and_unregister_dataframe(self, mocker):
        obj, mock_engine = self._make(mocker)
        mock_raw = MagicMock()
        mock_engine.raw_connection.return_value = mock_raw

        df = pd.DataFrame({"x": [10, 20]})
        obj.register("my_view", df)
        mock_raw.driver_connection.register.assert_called_once_with("my_view", df)

        obj.unregister("my_view")
        mock_raw.driver_connection.unregister.assert_called_once_with("my_view")
