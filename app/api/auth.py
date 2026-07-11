"""
Sapient OS — Authentication API Routes
Defines all /auth/* endpoints.

Routes:
  POST /auth/signup    — Register new user
  POST /auth/login     — Login and get JWT token
  GET  /auth/me        — Get current user (protected)

The prefix "/auth" is applied in main.py when this router
is registered.
"""

import logging
from fastapi import APIRouter, Depends, status

from app.schemas.auth_schema import (
    SignUpRequest,
    LoginRequest,
    SignUpResponse,
    LoginResponse,
    CurrentUserResponse
)
from app.controllers.auth_controller import (
    handle_signup,
    handle_login,
    handle_get_current_user
)
from app.dependencies.auth import get_current_user

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post(
    "/signup",
    response_model=SignUpResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user",
    description=(
        "Creates a new user account. "
        "A verification email will be sent. "
        "The user must verify their email before logging in."
    )
)
def signup(request: SignUpRequest):
    logger.info(f"POST /auth/signup called for {request.email}")
    return handle_signup(request)


@router.post(
    "/login",
    response_model=LoginResponse,
    status_code=status.HTTP_200_OK,
    summary="Login with email and password",
    description=(
        "Authenticates the user and returns a JWT access token. "
        "Use this token in the Authorization header as: Bearer <token>"
    )
)
def login(request: LoginRequest):
    logger.info(f"POST /auth/login called for {request.email}")
    return handle_login(request)


@router.get(
    "/me",
    response_model=CurrentUserResponse,
    status_code=status.HTTP_200_OK,
    summary="Get current authenticated user",
    description=(
        "Returns the identity of the currently authenticated user. "
        "Requires a valid JWT token in the Authorization header. "
        "Use this to verify your token is working."
    )
)
def get_me(current_user: dict = Depends(get_current_user)):
    logger.info(f"GET /auth/me called by user: {current_user['user_id']}")
    return handle_get_current_user(
        user_id=current_user["user_id"],
        email=current_user["email"]
    )