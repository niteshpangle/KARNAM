"""
Pydantic request/response models for the XAI Audit Platform API.
"""

from typing import List, Literal, Optional
from pydantic import BaseModel, ConfigDict, Field


class ApplicantInput(BaseModel):
    """Input features for a loan applicant."""
    RevolvingUtilizationOfUnsecuredLines: float = Field(
        default=0.5, description="Total balance on credit / credit limit"
    )
    age: int = Field(default=45, description="Age of borrower in years")
    NumberOfTime30_59DaysPastDueNotWorse: int = Field(
        default=0, description="Number of times 30-59 days past due"
    )
    DebtRatio: float = Field(
        default=0.3, description="Monthly debt payments / monthly gross income"
    )
    MonthlyIncome: float = Field(
        default=5000.0, description="Monthly income in dollars"
    )
    NumberOfOpenCreditLinesAndLoans: int = Field(
        default=8, description="Number of open credit lines and loans"
    )
    NumberOfTimes90DaysLate: int = Field(
        default=0, description="Number of times 90+ days late"
    )
    NumberRealEstateLoansOrLines: int = Field(
        default=1, description="Number of real estate loans or lines"
    )
    NumberOfTime60_89DaysPastDueNotWorse: int = Field(
        default=0, description="Number of times 60-89 days past due"
    )
    NumberOfDependents: float = Field(
        default=1.0, description="Number of dependents in family"
    )


class PredictRequest(BaseModel):
    """Full prediction request: applicant data + optional language preference."""
    applicant: ApplicantInput = Field(default_factory=ApplicantInput)
    language: str = Field(default="hi", description="Target language for translation (en/hi/mr)")


class FeatureContribution(BaseModel):
    """One feature's contribution to the prediction."""
    feature_name: str
    value: float
    shap_value: float
    direction: Literal["increases_risk", "decreases_risk"]


class PredictionResponse(BaseModel):
    """Response from the /predict endpoint."""
    model_config = ConfigDict(protected_namespaces=())
    decision: Literal["approved", "denied"]
    probability_of_default: float
    top_features: List[FeatureContribution]
    explanation_en: str
    explanation_translated: str
    language: str
    model_version: str
    timestamp: str
    record_id: str


class AuditRecord(BaseModel):
    """A single audit log entry."""
    model_config = ConfigDict(protected_namespaces=())
    record_id: str
    username: Optional[str] = None
    timestamp: str
    applicant_input: ApplicantInput
    decision: Literal["approved", "denied"]
    probability_of_default: float
    top_features: List[FeatureContribution]
    explanation_en: str
    explanation_translated: str
    language: str
    model_version: str


class UserAuth(BaseModel):
    username: str
    password: str


class Token(BaseModel):
    access_token: str
    token_type: str
    username: str
    role: str
