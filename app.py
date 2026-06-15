import streamlit as st
import sqlite3
import time

# Attempt to load the compiled pybind11 C++ module
try:
    import aml_engine
except ImportError:
    st.error("❌ Shared library 'aml_engine' not found! Please run the compile command first.")
    st.stop()

# ------------------------------------------------------------------------
# 1. DATABASE & INITIALIZATION UTILITIES
# ------------------------------------------------------------------------
DB_FILE = "bank_ledger.db"

def init_sqlite_db():
    """Creates the necessary tables if they do not exist."""
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS accounts (
        account_no INTEGER PRIMARY KEY,
        risk_status TEXT DEFAULT 'LOW',
        account_status TEXT DEFAULT 'ACTIVE',
        txn_count INTEGER DEFAULT 0,
        running_mean REAL DEFAULT 0.0,
        running_m2 REAL DEFAULT 0.0
    )""")
    
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS transactions (
        transaction_id INTEGER PRIMARY KEY,
        source_id INTEGER,
        destination_id INTEGER,
        amount REAL,
        timestamp INTEGER,
        FOREIGN KEY(source_id) REFERENCES accounts(account_no),
        FOREIGN KEY(destination_id) REFERENCES accounts(account_no)
    )""")
    conn.commit()
    conn.close()

def sync_db_to_cpp_graph():
    """Reads SQLite historical data to rebuild the C++ Graph in RAM."""
    cpp_graph = aml_engine.BankGraph()
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    # 1. Rebuild basic Accounts (Keep them ACTIVE by default so historical edges can form)
    cursor.execute("SELECT account_no, risk_status FROM accounts")
    for row in cursor.fetchall():
        acc_no, risk_str = row
        risk_enum = getattr(aml_engine.RISKTIER, risk_str, aml_engine.RISKTIER.LOW)
        cpp_graph.addAccount(acc_no, risk_enum)

    # 2. Replay all historical transactions
    # Replaying them through the C++ engine automatically recalculates 
    # the Welford running_mean and txn_count on the fly!
    cursor.execute("SELECT transaction_id, source_id, destination_id, amount, timestamp FROM transactions ORDER BY timestamp ASC")
    for row in cursor.fetchall():
        tx_id, src, dest, amount, ts = row
        cpp_graph.insertTransaction(tx_id, src, dest, amount, ts)
        
    # 3. Apply the final account statuses (SUSPENDED/CLOSED) AFTER edges are linked
    cursor.execute("SELECT account_no, account_status FROM accounts")
    for row in cursor.fetchall():
        acc_no, status_str = row
        status_enum = getattr(aml_engine.AccountStatus, status_str, aml_engine.AccountStatus.ACTIVE)
        cpp_graph.updateAccountStatus(acc_no, status_enum)

    conn.close()
    return cpp_graph

# Session state initialization to prevent resetting the graph on every button click
if "initialized" not in st.session_state:
    init_sqlite_db()
    st.session_state.graph = sync_db_to_cpp_graph()
    st.session_state.initialized = True

graph = st.session_state.graph

# ------------------------------------------------------------------------
# 2. UI DASHBOARD LAYOUT
# ------------------------------------------------------------------------
st.set_page_config(page_title="High-Performance AML Engine", layout="wide")
st.title("🛡️ Institutional Anti-Money Laundering (AML) Engine")
st.markdown("---")

col_left, col_right = st.columns([1, 2])

# ------------------------------------------------------------------------
# 3. LEFT COLUMN: CORE LEDGER OPERATIONS
# ------------------------------------------------------------------------
with col_left:
    st.header("🏢 Ledger Operations")
    
    # Account Management
    with st.expander("👤 Register / Modify Account", expanded=True):
        new_acc_no = st.number_input("Account Number", min_value=1, step=1, value=1001)
        risk_tier = st.selectbox("Risk Classification", ["LOW", "MEDIUM", "HIGH"])
        status_tier = st.selectbox("Account Status", ["ACTIVE", "SUSPENDED", "CLOSED"])
        
        if st.button("Apply Configuration"):
            # Update Database
            conn = sqlite3.connect(DB_FILE)
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO accounts (account_no, risk_status, account_status) 
                VALUES (?, ?, ?) 
                ON CONFLICT(account_no) DO UPDATE SET 
                    risk_status=excluded.risk_status,
                    account_status=excluded.account_status
            """, (new_acc_no, risk_tier, status_tier))
            conn.commit()
            conn.close()
            
            # Update C++ Engine
            risk_enum = getattr(aml_engine.RISKTIER, risk_tier)
            status_enum = getattr(aml_engine.AccountStatus, status_tier)
            
            # Using your exact C++ method spelling: accountExits
            if not graph.accountExits(new_acc_no):
                graph.addAccount(new_acc_no, risk_enum)
            graph.updateAccountStatus(new_acc_no, status_enum)
            
            st.success(f"✅ Account #{new_acc_no} synchronized!")

    # Wire Transfers
    with st.expander("💸 Process Wire Transfer", expanded=True):
        src_id = st.number_input("Source Account", min_value=1, step=1, value=1001, key="tx_src")
        dest_id = st.number_input("Destination Account", min_value=1, step=1, value=2002, key="tx_dest")
        amount = st.number_input("Transfer Value ($)", min_value=0.01, step=10.0, value=50.0)
        
        if st.button("Execute Transaction"):
            # Validation using your C++ methods
            if not graph.accountExits(src_id) or not graph.accountExits(dest_id):
                st.error("❌ Transmission Fault: Account does not exist.")
            elif not graph.canTransact(src_id) or not graph.canTransact(dest_id):
                st.error("🚨 Blocked: Source or Destination is SUSPENDED or CLOSED.")
            else:
                tx_id = int(time.time() * 1000) 
                ts = int(time.time())
                
                # Calculate Z-Score prior to inserting
                z_score = aml_engine.FraudEngine.calculateAndUpdateZScore(src_id, graph, amount)
                
                # Insert into C++ Graph
                graph.insertTransaction(tx_id, src_id, dest_id, amount, ts)
                
                # Fetch updated Welford metrics from C++ to save to DB
                account_node = graph.getAccount(src_id)
                
                # Save to Database
                conn = sqlite3.connect(DB_FILE)
                cursor = conn.cursor()
                cursor.execute("INSERT INTO transactions VALUES (?, ?, ?, ?, ?)", (tx_id, src_id, dest_id, amount, ts))
                cursor.execute("""
                    UPDATE accounts SET txn_count=?, running_mean=?, running_m2=? WHERE account_no=?
                """, (account_node.txn_count, account_node.running_mean, account_node.running_m2, src_id))
                conn.commit()
                conn.close()
                
                st.success(f"💸 Transfer Executed! Tx ID: {tx_id}")
                
                st.metric(label="Z-Score Deviation", value=f"{z_score:.2f}")
                if z_score > 3.0:
                    st.warning("⚠️ High Anomaly Triggered! Amount deviates sharply from historical baseline.")

# ------------------------------------------------------------------------
# 4. RIGHT COLUMN: THREAT SCANNERS & OVERVIEW
# ------------------------------------------------------------------------
with col_right:
    st.header("📊 Microsecond Analytics")
    
    tab_overview, tab_scanners = st.tabs(["📋 Ledger Overview", "🔎 Threat Scanners"])
    
    with tab_overview:
        conn = sqlite3.connect(DB_FILE)
        import pandas as pd
        
        st.subheader("Active Nodes")
        df_acc = pd.read_sql_query("SELECT account_no, risk_status, account_status, txn_count, running_mean FROM accounts", conn)
        st.dataframe(df_acc, use_container_width=True)
        
        st.subheader("Transaction History")
        df_tx = pd.read_sql_query("SELECT * FROM transactions ORDER BY timestamp DESC LIMIT 15", conn)
        st.dataframe(df_tx, use_container_width=True)
        conn.close()

    with tab_scanners:
        scan_col1, scan_col2 = st.columns(2)
        
        with scan_col1:
            st.markdown("#### **Smurfing Monitor**")
            smurf_acc = st.number_input("Account No", min_value=1, value=1001, key="smurf_id")
            smurf_thresh = st.number_input("Threshold ($)", value=10000.0)
            smurf_win = st.number_input("Window (Secs)", value=300)
            if st.button("Run Smurfing Scan"):
                if graph.accountExits(smurf_acc):
                    flagged = aml_engine.FraudEngine.detectSmurfing(smurf_acc, graph, smurf_thresh, smurf_win)
                    if flagged: st.error(f"🚨 ALERT: Smurfing tactics detected on Account #{smurf_acc}!")
                    else: st.success("✅ Profile baseline stable.")
                else: st.info("Account not found.")

            st.markdown("---")
            st.markdown("#### **Layering Tracer**")
            lay_src = st.number_input("Source Node", min_value=1, value=4001)
            lay_dest = st.number_input("Target Node", min_value=1, value=4003)
            lay_delta = st.number_input("Max Gap (Secs)", value=7200)
            if st.button("Trace Pathways"):
                if graph.accountExits(lay_src) and graph.accountExits(lay_dest):
                    flagged = aml_engine.FraudEngine.detectLayeringPath(lay_src, lay_dest, graph, lay_delta)
                    if flagged: st.error("🚨 ALERT: Unbroken layering chain detected!")
                    else: st.success("✅ No sequential temporal paths found.")
                else: st.info("Verify entry IDs.")

        with scan_col2:
            st.markdown("#### **Circular Laundering Loops**")
            if st.button("Execute Global DFS Sweep"):
                loops = aml_engine.FraudEngine.detectCircularLaundering(graph)
                if loops:
                    st.error(f"🚨 Found {len(loops)} circular round-tripping structures!")
                    for path in loops:
                        st.code(" -> ".join(map(str, path)))
                else:
                    st.success("✅ Network topology clean.")

            st.markdown("---")
            st.markdown("#### **Proximity Risk Factor**")
            prox_acc = st.number_input("Audit Account No", min_value=1, value=1001, key="prox_id")
            if st.button("Calculate Proximity Penalty"):
                if graph.accountExits(prox_acc):
                    penalty = aml_engine.FraudEngine.calculateProximityRisk(prox_acc, graph)
                    if penalty > 0: st.warning(f"⚠️ Proximity Penalty: {penalty:.2f} (Linked to Suspended hubs!)")
                    else: st.success("✅ Risk score stable.")
                else: st.info("Account not found.")