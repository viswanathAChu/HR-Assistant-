import os
import pandas as pd

from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import URL

# Load environment variables
BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env")

# Azure SQL configuration
connection_url = URL.create(
    "mssql+pyodbc",
    username=os.getenv("AZURE_SQL_USERNAME"),
    password=os.getenv("AZURE_SQL_PASSWORD"),
    host=os.getenv("AZURE_SQL_SERVER"),
    port=1433,
    database=os.getenv("AZURE_SQL_DATABASE"),
    query={
        "driver": "ODBC Driver 18 for SQL Server",
        "Encrypt": "yes",
        "TrustServerCertificate": "no"
    }
)

# Create database engine
engine = create_engine(
    connection_url,
    fast_executemany=True
)

# Dataset directory
DATA_FOLDER = BASE_DIR / "data"

# CSV to SQL table mapping
datasets = {
    "employees.csv": "employees",
    "departments.csv": "departments",
    "leave.csv": "leave_records",
    "attendance.csv": "attendance",
    "payroll.csv": "payroll"
}

def import_datasets():

    try:

        # Test database connection
        with engine.connect() as connection:
            print("Azure SQL connection successful!")

        for filename, table_name in datasets.items():

            file_path = DATA_FOLDER / filename

            if not file_path.exists():
                print(f"File not found: {filename}")
                continue

            print(f"\nImporting {filename}...")

            # Read CSV
            df = pd.read_csv(file_path)

            # Import into Azure SQL
            df.to_sql(
                name=table_name,
                con=engine,
                if_exists="fail",
                index=False,
                chunksize=500
            )

            print(
                f"Successfully imported {len(df)} records "
                f"into {table_name}"
            )

        print("\nAll dataset imports completed!")

    except Exception as error:

        print("\nDatabase import failed!")
        print("Error:", error)

    finally:
        engine.dispose()


if __name__ == "__main__":
    import_datasets()