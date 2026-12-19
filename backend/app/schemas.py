from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=12, max_length=256)


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    email: EmailStr
    roles: list[str]


class ClaimCreateRequest(BaseModel):
    claimNumber: str = Field(min_length=1, max_length=128, pattern=r"^[A-Za-z0-9._-]+$")


class ClaimResponse(BaseModel):
    id: UUID
    claimNumber: str
    ownerUserId: UUID
    status: str
    version: int


class DocumentResponse(BaseModel):
    id: UUID
    claimId: UUID
    originalFilename: str
    contentType: str
    byteSize: int
    contentHash: str
    processingStatus: str
    failureReason: str | None = None
    pageCount: int | None = None


class RetrievalRequest(BaseModel):
    query: str = Field(min_length=1, max_length=1000)
    topK: int | None = Field(default=None, ge=1, le=100)


class RetrievalCitation(BaseModel):
    documentId: UUID
    documentVersionId: UUID
    pageNumber: int
    chunkOrdinal: int
    similarityScore: float
    snippet: str
    embeddingModelId: str


class RetrievalResponse(BaseModel):
    query: str
    results: list[RetrievalCitation]


class AssessmentCreateRequest(BaseModel):
    focus: str = Field(default="Review claim evidence for risk signals and inconsistencies", min_length=1, max_length=500)
    topK: int | None = Field(default=None, ge=1, le=100)


class AssessmentFinding(BaseModel):
    category: str
    severity: str
    title: str
    explanation: str
    recommendation: str
    citations: list[RetrievalCitation]


class AssessmentResponse(BaseModel):
    id: UUID
    claimId: UUID
    status: str
    providerId: str
    promptVersion: str
    uncertainty: float
    summary: str
    insufficientEvidence: bool
    findings: list[AssessmentFinding]


class ReviewDecisionRequest(BaseModel):
    decision: Literal["approve_claim", "reject_claim", "request_more_evidence"]
    rationale: str = Field(min_length=10, max_length=5000)


class ReviewDecisionResponse(BaseModel):
    id: UUID
    assessmentId: UUID
    reviewerUserId: UUID
    decision: str
    rationale: str
    claimStatus: str
    createdAt: datetime


class ReviewQueueItem(BaseModel):
    assessmentId: UUID
    claimId: UUID
    claimNumber: str
    claimStatus: str
    uncertainty: float
    summary: str
    createdAt: datetime


class AuditEventResponse(BaseModel):
    id: UUID
    actorUserId: UUID | None
    action: str
    entityType: str
    entityId: str | None
    requestId: str | None
    metadata: dict
    createdAt: datetime

