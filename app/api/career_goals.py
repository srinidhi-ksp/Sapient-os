"""
Sapient OS — Career Goals API Routes
Defines all /career-goals/* endpoints.

Routes:
  POST   /career-goals/                Create a new career goal
  GET    /career-goals/                Get all career goals
  GET    /career-goals/{goal_id}       Get one career goal
  PUT    /career-goals/{goal_id}       Update a career goal
  DELETE /career-goals/{goal_id}       Delete a career goal
  PATCH  /career-goals/{goal_id}/progress  Update progress only

All routes are protected — valid JWT required.
The prefix "/career-goals" is applied in main.py.
"""

import logging
from fastapi import APIRouter, Depends, status

from app.schemas.career_goals_schema import (
    CreateCareerGoalRequest,
    UpdateCareerGoalRequest,
    UpdateCareerProgressRequest,
    CareerGoalResponse,
    CareerGoalCreatedResponse,
    CareerGoalUpdatedResponse,
    CareerGoalDeletedResponse,
    CareerGoalsListResponse
)
from app.controllers.career_goals_controller import (
    handle_create_career_goal,
    handle_get_all_career_goals,
    handle_get_career_goal,
    handle_update_career_goal,
    handle_delete_career_goal,
    handle_update_progress
)
from app.dependencies.auth import get_current_user

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post(
    "/",
    response_model=CareerGoalCreatedResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new career goal",
    description=(
        "Creates a new long-term career goal for the authenticated student. "
        "Only goal_title is required. target_date, if provided, must be future."
    )
)
def create_career_goal(
    request: CreateCareerGoalRequest,
    current_user: dict = Depends(get_current_user)
):
    logger.info(f"POST /career-goals/ by user: {current_user['user_id']}")
    return handle_create_career_goal(current_user["user_id"], request)


@router.get(
    "/",
    response_model=CareerGoalsListResponse,
    status_code=status.HTTP_200_OK,
    summary="Get all career goals",
    description=(
        "Returns all career goals for the authenticated student, "
        "most recently created first. Returns empty list if none exist."
    )
)
def get_all_career_goals(
    current_user: dict = Depends(get_current_user)
):
    logger.info(f"GET /career-goals/ by user: {current_user['user_id']}")
    return handle_get_all_career_goals(current_user["user_id"])


@router.get(
    "/{goal_id}",
    response_model=CareerGoalResponse,
    status_code=status.HTTP_200_OK,
    summary="Get a specific career goal",
    description=(
        "Returns one career goal by its ID. "
        "Returns 404 if not found or belongs to a different user."
    )
)
def get_career_goal(
    goal_id: str,
    current_user: dict = Depends(get_current_user)
):
    logger.info(
        f"GET /career-goals/{goal_id} by user: {current_user['user_id']}"
    )
    return handle_get_career_goal(goal_id, current_user["user_id"])


@router.put(
    "/{goal_id}",
    response_model=CareerGoalUpdatedResponse,
    status_code=status.HTTP_200_OK,
    summary="Update a career goal",
    description=(
        "Updates an existing career goal. "
        "All fields optional — send only what you want to change."
    )
)
def update_career_goal(
    goal_id: str,
    request: UpdateCareerGoalRequest,
    current_user: dict = Depends(get_current_user)
):
    logger.info(
        f"PUT /career-goals/{goal_id} by user: {current_user['user_id']}"
    )
    return handle_update_career_goal(goal_id, current_user["user_id"], request)


@router.delete(
    "/{goal_id}",
    response_model=CareerGoalDeletedResponse,
    status_code=status.HTTP_200_OK,
    summary="Delete a career goal",
    description=(
        "Permanently deletes a career goal. "
        "Returns 404 if not found or belongs to a different user."
    )
)
def delete_career_goal(
    goal_id: str,
    current_user: dict = Depends(get_current_user)
):
    logger.info(
        f"DELETE /career-goals/{goal_id} by user: {current_user['user_id']}"
    )
    return handle_delete_career_goal(goal_id, current_user["user_id"])


@router.patch(
    "/{goal_id}/progress",
    response_model=CareerGoalUpdatedResponse,
    status_code=status.HTTP_200_OK,
    summary="Update career goal progress",
    description=(
        "Updates the progress percentage of a career goal. "
        "Status is automatically updated: "
        "0% = Not Started, 1-99% = In Progress, 100% = Achieved."
    )
)
def update_progress(
    goal_id: str,
    request: UpdateCareerProgressRequest,
    current_user: dict = Depends(get_current_user)
):
    logger.info(
        f"PATCH /career-goals/{goal_id}/progress "
        f"by user: {current_user['user_id']}"
    )
    return handle_update_progress(goal_id, current_user["user_id"], request)