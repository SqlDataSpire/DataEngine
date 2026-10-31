"""Supabase Live Cloud Verification & Demo

Demonstrates DataEngine's SupabaseConnectionObject against a live Supabase project.
Supports either:
  1. Full Supabase URI string (from Project Settings -> Database -> Connection string -> URI)
  2. Structured parameters (project_ref, region, password)

Prerequisites:
  A free Supabase project at https://supabase.com
  Set credentials via environment variables:
    set SUPABASE_PROJECT_REF=your-project-ref
    set SUPABASE_PASSWORD=your-db-password
  or
    set SUPABASE_URL=postgresql://postgres.ref:secret@aws-0-us-east-1.pooler.supabase.com:6543/postgres
"""
import os
import pathlib
import sys

# Ensure src/ is on sys.path for direct standalone script execution
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))

from DataEngine import SupabaseConnectionObject


def main():
    print("=" * 60)
    print(" DataEngine -- Supabase Live Cloud Verification")
    print("=" * 60)

    # 1. Check for credentials in environment
    sb_url = os.environ.get("SUPABASE_URL")
    project_ref = os.environ.get("SUPABASE_PROJECT_REF")
    password = os.environ.get("SUPABASE_PASSWORD")
    region = os.environ.get("SUPABASE_REGION", "us-east-1")

    if not sb_url and not (project_ref and password):
        print("\n[!] No Supabase credentials found in environment variables.")
        print("To test against a live Supabase database, set one of the following:")
        print("\n  Option A: Full Dashboard URI")
        print("    set SUPABASE_URL=postgresql://postgres.[ref]:[pw]@[region].pooler.supabase.com:6543/postgres")
        print("\n  Option B: Structured Credentials")
        print("    set SUPABASE_PROJECT_REF=your-project-ref")
        print("    set SUPABASE_PASSWORD=your-database-password")
        print("    set SUPABASE_REGION=us-east-1  (optional, default: us-east-1)")
        print("\nGet free credentials in 60s at: https://supabase.com")
        return

    # 2. Establish connection
    print("\n[Step 1] Initializing SupabaseConnectionObject...")
    if sb_url:
        print(" Connecting via direct URI...")
        sb = SupabaseConnectionObject(name="supabase_live", connection=sb_url)
    else:
        print(f" Connecting via project_ref '{project_ref}' (region: {region})...")
        sb = SupabaseConnectionObject(
            name="supabase_live",
            project_ref=project_ref,
            region=region,
            PW=password,
        )

    print(f" Normalized DSN (safe masked): {sb.connection.split('@')[-1]}")

    # 3. Test ping & version
    print("\n[Step 2] Querying Supabase PostgreSQL version and database name...")
    df_info = sb.getTable("SELECT current_database() AS db, version() AS pg_version, NOW() AS server_time;")
    print(" Server Info:")
    print(df_info)
    print("[PASS] Step 2: Supabase database connection verified.")

    # 4. Test table creation, insertion, and query
    print("\n[Step 3] Testing table creation and query on Supabase...")
    test_table = "dataengine_smoke_test"
    sb.execute(f"DROP TABLE IF EXISTS {test_table};")
    sb.execute(f"""
        CREATE TABLE {test_table} (
            id SERIAL PRIMARY KEY,
            message TEXT,
            created_at TIMESTAMPTZ DEFAULT NOW()
        );
    """)

    print(" Inserting test rows...")
    sb.execute(f"INSERT INTO {test_table} (message) VALUES ('Hello from DataEngine'), ('Cloud Postgres verified');")

    df_rows = sb.getTable(f"SELECT * FROM {test_table};")
    print(f" Rows in {test_table}:")
    print(df_rows)
    assert len(df_rows) == 2, "Expected 2 rows!"
    print("[PASS] Step 3: Inserted and read rows successfully.")

    # 5. Clean up
    sb.execute(f"DROP TABLE {test_table};")
    print(f" Cleaned up test table '{test_table}'.")

    print("\n" + "=" * 60)
    print(" All Supabase live cloud verifications PASSED! [OK]")
    print("=" * 60)


if __name__ == "__main__":
    main()
