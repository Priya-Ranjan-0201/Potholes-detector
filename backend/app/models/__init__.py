"""SQLAlchemy database models registry for core product (v16).

Exports the simplified core database schema:
- Defects & Observations (Defect, DefectObservation, DefectMergeLog, SeverityAssessment)
- Work Orders & Maintenance (WorkOrder, WorkOrderHistory, Contractor)
- Road Network (Road, RoadSegment)
- User Authentication & RBAC (User, Role, UserRole, AuditLog)
- Inspection & Detection Media (Detection, Inspection, Media)
- Base Declarative Meta
"""

from backend.app.models.auth import AuditLog, Role, User, UserRole
from backend.app.models.base import Base
from backend.app.models.defect import (
    Defect,
    DefectMergeLog,
    DefectObservation,
    RoadHealthScore,
    SeverityAssessment,
)
from backend.app.models.device import Device
from backend.app.models.geo import Road, RoadSegment
from backend.app.models.maintenance import Contractor, WorkOrder, WorkOrderHistory
from backend.app.models.ml import Detection, Inspection, Measurement, Media

__all__ = [
    "AuditLog",
    "Base",
    "Contractor",
    "Defect",
    "DefectMergeLog",
    "DefectObservation",
    "Detection",
    "Device",
    "Inspection",
    "Measurement",
    "Media",
    "Road",
    "RoadHealthScore",
    "RoadSegment",
    "Role",
    "SeverityAssessment",
    "User",
    "UserRole",
    "WorkOrder",
    "WorkOrderHistory",
]
