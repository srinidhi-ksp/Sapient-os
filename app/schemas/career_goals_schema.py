"""
Sapient OS — Career Goals Schemas
Pydantic v2 models for the Career Goals module.

A Career Goal represents a long-term career objective,
distinct from a Study Goal (exam-scoped) and existing at
a months-to-years time horizon.

Schema types:
  CreateCareerGoalRequest  — what client sends to create a goal
  UpdateCareerGoalRequest  — what client sends to update a goal
  UpdateCareerProgressRequest — progress-only update
  CareerGoalResponse       — what the API returns for one goal
  CareerGoalsListResponse  — what the API returns for a list

Design decisions:
  - user_id is NEVER accepted from the client — always from JWT
  - status uses a fixed Literal set: Not Started / In Progress / Achieved
    (app-enforced since the DB has no CHECK constraint on this column)
  - target_date is optional — a career goal can exist without
    a fixed deadline, unlike a study goal which always has an exam_date
  - target_date, if provided, must be in the future
"""

from typing import Optional, List, Literal
from pydantic import BaseModel, Field, field_validator
from datetime import date, datetime


# -------------------------------------------------------
# REQUEST SCHEMAS
# -------------------------------------------------------

class CreateCareerGoalRequest(BaseModel):
    """
    Schema for creating a new career goal.

    Required:
      - goal_title : a short name for the career objective

    Optional:
      - target_company : the company the student is aiming for
      - target_role     : the specific role/title being targeted
      - target_date     : when the student hopes to achieve this
    """
    goal_title: str = Field(
        ...,
        min_length=2,
        max_length=200,
        description="Short name of the career goal",
        examples=["Become a Cloud Engineer"]
    )
    target_company: Optional[str] = Field(
        default=None,
        max_length=200,
        description="Target company, if any",
        examples=["Amazon"]
    )
    target_role: Optional[str] = Field(
        default=None,
        max_length=200,
        description="Target job role/title",
        examples=["Cloud Support Associate"]
    )
    target_date: Optional[date] = Field(
        default=None,
        description="Target date to achieve this goal (YYYY-MM-DD)",
        examples=["2026-06-01"]
    )

    @field_validator("goal_title")
    @classmethod
    def goal_title_must_not_be_blank(cls, v: str) -> str:
        if v.strip() == "":
            raise ValueError("goal_title cannot be blank or only spaces")
        return v.strip()

    @field_validator("target_company", "target_role", mode="before")
    @classmethod
    def strip_optional_strings(cls, v):
        if isinstance(v, str):
            stripped = v.strip()
            return stripped if stripped != "" else None
        return v

    @field_validator("target_date")
    @classmethod
    def target_date_must_be_future(cls, v: date) -> date:
        if v is not None and v < date.today():
            raise ValueError(
                f"Target date {v} is in the past. "
                "Please provide a future date, or leave it blank."
            )
        return v


class UpdateCareerGoalRequest(BaseModel):
    """
    Schema for updating an existing career goal.
    All fields optional — send only what you want to change.

    status is included here (unlike Study Goals, where status
    changes through completion_percentage logic). Career goal
    status is a more direct, manually-set field since there is
    no child task table driving it automatically yet.
    """
    goal_title: Optional[str] = Field(
        default=None,
        min_length=2,
        max_length=200,
        description="Updated goal title"
    )
    target_company: Optional[str] = Field(
        default=None,
        max_length=200,
        description="Updated target company"
    )
    target_role: Optional[str] = Field(
        default=None,
        max_length=200,
        description="Updated target role"
    )
    target_date: Optional[date] = Field(
        default=None,
        description="Updated target date"
    )
    status: Optional[Literal["Not Started", "In Progress", "Achieved"]] = Field(
        default=None,
        description="Updated status"
    )

    @field_validator("goal_title")
    @classmethod
    def goal_title_must_not_be_blank(cls, v: str) -> str:
        if v is not None and v.strip() == "":
            raise ValueError("goal_title cannot be blank")
        return v.strip() if v else v

    @field_validator("target_company", "target_role", mode="before")
    @classmethod
    def strip_optional_strings(cls, v):
        if isinstance(v, str):
            stripped = v.strip()
            return stripped if stripped != "" else None
        return v

    @field_validator("target_date")
    @classmethod
    def target_date_must_be_future(cls, v: date) -> date:
        if v is not None and v < date.today():
            raise ValueError("Target date cannot be in the past")
        return v


class UpdateCareerProgressRequest(BaseModel):
    """
    Schema for the dedicated progress update endpoint.
    PATCH /career-goals/{id}/progress
    """
    progress: int = Field(
        ...,
        ge=0,
        le=100,
        description="Progress percentage (0 to 100)",
        examples=[35]
    )


# -------------------------------------------------------
# RESPONSE SCHEMAS
# -------------------------------------------------------

class CareerGoalResponse(BaseModel):
    """Complete career goal object returned by the API."""
    id: str = Field(..., description="Career goal UUID")
    user_id: str = Field(..., description="Owner user UUID")
    goal_title: str = Field(..., description="Goal title")
    target_company: Optional[str] = Field(None, description="Target company")
    target_role: Optional[str] = Field(None, description="Target role")
    target_date: Optional[date] = Field(None, description="Target date")
    progress: int = Field(..., description="Progress percentage")
    status: str = Field(..., description="Current status")
    created_at: Optional[datetime] = Field(None, description="Creation time")
    updated_at: Optional[datetime] = Field(None, description="Last update time")

    model_config = {"from_attributes": True}


class CareerGoalCreatedResponse(BaseModel):
    message: str = Field(default="Career goal created successfully")
    career_goal: CareerGoalResponse


class CareerGoalUpdatedResponse(BaseModel):
    message: str = Field(default="Career goal updated successfully")
    career_goal: CareerGoalResponse


class CareerGoalDeletedResponse(BaseModel):
    message: str = Field(default="Career goal deleted successfully")
    id: str = Field(..., description="ID of the deleted goal")


class CareerGoalsListResponse(BaseModel):
    total: int = Field(..., description="Total number of career goals")
    career_goals: List[CareerGoalResponse]