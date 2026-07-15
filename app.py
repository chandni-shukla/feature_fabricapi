from fastapi import FastAPI, HTTPException
import pyodbc
import pandas as pd
import json

app = FastAPI()

SQL_SERVER = "yxtkwwpf7yzehmw5le26yntzam-s2o3x6z53alu3lvoimi7nhxq5u.datawarehouse.fabric.microsoft.com"
DATABASE = "Dataverse_Data"

def get_connection():
    return pyodbc.connect(
        f"""
        Driver={{ODBC Driver 17 for SQL Server}};
        Server={SQL_SERVER};
        Database={DATABASE};
        Authentication=ActiveDirectoryInteractive;
        Encrypt=yes;
        TrustServerCertificate=no;
        """
    )

# ---------------------------------------------------------
# Home
# ---------------------------------------------------------

@app.get("/")
def home():
    return {"message": "Fabric Lakehouse API is running"}

# ---------------------------------------------------------
# Get all table names
# ---------------------------------------------------------

@app.get("/tables")
def get_tables():

    try:
        conn = get_connection()

        query = """
        SELECT TABLE_NAME
        FROM INFORMATION_SCHEMA.TABLES
        WHERE TABLE_SCHEMA='dbo'
        ORDER BY TABLE_NAME
        """

        df = pd.read_sql(query, conn)

        conn.close()

        return df.to_dict(orient="records")

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ---------------------------------------------------------
# Get data from a table
# ---------------------------------------------------------

@app.get("/tables/{table_name}")
def get_table_data(table_name: str, columns: str = None):

    try:
        conn = get_connection()

        # Validate table exists
        validation_query = """
        SELECT TABLE_NAME
        FROM INFORMATION_SCHEMA.TABLES
        WHERE TABLE_SCHEMA='dbo'
        """

        valid_tables = pd.read_sql(validation_query, conn)["TABLE_NAME"].tolist()

        if table_name not in valid_tables:
            conn.close()
            raise HTTPException(
                status_code=404,
                detail=f"Table '{table_name}' not found."
            )

        # Build SELECT statement
        if columns:
            column_list = ", ".join([f"[{col.strip()}]" for col in columns.split(",")])
            query = f"""
            SELECT {column_list}
            FROM dbo.[{table_name}]
            """
        else:
            query = f"""
            SELECT *
            FROM dbo.[{table_name}]
            """

        df = pd.read_sql(query, conn)

        conn.close()

        # Replace NaN with None
        df = df.astype(object).where(pd.notnull(df), None)

        return json.loads(
            df.to_json(
                orient="records",
                date_format="iso"
            )
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))