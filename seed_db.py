import sqlite3
import time

DB_FILE = "bank_ledger.db"

def seed_database():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()

    print("🧹 Clearing old ledger data...")
    cursor.execute("DELETE FROM transactions")
    cursor.execute("DELETE FROM accounts")

    # Set a base time for yesterday so the timestamps look realistic
    base_time = int(time.time()) - 86400 

    print("👤 Provisioning Account Nodes...")
    # Schema: (account_no, risk_status, account_status, txn_count, running_mean, running_m2)
    accounts = [
        # Normal User (Pre-trained for Z-Score testing)
        (1001, 'LOW', 'ACTIVE', 5, 50.0, 0.0),
        
        # Ring for Feature 2 (Circular Laundering)
        (2001, 'HIGH', 'ACTIVE', 0, 0.0, 0.0),
        (2002, 'HIGH', 'ACTIVE', 0, 0.0, 0.0),
        (2003, 'HIGH', 'ACTIVE', 0, 0.0, 0.0),
        
        # Feature 5 (Proximity Penalty: 3001 is suspended, 3002 is too close to it)
        (3001, 'HIGH', 'SUSPENDED', 0, 0.0, 0.0),
        (3002, 'LOW', 'ACTIVE', 0, 0.0, 0.0),
        
        # Feature 3 (Layering: Source -> Mule -> Target)
        (4001, 'HIGH', 'ACTIVE', 0, 0.0, 0.0),
        (4002, 'MEDIUM', 'ACTIVE', 0, 0.0, 0.0),
        (4003, 'LOW', 'ACTIVE', 0, 0.0, 0.0),
        
        # Feature 1 (Smurfing: 5001 sends rapid bursts to 5002)
        (5001, 'MEDIUM', 'ACTIVE', 0, 0.0, 0.0),
        (5002, 'LOW', 'ACTIVE', 0, 0.0, 0.0)
    ]
    cursor.executemany("INSERT INTO accounts VALUES (?, ?, ?, ?, ?, ?)", accounts)

    print("💸 Injecting Fraudulent Transaction Edges...")
    # Schema: (tx_id, src, dest, amount, timestamp)
    transactions = [
        # --- Baseline Normal History for 1001 ---
        (1, 1001, 2002, 50.0, base_time + 1000),
        (2, 1001, 2003, 50.0, base_time + 2000),
        (3, 1001, 4003, 50.0, base_time + 3000),
        (4, 1001, 3002, 50.0, base_time + 4000),
        (5, 1001, 5002, 50.0, base_time + 5000),

        # --- Feature 2: Circular Ring (2001 -> 2002 -> 2003 -> 2001) ---
        (6, 2001, 2002, 15000.0, base_time + 6000),
        (7, 2002, 2003, 15000.0, base_time + 6100),
        (8, 2003, 2001, 15000.0, base_time + 6200),

        # --- Feature 5: Proximity (3002 transacts directly with suspended 3001) ---
        (9, 3002, 3001, 500.0, base_time + 7000),

        # --- Feature 3: Temporal Layering (Rapid movement across chain) ---
        (10, 4001, 4002, 25000.0, base_time + 8000),
        (11, 4002, 4003, 24900.0, base_time + 8200), # 200 seconds later

        # --- Feature 1: Smurfing (Under $10k in a tight window) ---
        (12, 5001, 5002, 3300.0, base_time + 9000),
        (13, 5001, 5002, 3300.0, base_time + 9010),
        (14, 5001, 5002, 3350.0, base_time + 9020) # Total: $9950 inside 20 seconds
    ]
    cursor.executemany("INSERT INTO transactions VALUES (?, ?, ?, ?, ?)", transactions)

    conn.commit()
    conn.close()
    print("✅ Database successfully seeded! Boot up your Streamlit app.")

if __name__ == "__main__":
    seed_database()