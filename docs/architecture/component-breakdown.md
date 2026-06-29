# Component Breakdown

## API Gateway
- Authentication & authorization
- Request routing
- Rate limiting

## Portfolio Service
- Enforces User → Portfolio → Bot → Strategy hierarchy
- Controls Paper vs Live execution mode
- Emits portfolio state change events

## Bot Manager Service
- Bot lifecycle management (start, pause, kill)
- Routes bots to correct execution engine
- Tracks bot health and status

## Strategy Management Service
- Strategy catalog
- Parameter schemas
- Versioned strategy definitions

## Backtesting & Optimization Engine
- Stateless historical simulation
- Parameter grid search
- Performance report generation

## Risk Management Service
- Portfolio-level circuit breakers
- Evaluates drawdown on every tick and fill
- Can forcibly halt all bots

## Execution Engines
### Paper Execution Engine
- Simulated order matching
- Virtual balances
- Configurable slippage

### Live Execution Engine
- Real broker API routing
- Real capital
- Strict credential isolation

## Event Bus
- Decouples services
- Enables real-time aggregation
- Supports fault tolerance

## Persistence Layer
- Relational DB (metadata)
- Time-series DB (PnL, equity)
- Append-only trade logs