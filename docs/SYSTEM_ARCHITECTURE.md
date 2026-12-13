# BANKCORE — System Architecture & Design Specification

## 1. Architectural Patterns

BANKCORE implements a **Layered Domain Architecture** (also known as N-Tier Architecture) coupled with the **Repository & Unit of Work Pattern**. This guarantees strict separation of concerns, testability, and adherence to SOLID engineering principles.

```mermaid
flowchart TD
    Client["React 18 Single-Page Application (Frontend)"]
    
    subgraph FastAPI_Backend ["FastAPI Application Server"]
        Router["API Router Layer (FastAPI Controllers)"]
        Deps["Dependency Injection & RBAC (api/deps.py)"]
        Service["Domain Service Layer (Business Logic & Concurrency)"]
        Repo["Repository Layer (Data Access Abstraction)"]
    end
    
    subgraph Database_Tier ["PostgreSQL 19 Engine"]
        Engine["SQLAlchemy 2.x Session Pool (pg8000 Pure-Python Driver)"]
        PG["PostgreSQL 19 Database (banking_management_db)"]
        Tables[("10 Relational Tables + 48 DB Constraints")]
        Views[("Analytical & Materialized Views")]
        Procs[("PL/pgSQL Stored Procedures")]
    end

    Client -->|HTTP / JSON REST API| Router
    Router --> Deps
    Router --> Service
    Service --> Repo
    Repo --> Engine
    Engine --> PG
    PG --> Tables
    PG --> Views
    PG --> Procs
```

---

## 2. Layer Responsibilities

### Layer 1: Presentation (React 18 SPA)
- Built with React 18, Tailwind CSS, and Lucide Icons.
- Mounted natively by FastAPI at `/portal` and `/dashboard` (and available as standalone Vite project in `frontend/`).
- Handles user interaction, client-side input formatting, asynchronous REST communication, and instant feedback toasts.

### Layer 2: API & Dependency Injection (`app/api/`)
- Manages HTTP routing, request deserialization, status codes, and response serialization via Pydantic v2 schemas.
- Injects database sessions (`get_db`) per request with automated cleanup.
- Enforces Role-Based Access Control via the `RequireRole` dependency, validating bearer JWT tokens before route execution.

### Layer 3: Domain Service Layer (`app/services/`)
- Contains 100% of the business logic.
- Enforces banking invariants: sufficient funds verification, minimum loan balances, age limits, and double-entry transaction integrity.
- Coordinates database transactions (`session.commit()` and `session.rollback()`).

### Layer 4: Repository Layer (`app/repositories/`)
- Encapsulates database queries using SQLAlchemy 2.0 type-safe expressions (`select()`, `update()`, `insert()`).
- Decouples services from raw SQL details, making business logic easily mockable in unit tests.

### Layer 5: Database Engine (PostgreSQL 19)
- Stores all data in BCNF-normalized tables.
- Enforces low-level schema integrity: Foreign Keys with explicit `ON DELETE` rules, `CHECK` constraints, unique indexes, and deterministic row locking.

---

## 3. Concurrency Control & ACID Guarantees

```mermaid
sequenceDiagram
    autonumber
    actor Alice as Client A (Transfer Out)
    actor Bob as Client B (Transfer In)
    participant FastAPI as Transfer Service
    participant DB as PostgreSQL 19 Engine
    
    Alice->>FastAPI: Transfer ₹1,000 (Src: Acct 1, Dst: Acct 2)
    FastAPI->>FastAPI: Sort UUIDs: Lock Acct 1, then Acct 2
    FastAPI->>DB: BEGIN TRANSACTION (Read Committed)
    FastAPI->>DB: SELECT * FROM accounts WHERE id = 1 FOR UPDATE
    DB-->>FastAPI: Acct 1 Row Locked (Exclusive)
    FastAPI->>DB: SELECT * FROM accounts WHERE id = 2 FOR UPDATE
    DB-->>FastAPI: Acct 2 Row Locked (Exclusive)
    FastAPI->>FastAPI: Validate balance (₹5,000 >= ₹1,000)
    FastAPI->>DB: UPDATE accounts SET balance = balance - 1000 WHERE id = 1
    FastAPI->>DB: UPDATE accounts SET balance = balance + 1000 WHERE id = 2
    FastAPI->>DB: INSERT INTO transfers (COMPLETED)
    FastAPI->>DB: INSERT INTO transactions (TRANSFER_DEBIT)
    FastAPI->>DB: INSERT INTO transactions (TRANSFER_CREDIT)
    FastAPI->>DB: COMMIT
    DB-->>FastAPI: Transaction Committed, Locks Released
    FastAPI-->>Alice: HTTP 201 Created (Transfer Success)
```

### Deterministic Deadlock Prevention
Deadlocks occur when two processes attempt to lock resources in opposite order:
- Process 1 locks Account A, waits for Account B.
- Process 2 locks Account B, waits for Account A.

BANKCORE implements deterministic locking order:
$$\text{Lock Order} = \min(\text{UUID}_A, \text{UUID}_B) \longrightarrow \max(\text{UUID}_A, \text{UUID}_B)$$
Because all concurrent transactions acquire row locks in this identical numerical order, cyclic dependency is mathematically impossible, eliminating deadlocks.
