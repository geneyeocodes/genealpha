# High-Level System Diagram

```text
┌────────────────────────────┐
│        Web / Mobile UI     │
│  (Dashboard, Strategy UI)  │
└─────────────▲──────────────┘
              │ WebSocket / HTTPS
┌─────────────┴──────────────┐
│        API Gateway         │
│ Auth • RBAC • Routing     │
└─────────────▲──────────────┘
              │
┌─────────────┴─────────────────────────────────────────────┐
│                  Application Layer                         │
│                                                             │
│ Portfolio Service • Bot Manager • Strategy Service          │
│ Backtesting Engine • Optimization Engine • Risk Service     │
│                                                             │
└─────────────▲─────────────────────────────────────────────┘
              │ Event Bus
┌─────────────┴─────────────────────────────────────────────┐
│                 Execution Layer                            │
│                                                             │
│ Paper Execution Engine        Live Execution Engine          │
│ Market Data Feeds             Broker APIs                   │
│                                                             │
└─────────────▲─────────────────────────────────────────────┘
              │
┌─────────────┴──────────────┐
│     Persistence Layer      │
│ Relational + Time-Series   │
└────────────────────────────┘