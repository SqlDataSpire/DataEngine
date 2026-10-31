"""PostgreSQL Azure Database with Microsoft Entra ID / MFA Verification & Demo

Demonstrates connecting to Azure Database for PostgreSQL (Flexible Server)
using Microsoft Entra ID (formerly Azure Active Directory) with MFA authentication.

How Azure PostgreSQL MFA Authentication Works:
  Unlike SQL Server (which has ActiveDirectoryInteractive built into the Microsoft ODBC driver),
  PostgreSQL uses standard open-source drivers (psycopg2).

  To authenticate to Azure Postgres with MFA:
    1. An OAuth2 access token is requested from Microsoft Entra ID for the resource:
       https://ossrdbms-aad.database.windows.net/.default
    2. The interactive credential opens a browser window for your standard MFA prompt
       (Microsoft Authenticator app, FIDO key, or SMS).
    3. The acquired Entra access token is passed as the PostgreSQL 'password' (PW),
       and your Azure AD email/username is passed as the user (UN).
    4. SSL mode is required by Azure (sslmode=require).

Prerequisites:
  1. An Azure Database for PostgreSQL Flexible Server with Microsoft Entra admin enabled.
  2. Install azure-identity for interactive browser MFA:
       pip install azure-identity
  3. Install postgres extra:
       pip install ".[postgres]"  (or pip install psycopg2-binary)

Set environment variables before running:
  set AZURE_POSTGRES_SERVER=myserver.postgres.database.azure.com
  set AZURE_POSTGRES_DATABASE=postgres
  set AZURE_POSTGRES_USER=your_user@yourcompany.com
"""
import os
import pathlib
import sys

# Ensure src/ is on sys.path for direct standalone script execution
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))

try:
    from DataEngine import PgConnectionObject
except ImportError as err:
    print(f"Error importing DataEngine: {err}")
    sys.exit(1)


def get_azure_mfa_token() -> str | None:
    """Acquires a temporary OAuth2 access token for Azure PostgreSQL via Interactive MFA."""
    try:
        from azure.identity import InteractiveBrowserCredential, AzureCliCredential, DefaultAzureCredential
    except ImportError:
        print("\n[!] 'azure-identity' is not installed.")
        print("To trigger an interactive MFA browser popup, install it with:")
        print("    pip install azure-identity")
        print("\nAlternatively, you can get a token from the Azure CLI using:")
        print("    az account get-access-token --resource-type oss-rdbms --query \"accessToken\" -o tsv")
        return None

    print("\n[MFA] Launching interactive browser authentication for Microsoft Entra ID...")
    try:
        # First attempt silent token retrieval if user is already logged in via az cli:
        try:
            cli_cred = AzureCliCredential()
            token_obj = cli_cred.get_token("https://ossrdbms-aad.database.windows.net/.default")
            print("  (Reused valid token from existing Azure CLI session)")
            return token_obj.token
        except Exception:
            pass

        # Otherwise, launch interactive browser MFA login:
        browser_cred = InteractiveBrowserCredential()
        token_obj = browser_cred.get_token("https://ossrdbms-aad.database.windows.net/.default")
        print("  (Successfully authenticated via Interactive Browser MFA)")
        return token_obj.token
    except Exception as e:
        print(f"[!] Interactive MFA token acquisition failed: {e}")
        return None


def main():
    print("=" * 60)
    print(" DataEngine -- PostgreSQL on Azure with MFA Verification")
    print("=" * 60)

    server = os.environ.get("AZURE_POSTGRES_SERVER")
    database = os.environ.get("AZURE_POSTGRES_DATABASE", "postgres")
    user = os.environ.get("AZURE_POSTGRES_USER")
    explicit_pw = os.environ.get("AZURE_POSTGRES_PASSWORD")
    port = int(os.environ.get("AZURE_POSTGRES_PORT", 5432))

    if not server or not user:
        print("\n[!] Azure PostgreSQL connection parameters not found in environment.")
        print("To test against Azure Database for PostgreSQL with MFA, set:")
        print("  set AZURE_POSTGRES_SERVER=myserver.postgres.database.azure.com")
        print("  set AZURE_POSTGRES_DATABASE=postgres")
        print("  set AZURE_POSTGRES_USER=your_email@yourdomain.com  (Entra ID user)")
        print("\nOptional fallback for static admin password (if not using MFA):")
        print("  set AZURE_POSTGRES_PASSWORD=your-db-admin-password")
        return

    # Determine authentication method: MFA token vs explicit password
    if explicit_pw:
        print("\n[Step 1] Using static password from AZURE_POSTGRES_PASSWORD...")
        token = explicit_pw
    else:
        print("\n[Step 1] Requesting Microsoft Entra ID Access Token with MFA...")
        token = get_azure_mfa_token()
        if not token:
            print("\nCould not acquire an MFA token. Aborting test.")
            return

    # Build PgConnectionObject
    print(f"\n[Step 2] Connecting to Azure PostgreSQL at {server}:{port}/{database}...")
    try:
        # Note: Azure requires SSL mode. PgConnectionObject automatically supports standard psycopg2 options.
        # We supply the Entra token as the password.
        db = PgConnectionObject(
            name="azure_postgres_mfa",
            server=server,
            database=database,
            UN=user,
            PW=token,
            port=port,
        )
    except Exception as e:
        print(f"\n[ERROR] Connection failed: {e}")
        return

    # Query server info and version
    print("\n[Step 3] Querying Azure PostgreSQL version and current authenticated user...")
    try:
        df_info = db.getTable("""
            SELECT
                current_database() AS database_name,
                current_user AS authenticated_user,
                version() AS postgres_version,
                NOW() AS server_timestamp;
        """)
        print(" Connected Session Info:")
        print(df_info)
        print("[PASS] Step 3: Azure PostgreSQL connection via Entra ID/MFA verified successfully!")
    except Exception as e:
        print(f"[ERROR] Query execution failed: {e}")
        return

    # Optional table test
    print("\n[Step 4] Testing read queries on Azure system catalogs...")
    try:
        df_tables = db.getTable("""
            SELECT table_schema, table_name
            FROM information_schema.tables
            WHERE table_schema NOT IN ('information_schema', 'pg_catalog')
            LIMIT 5;
        """)
        print(" User Tables in Database:")
        print(df_tables)
        print("[PASS] Step 4: System catalog queries returned valid pandas DataFrame.")
    except Exception as e:
        print(f"[ERROR] Catalog query failed: {e}")

    print("\n" + "=" * 60)
    print(" Azure PostgreSQL MFA Verification completed! [OK]")
    print("=" * 60)


if __name__ == "__main__":
    main()
