from fastapi import APIRouter
from backend.app.api.v1.endpoints import (
    postal_codes,
    customers,
    accounts,
    transactions,
    loans,
    dashboard,
    auth,
    audit_logs,
)

api_router = APIRouter()

api_router.include_router(
    auth.router, prefix="/auth", tags=["Staff Authentication & Identity"]
)
api_router.include_router(
    postal_codes.router, prefix="/postal-codes", tags=["Postal Codes (Locality)"]
)
api_router.include_router(
    customers.router, prefix="/customers", tags=["Customer Management"]
)
api_router.include_router(
    accounts.router, prefix="/accounts", tags=["Account Management"]
)
api_router.include_router(
    transactions.router, prefix="/transactions", tags=["Transaction Management"]
)
api_router.include_router(
    loans.router, prefix="/loans", tags=["Loan Management"]
)
api_router.include_router(
    dashboard.router, prefix="/dashboard", tags=["Executive Dashboard"]
)
api_router.include_router(
    audit_logs.router, prefix="/audit-logs", tags=["Regulatory Audit Trail"]
)
