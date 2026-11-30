from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, Field, field_validator

from deezy.copilot.models import APPLICATION_STATUSES, FACT_CATEGORIES


class RegisterRequest(BaseModel):
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=8, max_length=128)
    name: str = Field(default="", max_length=200)


class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=1, max_length=128)


class UserOut(BaseModel):
    id: str
    email: str
    name: str
    created_at: datetime

    model_config = {"from_attributes": True}


class FactCreate(BaseModel):
    category: str
    title: str = Field(min_length=1, max_length=200)
    content: str = Field(min_length=1, max_length=8000)
    source: str = Field(default="user", max_length=80)

    @field_validator("category")
    @classmethod
    def category_ok(cls, value: str) -> str:
        if value not in FACT_CATEGORIES:
            raise ValueError(f"category must be one of {FACT_CATEGORIES}")
        return value


class FactUpdate(BaseModel):
    category: str | None = None
    title: str | None = Field(default=None, min_length=1, max_length=200)
    content: str | None = Field(default=None, min_length=1, max_length=8000)
    source: str | None = Field(default=None, max_length=80)

    @field_validator("category")
    @classmethod
    def category_ok(cls, value: str | None) -> str | None:
        if value is not None and value not in FACT_CATEGORIES:
            raise ValueError(f"category must be one of {FACT_CATEGORIES}")
        return value


class FactOut(BaseModel):
    id: str
    category: str
    title: str
    content: str
    source: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ApplicationCreate(BaseModel):
    company: str = Field(min_length=1, max_length=200)
    role: str = Field(min_length=1, max_length=200)
    status: str = "saved"
    deadline: date | None = None
    location: str = Field(default="", max_length=200)
    url: str = Field(default="", max_length=2000)
    jd: str = Field(default="", max_length=40000)

    @field_validator("status")
    @classmethod
    def status_ok(cls, value: str) -> str:
        if value not in APPLICATION_STATUSES:
            raise ValueError(f"status must be one of {APPLICATION_STATUSES}")
        return value

    @field_validator("url")
    @classmethod
    def url_ok(cls, value: str) -> str:
        value = value.strip()
        if value and not (value.startswith("http://") or value.startswith("https://")):
            raise ValueError("url must start with http:// or https://")
        return value


class ApplicationUpdate(BaseModel):
    company: str | None = Field(default=None, min_length=1, max_length=200)
    role: str | None = Field(default=None, min_length=1, max_length=200)
    status: str | None = None
    deadline: date | None = None
    clear_deadline: bool = False
    location: str | None = Field(default=None, max_length=200)
    url: str | None = Field(default=None, max_length=2000)
    jd: str | None = Field(default=None, max_length=40000)

    @field_validator("status")
    @classmethod
    def status_ok(cls, value: str | None) -> str | None:
        if value is not None and value not in APPLICATION_STATUSES:
            raise ValueError(f"status must be one of {APPLICATION_STATUSES}")
        return value

    @field_validator("url")
    @classmethod
    def url_ok(cls, value: str | None) -> str | None:
        if value is None:
            return value
        value = value.strip()
        if value and not (value.startswith("http://") or value.startswith("https://")):
            raise ValueError("url must start with http:// or https://")
        return value


class RequirementOut(BaseModel):
    id: str
    text: str
    kind: str

    model_config = {"from_attributes": True}


class AssessmentOut(BaseModel):
    id: str
    requirement_id: str
    status: str
    evidence_quote: str
    notes: str
    requirement: RequirementOut | None = None

    model_config = {"from_attributes": True}


class ApplicationOut(BaseModel):
    id: str
    company: str
    role: str
    status: str
    deadline: date | None
    location: str
    url: str
    jd: str
    fit_score: float | None
    fit_label: str | None
    analysis_mode: str | None
    created_at: datetime
    updated_at: datetime
    requirements: list[RequirementOut] = []
    assessments: list[AssessmentOut] = []

    model_config = {"from_attributes": True}


class AnalyzeRequest(BaseModel):
    jd: str | None = Field(default=None, max_length=40000)


class AnalyzeOut(BaseModel):
    application: ApplicationOut
    analysis_mode: str
    model: str | None = None
    warning: str | None = None
    score: float
    label: str
    coverage: float | None
    similarity: float
    experience: float | None
