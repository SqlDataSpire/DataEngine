# DataEngine

A lightweight Python wrapper around SQLAlchemy, pandas, pyodbc, psycopg2-binary, pymysql, oracledb, duckdb, and pymongo that provides a unified interface for connecting to SQL Server, PostgreSQL, Supabase, DuckDB, MySQL, MariaDB, Oracle, and MongoDB.

All relational connections inherit from a shared `BaseRdbmsConnectionObject`, providing identical interfaces for raw connection strings, SQLAlchemy engines, scoped sessions, and pandas DataFrames.

Connection strings are stored in a single `database.env` file and loaded at runtime — no credentials in code.

---

## Installation

Requires Python >= 3.10 and an active virtual environment.

### Default Install (All Backends Included)
`pip install Python-DataEngine` installs DataEngine along with **all** supported database drivers out of the box:
```bash
pip install Python-DataEngine
```
*(Existing extra pins such as `Python-DataEngine[mssql]`, `Python-DataEngine[postgres]`, or `Python-DataEngine[all]` continue to work as no-op aliases.)*

### Trimming Unused Drivers
If you want to keep your environment lean, DataEngine gracefully skips any uninstalled backend at import time. You can safely uninstall drivers you don't use:

```bash
# Remove DuckDB
pip uninstall -y duckdb duckdb-engine

# Remove PostgreSQL / Supabase
pip uninstall -y psycopg2-binary

# Remove SQL Server
pip uninstall -y pymssql pyodbc

# Remove MySQL / MariaDB
pip uninstall -y pymysql cryptography

# Remove Oracle
pip uninstall -y oracledb

# Remove MongoDB
pip uninstall -y pymongo dnspython
```

> 💡 **Cross-Platform Compatibility:** DataEngine uses `psycopg2-binary`, `pymysql`, and `oracledb` (in pure-Python Thin mode), meaning PostgreSQL, MySQL, MariaDB, and Oracle install cleanly on Ubuntu/Linux, macOS, and Windows with **zero C-compiler or client library prerequisites**.

### SQL Server prerequisite

DataEngine uses pyodbc for SQL Server and requires a Microsoft ODBC driver. Supported drivers in order of preference:

1. ODBC Driver 18 for SQL Server *(recommended)*
2. ODBC Driver 17 for SQL Server
3. SQL Server Native Client 11.0
4. SQL Server

Download: https://go.microsoft.com/fwlink/?linkid=2266640

---

## Quick Start

```python
import DataEngine

DataEngine.initialize()  # loads database.env and creates connection objects

db = DataEngine.alchemyObjects["my_connection"]
rows = db.query("SELECT TOP 10 * FROM dbo.MyTable")
```

---

## Connection Configuration

Connections are stored in a file named `database.env` in your working directory. Each entry is a JSON object under the `databases` key.

### ⚠️ Security Disclaimer: Database Authentication

**Why are you connecting to a database with a username and password?**
Modern enterprise environments should use passwordless authentication: Windows Authentication, Azure Active Directory / Managed Identities, or Kerberos. Storing static database passwords in configuration files is an anti-pattern.

**DataEngine will not be responsible for leaked credentials.** If you must use password-based authentication, DataEngine provides safe mechanisms to avoid writing passwords to `database.env`:

1. **Windows Auth / Azure AD (Recommended):** Use `trusted="yes"` for Windows Auth, or pass `UN` alone for Azure AD Interactive SSO.
2. **Response / Password File (`file:<path>`):** Point to a single-line password file (e.g. `"PW": "file:~/.secrets/pg.pwd"` or Docker secrets `"file:/run/secrets/db_password"`) and protect it with strict OS file permissions (`chmod 600`).
3. **Runtime Environment Variable (`${VAR}`):** Set `"PW": "${PROD_DB_PASSWORD}"` to resolve passwords from runtime process environment variables.
4. **Connect-Time Prompt (`prompt`):** Set `"PW": "prompt"` to prompt the user interactively at runtime via masked terminal input (`getpass`).
5. **Plaintext:** Storing a plaintext password in `database.env` is supported but strongly discouraged; use at your own discretion.

```
databases = '{"my_connection": {"type": "mssql", "server": "MYSERVER", "database": "MyDB", "UN": "", "PW": "", "trusted": "yes"}}'
```

All values must be strings. Use the interactive builder to create this file:

```python
DataEngine.connectionStringBuilder()
```

### Connection document schema

| Field | Description |
|---|---|
| `type` | `"mssql"`, `"postgres"`, `"supabase"`, `"duckdb"`, `"mysql"`, `"mariadb"`, `"oracle"`, `"mongo"`, or `"generic"` |
| `server` | Server hostname or IP |
| `database` | Database name, Oracle service name, or DuckDB file path (`":memory:"` by default) |
| `UN` | Username — leave blank `""` where not needed |
| `PW` | Password reference: `"prompt"`, `"file:<path>"`, `"${ENV_VAR}"`, or literal password |
| `trusted` | `"yes"` for Windows Authentication (SQL Server only), `"no"` otherwise |
| `port` | Optional: Port number (defaults: MSSQL 1433, Postgres 5432, Supabase 6543/5432, MySQL/MariaDB 3306, Oracle 1521) |
| `project_ref` | Supabase only: Project reference ID |
| `region` | Supabase only: Region for Supavisor connection pooler (e.g. `us-east-1`) |
| `read_only` | DuckDB only: `true` / `false` for read-only database access |
| `connection` | Generic, Supabase, or DuckDB: Explicit connection string or URI |

---

## Two ways to use DataEngine

DataEngine supports two distinct consumption models. They are separate use cases with separate credential stories — pick the one that matches your program, and don't mix them.

| | **Declarative** (default) | **Programmatic** |
|---|---|---|
| Who uses it | Unattended jobs, ETL, schedulers, services | Interactive tools (Typer/Click CLIs), notebooks, apps that already own their config |
| Config source | `database.env`, read automatically | Whatever the host program supplies |
| Setup | `import DataEngine` — that's it | Construct connection objects directly |
| Credentials | Must already be on disk, or be ambient (Windows/Azure AD) | Supplied at call time — vault, prompt, platform secret |
| `database.env` | Required | Not used |

### Declarative — zero input

This is what DataEngine is built for. Importing the package auto-initializes it: `database.env` is read, every connection document is turned into a live object, and `alchemyObjects` is populated. No calls, no arguments, no prompts.

```python
import DataEngine                      # already initialized

db = DataEngine.alchemyObjects["main"]
df = db.getTable("SELECT * FROM dbo.Sales")
```

Because there is no interactive moment in this mode, **there is nowhere to inject a secret** — the credential must already be resolvable when the process starts. That makes ambient authentication the right answer here, not a fallback:

1. **Windows Authentication** (`"trusted": "yes"`) — the job runs as a service account; no credential is stored anywhere.
2. **Azure AD Integrated** — leave `UN` and `PW` blank. The ODBC driver uses a cached token. See the auth table under [SQL Server](#sql-server--sqlconnectionobject).
3. **A platform-injected environment variable** read into `database.env`'s place by your deployment tooling.

<a id="security"></a>
### ⚠️ Credentials in `database.env` are stored in plaintext

**`database.env` is not encrypted.** Any `PW` value in it is readable by anyone who can read the file, and `saveConnectionStrings()` writes it straight to disk in the clear. `connectionStringBuilder()` will happily prompt for a password and persist it the same way. The file is a deployment convenience, not a secrets store.

If your environment forbids at-rest plaintext credentials, do not put a password in `database.env` at all — use ambient auth above, or use the programmatic mode below.

Keep `database.env` out of source control (`*.env` is already in this repo's `.gitignore`). If a password has already been committed, rotate it — removing the file from the working tree does not remove it from git history.

### Programmatic — the host program owns the credentials

An interactive or self-configuring program does not need `database.env`. `SqlConnectionObject`, `PgConnectionObject`, `MysqlConnectionObject`, `OracleConnectionObject`, `MongoConnectionObject`, and `BaseRdbmsConnectionObject` are exported at package level and can be constructed directly, so a Typer CLI, a web service, or a notebook can resolve a credential however it likes — a prompt, a key vault, a platform secret — and hand it in at call time. Nothing touches disk.

```python
import typer
import DataEngine
from DataEngine import SqlConnectionObject, MysqlConnectionObject, OracleConnectionObject

def main(server: str, database: str, username: str,
         password: str = typer.Option(..., prompt=True, hide_input=True)):

    db = SqlConnectionObject(
        name="main",
        server=server,
        database=database,
        UN=username,
        PW=password,          # never written to database.env
        trusted="no",
    )

    # Optional: register it so the rest of your code resolves it by name
    DataEngine.alchemyObjects["main"] = db

    print(db.getTable("SELECT TOP 10 * FROM dbo.Sales"))

typer.run(main)
```

The resulting object is identical to one built from `database.env` — same methods, same `.connection` / `.engine` / `.session` layers. Only the source of the configuration differs.

Two notes when running in this mode:

- Importing DataEngine still attempts to auto-initialize. With no `database.env` present it prints a notice and continues; `alchemyObjects` is simply empty and yours to populate.
- Do **not** call `saveConnectionStrings()` — it serializes `alchemyConnections` to `database.env` in plaintext, which is exactly what this mode is avoiding.

---

## SQL Server — `SqlConnectionObject`

Supports three authentication modes, selected automatically based on the values in `database.env`:

| `trusted` | `UN` | `PW` | Auth mode |
|---|---|---|---|
| `"yes"` | — | — | Windows Authentication (on-prem, NTLM/Kerberos) |
| `"no"` | ✓ | ✓ | SQL Server login |
| `"no"` | ✓ | — | Azure AD Interactive (MFA browser prompt, pre-fills username) |
| `"no"` | — | — | Azure AD Integrated (silent SSO using cached token) |

Azure AD Interactive caches its token for approximately one hour, after which it silently re-authenticates using the cached session.

### Methods

| Method | Returns | Description |
|---|---|---|
| `query(sql)` | `list[Row]` | Execute a SELECT and return all rows |
| `getTable(sql)` | `DataFrame` | Execute a SELECT and return a pandas DataFrame |
| `chunkTable(sql, chunksize)` | `Generator[DataFrame]` | Stream results in DataFrame chunks |
| `queryStream(sql)` | `Generator[Row]` | Stream results row by row |
| `execute(sql)` | — | Execute a non-result statement (INSERT, UPDATE, DELETE) |
| `executeProcedure(name)` | — | Execute a stored procedure by name |
| `truncateTable(schema, name)` | — | Truncate a table |
| `interop(sql)` | `int` | Execute an INSERT and return the new `scope_identity()` |

### Example

```python
import DataEngine

DataEngine.initialize()
sql = DataEngine.alchemyObjects["sql"]

# Query to a list of rows
rows = sql.query("SELECT id, name FROM dbo.Users WHERE active = 1")

# Query to a DataFrame
df = sql.getTable("SELECT * FROM dbo.Sales")

# Stream a large result set in chunks
for chunk in sql.chunkTable("SELECT * FROM dbo.BigTable", chunksize=10000):
    process(chunk)

# Execute a stored procedure
sql.executeProcedure("dbo.usp_RefreshSummary")

# Insert and get the new row ID
new_id = sql.interop("INSERT INTO dbo.Log (message) VALUES ('started')")
```

---

## PostgreSQL — `PgConnectionObject`

Connects via psycopg2-binary. Always requires `UN` and `PW`.

### Methods

The unified interface provided by `BaseRdbmsConnectionObject`: `query`, `getTable`, `chunkTable`, `queryStream`, `execute`, `executeProcedure`, `truncateTable`.

### Example

```python
import DataEngine

DataEngine.initialize()
pg = DataEngine.alchemyObjects["postgres"]

df = pg.getTable("SELECT * FROM public.orders WHERE status = 'open'")
```

---

## Supabase — `SupabaseConnectionObject`

Connects to Supabase's PostgreSQL database via either a direct dashboard URI or structured credentials (`project_ref`, `PW`, `region`). Automatically manages the `psycopg2` driver, Supavisor connection pooling (port 6543/5432), and enforces `sslmode=require`.

### In `database.env`:
```json
{
  "supabase_pooler": {
    "type": "supabase",
    "project_ref": "your-project-ref",
    "region": "us-east-1",
    "PW": "${SUPABASE_DB_PASSWORD}"
  },
  "supabase_uri": {
    "type": "supabase",
    "connection": "postgresql://postgres.ref:secret@aws-0-us-east-1.pooler.supabase.com:6543/postgres"
  }
}
```

### In Python (Programmatic):
```python
from DataEngine import SupabaseConnectionObject

# Structured parameters with connection pooler:
sb = SupabaseConnectionObject(
    name="supabase",
    project_ref="your-project-ref",
    region="us-east-1",
    PW="your-db-password",
)

# Read query directly to a pandas DataFrame:
df = sb.getTable("SELECT * FROM profiles LIMIT 50")
```

---

## DuckDB — `DuckDbConnectionObject`

Connects to DuckDB for high-speed local analytical queries (OLAP). Supports in-memory databases (`":memory:"`) and local `.duckdb` files with zero network latency.

Integrates directly with SQLAlchemy and pandas, and includes DataFrame registration for zero-copy SQL queries against in-memory pandas DataFrames.

### In `database.env`:
```json
{
  "analytics_mem": {
    "type": "duckdb",
    "database": ":memory:"
  },
  "analytics_file": {
    "type": "duckdb",
    "database": "data/analytics.duckdb",
    "read_only": true
  }
}
```

### In Python (Programmatic):
```python
import pandas as pd
from DataEngine import DuckDbConnectionObject

duck = DuckDbConnectionObject(name="analytics", database=":memory:")

# Query into pandas DataFrame:
df = duck.getTable("SELECT 42 AS answer, 'hello' AS greeting")

# Register an existing pandas DataFrame for zero-copy SQL querying:
my_df = pd.DataFrame({"product": ["A", "B", "C"], "sales": [100, 200, 150]})
duck.register("my_df", my_df)

# Query registered DataFrame in SQL:
summary = duck.to_df("SELECT product, sales * 1.1 AS adjusted_sales FROM my_df WHERE sales > 120")
```

---

## MySQL & MariaDB — `MysqlConnectionObject`

Connects via the pure-Python `pymysql` driver. Supports both MySQL and MariaDB with zero client-library dependencies.

### Example

```python
import DataEngine

DataEngine.initialize()
mysql = DataEngine.alchemyObjects["mysql_db"]

df = mysql.getTable("SELECT * FROM inventory WHERE stock < 10")
```

---

## Oracle — `OracleConnectionObject`

Connects via `python-oracledb` in Thin mode (pure Python networking directly to the Oracle listener — no Oracle Instant Client needed).

### Example

```python
import DataEngine

DataEngine.initialize()
ora = DataEngine.alchemyObjects["oracle_db"]

df = ora.getTable("SELECT * FROM hr.employees WHERE department_id = 10")
```

---

## Custom & Other Databases — `GenericConnectionObject`

For use cases that require custom parameters, specialized cloud data warehouses (Snowflake, Databricks, Redshift, ClickHouse), embedded databases (SQLite, DuckDB), or connection strings with custom SSL/mTLS certificates, DataEngine exposes `GenericConnectionObject`.

Pass the complete SQLAlchemy connection URI directly, and `DataEngine` provides the full 3-pillar interface (`.connection`, `.engine`, `.session`) and all pandas helpers (`getTable()`, `chunkTable()`, `query()`, `execute()`).

### In `database.env`:
```json
{
  "warehouse": {
    "type": "generic",
    "connection": "snowflake://user:pass@account/db/schema?warehouse=wh"
  },
  "local_sqlite": {
    "type": "generic",
    "connection": "sqlite:///local.db"
  },
  "pg_mtls": {
    "type": "generic",
    "connection": "postgresql+psycopg2://app@host/db?sslmode=verify-full&sslcert=/certs/client.crt&sslkey=/certs/client.key"
  }
}
```

### In Python (Programmatic):
```python
from DataEngine import GenericConnectionObject

db = GenericConnectionObject(name="sqlite_db", connection="sqlite:///:memory:")
df = db.getTable("SELECT 1 AS val")
```

---

## Direct Connection Access

All relational connection objects (`SqlConnectionObject`, `PgConnectionObject`, `MysqlConnectionObject`, `OracleConnectionObject`, `GenericConnectionObject`) inherit from `BaseRdbmsConnectionObject` and expose three layers of the underlying connection stack for advanced workflows:

| Attribute | Type | Use it for |
| :--- | :--- | :--- |
| `.connection` | `str` | The driver-compatible connection string (pyodbc, psycopg2, pymysql, oracledb). Hand it to any library that takes a DSN, or to your own `create_engine()`. |
| `.engine` | `sqlalchemy.engine.Engine` | The `create_engine()` object. **This is what pandas wants** — pass it to `pd.read_sql()` / `DataFrame.to_sql()`. Also the route to a raw DB-API connection. |
| `.session` | `sqlalchemy.orm.scoping.scoped_session` | The SQLAlchemy **ORM** layer — mapped classes, `session.query()`, unit-of-work transactions. Thread-local. |

> **`.connection` is a string, not an open connection.** It holds the DSN, not a live handle. For a real DB-API 2.0 connection (with `.cursor()`), use `db.engine.raw_connection()`.

The string differs by backend:

| Backend | Driver | Shape of `.connection` |
| :--- | :--- | :--- |
| SQL Server | `pyodbc` | `mssql+pyodbc:///?odbc_connect=<url-encoded ODBC string>` |
| PostgreSQL | `psycopg2-binary` | `postgresql+psycopg2://<user>:<pw>@<server>/<database>` |
| MySQL / MariaDB | `pymysql` | `mysql+pymysql://<user>:<pw>@<server>:<port>/<database>?charset=utf8mb4` |
| Oracle | `oracledb` (Thin) | `oracle+oracledb://<user>:<pw>@<server>:<port>/?service_name=<service_name>` |

### Example

```python
import urllib.parse
import pandas as pd
import DataEngine
from sqlalchemy import create_engine, text, Column, Integer, String, Boolean
from sqlalchemy.orm import declarative_base

DataEngine.initialize()
db = DataEngine.alchemyObjects["my_connection"]

# ── 1. .connection — the driver connection string ────────────────────────────
# Build your own engine with different pool or logging options:
custom_engine = create_engine(db.connection, pool_size=20, echo=True)

# For SQL Server, recover the plain ODBC string for a direct pyodbc.connect():
odbc = urllib.parse.unquote_plus(db.connection.split("odbc_connect=")[1])

# ── 2. .engine — pandas and SQLAlchemy Core ──────────────────────────────────
df = pd.read_sql("SELECT * FROM dbo.Sales", db.engine)
df.to_sql("SalesStaging", db.engine, schema="dbo", if_exists="append", index=False)

with db.engine.connect() as conn:
    result = conn.execute(text("SELECT 1"))   # text() is required on SQLAlchemy 2.x

raw_conn = db.engine.raw_connection()          # live pyodbc / psycopg2 connection
cursor = raw_conn.cursor()
cursor.execute("SELECT 1")

# ── 3. .session — the ORM ────────────────────────────────────────────────────
Base = declarative_base()

class User(Base):
    __tablename__ = "Users"
    __table_args__ = {"schema": "dbo"}
    id = Column(Integer, primary_key=True)
    name = Column(String)
    active = Column(Boolean)

session = db.session()
try:
    user = session.query(User).filter(User.id == 1).one()
    user.active = False
    session.commit()
except Exception:
    session.rollback()
    raise
finally:
    db.session.remove()   # always release the thread-local session
```

For pooled connections without touching the engine directly, the objects also expose `getConnection()` and `getStreamingConnection()` — the latter sets `stream_results=True` for large result sets.

---

## MongoDB — `MongoConnectionObject`

Connects via pymongo using a standard `mongodb://` URI with `authSource=admin`.

### Methods

| Method | Returns | Description |
|---|---|---|
| `query(collection, query)` | `Cursor` | Find documents matching a query dict |
| `aggregate(collection, pipeline)` | `Cursor` | Run an aggregation pipeline |
| `dropDatabase(database)` | `str` | Drop a database |
| `mongoImport(**kwargs)` | `MongoResult` | Bulk import via `mongoimport.exe` |

### Example

```python
import DataEngine

DataEngine.initialize()
mongo = DataEngine.alchemyObjects["mongo"]

cursor = mongo.query("users", {"active": True})
for doc in cursor:
    print(doc)

result = mongo.aggregate("sales", [
    {"$match": {"year": 2025}},
    {"$group": {"_id": "$region", "total": {"$sum": "$amount"}}}
])
```

---

## Module-level API

| Function | Description |
|---|---|
| `initialize()` | Load `database.env` and populate `alchemyObjects`. Runs automatically on import — you rarely need to call it yourself. |
| `connectionGenerator()` | Reload `database.env` and rebuild `alchemyObjects` from it. The declarative path. |
| `connectionGenerator(dict)` | Build connection objects from a supplied dict, bypassing `database.env` entirely. The programmatic path. |
| `connectionStringBuilder()` | Interactive prompt to create or add connection entries. ⚠️ Persists any password you enter to `database.env` in plaintext. |
| `saveConnectionStrings()` | Persist `alchemyConnections` back to `database.env`. ⚠️ Plaintext — see [Security](#security). |
| `checkOdbcDriver()` | Print which ODBC driver DataEngine has selected |
| `help()` | Print usage summary and active connections |

Both forms of `connectionGenerator()` populate the same registry:

```python
DataEngine.alchemyObjects      # dict of connection objects, keyed by name
DataEngine.alchemyConnections  # dict of connection documents, keyed by name
```

The two forms differ in one respect worth knowing. `connectionGenerator()` with no argument refreshes `alchemyConnections` from disk; `connectionGenerator(dict)` does **not** copy the supplied dict into it. That is deliberate — `alchemyConnections` is what `saveConnectionStrings()` serializes to `database.env` in plaintext, so a credential handed in at runtime cannot be written to disk as a side effect of building the connection.

### Supplying your own connection documents

Each value follows the [connection document schema](#connection-document-schema), but only three keys are required. The rest default to the values that mean "not used", so a hand-built document carries only what is relevant to its auth mode:

| Key | Required | Default |
|---|---|---|
| `type` | ✔ | — |
| `server` | ✔ | — |
| `database` | ✔ | — |
| `UN` | | `""` |
| `PW` | | `""` |
| `trusted` | | `"no"` |

```python
# Windows auth — no credentials to supply
DataEngine.connectionGenerator({
    "main": {
        "type": "mssql",
        "server": "MYSERVER",
        "database": "MyDB",
        "trusted": "yes",
    },
})

# SQL login — trusted defaults to "no"
DataEngine.connectionGenerator({
    "main": {
        "type": "mssql",
        "server": "MYSERVER",
        "database": "MyDB",
        "UN": username,
        "PW": password,
    },
})
```

Omitting one of the three required keys raises `KeyError`. A `type` outside `"mssql"`, `"postgres"`, `"mysql"`, `"mariadb"`, `"oracle"`, `"mongo"`, and `"generic"` raises `ValueError` naming both the offending type and the connection it came from.

---

## What's New in v2.6.0

* **Supabase Support (`SupabaseConnectionObject` / `type="supabase"`):**
  * Seamless integration with Supabase managed Postgres.
  * Supports direct URI strings copied from the Supabase dashboard or structured parameters (`project_ref`, `region`, `PW`).
  * Automatically configures Supavisor pooler hostnames and ports (`6543`/`5432`) and enforces `sslmode=require`.
* **DuckDB Support (`DuckDbConnectionObject` / `type="duckdb"`):**
  * In-process OLAP analytical engine supporting `:memory:` and local `.duckdb` files.
  * Direct pandas integration with `duck.register(name, df)` for zero-copy SQL queries on in-memory DataFrames and `duck.to_df()`.
* **Modular Packaging & Optional Dependencies (`pip install Python-DataEngine[extra]`):**
  * Lightweight core installation: `pip install Python-DataEngine`.
  * Optional extras for individual drivers: `[duckdb]`, `[supabase]`, `[postgres]`, `[mssql]`, `[mysql]`, `[oracle]`, `[mongo]`, `[all]`.
  * Prevents binary installation failures (such as psycopg2 or ODBC build errors) when developers only need specific engines.
  * Resilient runtime imports: attempting to instantiate an uninstalled connector raises a clear, helpful installation command.

---

## What's New in v2.5.0

* **Universal RDBMS Abstraction (`BaseRdbmsConnectionObject`):**
  * All relational databases now share a single base class providing unified `.connection` (DSN URI), `.engine` (SQLAlchemy Engine), and `.session` (scoped session) attributes.
  * Standardized helper methods across all SQL backends: `query()`, `execute()`, `queryStream()`, `getTable()` (pandas DataFrame), `chunkTable()`, `truncateTable()`, and `executeProcedure()`.
* **Generic Connection Escape Hatch (`GenericConnectionObject` / `type="generic"`):**
  * Connect to any database (Snowflake, SQLite, DuckDB, ClickHouse) or use arbitrary connection strings (custom SSL certificates, Kerberos options, query flags) with the full DataEngine DataFrame and session interface.
* **Ambient & Passwordless Auth (`trusted="yes"` / empty `PW`):**
  * Standardized passwordless connection rules across all engines: SQL Server Windows Auth, PostgreSQL GSSAPI/Kerberos & peer auth, MySQL Windows native auth, and Oracle Wallet / OS external authentication (`/@`).
* **Cross-Platform Ubuntu / Linux Fix (`psycopg2-binary`):**
  * Replaced `psycopg2` source dependency with `psycopg2-binary>=2.9.9,<3.0.0`, eliminating `pg_config` and `libpq-dev` compilation errors on Ubuntu and Docker environments.
* **MySQL & MariaDB Support (`MysqlConnectionObject`):**
  * Native connection support via pure-Python `pymysql` (`type="mysql"` or `type="mariadb"`).
* **Oracle Database Support (`OracleConnectionObject`):**
  * Native connection support via `python-oracledb` in Thin mode (`type="oracle"`), connecting without requiring Oracle Instant Client binaries.
* **Enhanced Password Security & Safe Reference Modes:**
  * **Response / Password File:** Point to a 1-line file with `"PW": "file:<path>"`. Protect the file with strict OS filesystem permissions (`chmod 600`).
  * **Runtime Environment Variable:** Reference runtime secrets with `"PW": "${VAR_NAME}"`.
  * **Connect-Time Terminal Prompt:** Enter `"PW": "prompt"` to prompt interactively via masked terminal input (`getpass`) without saving credentials to disk.

---

## Development

Install dev dependencies:

```bash
pip install -r requirements-dev.txt
```

Run the test suite (no live database required — all tests are mocked):

```bash
pytest
```
