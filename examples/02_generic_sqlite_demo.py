"""Generic Connection (SQLite) Verification & Demo

Demonstrates DataEngine's GenericConnectionObject using standard SQLite (in-memory).
Tests the universal RDBMS interface (BaseRdbmsConnectionObject):
  1. Table creation & insertion
  2. getTable() returning pandas DataFrame
  3. chunkTable() generator streaming in chunks
  4. SQLAlchemy scoped session transaction rollback
"""
import pathlib
import sys

# Ensure src/ is on sys.path for direct standalone script execution
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))

import pandas as pd
from DataEngine import GenericConnectionObject


def main():
    print("=" * 60)
    print(" DataEngine -- Generic Connection (SQLite) Verification")
    print("=" * 60)

    print("\n[Step 1] Connecting to SQLite via GenericConnectionObject...")
    db = GenericConnectionObject(name="sqlite_demo", connection="sqlite:///:memory:")

    print(" Creating a sample 'inventory' table...")
    db.execute("""
        CREATE TABLE inventory (
            sku TEXT PRIMARY KEY,
            item_name TEXT,
            quantity INTEGER,
            unit_price REAL
        );
    """)

    print(" Inserting 1,000 sample rows...")
    with db.getConnection() as conn:
        for batch_start in range(0, 1000, 100):
            values = ", ".join(
                f"('SKU-{i:04d}', 'Item {i}', {i * 2}, {9.99 + (i % 10)})"
                for i in range(batch_start, batch_start + 100)
            )
            db.execute(f"INSERT INTO inventory VALUES {values};")

    print("\n[Step 2] getTable() -- reading into pandas DataFrame...")
    df = db.getTable("SELECT * FROM inventory WHERE quantity > 500 LIMIT 5")
    print(" Query Result:")
    print(df)
    assert len(df) == 5, "Expected 5 rows!"
    print("[PASS] Step 2: getTable() retrieved DataFrame successfully.")

    print("\n[Step 3] chunkTable() -- streaming 1,000 rows in chunks of 250...")
    chunk_count = 0
    total_streamed = 0
    for chunk in db.chunkTable("SELECT * FROM inventory", chunksize=250):
        chunk_count += 1
        total_streamed += len(chunk)
        print(f"  Received chunk {chunk_count}: {len(chunk)} rows (columns: {list(chunk.columns)})")

    assert chunk_count == 4, f"Expected 4 chunks of 250, got {chunk_count}"
    assert total_streamed == 1000, f"Expected 1000 total rows, got {total_streamed}"
    print(f"[PASS] Step 3: Streamed {total_streamed} rows across {chunk_count} chunks.")

    print("\n[Step 4] Testing SQLAlchemy Session rollback/commit...")
    session = db.session()
    try:
        from sqlalchemy import text
        session.execute(text("INSERT INTO inventory VALUES ('SKU-ROLLBACK', 'Ghost Item', 0, 0.0);"))
        # Force a rollback
        session.rollback()
    finally:
        db.session.remove()

    check_df = db.getTable("SELECT * FROM inventory WHERE sku = 'SKU-ROLLBACK'")
    assert check_df.empty, "Rolled-back record should not exist in database!"
    print("[PASS] Step 4: Scoped session rollback behaves as expected.")

    print("\n" + "=" * 60)
    print(" All Generic Connection (SQLite) verifications PASSED! [OK]")
    print("=" * 60)


if __name__ == "__main__":
    main()
