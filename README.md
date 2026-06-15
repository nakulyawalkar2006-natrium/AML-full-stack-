# 🛡️ Institutional Anti-Money Laundering (AML) Engine

A high-performance hybrid C++/Python microservice designed for real-time transaction monitoring, anomaly detection, and fraud ring identification. 

This project leverages the raw computational speed of C++ for complex graph traversals and mathematical calculations, integrated seamlessly into a Python/Streamlit interactive dashboard via `pybind11`.

---

## ✨ Core Features & Threat Scanners

1. **Smurfing Monitor (Structuring Detection)**
   - Monitors accounts for rapid, successive transactions that fall just below the legal reporting threshold (e.g., $10,000).
   - Utilizes a temporal sliding window to aggregate transaction volumes and flag structuring attempts.

2. **Circular Laundering Loops (Round-Tripping)**
   - Executes a global Depth-First Search (DFS) sweep across the transaction graph.
   - Identifies closed loops where funds are routed through multiple intermediary accounts before returning to the origin node.

3. **Temporal Layering Tracer**
   - Implements Breadth-First Search (BFS) to track the rapid movement of funds across a chain of accounts (Source -> Mule -> Target).
   - Flags unbroken temporal chains based on strict time-delta constraints.

4. **Microsecond Z-Score Anomaly Detection**
   - Calculates statistical anomalies in real-time as transactions occur.
   - Employs **Welford's Online Algorithm** to maintain running means and variance (`running_m2`) with minimal memory overhead, triggering alerts for massive standard deviation spikes.

5. **Proximity Risk Factor**
   - Assesses the "guilt by association" risk of an account.
   - Calculates a cumulative penalty score using bounded BFS based on topological distance to known `SUSPENDED` or high-risk entities.

---

## 🛠️ Tech Stack

* **Core Engine:** C++17 (Graph Data Structures, Welford's Algorithm, DFS/BFS)
* **Bindings:** `pybind11` (Bridges C++ logic to Python)
* **Frontend:** Streamlit (Real-time reactive dashboard)
* **Database:** SQLite (Persistent ledger storage)

---

## 📂 Project Structure

```text
├── bankGraph.h / .cpp    # Core C++ Bank Graph & Account tracking
├── fraudEngine.h / .cpp  # C++ implementation of fraud detection algorithms
├── types.h               # Shared C++ structs and enums
├── py_wrapper.cpp        # Pybind11 wrapper exposing C++ classes to Python
├── app.py                # Streamlit UI dashboard and SQLite integration
├── seed_db.py            # Utility script to pre-populate DB with test scenarios
└── bank_ledger.db        # SQLite database (Generated at runtime)
