from pymongo import MongoClient
import copy
from datetime import datetime, time, timedelta
import random 
    
def conn_db():
    
    global client, db
    # Conectar con MongoDB local
    client = MongoClient("mongodb://localhost:27017/")
    
    # Base de datos
    db = client["TFM-DB"]
    
    return db


#def bank_info_initialization(db):
def bank_info_initialization():
    bank_01A_info = {
        "bank_id": "01A",
        "name": "Pro Bank",
        "branches": [
            {
                "city": "Barcelona",
                "employees": 190
            },
            {
                "city": "Madrid",
                "employees": 150   
            }
        ],
        "headquarters_community": "Barcelona",
        "email": "bank_bank@gmail.com",
        "phone": 700000001,
        "founded_date": "09/06/1964"   
    }
    
    bank_02B_info = {
        "bank_id":"02B",
        "name": "Wild Bank",
        "branches": [
            {
                "city": "Barcelona",
                "employees": 90
            },
            {
                "city": "Sevilla",
                "employees": 30   
            },
            {
                "city": "Madrid",
                "employees": 80   
            }
        ],
        "headquarters_community": "Madrid",
        "email": "wild_bank@gmail.com",
        "phone": 700000002,
        "founded_date": "09/06/1978"   
    }
    
    bank_03C_info = {
        "bank_id":"03C",
        "name": "Your Bank",
        "branches": [
            {
                "city": "Barcelona",
                "employees": 300
            }
        ],
        "headquarters_community": "Barcelona",
        "email": "your_bank@gmail.com",
        "phone": 700000003,
        "founded_date": "09/06/1930"   
    }    
    
    bank_info = [bank_01A_info, bank_02B_info, bank_03C_info]
    db["banks_info"].insert_many(bank_info)

#def fraud_conditions_initialization(db):
def fraud_conditions_initialization():
    risks = []
    
    risk = {
        "factor": "High Amount Once",
        "threshold": 5000,
        "weight": 4    
    }
    risks.append(risk)
    
    risk = {
        "factor": "High Amount Month",
        "threshold_days": 30,
        "threshold_amount": 10000,
        "weight": 4
    }
    risks.append(risk)
    
    risk = {
        "factor": "Night Activity",
        "start_hour": 23,
        "end_hour": 6,
        "weight": 1   
    }
    risks.append(risk)
    
    risk = {
        "factor": "New Destination Account",
        "weight": 2 
    }
    risks.append(risk)
    
    risk = {
        "factor": "Same Customer Account",
        "weight": 2 
    }
    risks.append(risk)

    db["fraud_conditions"].insert_many(risks)





def system_initialization():
    conn_db()
    
    # Reset Database
    db["banks_info"].drop()
    db["fraud_conditions"].drop()
    db["login_events"].drop()
    db["notifications"].drop()
    db["frauds"].drop()

    # Initialize info
    #bank_info_initialization(db)
    #fraud_conditions_initialization(db)
    bank_info_initialization()
    fraud_conditions_initialization()


def notification_accounts(dni, type, status, time, reason=None, account_id=None):
    #db = conn_db()
    
    # Set notification id code
    notification = type + "-" + status
    if reason: notification += "-" + reason
    
    #  Initialize record with common data
    record = {
                "dni": dni,
                "type": type,
                "status": status,
                "time": time,
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M")
            }
    
    # Add specific data to the record
    match notification:
        case "create-failed-max_accounts":
            record.update({
                "reason": reason,
                "message": f"To: USER {dni}"+
                            f"\nA new account can not be created. Reached maximum number of accounts."
            })
        case "create-success":
            record.update({
                "account_id": account_id,
                "message": f"To: USER {dni}"+
                            f"\nThe account [ID: {account_id}] has been successfully created."
            })
        case "unfreeze-success":
            record.update({
                "account_id": account_id,
                "message": f"To: USER {dni}"+
                            f"\nThe account [ID: {account_id}] has been successfully activated."
            })
        case "freeze-success":
            record.update({
                "account_id": account_id,
                "message": f"To: USER {dni}"+
                            f"\nThe account [ID: {account_id}] has been successfully freezed."
            })
        case "delete-success":
            record.update({
                "account_id": account_id,
                "message": f"To: USER {dni}"+
                            f"\nThe account [ID: {account_id}] has been successfully deleted."
            })
    
    db["notifications"].insert_one(record)



def notification_transaction(time, type, status, reason=None, amount=0, fee=0,
                                dni_source=None, dni_dest=None, account_source=None, account_dest=None,
                                sched_start_date=None, sched_end_date=None):
    #db = conn_db()
    records = []
    
    # Set notification id code
    notification = type + "-" + status
    if reason: notification += "-" + reason
    
    # Initialize record with common data
    record = {
                "type": type,
                "status": status,
                "time": time,
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M")
            }
    
    # Add specific data to the record
    match notification:
        case "deposit-success":
            record.update({
                "dni": dni_dest,
                "data": {
                    "dni_dest": dni_dest,
                    "account_dest": account_dest,
                    "amount": amount,
                },
                "message": f"To: USER {dni_dest}"+
                            f"\nThe account [ID: {account_dest}] has received a deposit of {amount} EUR."
                            f"\n\nTransaction information:" +
                            f"\n\tDeposit amount: {amount} EUR." 
            })
            records.append(record)
        
        case "withdrawal-failed-insuf_balance":
            record.update({
                "dni": dni_source,
                "reason": reason,
                "data": {
                    "dni_source": dni_source,
                    "account_source": account_source,
                    "amount": amount,
                },
                "message": f"To: USER {dni_source}"+
                            f"\nThe withdrawal of {amount} EUR can not be made from the account [ID: {account_source}] due to Insufficient Balance." +
                            f"\n\nTransaction information:" +
                            f"\n\tWithdrawal amount: {amount} EUR."                
            })
            records.append(record)
        
        case "withdrawal-success":
            record.update({
                "dni": dni_source,
                "data": {
                    "dni_source": dni_source,
                    "account_source": account_source,
                    "amount": amount,
                    "fee": fee
                },
                "message": f"To: USER {dni_source}"+
                            f"\nThe withdrawal of {amount} EUR has been made from the account [ID: {account_source}]."
                            f"\n\nTransaction information:" +
                            f"\n\tWithdrawal amount: {amount} EUR."  
            })
            records.append(record)  
            
        case "transfer-failed-insuf_balance":
            record.update({
                "dni": dni_source,
                "reason": reason,
                "data": {
                    "dni_source": dni_source,
                    "account_source": account_source,
                    "dni_dest": dni_dest,
                    "account_dest": account_dest,
                    "amount": amount,
                    "fee": fee
                },
                "message": f"To: USER {dni_source}"+
                            f"\nThe transfer of {amount} EUR from the account [ID: {account_source}] to the account [ID: {account_dest}] can not be made due to Insufficient Balance." +
                            f"\n\nTransaction information:" +
                            f"\n\tWithdrawal amount: {amount} EUR." +
                            f"\n\tApplied fee: {fee} EUR." +
                            f"\n\tWithdrawal total amount: {amount+fee} EUR."
            })
            records.append(record)
            
        case "transfer-success":
            record.update({
                "dni": dni_source,
                "data": {
                    "dni_source": dni_source,
                    "account_source": account_source,
                    "dni_dest": dni_dest,
                    "account_dest": account_dest,
                    "amount": amount,
                    "fee": fee
                },
                "message": f"To: USER {dni_source}"+
                            f"\nThe transfer of {amount} EUR from the account [ID: {account_source}] to the account [ID: {account_dest}] has been successful." +
                            f"\n\nTransaction information:" +
                            f"\n\tWithdrawal amount: {amount} EUR." +
                            f"\n\tApplied fee: {fee} EUR." +
                            f"\n\tWithdrawal total amount: {amount+fee} EUR."
            })
            records.append(record)
            
            record = copy.deepcopy(record)
            record.update({
                "dni": dni_dest,
                "data": {
                    "dni_source": dni_source,
                    "account_source": account_source,
                    "dni_dest": dni_dest,
                    "account_dest": account_dest,
                    "amount": amount,
                    "fee": fee
                },
                "message": f"To: USER {dni_dest}"+
                            f"\n The account [ID: {account_dest}] has received a deposit of {amount} EUR from the account [ID: {account_source}]." +
                            f"\n\nTransaction information:" +
                            f"\n\tDeposit amount: {amount} EUR."
            })
            records.append(record)
            
        case "create_sched-success":
            record.update({
                "dni": dni_source,
                "data": {
                    "dni_source": dni_source,
                    "account_source": account_source,
                    "dni_dest": dni_dest,
                    "account_dest": account_dest,
                    "amount": amount,
                    "start_date": sched_start_date,
                    "end_date": sched_end_date
                },
                "message": f"To: USER {dni_source}"+
                            f"\nA scheduled transaction of {amount} EUR has been set from the account [ID: {account_source}] to the account [ID: {account_dest}]." +
                            f"\n\nScheduled transaction information:" +
                            f"\n\tTransfer amount: {amount} EUR." +
                            f"\n\tStart date: {sched_start_date} EUR." +
                            f"\n\tEnd date: {sched_end_date} EUR."          
            })
            records.append(record)
            
            record = copy.deepcopy(record)
            record.update({
                "dni": dni_dest,
                "data": {
                    "dni_source": dni_source,
                    "account_source": account_source,
                    "dni_dest": dni_dest,
                    "account_dest": account_dest,
                    "amount": amount,
                    "sched_start_date": sched_start_date,
                    "sched_end_date": sched_end_date
                },
                "message": f"To: USER {dni_dest}"+
                            f"\nA scheduled transaction of {amount} EUR has been set from the account [ID: {account_source}] to the account [ID: {account_dest}]." +
                            f"\n\nScheduled transaction information:" +
                            f"\n\tTransfer amount: {amount} EUR." +
                            f"\n\tStart date: {sched_start_date} EUR." +
                            f"\n\tEnd date: {sched_end_date} EUR."  
            })
            records.append(record)
        
        case "execute_sched-failed-unact_acc":
            record.update({
                "dni": dni_source,
                "reason": reason,
                "data": {
                    "dni_source": dni_source,
                    "account_source": account_source,
                    "dni_dest": dni_dest,
                    "account_dest": account_dest,
                },
                "message": f"To: USER {dni_source}"+
                            f"\nThe scheduled transaction from the account [ID: {account_source}] to the account [ID: {account_dest}] has failed due to an Unactive Account."
            })
            records.append(record)
            
            record = copy.deepcopy(record)
            record.update({
                "dni": dni_dest,
                "data": {
                    "dni_source": dni_source,
                    "account_source": account_source,
                    "dni_dest": dni_dest,
                    "account_dest": account_dest,
                },
                "message": f"To: USER {dni_dest}"+
                            f"\nThe scheduled transaction from the account [ID: {account_source}] to the account [ID: {account_dest}] has failed due to an Unactive Account."
            })
            records.append(record)        
    
    db["notifications"].insert_many(records)
        
    


def register_login(dni, time):
    #db = conn_db()
        
    # Authentication method
    methods = []
    method1 = random.choice(["password", "face scan", "fingerprint", "verification code"])
    methods.append(method1)
    method2 = random.choice(["password", "face scan", "fingerprint", "verification code", None])
    if method2==None or method1==method2:
        aut_type = "single"

    else:
        aut_type = "multiple"
        methods.append(method2)
        
    # Device
    device_type = random.choice(["Mobile", "Computer"])
    device_os = random.choice(["Android", "Apple", "iOS"])   
    
    # Insert data
    record = {
                "dni": dni,
                "time": time,
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M"),
                "authentication_method":
                    {
                        "type": aut_type,
                        "methods": methods    
                    },
                "device":
                    {
                        "type": device_type,
                        "os": device_os    
                    },
                "network":
                    {
                        "ip_address": "X.X.X.X",
                        "country": "ES",
                        "vpn_detected": False
                    }
                    
            }
    db["login_events"].insert_one(record)
 
  
def check_fraud(transaction_id, cursor):
    #db = conn_db()
    risk = 0
    conditions = []
    
    # Transaction's information
    query = f"""
        SELECT *
        FROM transactions
        WHERE transaction_id={transaction_id}
    """
    cursor.execute(query)
    
    record = cursor.fetchone()
    
    source_account_id = record[1]
    destination_account_id = record[2]
    amount = record[3]
    date_str = record[8]
    date = datetime.strptime(date_str, "%Y-%m-%d %H:%M")
    
    # Initialize the record with common data
    doc = {
        "transaction_id": transaction_id,
        "amount": float(amount),
        "date_str": date_str,
        "source_account_id": source_account_id,
        "destination_account_id": destination_account_id
    }
    
    # High Amount Once
    condition = db["fraud_conditions"].find_one({"factor": "High Amount Once"})
    if amount >= condition["threshold"]:
        risk += condition["weight"]
        conditions.append(condition["factor"])
    
    
    # High Amount Month
    condition = db["fraud_conditions"].find_one({"factor": "High Amount Month"})
    thrd_date = date - timedelta(hours=condition["threshold_days"])
    thrd_date_str = thrd_date.strftime("%Y-%m-%d %H:%M")
    
    # Check for transactions done the same month
    query = f"""
        SELECT sum(amount)
        FROM transactions
        WHERE time>= '{thrd_date_str}'
        AND source_account_id = {source_account_id}
        AND destination_account_id = {destination_account_id}
        AND type = 'Transfer' 
    """
    cursor.execute(query)
    
    total_amount = cursor.fetchone()[0]

    if total_amount >= condition["threshold_amount"]:
        risk += condition["weight"]
        conditions.append(condition["factor"])
    
    # Night Activity
    condition = db["fraud_conditions"].find_one({"factor": "Night Activity"})
    if date.time() < time(condition["end_hour"], 0) or time(condition["start_hour"], 0) < date.time():
        risk += condition["weight"]
        conditions.append(condition["factor"])
    
    # New Destination Account
    condition = db["fraud_conditions"].find_one({"factor": "New Destination Account"})
    
    # Check for transactions with same source and destination id
    query = f"""
        SELECT count(*)
        FROM transactions
        WHERE source_account_id = {source_account_id}
        AND destination_account_id = {destination_account_id}
        AND type = 'Transfer' 
    """
    cursor.execute(query)
    
    count = cursor.fetchone()[0]
    
    if count==1:
        risk += condition["weight"]
        conditions.append(condition["factor"])
        
    # Same Customer Account
    condition = db["fraud_conditions"].find_one({"factor": "Same Customer Account"})
    
    # Check for same source and destination dni
    query = f"""
        SELECT a_s.dni, a_d.dni
        FROM transactions t
        JOIN accounts a_s
        ON t.source_account_id=a_s.account_id
        JOIN accounts a_d
        ON t.destination_account_id=a_d.account_id
        WHERE transaction_id = {transaction_id}
    """
    cursor.execute(query)
    
    record = cursor.fetchone()
    source_dni = record[0]
    dest_dni = record[1]
    
    if source_dni == dest_dni:
        risk += condition["weight"]
        conditions.append(condition["factor"])
    
    doc["risk"] = risk
    doc["conditions"] = conditions
    
    print(f"\t\t [F] Amount: {doc['amount']}, Transaction ID: {doc['transaction_id']}, Risk: {doc['risk']} , conditions: {doc['conditions']}")
    db["frauds"].insert_one(doc)