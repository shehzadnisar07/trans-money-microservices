# TransMoney — Complete Technical Architecture & System Specification 💸

> **Comprehensive A-to-Z Engineering Documentation, System Architecture, UML Diagrams, ERD Schemas, State Machines, API Contracts, and Deployment Guide.**

---

## Table of Contents

1. [Executive Overview & Business Domain](#1-executive-overview--business-domain)
2. [Technology Stack & Architecture Matrix](#2-technology-stack--architecture-matrix)
3. [High-Level System Architecture (C4 Container Diagram)](#3-high-level-system-architecture)
4. [System Flow Diagrams (Mermaid)](#4-system-flow-diagrams)
   - [4.1 End-to-End Money Transfer Flowchart](#41-end-to-end-money-transfer-flowchart)
   - [4.2 Detailed Transfer Sequence Diagram](#42-detailed-transfer-sequence-diagram)
   - [4.3 Compensating Transaction (Saga Rollback Flow)](#43-compensating-transaction-saga-rollback-flow)
5. [UML Diagrams](#5-uml-diagrams)
   - [5.1 Microservices Component Diagram](#51-microservices-component-diagram)
   - [5.2 Transaction State Machine Diagram](#52-transaction-state-machine-diagram)
   - [5.3 Domain Class Diagram](#53-domain-class-diagram)
6. [Database ERD (Entity Relationship Diagrams) & Storage Schemas](#6-database-erd--storage-schemas)
   - [6.1 Relational Database ERD (MySQL)](#61-relational-database-erd-mysql)
   - [6.2 Redis In-Memory Data Structures](#62-redis-in-memory-data-structures)
   - [6.3 Apache Kafka Topic Schemas](#63-apache-kafka-topic-schemas)
7. [Complete Project Folder & Directory Structure](#7-complete-project-folder--directory-structure)
8. [Detailed Microservices Breakdown](#8-detailed-microservices-breakdown)
9. [REST API Contract & Endpoints Reference](#9-rest-api-contract--endpoints-reference)
10. [Security, Concurrency & Data Integrity](#10-security-concurrency--data-integrity)
11. [Deployment Guide (Vercel + Oracle Cloud Free Tier)](#11-deployment-guide)
12. [Technical Interview Preparation Guide & FAQs](#12-technical-interview-preparation-guide--faqs)

---

## 1. Executive Overview & Business Domain

**TransMoney** is a distributed, event-driven digital banking and wallet microservices platform simulating enterprise retail banking operations. It is architected to handle user identity verification, real-time ledger accounting, peer-to-peer (P2P) fund transfers, asynchronous fraud heuristic scoring, time-sensitive OTP step-up verification, and multi-channel notification dispatch.

### Core Architectural Challenges Solved
1. **Decoupling Read & Write Operations:** Traditional monolithic banking architectures bottleneck when high-frequency read requests (balance queries, account status) compete for database locks with compute-heavy transactional write requests (fraud scoring, ledger debits, audit publishing).
2. **Double-Spending Prevention:** Eliminates race conditions in balance mutations using **Pessimistic Database Row Locking (`PESSIMISTIC_WRITE`)**.
3. **Idempotency Guarantees:** Protects the system from duplicate fund deductions resulting from network timeouts or user retry clicks via unique UUID idempotency keys.
4. **Asynchronous Event Processing:** Utilizes **Apache Kafka** to isolate customer transfer acknowledgment from background fraud analysis, achieving sub-second API response times.
5. **Compensating Transactions (Saga Pattern):** Automatically triggers ledger credit rollbacks if post-debit fraud detection checks fail.

---

## 2. Technology Stack & Architecture Matrix

| Layer | Technologies | Role / Responsibility |
| :--- | :--- | :--- |
| **Frontend Client** | React 19, TypeScript, Vite, TailwindCSS, Zustand | Modern Single-Page Application (SPA) with responsive dashboards, real-time state, and transfer modals. |
| **API Gateway** | Spring Cloud Gateway, Spring WebFlux, Netty | Ingress reverse proxy, token-bucket rate limiting, JWT validation, dynamic route forwarding. |
| **Backend Services** | Java 21, Spring Boot 4.x, Spring Data JPA, Spring Security | 5 domain microservices implementing business logic, persistence, and event processing. |
| **Message Broker** | Apache Kafka 7.5, Zookeeper | Distributed event streaming platform for pub/sub message queues. |
| **In-Memory Cache** | Redis 7.0 | Ephemeral storage for OTP tokens (5 min TTL), request rate limiting, and velocity tracking. |
| **Databases** | MySQL 8.0 (Database-per-service pattern) | Isolated relational schemas: `banking` (auth), `account_db`, and `transaction_db`. |
| **Containerization** | Docker, Docker Compose | Multi-container local orchestration and cloud deployment. |

---

## 3. High-Level System Architecture

The following C4 container diagram visualizes the overall boundary between client applications, edge routing, backend microservices, distributed caches, event brokers, and isolated databases:

```mermaid
graph TD
    Client["React 19 Frontend (Vercel Edge CDN)"]
    Gateway["API Gateway :8080 (Spring Cloud Gateway)"]
    
    subgraph Data Stores
        Redis[("Redis 7.0 (OTP & Rate Limiting)")]
        Kafka[("Apache Kafka 7.5 (Event Bus)")]
        AuthDB[("MySQL: banking (Auth DB)")]
        AccountDB[("MySQL: account_db")]
        TxDB[("MySQL: transaction_db")]
    end

    subgraph Microservices Cluster
        AuthSvc["Auth Service :8086"]
        AccountSvc["Account Service :8081"]
        TxSvc["Transaction Service :8082"]
        FraudSvc["Fraud Detection Service :8084"]
        NotifSvc["Notification Service :8085"]
    end

    Client -->|HTTPS REST| Gateway
    Gateway -->|Rate Limit & Route| Redis
    Gateway -->|/api/v1/auth/**| AuthSvc
    Gateway -->|/api/v1/accounts/**| AccountSvc
    Gateway -->|/api/v1/transactions/**| TxSvc

    AuthSvc --> AuthDB
    AccountSvc --> AccountDB
    TxSvc --> TxDB
    TxSvc -->|Cache OTP / Idempotency| Redis

    TxSvc -->|Internal Feign Call: Deduct| AccountSvc
    TxSvc -->|Publish: transaction.created| Kafka
    Kafka -->|Consume: transaction.created| FraudSvc
    Kafka -->|Consume: transaction.created| NotifSvc
    FraudSvc -->|Query Sender Velocity| Redis
    FraudSvc -.->|Compensating Credit if Fraud| AccountSvc
```

---

## 4. System Flow Diagrams

### 4.1 End-to-End Money Transfer Flowchart

This flowchart outlines the complete path of a money transfer request, detailing decisions for idempotency checks, pessimistic locking, OTP validation, Kafka event emission, and fraud checks:

```mermaid
flowchart TD
    A([User Submits Transfer Request]) --> B[API Gateway: Validate JWT & Rate Limit]
    B -->|Passed| C[Transaction Service: Ingestion]
    B -->|Failed| B1[Return 401 / 429 Error]
    
    C --> D{Check Idempotency-Key in Redis/DB}
    D -->|Key Exists| E[Return Cached Transaction Response]
    D -->|New Key| F[Account Service: Lock Sender Row SELECT FOR UPDATE]
    
    F --> G{Is Balance Sufficient?}
    G -->|No| H[Record Failed Transaction & Return 400 Insufficient Funds]
    G -->|Yes| I[Deduct Sender Balance & Save DebitOperation]
    
    I --> J{Transfer Amount > OTP Threshold?}
    J -->|Yes| K[Generate 6-digit OTP -> Store in Redis TTL 5 min]
    K --> L[Return Status: WAITING_FOR_OTP]
    L --> M[User Submits OTP]
    M --> N{Verify OTP against Redis}
    N -->|Invalid / Expired| O[Fail Transfer -> Compensating Credit to Sender]
    N -->|Valid| P[Update Status to PENDING]
    
    J -->|No| P
    P --> Q[Publish transaction.created Event to Kafka]
    Q --> R[Return 202 Accepted to Client]
    
    subgraph Asynchronous Pipeline
        Q -.-> S[Fraud Detection Service: Consume Event]
        S --> T{Velocity & Heuristic Checks Passed?}
        T -->|Flagged as Fraud| U[Publish Compensating Reversal Event]
        U --> V[Account Service: Refund Sender Balance]
        U --> W[Update Transaction Status to REVERSED]
        
        T -->|Clean| X[Account Service: Credit Beneficiary Account]
        X --> Y[Update Transaction Status to SETTLED]
        
        Q -.-> Z[Notification Service: Consume Event & Dispatch Alert]
    end
```

---

### 4.2 Detailed Transfer Sequence Diagram

```mermaid
sequenceDiagram
    autonumber
    actor User as Customer / Web UI
    participant GW as API Gateway (:8080)
    participant TS as Transaction Service (:8082)
    participant AS as Account Service (:8081)
    participant RD as Redis 7.0
    participant KF as Apache Kafka
    participant FS as Fraud Detection (:8084)
    participant NS as Notification Service (:8085)

    User->>GW: POST /api/v1/transactions/transfer [Bearer JWT, Idempotency-Key]
    GW->>GW: Verify JWT & Token-Bucket Rate Limit
    GW->>TS: Forward Transfer Request

    TS->>RD: Check Idempotency-Key
    RD-->>TS: Key not found (First Attempt)

    TS->>AS: POST /internal/accounts/{sender}/deduct [X-Internal-Token]
    Note over AS: SELECT * FROM accounts WHERE id=? FOR UPDATE
    AS->>AS: Deduct Sender Balance & Save DebitOperation
    AS-->>TS: Debit Successful (200 OK)

    TS->>RD: Save OTP: "otp:tx-9921" = "584912" (TTL 300s)
    TS-->>GW: Return 202 Accepted [status: WAITING_OTP]
    GW-->>User: 202 Accepted [status: WAITING_OTP]

    User->>GW: POST /api/v1/transactions/tx-9921/verify-otp {"otp": "584912"}
    GW->>TS: Forward Verify Request
    TS->>RD: GET & Delete "otp:tx-9921"
    RD-->>TS: OTP Matches

    TS->>KF: Publish "transaction.created" event
    TS-->>User: 200 OK [status: PROCESSING]

    par Kafka Broadcast
        KF->>FS: Consume "transaction.created"
        FS->>RD: Check sliding window velocity
        FS->>FS: Score: Clean Transaction
        FS->>AS: POST /internal/accounts/{receiver}/credit
        AS-->>FS: Beneficiary Balance Credited
    and
        KF->>NS: Consume "transaction.created"
        NS->>NS: Format & Dispatch Notification (Email/SMS)
    end
```

---

### 4.3 Compensating Transaction (Saga Rollback Flow)

In distributed financial architectures without 2-phase distributed commit (XA), consistency is maintained through Saga compensations:

```mermaid
flowchart LR
    subgraph Forward Transaction
        Step1[1. Sender Balance Debited] --> Step2[2. Kafka Event Published]
    end
    
    subgraph Failure Trigger
        Step2 --> Step3{Fraud Detection Rejects Transfer}
    end

    subgraph Compensating Action
        Step3 -->|High Risk Detected| Step4[Publish transaction.failed Event]
        Step4 --> Step5[Account Service Consumes Reversal]
        Step5 --> Step6[Atomic Credit Refund to Sender Account]
        Step6 --> Step7[Mark Transaction as REVERSED]
    end
```

---

## 5. UML Diagrams

### 5.1 Microservices Component Diagram

```mermaid
graph TD
    subgraph Edge Layer
        ViteClient["Frontend Client (React 19 + TypeScript)"]
        APIGateway["Spring Cloud Gateway (:8080)"]
    end

    subgraph Service Mesh
        AuthSvc["Auth Service (:8086)"]
        AcctSvc["Account Service (:8081)"]
        TxSvc["Transaction Service (:8082)"]
        FraudSvc["Fraud Detection Service (:8084)"]
        NotifSvc["Notification Service (:8085)"]
    end

    subgraph Shared Middleware & Infrastructure
        RedisCache["Redis (OTP, Rate Limiting, Idempotency)"]
        KafkaBroker["Kafka Broker (Topics: banking.transactions, banking.fraud)"]
        DB_Auth[("MySQL: banking")]
        DB_Acct[("MySQL: account_db")]
        DB_Tx[("MySQL: transaction_db")]
    end

    ViteClient -->|HTTP/REST| APIGateway
    APIGateway -->|Route /auth| AuthSvc
    APIGateway -->|Route /accounts| AcctSvc
    APIGateway -->|Route /transactions| TxSvc
    APIGateway -->|RateLimit Filter| RedisCache

    AuthSvc --> DB_Auth
    AcctSvc --> DB_Acct
    TxSvc --> DB_Tx
    TxSvc --> RedisCache

    TxSvc -->|HTTP Feign| AcctSvc
    TxSvc -->|Produce Events| KafkaBroker
    KafkaBroker -->|Consume Events| FraudSvc
    KafkaBroker -->|Consume Events| NotifSvc
    FraudSvc -->|HTTP Feign / Refund| AcctSvc
```

---

### 5.2 Transaction State Machine Diagram

```mermaid
stateDiagram-v2
    [*] --> INITIATED : Client submits POST /transfer
    INITIATED --> WAITING_OTP : Amount exceeds threshold (OTP required)
    INITIATED --> PENDING : Within safe threshold (Direct processing)
    
    WAITING_OTP --> OTP_VERIFIED : Correct OTP supplied within 5 min TTL
    WAITING_OTP --> FAILED : OTP expired or 3 failed attempts
    
    OTP_VERIFIED --> PENDING : Ready for Kafka event publication
    PENDING --> FRAUD_ANALYSIS : Consumed by Fraud Service
    
    FRAUD_ANALYSIS --> SETTLED : Risk heuristics clean & Beneficiary credited
    FRAUD_ANALYSIS --> REVERSED : Risk threshold breached -> Compensating credit applied
    
    SETTLED --> [*]
    FAILED --> [*]
    REVERSED --> [*]
```

---

### 5.3 Domain Class Diagram

```mermaid
classDiagram
    class User {
        +Long id
        +String email
        +String passwordHash
        +Role role
        +Boolean enabled
        +String accountNumber
    }

    class Account {
        +String id (UUID)
        +String accountNumber
        +String accountHolderName
        +String email
        +String phone
        +AccountType accountType
        +AccountStatus accountStatus
        +BigDecimal balance
        +BigDecimal dailyTransactionLimit
        +LocalDateTime createdAt
        +LocalDateTime updatedAt
    }

    class DebitOperation {
        +String id (UUID)
        +String operationId
        +String accountNumber
        +BigDecimal amount
        +LocalDateTime createdAt
    }

    class Transaction {
        +String id (UUID)
        +String senderAccountNumber
        +String receiverAccountNumber
        +BigDecimal amount
        +TransactionType type
        +TransactionStatus status
        +String description
        +String failureReason
        +String referenceNumber
        +LocalDateTime createdAt
        +LocalDateTime completedAt
    }

    class IdempotencyRecord {
        +Long id
        +String userEmail
        +String idempotencyKey
        +String reqHash
        +String transactionId
        +String status
        +LocalDateTime createdAt
        +LocalDateTime updatedAt
    }

    User "1" --> "1" Account : owns
    Account "1" --> "0..*" DebitOperation : tracks debits
    Account "1" --> "0..*" Transaction : sends or receives
    Transaction "1" --> "0..1" IdempotencyRecord : idempotency mapping
```

---

## 6. Database ERD & Storage Schemas

### 6.1 Relational Database ERD (MySQL)

TransMoney enforces the **Database-per-Service** design. Below is the structural schema across the three independent database instances:

```mermaid
erDiagram
    %% Auth Service Database: banking
    USERS {
        BIGINT id PK "AUTO_INCREMENT"
        VARCHAR(255) email UK "Not Null, Unique Login"
        VARCHAR(255) password_hash "Not Null, BCrypt Encrypted"
        VARCHAR(50) role "USER, ADMIN"
        BOOLEAN enabled "Default true"
        VARCHAR(50) account_number UK "Linked Banking Account"
    }

    %% Account Service Database: account_db
    ACCOUNTS {
        VARCHAR(36) id PK "UUID"
        VARCHAR(50) account_number UK "Unique Account Identifier"
        VARCHAR(255) account_holder_name "Customer Full Name"
        VARCHAR(255) email "Not Null"
        VARCHAR(50) phone "Not Null"
        VARCHAR(50) account_type "SAVINGS, CHECKING"
        VARCHAR(50) account_status "ACTIVE, BLOCKED, FROZEN"
        DECIMAL(15_2) balance "Pessimistic Write Locked"
        DECIMAL(15_2) daily_transaction_limit "Daily Threshold"
        DATETIME created_at "Creation Timestamp"
        DATETIME updated_at "Last Mutation Timestamp"
    }

    DEBIT_OPERATIONS {
        VARCHAR(36) id PK "UUID"
        VARCHAR(255) operation_id UK "Unique Transfer Operation Id"
        VARCHAR(50) account_number "Sender Account"
        DECIMAL(15_2) amount "Debited Amount"
        DATETIME created_at "Execution Timestamp"
    }

    %% Transaction Service Database: transaction_db
    TRANSACTIONS {
        VARCHAR(36) id PK "UUID"
        VARCHAR(50) sender_account_number "Not Null"
        VARCHAR(50) receiver_account_number "Not Null"
        DECIMAL(15_2) amount "Transfer Amount"
        VARCHAR(50) type "TRANSFER, DEPOSIT, WITHDRAWAL"
        VARCHAR(50) status "INITIATED, PENDING, SETTLED, REVERSED, FAILED"
        VARCHAR(255) description "User Memo"
        VARCHAR(255) failure_reason "Nullable Error Log"
        VARCHAR(100) reference_number "Banking Reference Number"
        DATETIME created_at "Timestamp"
        DATETIME completed_at "Settlement Timestamp"
    }

    IDEMPOTENCY_RECORDS {
        BIGINT id PK "AUTO_INCREMENT"
        VARCHAR(255) user_email "Customer Email"
        VARCHAR(255) idempotency_key "Client Request Key"
        VARCHAR(255) request_hash "SHA-256 Request Payload Fingerprint"
        VARCHAR(36) transaction_id "Associated Transaction UUID"
        VARCHAR(50) status "PROCESSING, COMPLETED, FAILED"
        DATETIME created_at "Created Timestamp"
        DATETIME updated_at "Updated Timestamp"
    }

    USERS ||--|| ACCOUNTS : "1-to-1 Logical Domain Reference"
    ACCOUNTS ||--o{ DEBIT_OPERATIONS : "audit trails"
    ACCOUNTS ||--o{ TRANSACTIONS : "participates in"
    TRANSACTIONS ||--o| IDEMPOTENCY_RECORDS : "guarantees uniqueness"
```

---

### 6.2 Redis In-Memory Data Structures

| Key Pattern | Redis Type | TTL | Purpose |
| :--- | :--- | :--- | :--- |
| `otp:{transactionId}` | String | 300 seconds (5 min) | Secure 6-digit OTP code for step-up verification. |
| `idempotency:{key}` | String | 86400 seconds (24 hrs) | Cached response payload to prevent double debit execution. |
| `request_rate_limiter.{ip}` | Token Bucket Hash | N/A | Dynamic token bucket enforcing 10 req/s with burst of 20. |
| `fraud:velocity:{accNum}` | Sorted Set (ZSET) | 60 seconds | Rolling 1-minute transaction count for velocity fraud heuristics. |

---

### 6.3 Apache Kafka Topic Schemas

#### Topic: `banking.transactions` (Key: `senderAccountNumber`)
```json
{
  "eventId": "e9b4d8c2-39c4-4bf6-90b9-123456789abc",
  "transactionId": "tx-99214-a9c1",
  "senderAccountNumber": "TM-10029481",
  "receiverAccountNumber": "TM-88492019",
  "amount": 2500.00,
  "currency": "USD",
  "timestamp": "2026-11-04T23:30:00Z",
  "status": "PENDING"
}
```

#### Topic: `banking.fraud` (Key: `transactionId`)
```json
{
  "eventId": "f7a1c3d5-11e2-4aa8-b992-987654321def",
  "transactionId": "tx-99214-a9c1",
  "riskScore": 87,
  "decision": "REJECT",
  "reasons": [
    "VELOCITY_LIMIT_EXCEEDED: 6 transfers within 60 seconds",
    "BALANCE_DRAIN_ALERT: Transfer exceeds 90% of available balance"
  ],
  "timestamp": "2026-11-04T23:30:01Z"
}
```

---

## 7. Complete Project Folder & Directory Structure

```plaintext
transmoney-microservice/
├── .env.example                               # Unified environment template
├── .gitignore                                 # Git ignore patterns
├── README.md                                  # Primary repository overview
├── docs.md                                    # This complete specification document
│
├── docs/                                      # Project documentation & scripts
│   ├── generate_pdf.py                        # ReportLab PDF generator script
│   └── TransMoney_Complete_Project_Specification.pdf # Generated PDF manual
│
├── frontend/                                  # React 19 Client SPA
│   ├── public/                                # Public static assets
│   ├── src/
│   │   ├── api/                               # Axios HTTP client & API bindings
│   │   │   ├── client.ts                      # Axios instance with JWT interceptors
│   │   │   ├── authApi.ts                     # Login & Registration endpoints
│   │   │   └── transactionApi.ts              # Transfer & History endpoints
│   │   ├── features/                          # Domain feature modules
│   │   │   ├── auth/                          # LoginPage, RegisterPage
│   │   │   ├── dashboard/                     # Account summary, balance widgets
│   │   │   ├── transfers/                     # TransferPage (Send money form)
│   │   │   ├── transactions/                  # OTPVerificationPage, HistoryPage
│   │   │   ├── notifications/                 # NotificationsPage
│   │   │   └── profile/                       # ProfilePage
│   │   ├── store/                             # Zustand global state (useAuthStore.ts)
│   │   ├── types/                             # TypeScript interfaces (auth.ts, transaction.ts)
│   │   └── utils/                             # JWT decoders, UUID generators
│   ├── vercel.json                            # Vercel SPA routing rewrite config
│   ├── package.json                           # Frontend NPM dependencies
│   ├── tailwind.config.js                     # TailwindCSS layout & theme configuration
│   └── vite.config.ts                         # Vite build configuration
│
└── backend/                                   # Spring Boot Microservices
    ├── docker-compose.yml                     # MySQL, Redis, Zookeeper, Kafka orchestration
    ├── start-services.sh                      # 1-command startup script for all 6 services
    ├── stop-services.sh                       # 1-command shutdown script
    │
    ├── api-gateway/                           # Port 8080 (Spring Cloud Gateway)
    │   ├── src/main/java/com/transmoney/apigateway/
    │   │   ├── config/                        # SecurityConfig (CORS), RateLimitConfig
    │   │   ├── filter/                        # JwtAuthenticationFilter
    │   │   └── service/                       # JwtService
    │   └── pom.xml
    │
    ├── auth-service/                          # Port 8086 (Spring Boot + MySQL)
    │   ├── src/main/java/com/transmoney/authservice/
    │   │   ├── controller/                    # AuthController (/register, /login)
    │   │   ├── entity/                        # User.java, Role.java
    │   │   ├── repository/                    # UserRepository.java
    │   │   └── service/                       # AuthService.java, JwtService.java
    │   └── pom.xml
    │
    ├── account-service/                       # Port 8081 (Spring Boot + MySQL)
    │   ├── src/main/java/com/transmoney/accountservice/
    │   │   ├── Controller/                    # AccountController
    │   │   ├── Entity/                        # Account.java, DebitOperation.java
    │   │   ├── Repository/                    # AccountRepository.java (SELECT FOR UPDATE)
    │   │   └── Service/                       # AccountService.java
    │   └── pom.xml
    │
    ├── transaction-service/                   # Port 8082 (Spring Boot + Kafka + Redis + MySQL)
    │   ├── src/main/java/com/transmoney/transactionservice/
    │   │   ├── controller/                    # TransactionController (/transfer, /verify-otp)
    │   │   ├── entity/                        # Transaction.java, IdempotencyRecord.java
    │   │   ├── repository/                    # TransactionRepository.java
    │   │   └── service/                       # TransactionService.java, OtpService.java
    │   └── pom.xml
    │
    ├── fraud-detection-service/               # Port 8084 (Spring Boot + Kafka + Redis)
    │   ├── src/main/java/com/transmoney/frauddetection/
    │   │   ├── consumer/                      # TransactionKafkaConsumer.java
    │   │   └── service/                       # FraudEvaluationService.java
    │   └── pom.xml
    │
    └── notification-service/                  # Port 8085 (Spring Boot + Kafka)
        ├── src/main/java/com/transmoney/notificationservice/
        │   ├── consumer/                      # NotificationKafkaConsumer.java
        │   └── service/                       # DispatcherService.java
        └── pom.xml
```

---

## 8. Detailed Microservices Breakdown

### 8.1 API Gateway
* **Port:** `8080`
* **Technology:** Spring Cloud Gateway (Reactive WebFlux on Netty)
* **Core Responsibilities:**
  1. **Route Forwarding:** Translates public paths (`/api/v1/auth/**`, `/api/v1/accounts/**`, `/api/v1/transactions/**`) to internal service ports.
  2. **JWT Authentication Filter:** Extracts `Bearer <token>`, validates HMAC-SHA256 signature and expiration, and extracts claims (`sub`, `roles`).
  3. **Rate Limiting:** Protects endpoints using Redis token buckets (default: replenish rate 10 req/s, burst 20).
  4. **CORS:** Configured to dynamically allow local Vite (`http://localhost:5173`) and production domains (`https://*.vercel.app`).

### 8.2 Auth Service
* **Port:** `8086`
* **Database:** `banking` (MySQL)
* **Responsibilities:**
  - Manages user registration, BCrypt password hashing, and login credentials verification.
  - Generates signed JWT tokens containing user claims, permissions, and linked bank account numbers.

### 8.3 Account Service
* **Port:** `8081`
* **Database:** `account_db` (MySQL)
* **Responsibilities:**
  - Manages account lifecycles, user accounts, and account balance queries.
  - **Pessimistic Locking:** Executes `SELECT a FROM Account a WHERE a.accountNumber = :accNum` with `LockModeType.PESSIMISTIC_WRITE` to prevent double-spending.
  - Validates internal caller requests using the shared `X-Internal-Service-Token`.

### 8.4 Transaction Service
* **Port:** `8082`
* **Database:** `transaction_db` (MySQL) + Redis
* **Responsibilities:**
  - Orchestrates P2P transfers.
  - Manages `Idempotency-Key` headers in database and Redis.
  - Generates and validates time-limited (5-minute TTL) OTPs in Redis.
  - Publishes `transaction.created` events to Apache Kafka.

### 8.5 Fraud Detection Service
* **Port:** `8084`
* **Infrastructure:** Kafka Consumer + Redis
* **Responsibilities:**
  - Consumes transfer events in real time.
  - Heuristic 1: **Velocity Check:** Flags users sending > 5 transactions within 60 seconds.
  - Heuristic 2: **Anomalous Volume:** Flags transactions draining > 90% of account balance.
  - Emits reversal commands to Kafka if risk thresholds are breached.

### 8.6 Notification Service
* **Port:** `8085`
* **Infrastructure:** Kafka Consumer
* **Responsibilities:**
  - Consumes `transaction.created` and fraud alert messages.
  - Formats transaction summaries and simulates SMS/Email dispatch.

---

## 9. REST API Contract & Endpoints Reference

### Authentication Endpoints

#### 1. User Registration
* **Route:** `POST /api/v1/auth/register`
* **Auth:** Public
* **Request:**
  ```json
  {
    "email": "customer@transmoney.com",
    "password": "SecurePassword123!",
    "fullName": "John Doe",
    "phone": "+14155552671"
  }
  ```
* **Response (201 Created):**
  ```json
  {
    "message": "User registered successfully",
    "accountNumber": "TM-99214081"
  }
  ```

#### 2. User Login
* **Route:** `POST /api/v1/auth/login`
* **Auth:** Public
* **Request:**
  ```json
  {
    "email": "customer@transmoney.com",
    "password": "SecurePassword123!"
  }
  ```
* **Response (200 OK):**
  ```json
  {
    "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "type": "Bearer",
    "expiresIn": 86400
  }
  ```

---

### Account & Transaction Endpoints

#### 3. Get Account Balance
* **Route:** `GET /api/v1/accounts/me`
* **Auth:** Bearer JWT
* **Response (200 OK):**
  ```json
  {
    "accountNumber": "TM-99214081",
    "accountHolderName": "John Doe",
    "balance": 14250.75,
    "currency": "USD",
    "status": "ACTIVE"
  }
  ```

#### 4. Initiate Fund Transfer
* **Route:** `POST /api/v1/transactions/transfer`
* **Headers:**
  - `Authorization: Bearer <token>`
  - `Idempotency-Key: e4a3c2b1-9876-4321-abcd-1234567890ef`
* **Request:**
  ```json
  {
    "senderAccountNumber": "TM-99214081",
    "receiverAccountNumber": "TM-88201944",
    "amount": 1500.00,
    "description": "Invoice Payment #1042"
  }
  ```
* **Response (202 Accepted):**
  ```json
  {
    "transactionId": "tx-99214-a9c1",
    "status": "WAITING_OTP",
    "message": "Transfer initiated. Please verify with the 6-digit OTP sent to your phone."
  }
  ```

#### 5. Verify Transfer OTP
* **Route:** `POST /api/v1/transactions/{transactionId}/verify-otp`
* **Auth:** Bearer JWT
* **Request:**
  ```json
  {
    "otp": "492019"
  }
  ```
* **Response (200 OK):**
  ```json
  {
    "transactionId": "tx-99214-a9c1",
    "status": "PROCESSING",
    "message": "OTP verified successfully. Fund settlement is in progress."
  }
  ```

---

## 10. Security, Concurrency & Data Integrity

### 10.1 Concurrency & Double-Spending Prevention
* **Pessimistic Locking:** In [`AccountRepository.java`](file:///C:/Users/PMLS/.gemini/antigravity/worktrees/transmoney-microservice/vercel_deployment_integration_guide/backend/account-service/src/main/java/com/transmoney/accountservice/Repository/AccountRepository.java):
  ```java
  @Lock(LockModeType.PESSIMISTIC_WRITE)
  @Query("SELECT a FROM Account a WHERE a.accountNumber = :accountNumber")
  Optional<Account> findByAccountNumberWithLock(@Param("accountNumber") String accountNumber);
  ```
  This places an exclusive database row lock on the sender's account. Any concurrent transaction attempting to read or mutate the balance must wait until the enclosing transaction commits or rolls back.

### 10.2 Idempotency Enforcement
* Client requests include a unique `Idempotency-Key` (UUIDv4).
* The Transaction Service computes an MD5/SHA-256 fingerprint of the request payload and checks Redis.
* If a duplicate key is detected within 24 hours with matching parameters, the cached output is returned without executing a second debit.

### 10.3 Defense-in-Depth Layering
1. **Perimeter:** API Gateway validates JWT tokens and rate limits by client IP.
2. **Internal Perimeter:** Direct access to internal microservices (ports 8081, 8082, 8086) is blocked from external networks.
3. **Inter-Service Authentication:** Critical operations require the HTTP header `X-Internal-Service-Token`.

---

## 11. Deployment Guide

### Architecture: 100% Free Forever Tier
* **Frontend:** Deployed on **Vercel** (Global Edge Network, SSL enabled).
* **Backend:** Deployed on **Oracle Cloud Always Free Tier** (Ubuntu 24.04 ARM VM, 4 OCPUs, 24 GB RAM, Docker Compose).

### 1-Command Startup on Oracle Cloud VM
```bash
# 1. Connect to VM
ssh -i ssh-key.key ubuntu@<ORACLE_VM_IP>

# 2. Clone repository & enter backend directory
git clone <YOUR_REPO_URL>
cd transmoney-microservice/backend

# 3. Start everything with one command
chmod +x start-services.sh stop-services.sh
./start-services.sh
```

### Vercel Proxy Setup (`frontend/vercel.json`)
To avoid browser Mixed Content blocks (`https://` talking to `http://` backend), Vercel proxies API calls to your Oracle backend:
```json
{
  "rewrites": [
    {
      "source": "/api/:path*",
      "destination": "http://<YOUR_ORACLE_PUBLIC_IP>:8080/api/:path*"
    },
    {
      "source": "/(.*)",
      "destination": "/index.html"
    }
  ]
}
```

---

## 12. Technical Interview Preparation Guide & FAQs

### Q1: Why did you choose Apache Kafka over RabbitMQ for this banking system?
> **Answer:**  
> "RabbitMQ is a message broker best suited for transient, complex routing scenarios where messages are deleted once consumed. In financial transactions, we require an **immutable, replayable event log** with high throughput. Apache Kafka allows multiple independent consumer groups (Fraud Detection and Notification services) to process the same `transaction.created` event at their own pace without impacting sender response latency. If a new auditing service is added tomorrow, Kafka allows replaying past event streams from the earliest offset."

### Q2: How does the system handle distributed transactions without 2-Phase Commit (XA)?
> **Answer:**  
> "2-Phase Commit (2PC) is a blocking protocol that introduces severe latency and single points of failure, making it unsuitable for high-throughput retail banking. We adopted the **Saga Pattern**:
> 1. The sender's balance is debited synchronously in the Account Service using pessimistic row locks.
> 2. The event is published to Kafka.
> 3. Downstream services execute asynchronously. If fraud evaluation fails, a **compensating transaction** is dispatched to refund the sender's account."

### Q3: How do you prevent double-spending if a customer double-clicks the transfer button?
> **Answer:**  
> "We protect the system at two levels:
> 1. **Client & API Layer:** The frontend generates an `Idempotency-Key` (UUIDv4) per transfer. The Transaction Service checks Redis before taking action. Duplicate keys return the existing transaction response.
> 2. **Database Layer:** The Account Service acquires a `PESSIMISTIC_WRITE` lock (`SELECT ... FOR UPDATE`) on the sender's row. Concurrent threads wait for the lock, preventing race conditions on balance deductions."

---

*Document generated and maintained for the TransMoney Engineering Portfolio.*
