"""
Sapient OS — Project Tasks Schemas
Pydantic v2 models for the Project Tasks module.

Project Tasks are nested inside Projects.
Every task belongs to exactly one project.

Difference from Study Tasks:
  - No estimated_hours or completed_hours fields
    (project tasks track milestones, not hours)
  - status values are the same: Pending / In Progress / Completed
  - deadline is validated against parent project deadline
    in the service layer

Schema types:
  CreateProjectTaskRequest  — what client sends to create a task
  UpdateProjectTaskRequest  — what client sends to update a task
  ProjectTaskResponse       — what API returns for one task
  ProjectTasksListResponse  — what API returns for a list of tasks
"""

from typing import Optional, List, Literal
from pydantic import BaseModel, Field, field_validator
from datetime import date, datetime


# -------------------------------------------------------
# REQUEST SCHEMAS
# -------------------------------------------------------

class CreateProjectTaskRequest(BaseModel):
    """
    Schema for creating a new project task.

    Required:
      - task_name : name of the development milestone

    Optional:
      - description : details about what this milestone involves
      - deadline    : when this task should be finished
    """
    task_name: str = Field(
        ...,
        min_length=2,
        max_length=300,
        description="Name of the project milestone or task",
        examples=["Implement authentication module"]
    )
    description: Optional[str] = Field(
        default=None,
        max_length=1000,
        description="Details about what this task involves",
        examples=[
            "Set up Supabase Auth, build signup, login, "
            "and get_current_user dependency"
        ]
    )
    deadline: Optional[date] = Field(
        default=None,
        description="Deadline for this task (YYYY-MM-DD)",
        examples=["2025-10-10"]
    )

    @field_validator("task_name")
    @classmethod
    def task_name_must_not_be_blank(cls, v: str) -> str:
        if v.strip() == "":
            raise ValueError(
                "task_name cannot be blank or only spaces"
            )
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


class UpdateProjectTaskRequest(BaseModel):
    """
    Schema for updating an existing project task.
    All fields optional — send only what you want to change.
    """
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
    deadline: Optional[date] = Field(
        default=None,
        description="Updated deadline"
    )
    status: Optional[Literal[
        "Pending",
        "In Progress",
        "Completed"
    ]] = Field(
        default=None,
        description="Updated status"
    )

    @field_validator("task_name")
    @classmethod
    def task_name_must_not_be_blank(cls, v: str) -> str:
        if v is not None and v.strip() == "":
            raise ValueError("task_name cannot be blank")
        return v.strip() if v else v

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
            raise ValueError("Deadline cannot be in the past")
        return v


# -------------------------------------------------------
# RESPONSE SCHEMAS
# -------------------------------------------------------

class ProjectTaskResponse(BaseModel):
    """
    Complete project task object returned by the API.
    Matches all columns in the project_tasks table.
    """
    id: str = Field(..., description="Task UUID")
    project_id: str = Field(..., description="Parent project UUID")
    task_name: str = Field(..., description="Task name")
    description: Optional[str] = Field(None, description="Task description")
    deadline: Optional[date] = Field(None, description="Task deadline")
    status: str = Field(..., description="Current status")
    created_at: Optional[datetime] = Field(None, description="Creation time")
    updated_at: Optional[datetime] = Field(None, description="Last update time")

    model_config = {"from_attributes": True}


class ProjectTaskCreatedResponse(BaseModel):
    """Returned after creating a project task."""
    message: str = Field(default="Project task created successfully")
    task: ProjectTaskResponse


class ProjectTaskUpdatedResponse(BaseModel):
    """Returned after updating a project task."""
    message: str = Field(default="Project task updated successfully")
    task: ProjectTaskResponse


class ProjectTaskDeletedResponse(BaseModel):
    """Returned after deleting a project task."""
    message: str = Field(default="Project task deleted successfully")
    id: str = Field(..., description="ID of the deleted task")


class ProjectTasksListResponse(BaseModel):
    """
    Returned by GET /projects/{project_id}/tasks/
    Includes task count summary by status.
    """
    project_id: str = Field(..., description="Parent project UUID")
    total: int = Field(..., description="Total number of tasks")
    completed: int = Field(..., description="Completed tasks")
    in_progress: int = Field(..., description="In-progress tasks")
    pending: int = Field(..., description="Pending tasks")
    tasks: List[ProjectTaskResponse]