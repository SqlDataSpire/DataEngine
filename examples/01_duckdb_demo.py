"""DuckDB Standalone Verification & Demo

Demonstrates DuckDB's in-process analytical engine:
  1. In-memory database query execution
  2. Query results directly to pandas DataFrame (getTable / to_df)
  3. Zero-copy querying of an in-memory pandas DataFrame (register)
  4. Local persistent .duckdb file storage
"""
import os
import pathlib
import sys

# Ensure src/ is on sys.path for direct standalone script execution
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))

import pandas as pd

try:
    from DataEngine import DuckDbConnectionObject
except ImportError as err:
    print(f"Error importing DataEngine: {err}")
    sys.exit(1)


def main():
    print("=" * 60)
    print(" DataEngine -- DuckDB Live Engine Verification")
    print("=" * 60)

    # ---------------------------------------------------------
    # 1. In-Memory Database (Default)
    # ---------------------------------------------------------
    print("\n[Step 1] Connecting to in-memory DuckDB (:memory:)...")
    try:
        duck_mem = DuckDbConnectionObject(name="mem_test", database=":memory:")
    except ImportError as e:
        print(f"\n[!] DuckDB extra is not installed: {e}")
        print("Run: pip install \".[duckdb]\" (or pip install duckdb duckdb-engine)")
        return

    print(" Creating a sample 'sales' table...")
    duck_mem.execute("""
        CREATE TABLE sales (
            region VARCHAR,
            category VARCHAR,
            amount DECIMAL(10, 2)
        );
    """)

    print(" Inserting sample rows...")
    duck_mem.execute("""
        INSERT INTO sales VALUES
            ('North', 'Electronics', 1250.00),
            ('South', 'Appliances', 850.50),
            ('East',  'Electronics', 920.00),
            ('West',  'Software', 3100.75),
            ('North', 'Software', 1450.00);
    """)

    print(" Querying aggregation directly to pandas DataFrame...")
    df_agg = duck_mem.getTable("""
        SELECT
            category,
            COUNT(*) AS total_transactions,
            SUM(amount) AS total_revenue,
            ROUND(AVG(amount), 2) AS avg_sale
        FROM sales
        GROUP BY category
        ORDER BY total_revenue DESC;
    """)

    print("\n--- Pandas DataFrame Result (from DuckDB SQL) ---")
    print(df_agg)
    assert not df_agg.empty, "DataFrame should not be empty!"
    print("[PASS] Step 1: In-memory SQL execution and DataFrame conversion works!")

    # ---------------------------------------------------------
    # 2. Virtual Table Querying on In-Memory Pandas DataFrames
    # ---------------------------------------------------------
    print("\n[Step 2] Zero-copy querying on an in-memory Pandas DataFrame...")
    # Imagine you already loaded or transformed a DataFrame in Python:
    customers_df = pd.DataFrame({
        "customer_id": [101, 102, 103, 104],
        "name": ["Acme Corp", "Beta LLC", "Gamma Inc", "Delta Co"],
        "credit_score": [720, 680, 810, 650],
        "tier": ["Gold", "Silver", "Platinum", "Silver"],
    })
    print(" Local Pandas DataFrame:")
    print(customers_df)

    print("\n Registering DataFrame into DuckDB as 'v_customers'...")
    duck_mem.register("v_customers", customers_df)

    print(" Querying registered DataFrame using pure SQL...")
    df_filtered = duck_mem.to_df("""
        SELECT
            name,
            credit_score,
            CASE
                WHEN credit_score >= 800 THEN 'Excellent'
                WHEN credit_score >= 700 THEN 'Good'
                ELSE 'Standard'
            END AS risk_profile
        FROM v_customers
        WHERE tier IN ('Gold', 'Platinum')
        ORDER BY credit_score DESC;
    """)

    print(" Resulting DataFrame from SQL query on virtual DataFrame:")
    print(df_filtered)
    assert len(df_filtered) == 2, "Expected 2 high-tier customers!"
    duck_mem.unregister("v_customers")
    print("[PASS] Step 2: Virtual DataFrame registration and querying works!")

    # ---------------------------------------------------------
    # 3. Persistent Local File (.duckdb)
    # ---------------------------------------------------------
    db_file = pathlib.Path("test_lake.duckdb")
    print(f"\n[Step 3] Testing persistent disk database ({db_file})...")
    if db_file.exists():
        db_file.unlink()

    try:
        duck_file = DuckDbConnectionObject(name="file_test", database=str(db_file))
        duck_file.execute("CREATE TABLE metrics (metric_name VARCHAR, val DOUBLE);")
        duck_file.execute("INSERT INTO metrics VALUES ('cpu_usage', 42.5), ('mem_usage', 68.2);")

        df_disk = duck_file.getTable("SELECT * FROM metrics;")
        print(" Data read from disk file:")
        print(df_disk)
        assert len(df_disk) == 2, "Expected 2 rows from disk DB!"
        print("[PASS] Step 3: Persistent file database created and queried successfully!")
    finally:
        # Clean up disk file
        if db_file.exists():
            try:
                db_file.unlink()
                print(f" (Cleaned up temporary test file: {db_file})")
            except Exception:
                pass

    print("\n" + "=" * 60)
    print(" All DuckDB verifications PASSED successfully! [OK]")
    print("=" * 60)


if __name__ == "__main__":
    main()
