"""ORM models package. All 12 normalized models are imported here for Alembic discovery."""

from app.database.base import Base
from app.models.assistant import AIConversation, AIMessage
from app.models.crop import Crop, CropActivity
from app.models.crop_health import CropHealthRecord
from app.models.expert import ConsultationRequest, ConsultationResponse, ExpertProfile
from app.models.farm import Farm
from app.models.finance import Expense, Income, Loan, LoanRepayment
from app.models.knowledge import KnowledgeChunk
from app.models.market import MarketPriceRecord
from app.models.notification import Notification
from app.models.scheme import GovernmentScheme, SchemeEligibilityCheck
from app.models.soil import SoilRecord
from app.models.user_profile import UserProfile

__all__ = [
    "Base",
    "UserProfile",
    "Farm",
    "Crop",
    "CropActivity",
    "SoilRecord",
    "Expense",
    "Income",
    "Loan",
    "LoanRepayment",
    "ExpertProfile",
    "ConsultationRequest",
    "ConsultationResponse",
    "AIConversation",
    "AIMessage",
    "Notification",
    "KnowledgeChunk",
    "MarketPriceRecord",
    "CropHealthRecord",
    "GovernmentScheme",
    "SchemeEligibilityCheck",
]
