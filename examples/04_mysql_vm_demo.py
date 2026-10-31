"""MySQL / MariaDB Ubuntu VM Verification & Demo

Demonstrates DataEngine's MysqlConnectionObject against a MySQL or MariaDB
server running on your local network (e.g. an Ubuntu VM).

Prerequisites on Ubuntu VM:
  1. Install MariaDB:
     sudo apt update && sudo apt install -y mariadb-server
     sudo systemctl start mariadb

  2. Create test user and database:
     sudo mariadb -e "CREATE DATABASE IF NOT EXISTS testdb;"
     sudo mariadb -e "CREATE USER IF NOT EXISTS 'dataengine'@'%' IDENTIFIED BY 'TestPass123!';"
     sudo mariadb -e "GRANT ALL PRIVILEGES ON testdb.* TO 'dataengine'@'%';"
     sudo mariadb -e "FLUSH PRIVILEGES;"

  3. Allow remote connections in /etc/mysql/mariadb.conf.d/50-server.cnf:
     bind-address = 0.0.0.0
     sudo systemctl restart mariadb

Set environment variables before running:
  set MYSQL_HOST=192.168.1.50   (your VM IP)
  set MYSQL_DATABASE=testdb
  set MYSQL_USER=dataengine
  set MYSQL_PASSWORD=TestPass123!
"""
import os
import pathlib
import sys

# Ensure src/ is on sys.path for direct standalone script execution
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))

from DataEngine import MysqlConnectionObject


def main():
    print("=" * 60)
    print(" DataEngine -- MySQL / MariaDB VM Verification")
    print("=" * 60)

    server = os.environ.get("MYSQL_HOST")
    database = os.environ.get("MYSQL_DATABASE", "testdb")
    user = os.environ.get("MYSQL_USER", "dataengine")
    password = os.environ.get("MYSQL_PASSWORD")
    port = int(os.environ.get("MYSQL_PORT", 3306))

    if not server or not password:
        print("\n[!] No MySQL VM host/password found in environment variables.")
        print("To test against your Ubuntu VM, set the following environment variables:")
        print("  set MYSQL_HOST=<your-ubuntu-vm-ip>")
        print("  set MYSQL_DATABASE=testdb")
        print("  set MYSQL_USER=dataengine")
        print("  set MYSQL_PASSWORD=your-password")
        print("  set MYSQL_PORT=3306  (optional)")
        return

    print(f"\n[Step 1] Connecting to MySQL/MariaDB on {server}:{port}...")
    db = MysqlConnectionObject(
        name="vm_mysql",
        server=server,
        database=database,
        UN=user,
        PW=password,
        port=port,
    )

    print("\n[Step 2] Querying database version...")
    df_ver = db.getTable("SELECT VERSION() AS db_version, DATABASE() AS current_db, NOW() AS vm_time;")
    print(" VM Database Info:")
    print(df_ver)
    print("[PASS] Step 2: Connected and queried MySQL version.")

    print("\n[Step 3] Testing table creation, insert, and getTable()...")
    test_table = "dataengine_vm_test"
    db.execute(f"DROP TABLE IF EXISTS {test_table};")
    db.execute(f"""
        CREATE TABLE {test_table} (
            id INT AUTO_INCREMENT PRIMARY KEY,
            hostname VARCHAR(100),
            status VARCHAR(50)
        );
    """)

    db.execute(f"INSERT INTO {test_table} (hostname, status) VALUES ('ubuntu-node-1', 'online'), ('ubuntu-node-2', 'ready');")

    df_nodes = db.getTable(f"SELECT * FROM {test_table};")
    print(" Queried Rows:")
    print(df_nodes)
    assert len(df_nodes) == 2, "Expected 2 rows!"
    print("[PASS] Step 3: Inserted and read rows successfully.")

    # Clean up
    db.execute(f"DROP TABLE {test_table};")
    print(f" Cleaned up test table '{test_table}'.")

    print("\n" + "=" * 60)
    print(" MySQL / MariaDB VM verifications PASSED! [OK]")
    print("=" * 60)


if __name__ == "__main__":
    main()
