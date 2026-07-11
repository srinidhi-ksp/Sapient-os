"""
Sapient OS — Study Goals Schemas
Pydantic v2 models for the Study Goals module.

Schema types:
  CreateStudyGoalRequest  — what client sends to create a goal
  UpdateStudyGoalRequest  — what client sends to update a goal
  UpdateProgressRequest   — what client sends to update progress only
  StudyGoalResponse       — what the API returns for one goal
  StudyGoalsListResponse  — what the API returns for list of goals

Design decisions:
  - user_id is NEVER accepted from the client
    It always comes from the JWT token (security rule)
  - status has fixed allowed values enforced by Literal type
  - priority has fixed allowed values enforced by Literal type
  - exam_date must be a future date (validated in service layer)
  - completion_percentage is 0-100
"""

from typing import Optional, List
from typing import Literal
from pydantic import BaseModel, Field, field_validator
from datetime import date, datetime


# -------------------------------------------------------
# REQUEST SCHEMAS
# -------------------------------------------------------

class CreateStudyGoalRequest(BaseModel):
    subject: str = Field(
        ...,
        min_length=2,
        max_length=200,
        description="Subject name",
        examples=["Database Management Systems"]
    )
    exam_name: str = Field(
        ...,
        min_length=2,
        max_length=200,
        description="Name of the exam",
        examples=["End Semester Examination"]
    )
    exam_date: date = Field(
        ...,
        description="Date of the exam in YYYY-MM-DD format",
        examples=["2025-11-15"]
    )
    target_score: Optional[int] = Field(
        default=None,
        ge=0,
        le=100,
        description="Target score percentage (0 to 100)",
        examples=[85]
    )
    study_hours: Optional[int] = Field(
        default=None,
        ge=1,
        le=1000,
        description="Total planned study hours",
        examples=[40]
    )
    priority: Optional[Literal["High", "Medium", "Low"]] = Field(
        default="Medium",
        description="Priority level: High, Medium, or Low",
        examples=["High"]
    )

    @field_validator("subject", "exam_name")
    @classmethod
    def must_not_be_blank(cls, v: str) -> str:
        if v.strip() == "":
            raise ValueError("This field cannot be blank or only spaces")
        return v.strip()

    @field_validator("exam_date")
    @classmethod
    def exam_date_must_be_future(cls, v: date) -> date:
        if v < date.today():
            raise ValueError(
                f"Exam date {v} is in the past. "
                "Please provide a future exam date."
            )
        return v


class UpdateStudyGoalRequest(BaseModel):
    subject: Optional[str] = Field(
        default=None,
        min_length=2,
        max_length=200,
        description="Updated subject name"
    )
    exam_name: Optional[str] = Field(
        default=None,
        min_length=2,
        max_length=200,
        description="Updated exam name"
    )
    exam_date: Optional[date] = Field(
        default=None,
        description="Updated exam date in YYYY-MM-DD format"
    )
    target_score: Optional[int] = Field(
        default=None,
        ge=0,
        le=100,
        description="Updated target score"
    )
    study_hours: Optional[int] = Field(
        default=None,
        ge=1,
        le=1000,
        description="Updated planned study hours"
    )
    priority: Optional[Literal["High", "Medium", "Low"]] = Field(
        default=None,
        description="Updated priority"
    )
    status: Optional[Literal["Pending", "In Progress", "Completed"]] = Field(
        default=None,
        description="Updated status"
    )

    @field_validator("subject", "exam_name")
    @classmethod
    def must_not_be_blank(cls, v: str) -> str:
        if v is not None and v.strip() == "":
            raise ValueError("This field cannot be blank")
        return v.strip() if v else v

    @field_validator("exam_date")
    @classmethod
    def exam_date_must_be_future(cls, v: date) -> date:
        if v is not None and v < date.today():
            raise ValueError("Exam date cannot be in the past")
        return v


class UpdateProgressRequest(BaseModel):
    completion_percentage: int = Field(
        ...,
        ge=0,
        le=100,
        description="Completion percentage (0 to 100)",
        examples=[45]
    )


# -------------------------------------------------------
# RESPONSE SCHEMAS
# -------------------------------------------------------

class StudyGoalResponse(BaseModel):
    id: str = Field(..., description="Study goal UUID")
    user_id: str = Field(..., description="Owner user UUID")
    subject: str = Field(..., description="Subject name")
    exam_name: str = Field(..., description="Exam name")
    exam_date: date = Field(..., description="Exam date")
    target_score: Optional[int] = Field(None, description="Target score")
    study_hours: Optional[int] = Field(None, description="Planned study hours")
    priority: Optional[str] = Field(None, description="Priority level")
    status: str = Field(..., description="Current status")
    completion_percentage: int = Field(..., description="Progress percentage")
    created_at: Optional[datetime] = Field(None, description="Creation timestamp")
    updated_at: Optional[datetime] = Field(None, description="Last update timestamp")

    model_config = {"from_attributes": True}


class StudyGoalCreatedResponse(BaseModel):
    message: str = Field(default="Study goal created successfully")
    study_goal: StudyGoalResponse


class StudyGoalUpdatedResponse(BaseModel):
    message: str = Field(default="Study goal updated successfully")
    study_goal: StudyGoalResponse


class StudyGoalDeletedResponse(BaseModel):
    message: str = Field(default="Study goal deleted successfully")
    id: str = Field(..., description="ID of the deleted goal")


class StudyGoalsListResponse(BaseModel):
    total: int = Field(..., description="Total number of study goals")
    study_goals: List[StudyGoalResponse]