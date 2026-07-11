"""
Sapient OS — Study Tasks Schemas
Pydantic v2 models for the Study Tasks module.

Study Tasks are nested inside Study Goals.
Every task belongs to exactly one study goal.

Schema types:
  CreateStudyTaskRequest   — what client sends to create a task
  UpdateStudyTaskRequest   — what client sends to update a task
  StudyTaskResponse        — what the API returns for one task
  StudyTasksListResponse   — what the API returns for a list of tasks

Design decisions:
  - study_goal_id is NEVER accepted from the request body
    It always comes from the URL path parameter (goal_id)
  - user_id is NEVER accepted from the request body
    It always comes from the JWT token
  - status has fixed allowed values
  - completed_hours cannot exceed estimated_hours
    (validated in service layer)
  - deadline should not be after the parent goal's exam_date
    (validated in service layer)
"""

from typing import Optional, List
from typing import Literal
from pydantic import BaseModel, Field, field_validator
from datetime import date, datetime


# -------------------------------------------------------
# REQUEST SCHEMAS
# -------------------------------------------------------

class CreateStudyTaskRequest(BaseModel):
    task_name: str = Field(
        ...,
        min_length=2,
        max_length=300,
        description="Name of the study task",
        examples=["Study Unit 1: ER Model and Entity Sets"]
    )
    description: Optional[str] = Field(
        default=None,
        max_length=1000,
        description="Detailed description of what this task covers",
        examples=["Cover ER diagrams, entity types, relationship types, and weak entities"]
    )
    estimated_hours: Optional[int] = Field(
        default=None,
        ge=1,
        le=200,
        description="Estimated hours needed to complete this task",
        examples=[5]
    )
    deadline: Optional[date] = Field(
        default=None,
        description="Deadline for completing this task (YYYY-MM-DD)",
        examples=["2025-10-01"]
    )

    @field_validator("task_name")
    @classmethod
    def task_name_must_not_be_blank(cls, v: str) -> str:
        if v.strip() == "":
            raise ValueError("task_name cannot be blank or only spaces")
        return v.strip()

    @field_validator("description", mode="before")
    @classmethod
    def strip_description(cls, v):
        if isinstance(v, str):
            stripped = v.strip()
            return stripped if stripped != "" else None
        return v

    @field_validator("deadline")
    @classmethod
    def deadline_must_be_future(cls, v: date) -> date:
        if v is not None and v < date.today():
            raise ValueError(
                f"Deadline {v} is in the past. "
                "Please provide a future deadline."
            )
        return v


class UpdateStudyTaskRequest(BaseModel):
    task_name: Optional[str] = Field(
        default=None,
        min_length=2,
        max_length=300,
        description="Updated task name"
    )
    description: Optional[str] = Field(
        default=None,
        max_length=1000,
        description="Updated description"
    )
    estimated_hours: Optional[int] = Field(
        default=None,
        ge=1,
        le=200,
        description="Updated estimated hours"
    )
    completed_hours: Optional[int] = Field(
        default=None,
        ge=0,
        le=200,
        description="Actual hours spent on this task so far",
        examples=[3]
    )
    deadline: Optional[date] = Field(
        default=None,
        description="Updated deadline"
    )
    status: Optional[Literal["Pending", "In Progress", "Completed"]] = Field(
        default=None,
        description="Updated status"
    )

    @field_validator("task_name")
    @classmethod
    def task_name_must_not_be_blank(cls, v: str) -> str:
        if v is not None and v.strip() == "":
            raise ValueError("task_name cannot be blank")
        return v.strip() if v else v

    @field_validator("deadline")
    @classmethod
    def deadline_must_be_future(cls, v: date) -> date:
        if v is not None and v < date.today():
            raise ValueError("Deadline cannot be in the past")
        return v


# -------------------------------------------------------
# RESPONSE SCHEMAS
# -------------------------------------------------------

class StudyTaskResponse(BaseModel):
    id: str = Field(..., description="Task UUID")
    study_goal_id: str = Field(..., description="Parent goal UUID")
    task_name: str = Field(..., description="Task name")
    description: Optional[str] = Field(None, description="Task description")
    estimated_hours: Optional[int] = Field(None, description="Estimated hours")
    completed_hours: int = Field(
        ...,
        description="Hours spent so far (default 0)"
    )
    deadline: Optional[date] = Field(None, description="Task deadline")
    status: str = Field(..., description="Current status")
    created_at: Optional[datetime] = Field(None, description="Creation time")
    updated_at: Optional[datetime] = Field(None, description="Last update time")

    model_config = {"from_attributes": True}


class StudyTaskCreatedResponse(BaseModel):
    message: str = Field(default="Study task created successfully")
    task: StudyTaskResponse


class StudyTaskUpdatedResponse(BaseModel):
    message: str = Field(default="Study task updated successfully")
    task: StudyTaskResponse


class StudyTaskDeletedResponse(BaseModel):
    message: str = Field(default="Study task deleted successfully")
    id: str = Field(..., description="ID of the deleted task")


class StudyTasksListResponse(BaseModel):
    goal_id: str = Field(..., description="Parent goal UUID")
    total: int = Field(..., description="Total number of tasks")
    completed: int = Field(..., description="Number of completed tasks")
    in_progress: int = Field(..., description="Number of in-progress tasks")
    pending: int = Field(..., description="Number of pending tasks")
    tasks: List[StudyTaskResponse]