from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from backend.app.api.deps import get_db
from backend.app.schemas.dashboard import DashboardMetrics
from backend.app.services.dashboard_service import dashboard_service

router = APIRouter()


@router.get("/metrics", response_model=DashboardMetrics)
def get_dashboard_metrics(
    db: Session = Depends(get_db),
):
    """
    Retrieve aggregated real-time banking metrics:
    - Customer count & account count
    - Aggregate deposit, withdrawal, and transfer volumes
    - Active loan portfolio statistics
    - 10 most recent ledger transactions
    """
    return dashboard_service.get_metrics(db)
