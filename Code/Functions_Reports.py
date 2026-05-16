import pyodbc
import Functions_Database_SQL as db_SQL
import Functions_Database_MongoDB as db_NoSQL
import pandas as pd
from pymongo import MongoClient
from datetime import datetime, timedelta
import warnings
import json

def report_frauds(INITIAL_DATE, FINAL_DATE):
    initial_date_str = INITIAL_DATE.strftime("%Y-%m-%d")
    final_date_str = FINAL_DATE.strftime("%Y-%m-%d")
    
    # Set risk categories
    high_alert = 9
    mid_alert = 4
    
    db = db_NoSQL.conn_db()
    
    # High risk
    frauds = db["frauds"].find({"risk": {"$gte": high_alert}})
    string = f"HIGH RISK TRANSACTION ({high_alert}-13)\n\n"
    for fraud in frauds:
        string += f"{fraud['transaction_id']}; "
    
    # Medium risk
    frauds = db["frauds"].find({"risk": {"$gte": mid_alert, "$lt":high_alert}})
    string += f"\n\n\nMEDIUM RISK TRANSACTION ({mid_alert}-{high_alert-1})\n\n"
    for fraud in frauds:
        string += f"{fraud['transaction_id']}; "
     
    # Low risk   
    frauds = db["frauds"].find({"risk": {"$lt": mid_alert}})
    string += f"\n\n\nLOW RISK TRANSACTION (0-{mid_alert-1})\n\n"
    for fraud in frauds:
        string += f"{fraud['transaction_id']}; "
    
    string += f"\n\nInitial Date: {initial_date_str}\nFinal Date: {final_date_str}"
    
    # Store in .txt
    with open("Documents/Random/0. Documentación personal/Educación/" +
              "2024-2025. Master - Ciencia de datos/Semestre 26-S1/TFM/" +
              "Reports/fraud_report.txt", "w", encoding="utf-8") as f:
        f.write(string)
    
    

def report_transactions_full_info(INITIAL_DATE, FINAL_DATE):
    initial_date_str = INITIAL_DATE.strftime("%Y-%m-%d")
    final_date_str = FINAL_DATE.strftime("%Y-%m-%d")
    
    conn, cursor = db_SQL.start_connection()
    
    # Query joining all the data related to transactions
    query= f"""
        SELECT 
            -- Transaction
            t.transaction_id as transaction_id, 
            t.amount as amount,
            t.currency as currency,
            t.type as type,
            t.time as time,
            t.timestamp as timestamp,

            -- Source
            --- Accounts
            t.source_account_id as source_account_id,
            ac_sour.creation_date as source_acc_creation_date,
            ac_sour.creation_date_timestamp as source_acc_creation_date_timestamp,
            --- Accounts economy hist
            ac_e_sour.record_id as source_acc_record_id,
            ac_e_sour.balance as source_acc_balance,
            --- Customer
            c_sour.dni as source_dni,
            c_sour.name as source_customer_name,
            c_sour.email as source_customer_email,
            c_sour.phone as source_customer_phone,
            c_sour.birth_date as source_customer_birth_date,
            c_sour.postal_code as source_customer_postal_code,
            --- Banks
            b_sour.bank_id as source_bank_id,
            b_sour.name as source_bank_name,

            -- Destination
            --- Accounts
            t.destination_account_id as destination_account_id,
            ac_dest.creation_date as destination_acc_creation_date,
            ac_dest.creation_date_timestamp as destination_acc_creation_date_timestamp,
            --- Accounts economy hist
            ac_e_dest.record_id as destination_acc_record_id,
            ac_e_dest.balance as destination_acc_balance,
            --- Customers
            c_dest.dni as destination_dni,
            c_dest.name as destination_customer_name,
            c_dest.email as destination_customer_email,
            c_dest.phone as destination_customer_phone,
            c_dest.birth_date as destination_customer_birth_date,
            c_dest.postal_code as destination_customer_postal_code,
            --- Banks
            b_dest.bank_id as destination_bank_id,
            b_dest.name as destination_bank_name,
            
            -- fees
            t.fee_id as fee_id,
            c.fixed_fee as fixed_fee,
            c.percentage_fee as percentage_fee,

            -- Scheduled transactions
            t.scheduled_transaction_id as scheduled_transaction_id,
            st.start_date as sch_trans_start_date,
            st.end_date as sch_trans_end_date

        FROM transactions t

        LEFT JOIN accounts ac_sour
        ON ac_sour.account_id = t.source_account_id

        LEFT JOIN accounts ac_dest
        ON ac_dest.account_id = t.destination_account_id

        LEFT JOIN accounts_hist ac_e_sour
        ON ac_e_sour.account_id = t.source_account_id
        AND ac_e_sour.transaction_id = t.transaction_id

        LEFT JOIN accounts_hist ac_e_dest
        ON ac_e_dest.account_id = t.destination_account_id
        AND ac_e_dest.transaction_id = t.transaction_id

        LEFT JOIN customers c_sour
        ON c_sour.dni=ac_sour.dni

        LEFT JOIN customers c_dest
        ON c_dest.dni=ac_dest.dni

        LEFT JOIN banks b_sour
        ON b_sour.bank_id = ac_sour.bank_id

        LEFT JOIN banks b_dest
        ON b_dest.bank_id = ac_dest.bank_id

        LEFT JOIN scheduled_transactions st
        ON t.scheduled_transaction_id=st.scheduled_transaction_id

        LEFT JOIN fees c
        ON c.fee_id = t.fee_id
    """
    
    warnings.filterwarnings("ignore", category=UserWarning)
    df = pd.read_sql(query, conn)

    # Storing results in .xlsx
    df.to_excel(f"Documents/Random/0. Documentación personal/Educación/" +
              f"2024-2025. Master - Ciencia de datos/Semestre 26-S1/TFM/" +
              f"Reports/transactions_full_info-{initial_date_str}-{final_date_str}.xlsx", index=False)
    
    db_SQL.end_connection(conn)

def export_logins_json():
    db = db_NoSQL.conn_db()
    data = list(db["login_events"].find())
    with open("Documents/Random/0. Documentación personal/Educación/" +
              "2024-2025. Master - Ciencia de datos/Semestre 26-S1/TFM/" +
              "Reports/exported_logins.json", "w", encoding="utf-8") as f:
        json.dump(data, f, default=str, indent=4)


def report_customers(FINAL_DATE):
    final_date_str = FINAL_DATE.strftime("%Y-%m-%d %H:%M")
    conn, cursor = db_SQL.start_connection()
    
    # Reset exported tables
    cursor.execute(f"""
        --Eliminate DB Tables
        DROP TABLE IF EXISTS report_clients;
        DROP TABLE IF EXISTS report_clients_monthly_operations_value;
        DROP TABLE IF EXISTS report_clients_initial_balance;
        DROP TABLE IF EXISTS report_clients_final_balance;
    """)
    
    ## Accounts Balance (Line graph)
    # Get info related to customers, accounts and the evolution of the balance
    query = f"""
        SELECT 
            dni, 
            CAST(ae.account_id AS VARCHAR(20)) AS account_id, 
            balance, 
            update_date
        INTO report_clients
        FROM accounts_hist ae
        JOIN accounts a
        ON ae.account_id=a.account_id
    """
    cursor.execute(query)
    
    # Get all the accounts
    query = f"""
        SELECT account_id
        FROM accounts
    """
    cursor.execute(query)
    
    accounts_id = cursor.fetchall()
    # X-axis extension
    for account_id in accounts_id:
        # Get the last balance of the accounts
        query = f"""
            SELECT TOP 1 *
            FROM report_clients
            WHERE account_id = {account_id[0]}
            ORDER BY update_date DESC
        """
        cursor.execute(query)
        account_info = cursor.fetchone()

        # Insert a last record for each account with the final date and the last balance
        query = f"""
            INSERT INTO report_clients (dni, account_id, balance, update_date) VALUES
            ('{account_info[0]}', {account_info[1]}, {account_info[2]}, '{final_date_str}');
        """
        cursor.execute(query)
    
    # Total balance of customer
    query = f"""
        SELECT *
        FROM report_clients
    """
    warnings.filterwarnings("ignore", category=UserWarning)
    df = pd.read_sql(query, conn)
    
    dnis = list(df["dni"].unique())

    for dni in dnis: # For each customer
        accounts = list(df[df["dni"]==dni]["account_id"].unique()) # List of accounts
        dates = list(df[df["dni"]==dni]["update_date"].unique()) # All the balance updated dates

        for date in dates: # For each date
            current_balance = 0 # Variable to store the total amount of balance of the customer in each date
            for account in accounts: # For each account
                df_filt = df[((df["dni"]==dni) & 
                        (df["account_id"]==account) & 
                        (df["update_date"]<=date))]
                if df_filt.empty==False:
                    current_balance += df_filt.iloc[-1]["balance"]  # Add the nearest balance value to the variable
            
            # Insert data
            query = f"""
                INSERT INTO report_clients (dni, account_id, balance, update_date) VALUES
                    ('{dni}', 'Total', {current_balance}, '{date}')
            """ 
            cursor.execute(query)
            
    ## Deposites & Extracted Amounts (Grouped Bar Chart)
    query = f"""
        CREATE TABLE report_clients_monthly_operations_value (
            month NVARCHAR(7),
            dni NVARCHAR(9),
            type NVARCHAR(9),
            amount DECIMAL(9, 2)
        );
    """
    cursor.execute(query)
    
    # From the transactions obtain the amount, source and destination id and time
    query = f"""
        SELECT  
            transaction_id, 
            amount, 
            a_s.dni as source_dni, 
            a_d.dni as destination_dni, 
            time
        FROM transactions t
        LEFT JOIN accounts a_s
        ON t.source_account_id = a_s.account_id
        LEFT JOIN accounts a_d
        ON t.destination_account_id = a_d.account_id
        LEFT JOIN customers c_s
        ON a_s.dni = c_s.dni
        LEFT JOIN customers c_d
        ON a_d.dni = c_d.dni
    """ 
    
    df = pd.read_sql(query, conn)    
    df["time_month"] = df["time"].apply(lambda x: x[:7]) # Store the month

    months = list(df["time_month"].unique()) # List of all the months
    
    # Insert data
    query = f"INSERT INTO report_clients_monthly_operations_value (month, dni, type, amount) VALUES"

    for month in months:
        for dni in dnis:
            deposited = df[((df["destination_dni"]==dni) & (df["time_month"]==month))]["amount"].sum()
            deposited
            extracted = df[((df["source_dni"]==dni) & (df["time_month"]==month))]["amount"].sum()
            query += f"\n('{month}', '{dni}', 'Deposited', {deposited}),\n('{month}', '{dni}', 'Extracted', {extracted}),"
    
    query = query[:-1] + ";"      
    cursor.execute(query)
    
    ## Initial and Final value (KPI)
    query = f"""
        WITH cte_min_max_date AS(
            SELECT min(update_date) as min_date, max(update_date) as max_date
            FROM report_clients
        )
        SELECT dni, update_date, max(balance) as balance
        INTO report_clients_initial_balance
        FROM report_clients
        CROSS JOIN cte_min_max_date
        WHERE update_date = min_date
        GROUP BY dni, update_date;
        
        WITH cte_min_max_date AS(
            SELECT min(update_date) as min_date, max(update_date) as max_date
            FROM report_clients
        )
        SELECT dni, update_date, max(balance) as balance
        INTO report_clients_final_balance
        FROM report_clients
        CROSS JOIN cte_min_max_date
        WHERE update_date = max_date
        GROUP BY dni, update_date;
    """
    cursor.execute(query)
    
    db_SQL.end_connection(conn)


def report_system(FINAL_DATE):
    conn, cursor = db_SQL.start_connection()
    final_date_str = FINAL_DATE.strftime("%Y-%m-%d %H:%M")
    
    # Reset exported tables
    cursor.execute(f"""
        --Eliminate DB Tables
        DROP TABLE IF EXISTS report_banks;
        DROP TABLE IF EXISTS report_banks_aux;
        DROP TABLE IF EXISTS report_transactions_fees_corr
        DROP TABLE IF EXISTS report_amount_histogram
        DROP TABLE IF EXISTS report_accounts_distribution
    """)
    
    ## Bank Economy Evolution (Line Graph)
    query = """
        CREATE TABLE report_banks_aux (
            bank_id VARCHAR(5),
            internal_liquidity DECIMAL(18,2),
            revenue_fees DECIMAL(18,2),
            amount_accounts DECIMAL(18,2),
            update_date VARCHAR(16)
        );
    """
    cursor.execute(query)
    
    # Get info of the evolution of the accounts' balance for each bank
    query = """
        SELECT update_date, a.bank_id, a.account_id, balance
        FROM accounts_hist ae
        JOIN accounts a
        ON ae.account_id=a.account_id
    """
    
    warnings.filterwarnings("ignore", category=UserWarning)
    df_acc_e = pd.read_sql(query, conn)
    
    
    query = """
        SELECT bank_id, account_id
        FROM accounts a
    """
    
    warnings.filterwarnings("ignore", category=UserWarning)
    df_acc = pd.read_sql(query, conn)
    
    query = """
        SELECT *
        FROM banks_hist
    """
    warnings.filterwarnings("ignore", category=UserWarning)
    df_banks = pd.read_sql(query, conn)
    
    dates = df_acc_e["update_date"].unique() # List with all the dates (and times) with transactions

    banks_id = df_acc["bank_id"].unique() # List of all the banks
    
    for date in dates: # For each date
        for bank_id in banks_id: # For each bank
            amount_accounts = 0 # Variable to store the total amount of balance of the accounts for each bank in each date
            for account in df_acc[df_acc["bank_id"]==bank_id]["account_id"]: # For each account
                df_filt = df_acc_e[((df_acc_e["account_id"]==account) & (df_acc_e["update_date"]<=date))]
                if df_filt.empty==False:
                    amount_accounts += df_filt.iloc[-1]["balance"] # Add the nearest balance value to the variable

            # For each date + bank: internal_liquidity & revenue_fees
            df_filt = df_banks[((df_banks["bank_id"]==bank_id) &  
                        (df_banks["update_date"]<=date))]
            if df_filt.empty==False:
                internal_liquidity = df_filt.iloc[-1]["internal_liquidity"]  
                revenue_fees = df_filt.iloc[-1]["revenue_fees"] 
            
            # Insert data
            query = f"""
                INSERT INTO report_banks_aux (bank_id, internal_liquidity, revenue_fees, amount_accounts, update_date) VALUES
                ('{bank_id}', {internal_liquidity}, {revenue_fees}, {amount_accounts}, '{date}')
            """
            cursor.execute(query)
    

    
    # Total Balance
    query = """
        WITH cte_info_banks AS(
            SELECT 
                bank_id, 
                update_date, 
                max(internal_liquidity) as internal_liquidity, 
                max(revenue_fees) as revenue_fees,
                max(amount_accounts) as amount_accounts
            FROM report_banks_aux
            GROUP BY bank_id, update_date
        )
        SELECT *, internal_liquidity + revenue_fees + amount_accounts as total_balance 
        INTO report_banks
        FROM cte_info_banks
    """
    cursor.execute(query)
    
    
    ## System Economy Evolution (Line Graph)
    query = f"""
        SELECT bank_id
        FROM banks
    """
    cursor.execute(query)
    
    banks_id = cursor.fetchall()
    
    # X-axis extension
    for bank_id in banks_id:
        # Get the last balance of the banks
        query = f"""
            SELECT TOP 1 *
            FROM report_banks
            WHERE bank_id = '{bank_id[0]}'
            ORDER BY update_date DESC
        """
        cursor.execute(query)
        bank_info = cursor.fetchone()
        
        # Insert a last record for each account with the final date and the last balance
        query = f"""
            INSERT INTO report_banks (bank_id, internal_liquidity, revenue_fees, amount_accounts, total_balance, update_date) VALUES
            ('{bank_info[0]}', {bank_info[2]}, {bank_info[3]}, {bank_info[4]}, {bank_info[5]}, '{final_date_str}');
        """
        cursor.execute(query)
    
    
    query = f"""
        SELECT *
        FROM report_banks
    """
    warnings.filterwarnings("ignore", category=UserWarning)
    df = pd.read_sql(query, conn)
    
    banks_id = list(df["bank_id"].unique()) # List of banks
    dates = list(df["update_date"].unique()) # List of dates

    # Total balance of the system
    for date in dates: # For each date:
        current_internal = 0
        current_fee = 0
        current_account = 0
        current_balance = 0
        
        for bank_id in banks_id: # For each bank
            df_filt = df[((df["bank_id"]==bank_id) &  
                    (df["update_date"]<=date))]
            if df_filt.empty==False:
                # Add the nearest balance value to the variable
                current_internal += df_filt.iloc[-1]["internal_liquidity"]  
                current_fee += df_filt.iloc[-1]["revenue_fees"] 
                current_account += df_filt.iloc[-1]["amount_accounts"] 
                current_balance += df_filt.iloc[-1]["total_balance"]
        
        # Insert data
        query = f"""
            INSERT INTO report_banks (bank_id, internal_liquidity, revenue_fees, amount_accounts, total_balance, update_date) VALUES
                ('Total', {current_internal}, {current_fee}, {amount_accounts}, {current_balance},'{date}')
        """ 
        cursor.execute(query)
        
    ## Fees by Transactions Amounts (Scatter)
    query = f"""
        SELECT amount, fixed_fee, percentage_fee, fixed_fee + amount*percentage_fee as total_fee
        INTO report_transactions_fees_corr
        FROM transactions t
        JOIN fees c
        ON t.fee_id = c.fee_id
        WHERE fixed_fee <> 0
    """
    cursor.execute(query)
    
    ## Transactions Amount Distribution (Histogram)
    query = f"""
        CREATE TABLE report_amount_histogram (
            amount INT, 
            n INT
        );
    """
    cursor.execute(query)
    
    query = f"""
        SELECT amount, count(*) as n

        FROM transactions
        GROUP BY amount
    """
    warnings.filterwarnings("ignore", category=UserWarning)
    df = pd.read_sql(query, conn)
    
    # Group by bins
    value = 0
    bins = 20
    while value < df["amount"].quantile(0.95):
        count = df[((df["amount"] >= value) & (df["amount"] < value+bins))]["n"].sum()
        query = f"""
            INSERT INTO report_amount_histogram (amount, n) VALUES
                ({value+bins}, {count})
        """
        cursor.execute(query)
        value += bins

    db_SQL.end_connection(conn)

def create_reports(INITIAL_DATE, FINAL_DATE):
    report_frauds(INITIAL_DATE, FINAL_DATE)
    report_transactions_full_info(INITIAL_DATE, FINAL_DATE)
    export_logins_json()
    report_customers(FINAL_DATE)
    report_system(FINAL_DATE)