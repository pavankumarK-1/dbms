import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from backend.app.core.config import settings
from backend.app.api.v1.api import api_router
from backend.app.db.session import verify_database_connection

app = FastAPI(
    title=settings.PROJECT_NAME,
    description="""
# BANKCORE API
### Placement-Oriented Enterprise Banking Management & Transaction Processing System

Follows strict **Layered Architecture**:
`Frontend` ➔ `API Router` ➔ `Service Layer` ➔ `Repository Layer` ➔ `SQLAlchemy 2.x` ➔ `PostgreSQL 19`

- **Customer KYC & Onboarding**: Strict 18+ age verification, uniqueness guards, BCNF locality preservation.
- **Account Management**: Auto-generated ISO account numbers, single & joint ownership support.
- **ACID Transactions**: Pessimistic row locking, idempotency protection, immutable double-entry ledger.
    """,
    version="1.0.0",
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS Configuration for React Frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows all origins in development
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include v1 API routes
app.include_router(api_router, prefix=settings.API_V1_STR)

# Static files and React SPA portal mounting
static_dir = os.path.join(os.path.dirname(__file__), "static")
if os.path.exists(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")


@app.get("/", tags=["Frontend Portal"], response_class=FileResponse)
@app.get("/portal", tags=["Frontend Portal"], response_class=FileResponse)
@app.get("/dashboard", tags=["Frontend Portal"], response_class=FileResponse)
def serve_portal():
    """Serves the BANKCORE Single-Page Banking Management Portal."""
    index_file = os.path.join(static_dir, "index.html")
    if os.path.exists(index_file):
        return FileResponse(
            index_file,
            headers={"Cache-Control": "no-store, no-cache, must-revalidate"},
        )
    return {"message": "Portal UI under construction"}


@app.get("/api/status", tags=["System Status"])
def system_status():
    """System status and API metadata endpoint."""
    return {
        "system": settings.PROJECT_NAME,
        "environment": settings.ENVIRONMENT,
        "version": "1.0.0",
        "documentation": "/docs",
        "frontend_portal": "/portal",
        "api_v1_base": settings.API_V1_STR,
    }


@app.get("/health", tags=["System Status"])
def health_check():
    """Health check endpoint verifying live connection to PostgreSQL 19."""
    db_status = verify_database_connection()
    return {
        "status": "healthy",
        "database": db_status,
    }
