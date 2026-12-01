"""Read-only queries to the Fabric Warehouse (and lakehouse SQL endpoints) as an Entra service principal.

Run `python -m integrations.fabric_sql` once after creating the service principal: Fabric needs one REST API call
from a new service principal before the SQL endpoint accepts its login.
"""
from decimal import Decimal

import mssql_python
import pandas as pd
import requests
from azure.identity import ClientSecretCredential

from integrations.settings import env, load_config

SQL = load_config()["integrations"]["fabric_sql"]


def connection_string():
    return (
        f"Server={env('FABRIC_SQL_SERVER')},{SQL['port']};Database={SQL['database']};"
        f"Authentication=ActiveDirectoryServicePrincipal;UID={env('FABRIC_CLIENT_ID')};PWD={env('FABRIC_CLIENT_SECRET')};"
        "Encrypt=yes;TrustServerCertificate=no"
    )


def decimals_to_float(df):
    """SQL DECIMAL arrives as Python Decimal; statistics and JSON need float."""
    columns = [c for c in df.columns if df[c].map(lambda v: isinstance(v, Decimal)).any()]
    return df.astype({c: float for c in columns})


def query(sql, params=()):
    conn = mssql_python.connect(connection_string(), timeout=SQL["login_timeout_s"])
    try:
        cursor = conn.cursor()
        cursor.execute(sql, *params)
        columns = [c[0] for c in cursor.description]
        return decimals_to_float(pd.DataFrame([tuple(r) for r in cursor.fetchall()], columns=columns))
    finally:
        conn.close()


def check_access():
    """One Fabric REST call (registers the service principal in Fabric), then one SQL query."""
    credential = ClientSecretCredential(env("FABRIC_TENANT_ID"), env("FABRIC_CLIENT_ID"), env("FABRIC_CLIENT_SECRET"))
    token = credential.get_token(SQL["api_scope"]).token
    response = requests.get(SQL["api_check_url"], headers={"Authorization": f"Bearer {token}"}, timeout=30)
    response.raise_for_status()
    print("Workspaces visible to the service principal:", [w["displayName"] for w in response.json()["value"]])
    print(query("SELECT COUNT(*) AS fact_taxi_rows FROM dbo.FactTaxiDaily"))


if __name__ == "__main__":
    check_access()
