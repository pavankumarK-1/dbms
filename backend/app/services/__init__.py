from backend.app.services.customer_service import (
    customer_service,
    CustomerService,
)
from backend.app.services.account_service import (
    account_service,
    AccountService,
)
from backend.app.services.transaction_service import (
    transaction_service,
    TransactionService,
)
from backend.app.services.loan_service import (
    loan_service,
    LoanService,
)
from backend.app.services.dashboard_service import (
    dashboard_service,
    DashboardService,
)
from backend.app.services.auth_service import (
    auth_service,
    AuthService,
)

__all__ = [
    "customer_service",
    "CustomerService",
    "account_service",
    "AccountService",
    "transaction_service",
    "TransactionService",
    "loan_service",
    "LoanService",
    "dashboard_service",
    "DashboardService",
    "auth_service",
    "AuthService",
]
