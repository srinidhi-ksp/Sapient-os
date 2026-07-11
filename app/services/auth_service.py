"""
Sapient OS — Authentication Service
Business logic for all authentication operations.

Responsibilities:
  - Call Supabase Auth APIs
  - Handle Supabase errors and translate them
    into clean FastAPI HTTP exceptions
  - Return structured data to the controller

This layer does NOT know about HTTP requests or responses.
It only knows about business operations.
"""

import logging
from app.database.supabase import supabase
from app.utils.exceptions import unauthorized, bad_request, internal_error

logger = logging.getLogger(__name__)


def signup_user(email: str, password: str) -> dict:
    try:
        response = supabase.auth.sign_up({
            "email": email,
            "password": password
        })

        # Supabase returns a user object if signup succeeded
        if response.user is None:
            logger.error(f"Signup failed for {email}: no user in response")
            raise bad_request("Signup failed. Please try again.")

        logger.info(f"New user registered: {email}")

        return {
            "message": "Account created successfully. Please check your email to verify your account.",
            "email": email
        }

    except Exception as e:
        error_message = str(e).lower()

        # Supabase returns this message when email already exists
        if "already registered" in error_message or "already been registered" in error_message:
            raise bad_request("This email is already registered. Please login instead.")

        # If it is already an HTTPException from our utils, re-raise it
        from fastapi import HTTPException
        if isinstance(e, HTTPException):
            raise e

        logger.error(f"Unexpected signup error for {email}: {str(e)}")
        raise internal_error("Signup failed due to a server error. Please try again.")


def login_user(email: str, password: str) -> dict:
    try:
        response = supabase.auth.sign_in_with_password({
            "email": email,
            "password": password
        })

        # Supabase returns session with access_token on success
        if response.session is None:
            raise unauthorized("Login failed. Please check your email and password.")

        session = response.session
        user = response.user

        logger.info(f"User logged in: {email}")

        return {
            "access_token": session.access_token,
            "token_type": "bearer",
            "user": {
                "id": str(user.id),
                "email": user.email
            }
        }

    except Exception as e:
        error_message = str(e).lower()

        # Wrong credentials
        if "invalid login credentials" in error_message:
            raise unauthorized("Invalid email or password.")

        # Email not verified
        if "email not confirmed" in error_message:
            raise unauthorized("Please verify your email before logging in.")

        # Re-raise HTTPExceptions
        from fastapi import HTTPException
        if isinstance(e, HTTPException):
            raise e

        logger.error(f"Unexpected login error for {email}: {str(e)}")
        raise internal_error("Login failed due to a server error. Please try again.")


def get_user_by_id(user_id: str) -> dict:
    return {
        "user_id": user_id,
        "message": "Token is valid"
    }