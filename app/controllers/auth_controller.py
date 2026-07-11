"""
Sapient OS — Authentication Controller
Bridge between the API layer and the Auth Service.

Responsibilities:
  - Receive validated data from the API route
  - Call the appropriate service function
  - Return the service result to the API

This layer does NOT:
  - Contain business logic (that belongs in service)
  - Know about database operations (that belongs in repository)
  - Validate data (Pydantic schemas handle that)
"""

import logging
from app.services.auth_service import signup_user, login_user
from app.schemas.auth_schema import (
    SignUpRequest,
    LoginRequest,
    SignUpResponse,
    LoginResponse,
    CurrentUserResponse
)

logger = logging.getLogger(__name__)


def handle_signup(request: SignUpRequest) -> SignUpResponse:
    logger.info(f"Signup request received for: {request.email}")
    result = signup_user(
        email=request.email,
        password=request.password
    )
    return SignUpResponse(
        message=result["message"],
        email=result["email"]
    )


def handle_login(request: LoginRequest) -> LoginResponse:
    logger.info(f"Login request received for: {request.email}")
    result = login_user(
        email=request.email,
        password=request.password
    )
    return LoginResponse(
        access_token=result["access_token"],
        token_type=result["token_type"],
        user=result["user"]
    )


def handle_get_current_user(user_id: str, email: str) -> CurrentUserResponse:
    logger.info(f"Current user requested: {user_id}")
    return CurrentUserResponse(
        user_id=user_id,
        email=email
    )