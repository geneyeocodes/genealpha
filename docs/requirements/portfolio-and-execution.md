# Functional Requirements

##  Portfolio & Execution Management
- Hierarchical structure: User → Portfolio → Bot → Strategy
- Portfolio-level execution mode
- Automatic bot inheritance of execution mode
- Isolation of paper and live financial data

## Aggregated Portfolio Dashboard
- Real-time metrics via event aggregation
- Equity curve from time-series DB
- Bot list with live status
- Bot Detail Page via Bot Manager

## Strategies, Backtesting, Optimization
- Strategy catalog with parameter schemas
- Stateless backtesting engine
- Grid search optimization
- Metric comparison matrices

## Risk & Infrastructure
- Portfolio-level circuit breaker
- Backend execution independent of frontend