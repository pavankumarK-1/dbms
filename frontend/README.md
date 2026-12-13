# BANKCORE Frontend — Modern Banking Management Portal

A modern, responsive React Single-Page Application (SPA) designed for bank branch operations, customer self-service, inter-account funds transfer, and staff audit monitoring.

---

## 1. Key Architectural Features

1. **Customer Portal & Live Ledger:**
   - Real-time customer profile selector with BCNF-compliant address representation.
   - Account balance cards showing available funds (`INR`), account type (`SAVINGS` / `CHECKING`), and operational state (`ACTIVE`).
   - Double-entry ledger statement table tracking timestamp, UUID transaction reference, credit/debit leg type, and live running balance snapshots.
   - Direct cash deposit and withdrawal actions with modal confirmation.

2. **ACID Inter-Account Transfer Engine:**
   - Double-entry fund transfer interface with source and destination account selectors.
   - Client-side auto-generated UUIDv4 **Idempotency Key** (`TRF-CLI-...`) preventing network retry double-debits.
   - Real-time client balance checks and server-side row-level pessimistic locking (`SELECT ... FOR UPDATE`).
   - Deadlock-free execution with deterministic locking order.

3. **Loan Application & Real-Time EMI Amortization:**
   - Dynamic EMI calculator computing monthly installments using standard reducing-balance math:
     $$EMI = P \cdot r \cdot \frac{(1+r)^n}{(1+r)^n - 1}$$
   - Direct loan submission with automatic balance credit on approval and disbursement.

4. **Staff Audit Trail & Executive Dashboard (SOX & ISO 27001 Compliant):**
   - High-level KPIs: Total Bank Deposits, Active Account Count, Total Active Loans, and Ledger Transaction Volume.
   - Immutable audit trail table showing actor, action, affected entity, entity UUID, and client IP address.

---

## 2. Running Options

### Option A: Out-of-the-Box with FastAPI (Recommended, Zero Node Setup)
The React application is mounted directly into FastAPI! You don't need to install Node or npm.

```powershell
# From D:\DBMS\backend
d:\DBMS\backend\.venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```
Then simply open your browser and navigate to:
- **Banking Portal:** [http://localhost:8000/portal](http://localhost:8000/portal)
- **API Swagger Documentation:** [http://localhost:8000/docs](http://localhost:8000/docs)

---

### Option B: Running with Vite Dev Server (If Node.js is installed)
If you have Node.js installed on your machine and want live React hot-module reloading:

```powershell
cd D:\DBMS\frontend
npm install
npm run dev
```
The Vite server starts on `http://localhost:3000` with requests to `/api` automatically proxied to FastAPI on port 8000.
