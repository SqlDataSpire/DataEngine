"""Oracle Database Standalone Verification & Demo

Demonstrates DataEngine's OracleConnectionObject using python-oracledb in Thin mode.
No Oracle Instant Client or external binaries are required!

Prerequisites:
  An Oracle database instance (e.g. Oracle XE, Oracle Cloud Free Tier, or an Ubuntu VM).
  Install oracle optional dependencies:
    pip install ".[oracle]"  (or pip install oracledb)

Set environment variables before running:
  set ORACLE_HOST=192.168.1.60
  set ORACLE_DATABASE=XE        (or service_name, e.g. XEPDB1, FREEPDB1)
  set ORACLE_USER=system
  set ORACLE_PASSWORD=YourPassword123!
  set ORACLE_PORT=1521          (optional, default: 1521)
"""
import os
import pathlib
import sys

# Ensure src/ is on sys.path for direct standalone script execution
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))

try:
    from DataEngine import OracleConnectionObject
except ImportError as err:
    print(f"Error importing DataEngine: {err}")
    sys.exit(1)


def main():
    print("=" * 60)
    print(" DataEngine -- Oracle Database Live Engine Verification")
    print("=" * 60)

    server = os.environ.get("ORACLE_HOST")
    service_name = os.environ.get("ORACLE_SERVICE_NAME") or os.environ.get("ORACLE_DATABASE", "XEPDB1")
    user = os.environ.get("ORACLE_USER", "system")
    password = os.environ.get("ORACLE_PASSWORD")
    port = int(os.environ.get("ORACLE_PORT", 1521))

    if not server or not password:
        print("\n[!] No Oracle host/password found in environment variables.")
        print("To test against an Oracle instance, set the following environment variables:")
        print("  set ORACLE_HOST=<oracle-server-ip>")
        print("  set ORACLE_SERVICE_NAME=XEPDB1   (or ORACLE_DATABASE=XE)")
        print("  set ORACLE_USER=system")
        print("  set ORACLE_PASSWORD=your-password")
        print("  set ORACLE_PORT=1521             (optional, default: 1521)")
        print("\nNote: DataEngine uses python-oracledb Thin mode -- pure Python networking directly to the listener.")
        return

    print(f"\n[Step 1] Connecting to Oracle at {server}:{port}/?service_name={service_name} (Thin mode)...")
    try:
        db = OracleConnectionObject(
            name="oracle_live",
            server=server,
            service_name=service_name,
            database=service_name,
            UN=user,
            PW=password,
            port=port,
        )
    except Exception as e:
        print(f"\n[ERROR] Failed to initialize Oracle connection: {e}")
        return

    print("\n[Step 2] Querying database version and sysdate...")
    try:
        df_ver = db.getTable("SELECT banner AS db_version FROM v$version WHERE ROWNUM = 1")
        print(" Oracle Version:")
        print(df_ver)

        df_date = db.getTable("SELECT SYSDATE AS server_time, USER AS current_user FROM DUAL")
        print("\n Server Time & User:")
        print(df_date)
        print("[PASS] Step 2: Successfully connected and queried Oracle.")
    except Exception as e:
        print(f"[ERROR] Query failed: {e}")
        return

    print("\n[Step 3] Testing table creation, insertion, and getTable()...")
    test_table = "dataengine_oracle_test"
    try:
        try:
            db.execute(f"DROP TABLE {test_table}")
        except Exception:
            pass  # Table might not exist yet

        db.execute(f"""
            CREATE TABLE {test_table} (
                id NUMBER GENERATED ALWAYS AS IDENTITY,
                emp_name VARCHAR2(100),
                dept VARCHAR2(50),
                salary NUMBER(10, 2)
            )
        """)

        db.execute(f"""
            INSERT INTO {test_table} (emp_name, dept, salary)
            VALUES ('John Doe', 'Engineering', 95000.00)
        """)
        db.execute(f"""
            INSERT INTO {test_table} (emp_name, dept, salary)
            VALUES ('Jane Smith', 'Analytics', 105000.00)
        """)

        df_rows = db.getTable(f"SELECT * FROM {test_table}")
        print(" Queried Rows:")
        print(df_rows)
        assert len(df_rows) == 2, "Expected 2 rows!"
        print("[PASS] Step 3: Inserted and read rows successfully.")

        # Clean up
        db.execute(f"DROP TABLE {test_table}")
        print(f" Cleaned up test table '{test_table}'.")
    except Exception as e:
        print(f"[ERROR] Table test failed: {e}")
        return

    print("\n" + "=" * 60)
    print(" All Oracle verifications PASSED! [OK]")
    print("=" * 60)


if __name__ == "__main__":
    main()
