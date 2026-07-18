from enum import Enum
from pydantic import BaseModel
from typing import Optional, List


class LoanStatus(str, Enum):
    PENDING = 'Pending'
    APPROVED = 'Approved'
    REJECTED = 'Rejected'


class LoanType(str, Enum):
    STANDARD = 'Standard'
    INCOME_BASED = 'Income-Based'
    NOT_ELIGIBLE = 'Not Eligible'


class RiskLevel(str, Enum):
    LOW = 'Low'
    MEDIUM = 'Medium'
    HIGH = 'High'


class ApplicantInput(BaseModel):
    name: str
    year: int
    marks: float
    exam: float
    attempts: int = 1
    income: float
    family_size: int = 1
    expenses: float
    credit_score: float = 300
    defaults: int = 0
    rank: int = 1000
    placement: float = 60
    existing_loans: float = 0
    emi: float = 0
    loan_amount_requested: float = 0


class ScoresResponse(BaseModel):
    asi: float
    fns: float
    crs: float
    ics: float
    lrs: float
    pps: float
    financial: float
    potential: float


class ApplicationResponse(BaseModel):
    id: int
    name: str
    status: str
    scores: ScoresResponse
    max_loan: float
    loan_type: str
    ml_approval_prob: Optional[float] = None
    ml_loan_amount: Optional[float] = None


class DisbursementResponse(BaseModel):
    application_id: int
    loan_type: str
    approved: float
    released: float
    remaining: float
    status: str
    schedule: List[dict]


class ReleaseRequest(BaseModel):
    current_ASI: float
    prev_ASI: Optional[float] = None
    missed: int = 0


class ResumeRequest(BaseModel):
    current_ASI: float


class StatusResponse(BaseModel):
    status: str
    released: float
    remaining: float
    progress_percent: float


class RiskResponse(BaseModel):
    flags: List[str]
    level: str


class MonitorResponse(BaseModel):
    application_id: int
    risk: RiskResponse
    disbursement_status: str
    recommendation: str
