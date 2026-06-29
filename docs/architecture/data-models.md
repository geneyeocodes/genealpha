# Core Data Models

## Hierarchical Model

User  
└── Portfolio (mode: PAPER | LIVE)  
  └── Bot  
    └── Strategy (versioned)

## Execution-Specific Models

Paper and Live data are stored separately:

- PortfolioBalance_Paper
- PortfolioBalance_Live
- Orders_Paper
- Orders_Live
- Positions_Paper
- Positions_Live

No shared polymorphic tables are allowed.