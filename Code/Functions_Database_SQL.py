import pyodbc
from decimal import Decimal
import random
from datetime import datetime, timedelta
import Functions_Database_MongoDB as db_NoSQL

def start_connection():
    # Create connection
    conn = pyodbc.connect(
        'DRIVER={ODBC Driver 17 for SQL Server};'
        'SERVER=localhost;'
        'DATABASE=TFM-DB;'
        'Trusted_Connection=yes;'
    )
    
    # Create cursor
    cursor = conn.cursor()
    
    return conn, cursor

def end_connection(conn):
    # Apply changes
    conn.commit()

    # Close connection
    conn.close()

def system_initialization(current_date_str):
    
    db_NoSQL.system_initialization()
    
    conn, cursor = start_connection()
    
    # Reset Database
    cursor.execute(f"""
        --Eliminate DB Tables
        DROP TABLE IF EXISTS banks_economy;
        DROP TABLE IF EXISTS accounts_economy;
        DROP TABLE IF EXISTS banks_hist;
        DROP TABLE IF EXISTS accounts_hist;
        DROP TABLE IF EXISTS transactions;
        DROP TABLE IF EXISTS scheduled_transactions;
        DROP TABLE IF EXISTS fees;
        DROP TABLE IF EXISTS accounts; 
        DROP TABLE IF EXISTS customers;
        DROP TABLE IF EXISTS banks; 
    """)
    
    end_connection(conn) # Apply changes
    
    conn, cursor = start_connection()
    
    # Create and initialize tables
    cursor.execute(f"""    
        --Create DB Tables
        CREATE TABLE banks (
            bank_id NVARCHAR(20) PRIMARY KEY NOT NULL,
            name NVARCHAR(20)
        );

        CREATE TABLE customers (
            dni NVARCHAR(20) PRIMARY KEY,         
            name NVARCHAR(100) NOT NULL,           -- Name
            email NVARCHAR(100) NOT NULL,          -- Email
            phone INT NULL,                        -- Teléfono opcional
            birth_date DATE,                       -- Birth date
            postal_code INT NULL,                  -- Postal code
        );

        CREATE TABLE accounts (
            account_id INT IDENTITY(1,1) PRIMARY KEY,       
            dni NVARCHAR(20) NOT NULL,                          -- FK a Customers
            bank_id NVARCHAR(20),                               -- FK a Banks
            status NVARCHAR(10) NOT NULL DEFAULT 'Active',      -- Active o Freezed
            creation_date VARCHAR(16) NOT NULL,
            creation_date_timestamp DATETIME NOT NULL DEFAULT GETDATE(),

            --Foreign Keys
            CONSTRAINT FK_accounts_customers FOREIGN KEY (dni) REFERENCES customers(dni),
            CONSTRAINT FK_accounts_banks FOREIGN KEY (bank_id) REFERENCES banks(bank_id),
            
            -- Checks
            CONSTRAINT CK_accounts_status CHECK (status IN ('Active','Freezed', 'Deleted')),
        );  
        

        CREATE TABLE fees (
            fee_id INT IDENTITY(1,1) PRIMARY KEY,                    -- Autoincremental
            source_bank_id NVARCHAR(20) NOT NULL,                           -- FK source bank
            destination_bank_id NVARCHAR(20) NOT NULL,                      -- FK destination bank
            fixed_fee DECIMAL(9,2) DEFAULT 0 CHECK (fixed_fee >= 0),        -- Fixed fee
            percentage_fee DECIMAL(5,2) NOT NULL CHECK (percentage_fee >= 0),   -- Perc fee
            update_date VARCHAR(16) NOT NULL,
            update_date_timestamp DATETIME NOT NULL DEFAULT GETDATE(),
            
            -- Foreign Keys
            CONSTRAINT FK_fees_bank_origin FOREIGN KEY (source_bank_id) REFERENCES banks(bank_id),
            CONSTRAINT FK_fees_bank_destination FOREIGN KEY (destination_bank_id) REFERENCES banks(bank_id)
        );

        CREATE TABLE scheduled_transactions (
            scheduled_transaction_id INT IDENTITY(1,1) PRIMARY KEY,       
            source_account_id INT NOT NULL,               -- FK a Accounts
            destination_account_id INT NOT NULL,                 -- FK a Accounts
            amount DECIMAL(18,2) NOT NULL DEFAULT 0,    
            currency CHAR(3) NOT NULL DEFAULT 'EUR',    
            start_date NVARCHAR(10) NOT NULL,
            end_date NVARCHAR(10) NOT NULL,
            fee_id INT NOT NULL,

            --Foreign Keys
            CONSTRAINT FK_scheduled_transactions_accounts_from FOREIGN KEY (source_account_id) REFERENCES accounts(account_id),
            CONSTRAINT FK_scheduled_transactions_accounts_to FOREIGN KEY (destination_account_id) REFERENCES accounts(account_id),
            CONSTRAINT FK_scheduled_transactions_fee FOREIGN KEY (fee_id) REFERENCES fees(fee_id),

            --Checks
            CONSTRAINT CK_scheduled_transactions CHECK (currency = 'EUR')
        );
        
        CREATE TABLE transactions (
            transaction_id INT IDENTITY(1,1) PRIMARY KEY,        -- Autoincremental
            source_account_id INT NULL,                          -- FK a Accounts
            destination_account_id INT NULL,                     -- FK a Accounts
            amount DECIMAL(9,2) NOT NULL,                       
            currency CHAR(3) NOT NULL DEFAULT 'EUR',            
            type NVARCHAR(20) NOT NULL,                         
            fee_id INT NULL,                              -- FK a Comisiones
            scheduled_transaction_id INT,
            time VARCHAR(16) NOT NULL,
            timestamp DATETIME NOT NULL DEFAULT GETDATE(),     

            -- Foreign Keys
            CONSTRAINT FK_transactions_account_from FOREIGN KEY (source_account_id) REFERENCES accounts(account_id),
            CONSTRAINT FK_transactions_account_to FOREIGN KEY (destination_account_id) REFERENCES accounts(account_id),
            CONSTRAINT FK_transactions_fee FOREIGN KEY (fee_id) REFERENCES fees(fee_id),
            CONSTRAINT FK_transactions_scheduled_transactions FOREIGN KEY (scheduled_transaction_id) REFERENCES scheduled_transactions(scheduled_transaction_id),

            -- Checks
            CONSTRAINT CK_transactions_type CHECK (type IN ('Deposit', 'Withdrawal', 'Transfer', 'Scheduled Transfer')),
            CONSTRAINT CK_transactions_currency CHECK (currency = 'EUR')
            
        );

        CREATE TABLE banks_hist (
            record_id INT IDENTITY(1,1) PRIMARY KEY NOT NULL,
            bank_id NVARCHAR(20) NOT NULL,
            internal_liquidity DECIMAL(9,2) NOT NULL,
            revenue_fees DECIMAL(9,2) NOT NULL,
            transaction_id INT,
            update_date VARCHAR(16) NOT NULL,
            update_date_timestamp DATETIME NOT NULL DEFAULT GETDATE(),
            
            --Foreign Keys
            CONSTRAINT FK_banks_hist_banks FOREIGN KEY (bank_id) REFERENCES banks(bank_id),
            CONSTRAINT FK_banks_hist_transactions FOREIGN KEY (transaction_id) REFERENCES transactions(transaction_id),
        );
        
        CREATE TABLE accounts_hist (
            record_id INT IDENTITY(1,1) PRIMARY KEY,       
            account_id INT NOT NULL,                            -- FK a Accounts
            balance DECIMAL(18,2) NOT NULL DEFAULT 0,  
            currency CHAR(3) NOT NULL DEFAULT 'EUR',            
            transaction_id INT,
            update_date VARCHAR(16) NOT NULL,
            update_date_timestamp DATETIME NOT NULL DEFAULT GETDATE(),
            
            --Foreign Keys
            CONSTRAINT FK_accounts_hist_accounts FOREIGN KEY (account_id) REFERENCES accounts(account_id),
            CONSTRAINT FK_accounts_hist_transactions FOREIGN KEY (transaction_id) REFERENCES transactions(transaction_id),
            
            -- Checks
            CONSTRAINT CK_accounts_currency CHECK (currency = 'EUR')
        );
        
        
        
        -- Insert initial information
        INSERT INTO banks (bank_id, name) VALUES
            ('01A', 'Pro Bank'),
            ('02B', 'Wild Bank'),
            ('03C', 'Your Bank');

        
        INSERT INTO customers (dni, name, email, phone, birth_date, postal_code) VALUES
            ('10000001A', 'Juan Pérez', 'juan.perez@email.com', 600000001, '1989-03-14', 28001),
            ('10000002B', 'María López', 'maria.lopez@email.com', 600000002,'1995-07-22', 08001),
            ('10000003C', 'Carlos Gómez', 'carlos.gomez@email.com', 600000003, '1978-11-05', 46001),
            ('10000004D', 'Laura Martínez', 'laura.martinez@email.com', 600000004,'1992-01-30', 41001),
            ('10000005E', 'David Sánchez', 'david.sanchez@email.com', 600000005,'1984-09-18', 50001),
            ('10000006F', 'Ana Torres', 'ana.torres@email.com', 600000006,'1997-05-11', 29001),
            ('10000007G', 'Pedro Ruiz', 'pedro.ruiz@email.com', 600000007,'1971-12-02', 03001),
            ('10000008H', 'Lucía Navarro', 'lucia.navarro@email.com', 600000008,'2001-08-27', 07001),
            ('10000009I', 'Javier Moreno', 'javier.moreno@email.com', 600000009,'1976-04-09', 35001),
            ('10000010J', 'Elena Romero', 'elena.romero@email.com', 600000010,'1987-10-16', 18001); 

        INSERT INTO accounts (dni, bank_id, status, creation_date) VALUES
            ('10000001A', '01A', 'Active', '{current_date_str}'),
            ('10000002B', '02B', 'Active', '{current_date_str}'),
            ('10000003C', '03C', 'Active', '{current_date_str}'),
            ('10000004D', '01A', 'Active', '{current_date_str}'),
            ('10000005E', '02B', 'Active', '{current_date_str}'),
            ('10000006F', '03C', 'Active', '{current_date_str}'),
            ('10000007G', '03C', 'Active', '{current_date_str}'),
            ('10000008H', '02B', 'Active', '{current_date_str}'),
            ('10000009I', '01A', 'Active', '{current_date_str}'),
            ('10000010J', '02B', 'Active', '{current_date_str}'); 
        
        INSERT INTO transactions (destination_account_id, amount, currency, type, time) VALUES
            (1, 1000, 'EUR', 'Deposit', '{current_date_str}'),
            (2, 10000, 'EUR', 'Deposit', '{current_date_str}'),
            (3, 2000, 'EUR', 'Deposit', '{current_date_str}'),
            (4, 150000, 'EUR', 'Deposit', '{current_date_str}'),
            (5, 45000, 'EUR', 'Deposit', '{current_date_str}'),
            (6, 1500, 'EUR', 'Deposit', '{current_date_str}'),
            (7, 350000, 'EUR', 'Deposit', '{current_date_str}'),
            (8, 4000, 'EUR', 'Deposit', '{current_date_str}'),
            (9, 3700, 'EUR', 'Deposit', '{current_date_str}'),
            (10, 29500, 'EUR', 'Deposit', '{current_date_str}'); 
        
        INSERT INTO banks_hist (bank_id, internal_liquidity, revenue_fees, update_date) VALUES 
            ('01A', 300000.00, 0, '{current_date_str}'),
            ('02B', 150000.00, 0, '{current_date_str}'),
            ('03C', 250000.00, 0, '{current_date_str}');  
        
        INSERT INTO accounts_hist (account_id, balance, currency, update_date) VALUES
            (1, 1000, 'EUR', '{current_date_str}'),
            (2, 10000, 'EUR', '{current_date_str}'),
            (3, 2000, 'EUR', '{current_date_str}'),
            (4, 150000, 'EUR', '{current_date_str}'),
            (5, 45000, 'EUR', '{current_date_str}'),
            (6, 1500, 'EUR', '{current_date_str}'),
            (7, 350000, 'EUR', '{current_date_str}'),
            (8, 4000, 'EUR', '{current_date_str}'),
            (9, 3700, 'EUR', '{current_date_str}'),
            (10, 29500, 'EUR', '{current_date_str}');
                              
    """)
    
    end_connection(conn)


def latest_bank_economy_record(bank_id, cursor):
    """
        Obtain the last balance registered of the chosen bank
    """
    
    query = f"""
        WITH ranked AS(
            SELECT *, 
            ROW_NUMBER() OVER(PARTITION BY bank_id ORDER BY update_date_timestamp DESC) as rn
            FROM banks_hist
        )
        SELECT *
        FROM ranked
        WHERE rn = 1
        AND bank_id = '{bank_id}'
    """
    
    cursor.execute(query)
    
    return cursor.fetchone()

#---------------------------------------------------------------------------------    

def update_fees(current_date_str):
    conn, cursor = start_connection()
    
    # Obtain information related to the last record for each bank's economy
    query= f"""
        WITH ranked AS (
            SELECT
                bank_id,
                internal_liquidity,
                revenue_fees,
                update_date,
                ROW_NUMBER() OVER (PARTITION BY bank_id ORDER BY update_date_timestamp DESC) AS rn
            FROM banks_hist
        )
        SELECT
            bank_id,
            internal_liquidity,
            revenue_fees,
            update_date
        FROM ranked
        WHERE rn = 1;
    """
    
    cursor.execute(query)
    records = [record for record in cursor]
    
    # Obtain information related to the last record for each account's economy
    query = f"""
        WITH cte_latest_economy AS(
            SELECT 
                bank_id,
                a.account_id,
                balance,
                ROW_NUMBER() OVER(PARTITION BY a.account_id ORDER BY update_date_timestamp DESC) AS rn
            FROM accounts_hist ae
            JOIN accounts a
            ON a.account_id=ae.account_id
        ), cte_sum_economy AS(
            SELECT *
            FROM cte_latest_economy
            WHERE rn=1
        )

        SELECT bank_id, sum(balance)
        FROM cte_sum_economy
        GROUP BY bank_id"""
    
    cursor.execute(query)
    accounts_liquidity = {record[0]:record[1] for record in cursor}
    
    # Create the fees and update the table
    query = "INSERT INTO fees (source_bank_id, destination_bank_id, fixed_fee, percentage_fee, update_date) VALUES"
    
    for r1 in records:
        for r2 in records:
            source_bank_id = r1[0]
            source_liquidity = r1[1]
            source_revenue_fees = r1[2]
            source_acc_liquidity = accounts_liquidity[source_bank_id]
            destination_bank_id = r2[0]
            destination_liquidity = r2[1]
            destination_revenue_fees = r2[2]
            destination_acc_liquidity = accounts_liquidity[destination_bank_id]
            
            base = (destination_liquidity + destination_revenue_fees + destination_acc_liquidity) - (source_liquidity + source_revenue_fees + source_acc_liquidity)
            fixed_fee = base * Decimal("1e-3") * 2/3
            perc_fee = base * Decimal("1e-6")
            
            if fixed_fee < 0:
                fixed_fee = 0
                perc_fee = 0
            
            query += f"\n('{source_bank_id}', '{destination_bank_id}', {fixed_fee}, {perc_fee}, '{current_date_str}'),"
    
    query = query[:-1] + ";"    
    cursor.execute(query)
    
    end_connection(conn)

def execute_scheduled_transactions(current_date_str):
    conn, cursor = start_connection()
    
    # Obtain the scheduled transations to be executed today
    query = f"""
        SELECT *
        FROM scheduled_transactions
        WHERE start_date <= '{current_date_str[:10]}'
        AND end_date >= '{current_date_str[:10]}'
    """
    cursor.execute(query)
    
    scheduled_transactions = [register for register in cursor]
    
    if len(scheduled_transactions) == 0:
        print("\t[N't] There are not scheduled transactions.")
        return
    
    for transaction in scheduled_transactions: # Iterate transactions
        scheduled_transaction_id = transaction[0]
        source_account_id = transaction[1]
        destination_account_id = transaction[2]
        
        # Obtain source dni
        query = f"""
            SELECT dni
            FROM accounts
            WHERE account_id = {source_account_id}
        """
        cursor.execute(query)
        
        source_dni = cursor.fetchone()[0]
        
        # Obtain destination dni
        query = f"""
            SELECT dni
            FROM accounts
            WHERE account_id = {destination_account_id}
        """
        cursor.execute(query)
        
        destination_dni = cursor.fetchone()[0]
        
        # Check if account's status is Active
        query = f"""
            SELECT status
            FROM accounts
            WHERE account_id IN ({source_account_id}, {destination_account_id})
        """
        cursor.execute(query)
        status_acc = [register for register in cursor]
        if status_acc[0][0]!= 'Active' or status_acc[1][0]!= 'Active':
            db_NoSQL.notification_transaction(type="execute_sched", status="failed", reason="unact_acc", time=current_date_str,
                                              dni_source=source_dni, dni_dest=destination_dni, account_source=source_account_id, account_dest=destination_account_id)
            print(f"\t[N] The scheduled transaction ({scheduled_transaction_id}) ({source_account_id} -> {destination_account_id}) has failed due to an Unactive Account.")
            continue 
        
        # If Active:
        amount = transaction[3]
        fee_id = transaction[7]
        source_balance = latest_account_balance(source_account_id, cursor)
        destination_balance = latest_account_balance(destination_account_id, cursor)
        
        # Obtain source bank_id
        query = f"""
            SELECT bank_id
            FROM accounts
            WHERE account_id = {source_account_id}
        """
        cursor.execute(query)
        
        source_bank_id = cursor.fetchone()[0]
        
        # Obtain fees
        query = f"""
            SELECT fixed_fee, percentage_fee
            FROM fees
            WHERE fee_id = {fee_id}
        """
        cursor.execute(query)
        
        record = cursor.fetchone()
        fixed_fee = record[0]
        percentage_fee = record[1]
        
        # Calculate the amount with fees aplied
        total_fee = fixed_fee + amount*percentage_fee
        amount_plus_comm = amount + total_fee
        
        new_source_balance = source_balance - amount_plus_comm
        new_destination_balance = destination_balance + amount
        
        if new_source_balance < 0:
            db_NoSQL.notification_transaction(type="transfer", status="failed", reason="insuf_balance", 
                         amount=float(amount), fee=float(total_fee), time=current_date_str, 
                         dni_source=source_dni, dni_dest=destination_dni, account_source=source_account_id, account_dest=destination_account_id)
            print(f"\t[N] The scheduled transaction ({scheduled_transaction_id}) ({source_account_id} -> {destination_account_id}) has failed due to Insufficient Balance.") 
            continue
        
        # Insert data
        query = f"""            
            INSERT INTO transactions (source_account_id, destination_account_id, amount, type, scheduled_transaction_id, fee_id, time) 
            OUTPUT INSERTED.transaction_id
            VALUES
                    ({source_account_id}, {destination_account_id}, {amount}, 'Scheduled Transfer', {scheduled_transaction_id}, {fee_id}, '{current_date_str}');
        """
        cursor.execute(query)
        transaction_id = cursor.fetchone()[0]
        
        query = f"""
            INSERT INTO accounts_hist (account_id, balance, transaction_id, update_date) VALUES
                ({source_account_id}, {new_source_balance}, {transaction_id}, '{current_date_str}'),
                ({destination_account_id}, {new_destination_balance}, {transaction_id}, '{current_date_str}');
        """
        cursor.execute(query)
        
        if total_fee > 0:
            record_source_bank = latest_bank_economy_record(source_bank_id, cursor)
            query = f"""            
                INSERT INTO banks_hist (bank_id, internal_liquidity, revenue_fees, transaction_id, update_date) VALUES 
                    ('{source_bank_id}', {record_source_bank[2]}, {record_source_bank[3] + total_fee}, {transaction_id}, '{current_date_str}');
            """
            cursor.execute(query)   
        
        db_NoSQL.notification_transaction(type="transfer", status="success", 
                         amount=float(amount), fee=float(total_fee), time=current_date_str, 
                         dni_source=source_dni, dni_dest=destination_dni, account_source=source_account_id, account_dest=destination_account_id)
        
        print(f"\t[N] The scheduled transaction ({scheduled_transaction_id}) ({source_account_id} -> {destination_account_id}) has been succefully executed.")
        
    end_connection(conn)
#---------------------------------------------------------------------------------

def system_processing(current_date_str):
    update_fees(current_date_str)
    execute_scheduled_transactions(current_date_str)
    
#---------------------------------------------------------------------------------

def create_account(dni, current_date_str):
    conn, cursor = start_connection()
    
    # Count the non deleted accounts from the customer
    query = f"""
        SELECT count(*)
        FROM accounts
        WHERE dni = '{dni}'
        AND status <> 'Deleted'
    """
    cursor.execute(query)
    
    if cursor.fetchone()[0] == 5: # If they are 5 cancel the operation
        db_NoSQL.notification_accounts(dni=dni, type="create", status="failed", reason="max_accounts", time=current_date_str)
        print(f"\t[N] USER ({dni}): The creation of the account failed due to reaching the maximum number of accounts.")
        return

    # If they are less than 5:
    # Choose bank
    query = f"""
        SELECT bank_id
        FROM banks
    """
    cursor.execute(query)
    
    records = [record for record in cursor]
    chosen_bank_id = random.choice(records)[0]
    
    # Set initial balance
    initial_balance = int(random.gauss(15000, 15000))

    if initial_balance < 0:
        initial_balance = 0

    # Insert data
    query = f"""
        INSERT INTO accounts (dni, bank_id, status, creation_date) 
        OUTPUT INSERTED.account_id
        VALUES
            ('{dni}', '{chosen_bank_id}', 'Active', '{current_date_str}');   
    """
    cursor.execute(query)
    new_account_id = cursor.fetchone()[0]

    db_NoSQL.notification_accounts(dni=dni, type="create", status="success", account_id=new_account_id, time=current_date_str)
    print(f"\t[N] USER ({dni}): The creation of the account ({new_account_id}) has been successful.")
    
    query = f"""
        INSERT INTO transactions (destination_account_id, amount, currency, type, time) 
        OUTPUT INSERTED.transaction_id
        VALUES
                ({new_account_id}, {initial_balance}, 'EUR', 'Deposit', '{current_date_str}');
    """
    cursor.execute(query)
    transaction_id = cursor.fetchone()[0]
    
    query = f"""
        INSERT INTO accounts_hist (account_id, balance, transaction_id, update_date) VALUES
        ({new_account_id}, {initial_balance}, {transaction_id},'{current_date_str}')
    """
    cursor.execute(query)
    
    
    db_NoSQL.notification_transaction(type="deposit", status="success", 
                         amount=float(initial_balance), time=current_date_str, 
                         dni_dest=dni, account_dest=new_account_id)
    end_connection(conn)
 

#---------------------------------------------------------------------------------

def freeze_unfreeze_account(dni, current_date_str):
    conn, cursor = start_connection()
    
    # Choose non deleted accounts from the customer
    query = f"""
        SELECT account_id, status
        FROM accounts
        WHERE dni = '{dni}'
        AND status <> 'Deleted'
    """
    cursor.execute(query)
    records = [record for record in cursor]
    
    if len(records) == 0:
        print(f"\t[N] USER ({dni}): There are not existing accounts to do the freeze/unfreeze action.")
        return
    
    chosen_account = random.choice(records)
    account_id = chosen_account[0]
    current_status = chosen_account[1]

    # Change account's status
    if current_status == 'Active':
        new_status = 'Freezed'
        db_NoSQL.notification_accounts(dni=dni, type="freeze", status="success", account_id=account_id, time=current_date_str)
    else:
        new_status = 'Active'
        db_NoSQL.notification_accounts(dni=dni, type="unfreeze", status="success", account_id=account_id, time=current_date_str)
    
    query = f"""
        UPDATE accounts
        SET status = '{new_status}'
        WHERE account_id = '{account_id}'
    """
    cursor.execute(query)
    print(f"\t[N] USER ({dni}): The account ({account_id}) has changed it status to ({new_status}) ")
    end_connection(conn)



#---------------------------------------------------------------------------------

def delete_account(dni, current_date_str):
    conn, cursor = start_connection()
    
    # Choose non deleted accounts from the customer
    query = f"""
        SELECT account_id
        FROM accounts
        WHERE dni = '{dni}'
        AND status <> 'Deleted'
    """
    cursor.execute(query)
    
    records = [record for record in cursor]
    
    if len(records) == 0:
        print(f"\t[N] USER ({dni}): There are not existing accounts to do the Delete action.")
        return  
    
    chosen_account_id = random.choice(records)[0]

    # Delete the chosen account
    query = f"""
        UPDATE accounts
        SET status = 'Deleted'
        WHERE account_id = '{chosen_account_id}'
    """
    cursor.execute(query)
    
    
    
    
    
    db_NoSQL.notification_accounts(dni=dni, type="delete", status="success", account_id=chosen_account_id, time=current_date_str)
    print(f"\t[N] USER ({dni}): The account ({chosen_account_id}) has been Deleted.")
    
    
    balance = latest_account_balance(chosen_account_id, cursor)
    
    query = f"""
        INSERT INTO transactions (source_account_id, amount, type, time) 
        OUTPUT INSERTED.transaction_id
        VALUES
            ({chosen_account_id}, {balance}, 'Withdrawal', '{current_date_str}');
        
    """
    cursor.execute(query)
    transaction_id = cursor.fetchone()[0]

    query = f"""
        INSERT INTO accounts_hist (account_id, balance, transaction_id, update_date) VALUES
        ({chosen_account_id}, 0, {transaction_id}, '{current_date_str}');
        
    """
    cursor.execute(query)
    
    db_NoSQL.notification_transaction(type="withdrawal", status="success", 
                         amount=float(balance), time=current_date_str, 
                         dni_source=dni, account_source=chosen_account_id)
    
    
    end_connection(conn)


#---------------------------------------------------------------------------------

def choose_customer_active_account(dni, cursor):  # Auxiliar function
    query = f"""
        SELECT account_id
        FROM accounts
        WHERE dni = '{dni}'
        AND status not in ('Deleted', 'Freezed')
    """
    cursor.execute(query)
    
    records = [record for record in cursor]
    
    if len(records) == 0:
        print(f"\t[N] USER ({dni}): The are not Active accounts to do Operations.")
        return False
        
    chosen_account_id = random.choice(records)[0]
    
    return chosen_account_id


def latest_account_balance(account_id, cursor):   # Auxiliar function
    query = f"""
        SELECT TOP 1 balance
        FROM accounts_hist
        WHERE account_id = '{account_id}'
        ORDER BY update_date_timestamp DESC
    """
    cursor.execute(query)
    
    currency_balance = cursor.fetchone()[0]
    
    return currency_balance
    

def latest_fee(source_bank_id, destination_bank_id, cursor):
    query = f"""
        WITH ranked AS(
            SELECT *, 
            ROW_NUMBER() OVER(PARTITION BY source_bank_id, destination_bank_id ORDER BY update_date DESC) as rn
            FROM fees
        )
        SELECT fee_id, fixed_fee, percentage_fee
        FROM ranked
        WHERE rn = 1
        AND source_bank_id = '{source_bank_id}'
        AND destination_bank_id = '{destination_bank_id}'
    """
    cursor.execute(query)
    
    return cursor.fetchone()


def source_destination_account(dni, cursor):
    """
        Returns information from a source account from the customer and a random account to receive the transaction.
    """
    info = []
    # Account from the customer
    source_account_id = choose_customer_active_account(dni, cursor)
    if source_account_id == False: # If the customer does not have an active account
        return False
    
    
    # Bank related to the account
    query = f"""
        SELECT bank_id
        FROM accounts
        WHERE account_id = '{source_account_id}'
    """
    cursor.execute(query)
    
    source_bank_id = cursor.fetchone()[0]
    
    
    # Destination account
    query = f"""
        SELECT dni, account_id, bank_id
        FROM accounts
        WHERE account_id <> '{source_account_id}'
        AND status not in ('Deleted', 'Freezed')
    """
    cursor.execute(query)
    
    records = [record for record in cursor]
    
    if len(records) == 0: # If there isn't an active account
        print(f"\t[N] USER ({dni}): The are not other Active accounts to do Operations.")
        return False
    
    chosen_destination_account = random.choice(records)
    destination_dni = chosen_destination_account[0]
    destination_account_id = chosen_destination_account[1]
    destination_bank_id = chosen_destination_account[2]
    
    # Fees to apply
    fee_info = latest_fee(source_bank_id, destination_bank_id, cursor)
    fee_id = fee_info[0]
    fixed_fee = fee_info[1]
    percentage_fee = fee_info[2]
    
    return [source_account_id, source_bank_id, 
            destination_dni, destination_account_id, destination_bank_id,
            fee_id, fixed_fee, percentage_fee]
    
def random_amount(fraud = False):
    min_val = 1
    degree = 7

    if fraud:
        if random.random() <= 0.2:
            degree = 8
    return max(min_val, int(random.lognormvariate(degree, 1)))

#---------------------------------------------------------------------------------

def deposit_money(dni, current_date_str):
    conn, cursor = start_connection()
    
    account_id = choose_customer_active_account(dni, cursor)
    
    if account_id == False:
        end_connection(conn)
        return
    
    account_balance = latest_account_balance(account_id, cursor)
    amount = random_amount()
    new_account_balance = account_balance + amount
    
    # Insert data
    query = f"""
        INSERT INTO transactions (destination_account_id, amount, currency, type, time) 
        OUTPUT INSERTED.transaction_id
        VALUES
                ({account_id}, {amount}, 'EUR', 'Deposit', '{current_date_str}');
    """
    cursor.execute(query)
    transaction_id = cursor.fetchone()[0]
    
    query = f"""
        INSERT INTO accounts_hist (account_id, balance, transaction_id, update_date) VALUES
        ({account_id}, {new_account_balance}, {transaction_id},'{current_date_str}')
    """
    cursor.execute(query)

    
    db_NoSQL.notification_transaction(type="deposit", status="success", 
                         amount=float(amount), time=current_date_str, 
                         dni_dest=dni, account_dest=account_id)
    print(f"\t[N] USER ({dni}): The account ({account_id}) has received a deposit of ({amount}) EUR.")
    end_connection(conn)


#---------------------------------------------------------------------------------

def withdrawal_money(dni, current_date_str):
    conn, cursor = start_connection()
    
    account_id = choose_customer_active_account(dni, cursor)
    
    if account_id == False:
        end_connection(conn)
        return
    
    account_balance = latest_account_balance(account_id, cursor)
    amount = random_amount()
    new_account_balance = account_balance - amount
    
    if new_account_balance < 0:
        db_NoSQL.notification_transaction(type="withdrawal", status="failed", reason="insuf_balance", 
                         amount=float(amount), time=current_date_str, 
                         dni_source=dni, account_source=account_id)
        
        print(f"\t[N] USER ({dni}): The account ({account_id}) does not have enought balance to extract ({amount}) EUR.")
        end_connection(conn)
        return
    
    # Insert data
    query = f"""
        INSERT INTO transactions (source_account_id, amount, type, time) 
        OUTPUT INSERTED.transaction_id
        VALUES
            ({account_id}, {amount}, 'Withdrawal', '{current_date_str}');
        
    """
    cursor.execute(query)
    transaction_id = cursor.fetchone()[0]

    query = f"""
        INSERT INTO accounts_hist (account_id, balance, transaction_id, update_date) VALUES
        ({account_id}, {new_account_balance}, {transaction_id}, '{current_date_str}');
        
    """
    cursor.execute(query)
    
    db_NoSQL.notification_transaction(type="withdrawal", status="success", 
                         amount=float(amount), time=current_date_str, 
                         dni_source=dni, account_source=account_id)
    
    print(f"\t[N] USER ({dni}): The account ({account_id}) has received an extraction of ({amount}) EUR.")
    end_connection(conn)

#---------------------------------------------------------------------------------

def transfer_money(dni, current_date_str):
    conn, cursor = start_connection()
    
    source_destination_info = source_destination_account(dni, cursor)

    if source_destination_info == False:
        end_connection(conn)
        return
    
    source_account_id = source_destination_info[0]
    source_bank_id = source_destination_info[1]
    destination_dni = source_destination_info[2]
    destination_account_id = source_destination_info[3]
    destination_bank_id = source_destination_info[4]
    fee_id = source_destination_info[5] 
    fixed_fee = source_destination_info[6]
    percentage_fee = source_destination_info[7]
    
    # Calculation of currency
    source_balance = latest_account_balance(source_account_id, cursor)
    destination_balance = latest_account_balance(destination_account_id, cursor)

    amount = random_amount(fraud=True)
    total_fee = fixed_fee + amount*percentage_fee
    amount_plus_comm = amount + total_fee
    
    new_source_balance = source_balance - amount_plus_comm
    new_destination_balance = destination_balance + amount
    
    if new_source_balance < 0:
        db_NoSQL.notification_transaction(type="transfer", status="failed", reason="insuf_balance", 
                         amount=float(amount), fee=float(total_fee), time=current_date_str, 
                         dni_source=dni, dni_dest=destination_dni, account_source=source_account_id, account_dest=destination_account_id)
        print(f"\t[N] USER ({dni}): The account ({source_account_id}) does not have enought balance to extract ({amount}) EUR.")
        return
    
    # Insert data
    query = f"""    
        INSERT INTO transactions (source_account_id, destination_account_id, amount, type, fee_id, time) 
        OUTPUT INSERTED.transaction_id
        VALUES
            ({source_account_id}, {destination_account_id}, {amount}, 'Transfer', {fee_id}, '{current_date_str}');
    """
    cursor.execute(query)
    transaction_id = cursor.fetchone()[0]
    
    query = f"""
        INSERT INTO accounts_hist (account_id, balance, transaction_id, update_date) VALUES
            ({source_account_id}, {new_source_balance}, {transaction_id},'{current_date_str}'),
            ({destination_account_id}, {new_destination_balance}, {transaction_id}, '{current_date_str}');
    """
    cursor.execute(query)
    
    if total_fee > 0:
        record_source_bank = latest_bank_economy_record(source_bank_id, cursor)
        query = f"""            
            INSERT INTO banks_hist (bank_id, internal_liquidity, revenue_fees, transaction_id, update_date) VALUES 
                ('{source_bank_id}', {record_source_bank[2]}, {record_source_bank[3] + total_fee}, {transaction_id}, '{current_date_str}');
        """
        cursor.execute(query)
    
    db_NoSQL.notification_transaction(type="transfer", status="success", 
                         amount=float(amount), fee=float(total_fee), time=current_date_str, 
                         dni_source=dni, dni_dest=destination_dni, account_source=source_account_id, account_dest=destination_account_id)
    
    print(f"\t[N] USER ({dni}): The transaction of ({amount}) EUR has been done from account ({source_account_id}) to account ({destination_account_id}).")

    end_connection(conn)
    
    conn, cursor = start_connection()
    db_NoSQL.check_fraud(transaction_id, cursor)
    end_connection(conn)
#---------------------------------------------------------------------------------

def create_scheduled_transaction(dni, current_date_tick, FINAL_DATE):
    conn, cursor = start_connection()
    
    source_destination_info = source_destination_account(dni, cursor)

    if source_destination_info == False:
        end_connection(conn)
        return
    
    source_account_id = source_destination_info[0]
    destination_dni = source_destination_info[2]
    destination_account_id = source_destination_info[3]
    fee_id = source_destination_info[5]
    
    amount = random_amount()
    
    start_date = current_date_tick.date() + timedelta(days=random.randint(0,(FINAL_DATE-current_date_tick).days))
    end_date = start_date + timedelta(days=random.randint(0,(FINAL_DATE.date()-start_date).days))
    start_date = start_date.strftime("%Y-%m-%d")
    end_date = end_date.strftime("%Y-%m-%d")

    # Insert data
    query = f"""            
            INSERT INTO scheduled_transactions (source_account_id, destination_account_id, amount, start_date, end_date, fee_id) 
            OUTPUT INSERTED.scheduled_transaction_id
            VALUES 
                ('{source_account_id}', {destination_account_id}, {amount}, '{start_date}', '{end_date}', {fee_id});
        """
    cursor.execute(query)
    scheduled_transaction_id = cursor.fetchone()[0]
    
    db_NoSQL.notification_transaction(type="create_sched", status="success",
                         amount=float(amount), time=current_date_tick.strftime("%Y-%m-%d %H:%M"), 
                         dni_source=dni, dni_dest=destination_dni, account_source=source_account_id, account_dest=destination_account_id, 
                         sched_start_date=start_date, sched_end_date=end_date)
        
    print(f"\t[N] USER ({dni}): The scheduled transaction ({scheduled_transaction_id}) of ({amount}) EUR " +
          f"from account ({source_account_id}) to account ({destination_account_id}) " + 
          f"has been created starting at ({start_date}) ending at ({end_date}).")

    end_connection(conn)
    

    
    
