"""
Sapient OS — Projects Schemas
Pydantic v2 models for the Projects module.

A Project represents a technical project the student is
building or has built — part of their portfolio.

Schema types:
  CreateProjectRequest      — what client sends to create a project
  UpdateProjectRequest      — what client sends to update a project
  UpdateProjectProgressRequest — progress-only update
  ProjectResponse           — what the API returns for one project
  ProjectsListResponse      — what the API returns for a list

Design decisions:
  - user_id is NEVER accepted from the client — always from JWT
  - project_title is the only required field
  - deadline is optional (unlike exam_date in study_goals)
  - status uses Literal: Planning / In Progress / Completed / On Hold
    (app-enforced since DB has no CHECK constraint on this column)
  - tech_stack is a free-text comma-separated string
    e.g. "FastAPI, Supabase, PostgreSQL"
  - github_url is optional and validated as a URL format
  - completion_percentage drives status auto-update in PATCH /progress:
      0%      → Planning
      1-99%   → In Progress
      100%    → Completed
"""

from typing import Optional, List, Literal
from pydantic import BaseModel, Field, field_validator, AnyHttpUrl
from datetime import date, datetime


# -------------------------------------------------------
# REQUEST SCHEMAS
# -------------------------------------------------------

class CreateProjectRequest(BaseModel):
    """
    Schema for creating a new project.

    Required:
      - project_title : name of the project

    Optional:
      - domain        : field/area (e.g. "AI", "Web Development")
      - description   : what the project does
      - tech_stack    : comma-separated technologies used
      - github_url    : link to the repository
      - deadline      : target completion date
    """
    project_title: str = Field(
        ...,
        min_length=2,
        max_length=200,
        description="Name or title of the project",
        examples=["Sapient OS — Agentic Student OS"]
    )
    domain: Optional[str] = Field(
        default=None,
        max_length=100,
        description="Domain or field of the project",
        examples=["Artificial Intelligence"]
    )
    description: Optional[str] = Field(
        default=None,
        max_length=2000,
        description="Description of what the project does",
        examples=["An agentic platform that helps students manage goals"]
    )
    tech_stack: Optional[str] = Field(
        default=None,
        max_length=500,
        description="Comma-separated list of technologies used",
        examples=["FastAPI, Supabase, PostgreSQL, LangGraph, React"]
    )
    github_url: Optional[str] = Field(
        default=None,
        max_length=300,
        description="GitHub repository URL",
        examples=["https://github.com/username/project-name"]
    )
    deadline: Optional[date] = Field(
        default=None,
        description="Target completion date (YYYY-MM-DD)",
        examples=["2025-11-30"]
    )

    @field_validator("project_title")
    @classmethod
    def project_title_must_not_be_blank(cls, v: str) -> str:
        if v.strip() == "":
            raise ValueError("project_title cannot be blank or only spaces")
        return v.strip()

    @field_validator("domain", "description", "tech_stack", mode="before")
    @classmethod
    def strip_optional_strings(cls, v):
        if isinstance(v, str):
            stripped = v.strip()
            return stripped if stripped != "" else None
        return v

    @field_validator("github_url")
    @classmethod
    def validate_github_url(cls, v: str) -> str:
        """
        Validate that github_url starts with http:// or https://
        We do a simple prefix check rather than full URL parsing
        to keep the validation easy to understand and explain in viva.
        """
        if v is not None:
            v = v.strip()
            if v == "":
                return None
            if not (v.startswith("http://") or v.startswith("https://")):
                raise ValueError(
                    "github_url must be a valid URL starting with "
                    "http:// or https://"
                )
        return v

    @field_validator("deadline")
    @classmethod
    def deadline_must_be_future(cls, v: date) -> date:
        if v is not None and v < date.today():
            raise ValueError(
                f"Deadline {v} is in the past. "
                "Please provide a future date or leave it blank."
            )
        return v


class UpdateProjectRequest(BaseModel):
    """
    Schema for updating an existing project.
    All fields optional — send only what you want to change.
    """
    project_title: Optional[str] = Field(
        default=None,
        min_length=2,
        max_length=200,
        description="Updated project title"
    )
    domain: Optional[str] = Field(
        default=None,
        max_length=100,
        description="Updated domain"
    )
    description: Optional[str] = Field(
        default=None,
        max_length=2000,
        description="Updated description"
    )
    tech_stack: Optional[str] = Field(
        default=None,
        max_length=500,
        description="Updated tech stack"
    )
    github_url: Optional[str] = Field(
        default=None,
        max_length=300,
        description="Updated GitHub URL"
    )
    deadline: Optional[date] = Field(
        default=None,
        description="Updated deadline"
    )
    status: Optional[Literal[
        "Planning",
        "In Progress",
        "Completed",
        "On Hold"
    ]] = Field(
        default=None,
        description="Updated status"
    )

    @field_validator("project_title")
    @classmethod
    def project_title_must_not_be_blank(cls, v: str) -> str:
        if v is not None and v.strip() == "":
            raise ValueError("project_title cannot be blank")
        return v.strip() if v else v

    @field_validator("domain", "description", "tech_stack", mode="before")
    @classmethod
    def strip_optional_strings(cls, v):
        if isinstance(v, str):
            stripped = v.strip()
            return stripped if stripped != "" else None
        return v

    @field_validator("github_url")
    @classmethod
    def validate_github_url(cls, v: str) -> str:
        if v is not None:
            v = v.strip()
            if v == "":
                return None
            if not (v.startswith("http://") or v.startswith("https://")):
                raise ValueError(
                    "github_url must start with http:// or https://"
                )
        return v

    @field_validator("deadline")
    @classmethod
    def deadline_must_be_future(cls, v: date) -> date:
        if v is not None and v < date.today():
            raise ValueError("Deadline cannot be in the past")
        return v


class UpdateProjectProgressRequest(BaseModel):
    """
    Schema for the dedicated progress update endpoint.
    PATCH /projects/{id}/progress

    completion_percentage drives automatic status update:
      0%      → Planning
      1-99%   → In Progress
      100%    → Completed
    """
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

class ProjectResponse(BaseModel):
    """
    Complete project object returned by the API.
    """
    id: str = Field(..., description="Project UUID")
    user_id: str = Field(..., description="Owner user UUID")
    project_title: str = Field(..., description="Project title")
    domain: Optional[str] = Field(None, description="Project domain")
    description: Optional[str] = Field(None, description="Project description")
    tech_stack: Optional[str] = Field(None, description="Technologies used")
    github_url: Optional[str] = Field(None, description="GitHub URL")
    deadline: Optional[date] = Field(None, description="Target completion date")
    status: str = Field(..., description="Current status")
    completion_percentage: int = Field(..., description="Completion percentage")
    created_at: Optional[datetime] = Field(None, description="Creation time")
    updated_at: Optional[datetime] = Field(None, description="Last update time")

    model_config = {"from_attributes": True}


class ProjectCreatedResponse(BaseModel):
    message: str = Field(default="Project created successfully")
    project: ProjectResponse


class ProjectUpdatedResponse(BaseModel):
    message: str = Field(default="Project updated successfully")
    project: ProjectResponse


class ProjectDeletedResponse(BaseModel):
    message: str = Field(default="Project deleted successfully")
    id: str = Field(..., description="ID of the deleted project")


class ProjectsListResponse(BaseModel):
    """
    Returned by GET /projects/
    Includes a status breakdown summary.
    """
    total: int = Field(..., description="Total number of projects")
    planning_count: int = Field(..., description="Projects in Planning")
    in_progress_count: int = Field(..., description="Projects In Progress")
    completed_count: int = Field(..., description="Completed projects")
    on_hold_count: int = Field(..., description="Projects On Hold")
    projects: List[ProjectResponse]