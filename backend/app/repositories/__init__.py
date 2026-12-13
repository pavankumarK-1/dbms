from backend.app.repositories.postal_code_repository import (
    postal_code_repo,
    PostalCodeRepository,
)
from backend.app.repositories.customer_repository import (
    customer_repo,
    CustomerRepository,
)
from backend.app.repositories.account_repository import (
    account_repo,
    AccountRepository,
)
from backend.app.repositories.transaction_repository import (
    transaction_repo,
    TransactionRepository,
)
from backend.app.repositories.transfer_repository import (
    transfer_repo,
    TransferRepository,
)
from backend.app.repositories.loan_repository import (
    loan_repo,
    LoanRepository,
)
from backend.app.repositories.employee_repository import (
    employee_repo,
    EmployeeRepository,
)
from backend.app.repositories.audit_log_repository import (
    audit_log_repo,
    AuditLogRepository,
)

__all__ = [
    "postal_code_repo",
    "PostalCodeRepository",
    "customer_repo",
    "CustomerRepository",
    "account_repo",
    "AccountRepository",
    "transaction_repo",
    "TransactionRepository",
    "transfer_repo",
    "TransferRepository",
    "loan_repo",
    "LoanRepository",
    "employee_repo",
    "EmployeeRepository",
    "audit_log_repo",
    "AuditLogRepository",
]
