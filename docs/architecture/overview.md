# System Architecture Overview

This platform is designed as a backend-driven, event-oriented trading system with strict separation between simulation (Paper) and real capital execution (Live).

## Architectural Principles

### 1. Environment Isolation
Paper and Live environments are fully isolated at:
- Execution layer
- Database layer
- Credential storage

This prevents accidental live execution.

### 2. Portfolio as Execution Boundary
Execution mode is controlled at the **Portfolio** level.
All bots inherit their execution environment from their parent portfolio.

### 3. Stateless Frontend
The frontend is a visualization and control plane only.
Closing the browser does not affect running bots.

### 4. Event-Driven Execution
Market data, order fills, risk checks, and bot state changes are handled via asynchronous events to ensure resilience and scalability.