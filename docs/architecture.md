# GeneAlpha – System Architecture

This document describes the high-level architecture, core components, execution model, and technology stack for the automated trading platform.

The system is designed to support:
- Portfolio-based execution control (Paper vs Live)
- Multi-bot orchestration
- Strategy backtesting and optimization
- Portfolio-level risk management
- Real-time monitoring and dashboards

---

## 1. Architectural Principles

### 1.1 Strong Environment Isolation
Paper and Live environments are fully isolated at:
- Execution layer
- Database layer
- Credential storage

This prevents accidental live execution and enforces safety by design.

---

### 1.2 Portfolio as the Execution Boundary
Execution mode (`PAPER` or `LIVE`) is controlled exclusively at the **Portfolio** level.

All bots inherit their execution environment from their parent portfolio.
Bots cannot override this setting.

---

### 1.3 Stateless Frontend
The frontend acts purely as a control and visualization layer.

- Closing the browser does **not** interrupt bot execution
- All trading logic runs server-side

---

### 1.4 Event-Driven Architecture
Market data, order fills, risk checks, and bot state changes are handled via events.

This enables:
- Loose coupling
- Scalability
- Real-time dashboards
- Centralized risk enforcement

---

## 2. Functional Scope Overview

### 2.1 Portfolio & Execution Management
- Hierarchy: **User → Portfolio → Bot → Strategy**
- Portfolio-level toggle between Paper and Live
- Automatic execution mode inheritance for all bots
- Complete separation of balances, orders, and credentials

---

### 2.2 Aggregated Portfolio Dashboard
- Real-time aggregated metrics:
  - Total Equity
  - Net PnL
  - Win Rate
  - Maximum Drawdown
- Portfolio equity curve
- Bot list with:
  - Status (Running / Paused / Error)
  - Position size
  - Today’s PnL
- Bot detail view with trade logs and controls

---

### 2.3 Strategies, Backtesting & Optimization
- Strategy catalog with configurable parameters
- Historical backtesting engine
- Parameter optimization with defined ranges and steps
- Performance comparison across optimization runs

---

### 2.4 Risk Management & Infrastructure
- Portfolio-level circuit breaker evaluated on every tick and fill
- Immediate cancellation of orders and bot pause on breach
- Backend execution independent of frontend state

---

## 3. High-Level System Architecture
```mermaid
graph TD
    %% Custom Theme Styling
    classDef ui fill:#E3F2FD,stroke:#1E88E5,stroke-width:2px,color:#0D47A1;
    classDef gateway fill:#EDE7F6,stroke:#5E35B1,stroke-width:2px,color:#4A148C;
    classDef app fill:#E8F5E9,stroke:#43A047,stroke-width:2px,color:#1B5E20;
    classDef exec fill:#FFF3E0,stroke:#FB8C00,stroke-width:2px,color:#E65100;
    classDef db fill:#ECEFF1,stroke:#546E7A,stroke-width:2px,color:#263238;
    classDef subgraphStyle fill:#FAFAFA,stroke:#BDBDBD,stroke-width:1px,stroke-dasharray: 5 5;

    %% Nodes Definition
    UI["🌐 Web / Mobile UI<br><i>Dashboards & Strategy UI</i>"]:::ui
    GW["🔒 API Gateway<br><small>Auth • RBAC • Routing</small>"]:::gateway
    
    subgraph AppLayer ["🧱 Application Layer"]
        direction TB
        Services["💼 Core Services<br><small>Portfolio • Bot Manager • Strategy</small>"]
        Engines["⚙️ Analytical Engines<br><small>Backtesting • Optimization • Risk</small>"]
    end
    style AppLayer fill:#F4FBF7,stroke:#43A047,stroke-width:1px;
    class Services,Engines app;

    subgraph ExecLayer ["⚡ Execution Layer"]
        direction LR
        Engines_Exec["🤖 Paper & Live Engines"]
        Feeds["🔌 Market Data & Broker APIs"]
    end
    style ExecLayer fill:#FFF9C4,stroke:#FB8C00,stroke-width:1px;
    class Engines_Exec,Feeds exec;

    DB[("💾 Persistence Layer<br><i>Relational + Time-Series</i>")]:::db

    %% Flow/Connections
    UI <==> |"WebSocket / HTTPS"| GW
    GW <==> |"gRPC / Internal REST"| AppLayer
    AppLayer <==> |"Event Bus (Kafka/RabbitMQ)"| ExecLayer
    ExecLayer ==> |"Read / Write"| DB
```

---

## 4. Core Components

### 4.1 API Gateway
- Authentication and authorization
- Request routing
- Rate limiting

---

### 4.2 Portfolio Service
- Enforces system hierarchy
- Controls portfolio execution mode
- Emits portfolio state change events

---

### 4.3 Bot Manager Service
- Bot lifecycle management (start, pause, kill)
- Routes bots to correct execution engine
- Tracks bot health, position, and PnL

---

### 4.4 Strategy Management Service
- Strategy catalog
- Parameter schemas
- Versioned strategy definitions

---

### 4.5 Backtesting & Optimization Engine
- Stateless historical simulation
- Parameter grid search
- Performance metric generation

Backtests never interact with live execution paths.

---

### 4.6 Risk Management Service
- Evaluates portfolio-level drawdown
- Runs on every market tick and order fill
- Can forcibly cancel orders and pause all bots

This service is non-overridable.

---

### 4.7 Execution Engines

#### Paper Execution Engine
- Simulated order matching
- Virtual balances
- Configurable slippage and latency

#### Live Execution Engine
- Real broker API routing
- Real balances
- Strict credential isolation

Paper and Live engines never share order-routing code paths.

---

### 4.8 Event Bus
- Decouples services
- Enables real-time aggregation
- Distributes risk and execution events

---

### 4.9 Persistence Layer
- Relational database for metadata
- Time-series database for performance data
- Append-only trade logs for auditability

Paper and Live data are stored separately.

---

## 5. Core Data Model
```mermaid
graph TD
    %% Styling
    classDef user fill:#E3F2FD,stroke:#1E88E5,stroke-width:2px,color:#0D47A1;
    classDef portfolio fill:#FFF3E0,stroke:#FB8C00,stroke-width:2px,color:#E65100;
    classDef bot fill:#E8F5E9,stroke:#43A047,stroke-width:2px,color:#1B5E20;
    classDef strategy fill:#EDE7F6,stroke:#5E35B1,stroke-width:2px,color:#4A148C;
    classDef badge fill:#CFD8DC,stroke:#78909C,stroke-width:1px,color:#37474F;

    %% Nodes
    User["👤 User"]:::user
    Portfolio["💼 Portfolio"]:::portfolio
    Bot["🤖 Bot"]:::bot
    Strategy["📜 Strategy<br><small><i>(Versioned)</i></small>"]:::strategy
    
    %% Mode Badges
    subgraph Mode ["Execution Mode"]
        Paper["📄 PAPER"]:::badge
        Live["⚡ LIVE"]:::badge
    end
    style Mode fill:none,stroke:#BDBDBD,stroke-dasharray: 5 5;

    %% Relationships
    User -->|owns 1..*| Portfolio
    Portfolio -->|executes via| Bot
    Bot -->|runs| Strategy
    
    Portfolio -.-> Paper
    Portfolio -.-> Live
```

Execution-specific data:
- Orders_Paper / Orders_Live
- Positions_Paper / Positions_Live
- Balances_Paper / Balances_Live

No shared polymorphic tables.

---

## 6. Critical Execution & Safety Flows

### 6.1 Portfolio Mode Switch
1. User changes portfolio execution mode
2. Portfolio Service validates permissions
3. Event emitted: `PortfolioModeChanged`
4. Bot Manager redeploys bots
5. Risk Service re-evaluates exposure

---

### 6.2 Circuit Breaker Trigger
1. Market tick or order fill received
2. Risk Service evaluates drawdown
3. Threshold breached
4. Event emitted: `PortfolioHalted`
5. All open orders cancelled
6. All bots paused

This flow is mandatory and cannot be bypassed.

---

## 7. Technology Stack

### 7.1 Frontend
- React
- TypeScript
- WebSockets
- Charting (Recharts / ECharts)

Used for dashboards, strategy configuration, and monitoring.

---

### 7.2 Backend Control Plane
- Node.js
- TypeScript
- NestJS

Responsible for orchestration, APIs, and risk enforcement.
Does not execute trading logic directly.

---

### 7.3 Execution & Backtesting
- Python

Used for:
- Live execution engines
- Paper simulation
- Backtesting and optimization

---

### 7.4 Data & Messaging
- PostgreSQL (metadata)
- TimescaleDB (time-series metrics)
- Redis (cache, state, streams)
- Kafka (future scale)

---

### 7.5 Infrastructure
- Docker
- Kubernetes
- AWS or GCP

---

### 7.6 Observability & CI/CD
- Prometheus & Grafana
- Structured logging
- GitHub Actions for CI/CD

---

## 8. Summary

This architecture prioritizes:
- Execution safety
- Clear execution boundaries
- Scalability
- Auditability
- Long-term extensibility

It is suitable for both MVP development and institutional-grade evolution.

