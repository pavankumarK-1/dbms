from backend.app.schemas.common import MessageResponse, PaginatedResponse
from backend.app.schemas.postal_code import PostalCodeCreate, PostalCodeResponse
from backend.app.schemas.customer import (
    CustomerCreate,
    CustomerUpdate,
    CustomerResponse,
)
from backend.app.schemas.account import (
    AccountCreate,
    AccountStatusUpdate,
    AccountResponse,
    AccountDetailResponse,
    AccountHolderInfo,
)
from backend.app.schemas.transaction import (
    DepositRequest,
    WithdrawRequest,
    TransferRequest,
    TransactionResponse,
    TransferResponse,
)
from backend.app.schemas.loan import (
    LoanApplicationCreate,
    LoanStatusUpdate,
    LoanResponse,
)
from backend.app.schemas.dashboard import DashboardMetrics
from backend.app.schemas.auth import (
    StaffRegisterRequest,
    LoginRequest,
    TokenResponse,
    StaffResponse,
)
from backend.app.schemas.audit_log import AuditLogResponse

__all__ = [
    "MessageResponse",
    "PaginatedResponse",
    "PostalCodeCreate",
    "PostalCodeResponse",
    "CustomerCreate",
    "CustomerUpdate",
    "CustomerResponse",
    "AccountCreate",
    "AccountStatusUpdate",
    "AccountResponse",
    "AccountDetailResponse",
    "AccountHolderInfo",
    "DepositRequest",
    "WithdrawRequest",
    "TransferRequest",
    "TransactionResponse",
    "TransferResponse",
    "LoanApplicationCreate",
    "LoanStatusUpdate",
    "LoanResponse",
    "DashboardMetrics",
    "StaffRegisterRequest",
    "LoginRequest",
    "TokenResponse",
    "StaffResponse",
    "AuditLogResponse",
]
