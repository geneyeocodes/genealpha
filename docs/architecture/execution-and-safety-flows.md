# Execution & Safety Flows

## Portfolio Mode Switch
1. User changes portfolio execution mode
2. Portfolio Service validates permissions
3. Event emitted: PortfolioModeChanged
4. Bot Manager redeploys bots
5. Risk Service re-evaluates exposure

## Circuit Breaker Trigger
1. Market tick or order fill received
2. Risk Service evaluates drawdown
3. Threshold breached
4. Event emitted: PortfolioHalted
5. All open orders cancelled
6. All bots paused

This flow is non-overridable.