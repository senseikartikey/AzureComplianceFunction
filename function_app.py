import azure.functions as func
import pandas as pd
import pyodbc
from sqlalchemy import create_engine
import urllib
import os
import logging

# This line creates the Function App "host"
app = func.FunctionApp()

# This decorator REPLACES the function.json file. This is the v2 model.
@app.timer_trigger(schedule="0 0 1 * * *", arg_name="mytimer", run_on_startup=False) 
def DailyComplianceETL(mytimer: func.TimerRequest) -> None:
    
    logging.info('Python timer trigger function ran at %s', func.Timestamp.now())
    
    # --- OUR ETL SCRIPT STARTS HERE ---

    # --- DATABASE CONNECTION DETAILS ---
    password = os.environ.get('DB_PASSWORD') 
    
    if not password:
        logging.error("FATAL: DB_PASSWORD environment variable not set.")
        return

    server = 'auto-compliance-server.database.windows.net' # <-- MAKE SURE TO UPDATE THIS
    database = 'ComplianceDB' # <-- MAKE SURE TO UPDATE THIS
    username = 'master' # <-- MAKE SURE TO UPDATE THIS
    driver = '{ODBC Driver 17 for SQL Server}'
    
    # --- 1. EXTRACT ---
    # This will look for the CSV in the same folder as the function_app.py
    try:
        # Get the directory of the currently running script
        script_dir = os.path.dirname(os.path.abspath(__file__))
        csv_path = os.path.join(script_dir, 'USA_cars_datasets.csv')
        
        df = pd.read_csv(csv_path)
        logging.info("Successfully extracted data from USA_cars_datasets.csv.")
    except FileNotFoundError:
        logging.error(f"FATAL: USA_cars_datasets.csv not found at {csv_path}.")
        return

    # --- 2. TRANSFORM ---
    logging.info("Applying 'SAE-J1979' compliance monitoring algorithm...")
    
    def check_sae_j1979_compliance(row):
        try:
            if row['safety_rating'] < 3: return 'Non-Compliant (Safety)'
            if row['emissions_reading'] >= 4.5: return 'Non-Compliant (Emissions)'
            if str(row['brand']).lower() == 'ford' and row['emissions_reading'] >= 3.0:
                return 'Non-Compliant (Ford Emissions)'
            return 'Compliant'
        except Exception as e:
            return 'Data Error'

    df['Compliance_Status'] = df.apply(check_sae_j1979_compliance, axis=1)
    
    df = df.rename(columns={
        'brand': 'Brand', 'model': 'Model', 'year': 'Year', 'price': 'Price',
        'emissions_reading': 'Emissions_Reading', 'safety_rating': 'Safety_Rating'
    })
    clean_df = df[['Brand', 'Model', 'Year', 'Price', 'Compliance_Status', 'Emissions_Reading', 'Safety_Rating']]
    logging.info("Transformation complete.")

    # --- 3. LOAD ---
    logging.info("Loading transformed data into Azure SQL...")
    try:
        params = urllib.parse.quote_plus(
            f'DRIVER={driver};'
            f'SERVER=tcp:{server},1433;'
            f'DATABASE={database};'
            f'UID={username};'
            f'PWD={password};'
            'Encrypt=yes;'
            'TrustServerCertificate=no;'
            'Connection Timeout=30;'
        )
        engine = create_engine(f"mssql+pyodbc:///?odbc_connect={params}")
        clean_df.to_sql('ComplianceData', con=engine, if_exists='replace', index=False)
        logging.info("LOAD COMPLETE: 'ComplianceData' table is updated in Azure.")
    
    except Exception as e:
        logging.error(f"An error occurred during loading: {e}")
    
    # --- OUR ETL SCRIPT ENDS HERE ---