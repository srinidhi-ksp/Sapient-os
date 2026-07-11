"""
Sapient OS — Profile Schemas
Pydantic v2 models for the profile module.

Three types of schemas:
  - CreateProfileRequest  : what the client sends to create a profile
  - UpdateProfileRequest  : what the client sends to update a profile
  - ProfileResponse       : what the API returns when profile is fetched

Design decisions:
  - email is NOT in CreateProfileRequest because we take it from the JWT token
  - user_id is NOT in any request schema because we take it from the JWT token
  - All profile fields except full_name are optional in update
    so the student can update just one field at a time
"""

from typing import Optional
from pydantic import BaseModel, Field, field_validator
from datetime import datetime


# -------------------------------------------------------
# REQUEST SCHEMAS
# -------------------------------------------------------

class CreateProfileRequest(BaseModel):
    full_name: str = Field(
        ...,
        min_length=2,
        max_length=100,
        description="Student's full name",
        examples=["Sri Krishnan"]
    )
    college: Optional[str] = Field(
        default=None,
        max_length=200,
        description="College or university name",
        examples=["Mepco Schlenk Engineering College"]
    )
    department: Optional[str] = Field(
        default=None,
        max_length=100,
        description="Department name",
        examples=["Computer Science and Engineering"]
    )
    year_of_study: Optional[int] = Field(
        default=None,
        ge=1,
        le=8,
        description="Current year of study (1 to 8)",
        examples=[4]
    )
    cgpa: Optional[float] = Field(
        default=None,
        ge=0.0,
        le=10.0,
        description="Current CGPA (0.0 to 10.0)",
        examples=[8.5]
    )
    career_goal: Optional[str] = Field(
        default=None,
        max_length=300,
        description="Primary career goal or aspiration",
        examples=["Become a Cloud Engineer at Amazon"]
    )
    daily_free_hours: Optional[int] = Field(
        default=None,
        ge=0,
        le=24,
        description="Hours available for studying per day",
        examples=[3]
    )

    @field_validator("full_name")
    @classmethod
    def full_name_must_not_be_blank(cls, v: str) -> str:
        """Reject full_name that is only spaces."""
        if v.strip() == "":
            raise ValueError("full_name cannot be blank or only spaces")
        return v.strip()

    @field_validator("college", "department", "career_goal", mode="before")
    @classmethod
    def strip_string_fields(cls, v):
        """Remove leading/trailing spaces from string fields."""
        if isinstance(v, str):
            return v.strip() if v.strip() != "" else None
        return v


class UpdateProfileRequest(BaseModel):
    full_name: Optional[str] = Field(
        default=None,
        min_length=2,
        max_length=100,
        description="Updated full name",
        examples=["Sri Krishnan R"]
    )
    college: Optional[str] = Field(
        default=None,
        max_length=200,
        description="Updated college name"
    )
    department: Optional[str] = Field(
        default=None,
        max_length=100,
        description="Updated department"
    )
    year_of_study: Optional[int] = Field(
        default=None,
        ge=1,
        le=8,
        description="Updated year of study"
    )
    cgpa: Optional[float] = Field(
        default=None,
        ge=0.0,
        le=10.0,
        description="Updated CGPA"
    )
    career_goal: Optional[str] = Field(
        default=None,
        max_length=300,
        description="Updated career goal"
    )
    daily_free_hours: Optional[int] = Field(
        default=None,
        ge=0,
        le=24,
        description="Updated daily free hours"
    )

    @field_validator("full_name")
    @classmethod
    def full_name_must_not_be_blank(cls, v: str) -> str:
        if v is not None and v.strip() == "":
            raise ValueError("full_name cannot be blank")
        return v.strip() if v else v

    @field_validator("college", "department", "career_goal", mode="before")
    @classmethod
    def strip_string_fields(cls, v):
        if isinstance(v, str):
            return v.strip() if v.strip() != "" else None
        return v


# -------------------------------------------------------
# RESPONSE SCHEMAS
# -------------------------------------------------------

class ProfileResponse(BaseModel):
    id: str = Field(..., description="Profile UUID")
    user_id: str = Field(..., description="Auth user UUID")
    full_name: str = Field(..., description="Student full name")
    email: str = Field(..., description="Student email")
    college: Optional[str] = Field(None, description="College name")
    department: Optional[str] = Field(None, description="Department")
    year_of_study: Optional[int] = Field(None, description="Year of study")
    cgpa: Optional[float] = Field(None, description="CGPA")
    career_goal: Optional[str] = Field(None, description="Career goal")
    daily_free_hours: Optional[int] = Field(None, description="Daily free hours")
    created_at: Optional[datetime] = Field(None, description="Profile creation time")
    updated_at: Optional[datetime] = Field(None, description="Last update time")

    model_config = {"from_attributes": True}


class ProfileCreatedResponse(BaseModel):
    message: str = Field(
        default="Profile created successfully",
        description="Success message"
    )
    profile: ProfileResponse = Field(
        ...,
        description="The newly created profile"
    )


class ProfileUpdatedResponse(BaseModel):
    message: str = Field(
        default="Profile updated successfully",
        description="Success message"
    )
    profile: ProfileResponse = Field(
        ...,
        description="The updated profile"
    )