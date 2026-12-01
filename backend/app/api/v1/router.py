"""API v1 router registry for core product (v16)."""

from fastapi import APIRouter
from backend.app.api.health import router as health_router
from backend.app.api.v1.auth import router as auth_router
from backend.app.api.v1.defects import router as defects_router
from backend.app.api.v1.maintenance import router as maintenance_router
from backend.app.api.v1.infer import router as infer_router
from backend.app.api.v1.benchmarks import router as benchmarks_router
from backend.app.api.v1.reports import router as reports_router
from backend.app.api.v1.review import router as review_router
from backend.app.api.v1.media import router as media_router
from backend.app.api.v1.sync import router as sync_router

api_v1_router = APIRouter()

# 1. Health endpoints
api_v1_router.include_router(health_router, prefix="", tags=["Health"])

# 2. Real-Time AI Inference (One Clean Pipeline)
api_v1_router.include_router(infer_router, prefix="", tags=["AI Inference"])

# 3. Defects & Observations (Master Catalog & Ingestion)
api_v1_router.include_router(defects_router, prefix="", tags=["Defects"])
api_v1_router.include_router(sync_router, prefix="", tags=["Ingestion & Sync"])

# 4. Media & Evidence Uploads
api_v1_router.include_router(media_router, prefix="/media", tags=["Media & Evidence"])

# 5. Human Review Loop (Triage & Verification)
api_v1_router.include_router(review_router, prefix="", tags=["Human Review Loop"])

# 6. Work Orders (Simple Maintenance Flow: Open / In Progress / Done)
api_v1_router.include_router(maintenance_router, prefix="", tags=["Maintenance & Work Orders"])

# 7. Model Benchmarks & Scored Results
api_v1_router.include_router(benchmarks_router, prefix="", tags=["Model Benchmarks"])

# 8. Chainage Reporting & Exports
api_v1_router.include_router(reports_router, prefix="", tags=["Reports"])

# 9. Authentication & Users
api_v1_router.include_router(auth_router, prefix="", tags=["Authentication"])
