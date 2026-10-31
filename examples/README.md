# DataEngine Examples & Verification Workbench

This directory contains standalone, runnable examples for testing and demonstrating each database connector in DataEngine.

You can use these scripts as a **live verification workbench** to test connectors against real engines, or as **reference templates** for your own projects.

---

## Directory Overview

| Script | Engine | Environment Needed | What It Tests |
|---|---|---|---|
| [`01_duckdb_demo.py`](file:///x:/Projects/python/virtual/DataToolBox/DataEngine/examples/01_duckdb_demo.py) | **DuckDB** | Local (in-process) | In-memory, persistent files, pandas `getTable()`, zero-copy DataFrame `register()`, and SQL querying |
| [`02_generic_sqlite_demo.py`](file:///x:/Projects/python/virtual/DataToolBox/DataEngine/examples/02_generic_sqlite_demo.py) | **SQLite (Generic)** | Local (in-process) | `GenericConnectionObject` with arbitrary SQLAlchemy URIs, streaming, and chunking |
| [`03_supabase_demo.py`](file:///x:/Projects/python/virtual/DataToolBox/DataEngine/examples/03_supabase_demo.py) | **Supabase** | Cloud (free tier / hosted) | Supavisor pooler (port 6543), project ref, SSL enforcement, and live cloud queries |
| [`04_mysql_vm_demo.py`](file:///x:/Projects/python/virtual/DataToolBox/DataEngine/examples/04_mysql_vm_demo.py) | **MySQL / MariaDB** | Ubuntu VM / Network host | Pure-Python `pymysql` driver against an Ubuntu VM database |
| [`05_oracle_demo.py`](file:///x:/Projects/python/virtual/DataToolBox/DataEngine/examples/05_oracle_demo.py) | **Oracle Database** | Oracle instance / VM | `python-oracledb` Thin mode (no Oracle Instant Client needed) |
| [`06_postgres_azure_mfa_demo.py`](file:///x:/Projects/python/virtual/DataToolBox/DataEngine/examples/06_postgres_azure_mfa_demo.py) | **PostgreSQL (Azure MFA)** | Azure Postgres Flexible Server | Microsoft Entra ID / MFA OAuth token acquisition and Azure Postgres connection |

---

## How to Run

Activate your virtual environment and run any script directly:

### 1. Test DuckDB (Immediate / No VM required)
```bash
# Make sure duckdb optional dependencies are installed:
pip install ".[duckdb]"

# Run the demo:
python examples/01_duckdb_demo.py
```

### 2. Test Generic SQLite (Zero external dependencies)
```bash
python examples/02_generic_sqlite_demo.py
```

### 3. Test Supabase (Cloud Postgres)
Set your credentials via environment variables (or edit the script directly):
```bash
set SUPABASE_PROJECT_REF=your-project-ref
set SUPABASE_PASSWORD=your-database-password
# or
set SUPABASE_URL=postgresql://postgres.ref:pw@aws-0-us-east-1.pooler.supabase.com:6543/postgres

python examples/03_supabase_demo.py
```

### 4. Test MySQL / MariaDB (Ubuntu VM)
Set your VM connection details via environment variables:
```bash
set MYSQL_HOST=192.168.1.50
set MYSQL_DATABASE=testdb
set MYSQL_USER=dataengine
set MYSQL_PASSWORD=TestPass123!

python examples/04_mysql_vm_demo.py
```

### 5. Test Oracle (Thin Mode)
```bash
set ORACLE_HOST=192.168.1.60
set ORACLE_SERVICE_NAME=XEPDB1
set ORACLE_USER=system
set ORACLE_PASSWORD=YourPassword123!

python examples/05_oracle_demo.py
```

### 6. Test PostgreSQL on Azure with MFA
```bash
# Optional: install azure-identity if you want interactive browser MFA prompts
pip install azure-identity

set AZURE_POSTGRES_SERVER=myserver.postgres.database.azure.com
set AZURE_POSTGRES_DATABASE=postgres
set AZURE_POSTGRES_USER=your_email@yourdomain.com

python examples/06_postgres_azure_mfa_demo.py
```
