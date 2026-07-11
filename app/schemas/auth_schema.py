"""
Sapient OS — Authentication Schemas
Pydantic v2 models for request validation and response shaping.

These schemas define:
  - What data the API accepts (Request schemas)
  - What data the API returns (Response schemas)

Pydantic automatically validates incoming data against these schemas.
If the data does not match, FastAPI returns 422 automatically.
"""

from pydantic import BaseModel, EmailStr, Field


# -------------------------------------------------------
# REQUEST SCHEMAS
# These define what the client must send to the API.
# -------------------------------------------------------

class SignUpRequest(BaseModel):
    email: EmailStr = Field(
        ...,
        description="Valid email address",
        examples=["student@college.edu"]
    )
    password: str = Field(
        ...,
        min_length=8,
        description="Password with minimum 8 characters",
        examples=["SecurePass@123"]
    )


class LoginRequest(BaseModel):
    email: EmailStr = Field(
        ...,
        description="Registered email address",
        examples=["student@college.edu"]
    )
    password: str = Field(
        ...,
        min_length=1,
        description="Account password",
        examples=["SecurePass@123"]
    )


# -------------------------------------------------------
# RESPONSE SCHEMAS
# These define what the API returns to the client.
# -------------------------------------------------------

class UserResponse(BaseModel):
    id: str = Field(..., description="Supabase user UUID")
    email: str = Field(..., description="User email address")


class SignUpResponse(BaseModel):
    message: str = Field(
        ...,
        description="Success message",
        examples=["Account created. Please verify your email."]
    )
    email: str = Field(
        ...,
        description="The email that was registered"
    )


class LoginResponse(BaseModel):
    access_token: str = Field(
        ...,
        description="JWT Bearer token for authentication"
    )
    token_type: str = Field(
        default="bearer",
        description="Always 'bearer'"
    )
    user: UserResponse = Field(
        ...,
        description="Authenticated user details"
    )


class CurrentUserResponse(BaseModel):
    user_id: str = Field(..., description="Supabase user UUID")
    email: str = Field(..., description="User email address")


class MessageResponse(BaseModel):
    message: str