import threading
import time
import random
from datetime import datetime, timedelta
import Functions_Database_SQL as db_SQL
import Functions_Database_MongoDB as db_NoSQL
import Functions_Reports as report

def thread_system():
    print("[SYSTEM] Initializing...")
    db_SQL.system_initialization(current_date_str) # Inizialization of the system
    print("[SYSTEM] Ready.")
    
    while current_date < FINAL_DATE:
        print("[SYSTEM] Processing daily system...")
        db_SQL.system_processing(current_date_str)
        print("[SYSTEM] System processed...")
        
        time_event.set() # Start timer
        system_event.clear() # End the processing
        system_event.wait()  # Waiting to process the system
    
    time.sleep(1)    
    print("[SYSTEM] Creating report...")
    report.create_reports(INITIAL_DATE, FINAL_DATE) # Create reports


def thread_time():    
    
    global current_date, current_date_str
    
    print("[TIME] OK.")

    while current_date < FINAL_DATE:
        
        print(f"\n[TIME] Date: {current_date_str}")
        time_event.wait() # Waiting start the timer
        customer_event.set() # Activate clients
        
        for i in range(24*DIV_TIME-1): # Timer
            time.sleep(SEC_DAYS/(24*DIV_TIME))
            current_date += timedelta(minutes=60/DIV_TIME)
            current_date_str = current_date.strftime("%Y-%m-%d %H:%M")
        
        customer_event.clear() # Stop clients
        time_event.clear() # Stop time
        time.sleep(1) # Waiting to end the daily operations
        current_date += timedelta(minutes=60/DIV_TIME)   # Start next day
        current_date_str = current_date.strftime("%Y-%m-%d %H:%M")
        system_event.set() # Start daily system actualization
    
    current_date -= timedelta(minutes=60/DIV_TIME) # Adjust final time
    current_date_str = current_date.strftime("%Y-%m-%d %H:%M")
    customer_event.set() # End clients
    time.sleep(1)
    system_event.set() # End system
    print(f"[TIME] Ended. Date: {current_date_str}.")


def thread_customer(dni):

    print(f"[CUSTOMER {dni}] OK.")

    while current_date < FINAL_DATE:
        
        time.sleep(random.random()*6*1/24) # Random wait
        customer_event.wait()  # Waiting for the day to start
        time.sleep(random.random()*3*1/24) # Random wait
        
        # Login registration
        if current_date.strftime("%H:%M") != "23:45" or (current_date.strftime("%H:%M") == "23:45" and random.random() < 0.3):
            db_NoSQL.register_login(dni, current_date_str)

        # Decision tree    
        operation = random.random()
        if operation < 0.01:  # Manage account (1%)
            if operation < 0.01*0.35: # Create account (35%)
                print(f"[CUSTOMER {dni} DATE {current_date_str}] Create account")
                db_SQL.create_account(dni, current_date_str)
            elif operation < 0.01*(0.35+0.5): # Change status account (freeze/unfreeze) (50%)
                print(f"[CUSTOMER {dni} DATE {current_date_str}] Freeze/Unfreeze account")
                db_SQL.freeze_unfreeze_account(dni, current_date_str)
            else: # Delete account (15%)
                print(f"[CUSTOMER {dni} DATE {current_date_str}] Delete account")
                db_SQL.delete_account(dni, current_date_str)
            
        elif operation < (0.01+0.64): # Operate (64%)
            if operation < 0.01+0.64*0.3: # Deposit (30%)
                print(f"[CUSTOMER {dni} DATE {current_date_str}] Operate - Transacción - Deposit")
                db_SQL.deposit_money(dni, current_date_str)
            elif operation < 0.01+0.64*(0.3+0.3): # Extract (30%)
                print(f"[CUSTOMER {dni} DATE {current_date_str}] Operate - Transacción - Extraction")
                db_SQL.withdrawal_money(dni, current_date_str)
            elif operation < 0.01+0.64*(0.3+0.3+0.35): # Move (35%)
                print(f"[CUSTOMER {dni} DATE {current_date_str}] Operate - Transacción - Transfer")
                db_SQL.transfer_money(dni, current_date_str)
            else: # Scheduled transaction (5%)
                print(f"[CUSTOMER {dni} DATE {current_date_str}] Operate - Scheduled transaction - Create")
                db_SQL.create_scheduled_transaction(dni, current_date, FINAL_DATE)
        else: # Nothing (35%)
            print(f"[CUSTOMER {dni} DATE {current_date_str}] Does Nothing")
    
    print(f"\n[CUSTOMER {dni}] Ending simulation.")
  
        
def simulation():
    
    # Coordination events
    global system_event, time_event, customer_event, time_lock
    
    system_event = threading.Event()
    time_event = threading.Event()
    customer_event = threading.Event()
    time_lock = threading.Lock()

    system_event.set()
    time_event.clear()
    customer_event.clear()

    # Simulation time
    global INITIAL_DATE, FINAL_DATE, current_date, current_date_str, DIV_TIME, SEC_DAYS
    
    INITIAL_DATE = datetime(2026, 1, 1, 0, 0, 0)
    FINAL_DATE = datetime(2026, 3, 31, 23, 45, 0)
    current_date = INITIAL_DATE
    current_date_str = current_date.strftime("%Y-%m-%d %H:%M")
    DIV_TIME = 4 # How a simulated hour is segmented
    SEC_DAYS = 1 # How much seconds a simulated day lasts
    
    
    # System
    t_sistema = threading.Thread(target=thread_system)
    t_sistema.start()

    # Time
    t_tiempo = threading.Thread(target=thread_time)
    t_tiempo.start()

    # Customers
    threads_customers = []
    dni_customers = ['10000001A', '10000002B', '10000003C', '10000004D', '10000005E',
                    '10000006F', '10000007G', '10000008H', '10000009I','10000010J']

    for dni in dni_customers:
        t = threading.Thread(target=thread_customer, args=(dni,))
        threads_customers.append(t)
        t.start()

    # Waiting the threads
    for t in threads_customers:
        t.join()
    t_tiempo.join()
    t_sistema.join()
    
    print("SIMULATION COMPLETED.")
    