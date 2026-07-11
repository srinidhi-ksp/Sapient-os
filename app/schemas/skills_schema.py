"""
Sapient OS — Skills Schemas
Pydantic v2 models for the Skills module.

A Skill represents one technology, language, tool, or concept
in the student's personal skill inventory.

Schema types:
  CreateSkillRequest      — what client sends to create a skill
  UpdateSkillRequest      — what client sends to update a skill
  MarkPracticedRequest    — what client sends to mark as practiced
  SkillResponse           — what the API returns for one skill
  SkillsListResponse      — what the API returns for a list of skills

Design decisions:
  - user_id is NEVER accepted from the client — always from JWT
  - skill_level uses Literal: Beginner / Intermediate / Advanced
    (app-enforced since DB has no CHECK constraint on this column)
  - category is free-text — students can write any category name
  - proficiency_percentage is 0-100
  - last_practiced is optional — skill can exist without practice date
  - MarkPracticedRequest optionally accepts increment_by to control
    how much proficiency increases when practiced
  - Uniqueness of skill_name per user is enforced in the service layer
    (not in DB schema for your scope — a soft check is enough)
"""

from typing import Optional, List, Literal
from pydantic import BaseModel, Field, field_validator
from datetime import date, datetime


# -------------------------------------------------------
# REQUEST SCHEMAS
# -------------------------------------------------------

class CreateSkillRequest(BaseModel):
    """
    Schema for adding a new skill to the student's inventory.

    Required:
      - skill_name : name of the skill (e.g. "Python", "Docker")

    Optional:
      - category             : grouping category
      - skill_level          : Beginner / Intermediate / Advanced
      - proficiency_percentage : 0 to 100
      - last_practiced       : date when last practiced
    """
    skill_name: str = Field(
        ...,
        min_length=1,
        max_length=100,
        description="Name of the skill or technology",
        examples=["Python"]
    )
    category: Optional[str] = Field(
        default=None,
        max_length=100,
        description="Category or domain of the skill",
        examples=["Programming Language"]
    )
    skill_level: Optional[Literal["Beginner", "Intermediate", "Advanced"]] = Field(
        default="Beginner",
        description="Current level: Beginner, Intermediate, or Advanced",
        examples=["Intermediate"]
    )
    proficiency_percentage: Optional[int] = Field(
        default=0,
        ge=0,
        le=100,
        description="Proficiency percentage from 0 to 100",
        examples=[65]
    )
    last_practiced: Optional[date] = Field(
        default=None,
        description="Date when this skill was last practiced (YYYY-MM-DD)",
        examples=["2025-06-15"]
    )

    @field_validator("skill_name")
    @classmethod
    def skill_name_must_not_be_blank(cls, v: str) -> str:
        if v.strip() == "":
            raise ValueError("skill_name cannot be blank or only spaces")
        return v.strip()

    @field_validator("category", mode="before")
    @classmethod
    def strip_category(cls, v):
        if isinstance(v, str):
            stripped = v.strip()
            return stripped if stripped != "" else None
        return v

    @field_validator("last_practiced")
    @classmethod
    def last_practiced_not_future(cls, v: date) -> date:
        """
        last_practiced should not be in the future.
        You cannot practice something tomorrow yet.
        """
        if v is not None and v > date.today():
            raise ValueError(
                f"last_practiced ({v}) cannot be in the future. "
                "You can only mark a past or today's date."
            )
        return v


class UpdateSkillRequest(BaseModel):
    """
    Schema for updating an existing skill.
    All fields optional — send only what you want to change.
    """
    skill_name: Optional[str] = Field(
        default=None,
        min_length=1,
        max_length=100,
        description="Updated skill name"
    )
    category: Optional[str] = Field(
        default=None,
        max_length=100,
        description="Updated category"
    )
    skill_level: Optional[Literal["Beginner", "Intermediate", "Advanced"]] = Field(
        default=None,
        description="Updated skill level"
    )
    proficiency_percentage: Optional[int] = Field(
        default=None,
        ge=0,
        le=100,
        description="Updated proficiency percentage"
    )
    last_practiced: Optional[date] = Field(
        default=None,
        description="Updated last practiced date"
    )

    @field_validator("skill_name")
    @classmethod
    def skill_name_must_not_be_blank(cls, v: str) -> str:
        if v is not None and v.strip() == "":
            raise ValueError("skill_name cannot be blank")
        return v.strip() if v else v

    @field_validator("category", mode="before")
    @classmethod
    def strip_category(cls, v):
        if isinstance(v, str):
            stripped = v.strip()
            return stripped if stripped != "" else None
        return v

    @field_validator("last_practiced")
    @classmethod
    def last_practiced_not_future(cls, v: date) -> date:
        if v is not None and v > date.today():
            raise ValueError("last_practiced cannot be in the future")
        return v


class MarkPracticedRequest(BaseModel):
    """
    Schema for the PATCH /skills/{id}/practiced endpoint.

    Sets last_practiced to today.

    Optionally increases proficiency_percentage by increment_by.
    Proficiency is capped at 100 — it will never go above 100
    even if increment pushes it over.

    Also optionally updates skill_level if student feels they
    have levelled up after practice.

    All fields optional:
      - If no body sent, just sets last_practiced to today
      - increment_by defaults to 0 (no auto-increment)
    """
    increment_by: Optional[int] = Field(
        default=0,
        ge=0,
        le=50,
        description=(
            "How much to increase proficiency_percentage by. "
            "Capped at 50 per practice session. "
            "Resulting percentage is capped at 100."
        ),
        examples=[5]
    )
    skill_level: Optional[Literal["Beginner", "Intermediate", "Advanced"]] = Field(
        default=None,
        description="Update skill level if you feel you've levelled up",
        examples=["Intermediate"]
    )


# -------------------------------------------------------
# RESPONSE SCHEMAS
# -------------------------------------------------------

class SkillResponse(BaseModel):
    """
    Complete skill object returned by the API.
    Includes all database fields.
    """
    id: str = Field(..., description="Skill UUID")
    user_id: str = Field(..., description="Owner user UUID")
    skill_name: str = Field(..., description="Skill name")
    category: Optional[str] = Field(None, description="Skill category")
    skill_level: Optional[str] = Field(None, description="Skill level")
    proficiency_percentage: int = Field(
        ...,
        description="Proficiency percentage 0-100"
    )
    last_practiced: Optional[date] = Field(None, description="Last practiced date")
    created_at: Optional[datetime] = Field(None, description="Creation time")
    updated_at: Optional[datetime] = Field(None, description="Last update time")

    model_config = {"from_attributes": True}


class SkillCreatedResponse(BaseModel):
    message: str = Field(default="Skill added successfully")
    skill: SkillResponse


class SkillUpdatedResponse(BaseModel):
    message: str = Field(default="Skill updated successfully")
    skill: SkillResponse


class SkillDeletedResponse(BaseModel):
    message: str = Field(default="Skill deleted successfully")
    id: str = Field(..., description="ID of the deleted skill")


class SkillsListResponse(BaseModel):
    """
    Returned by GET /skills/
    Includes a summary breakdown by skill level.
    This is useful for the dashboard and AI agents.
    """
    total: int = Field(..., description="Total number of skills")
    beginner_count: int = Field(..., description="Number of beginner skills")
    intermediate_count: int = Field(
        ..., description="Number of intermediate skills"
    )
    advanced_count: int = Field(..., description="Number of advanced skills")
    skills: List[SkillResponse]