"""
Sapient OS — Career Goals Controller
Bridge between API layer and Career Goals Service.
"""

import logging
from typing import List
from app.services.career_goals_service import (
    create_new_career_goal,
    get_all_goals_for_user,
    get_single_goal,
    update_existing_goal,
    delete_existing_goal,
    update_goal_progress
)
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

logger = logging.getLogger(__name__)


def handle_create_career_goal(
    user_id: str,
    request: CreateCareerGoalRequest
) -> CareerGoalCreatedResponse:
    """Handles POST /career-goals/"""
    goal_data = request.model_dump()
    new_goal = create_new_career_goal(user_id, goal_data)
    return CareerGoalCreatedResponse(
        message="Career goal created successfully",
        career_goal=CareerGoalResponse(**new_goal)
    )


def handle_get_all_career_goals(user_id: str) -> CareerGoalsListResponse:
    """Handles GET /career-goals/"""
    goals = get_all_goals_for_user(user_id)
    return CareerGoalsListResponse(
        total=len(goals),
        career_goals=[CareerGoalResponse(**g) for g in goals]
    )


def handle_get_career_goal(
    goal_id: str,
    user_id: str
) -> CareerGoalResponse:
    """Handles GET /career-goals/{id}"""
    goal = get_single_goal(goal_id, user_id)
    return CareerGoalResponse(**goal)


def handle_update_career_goal(
    goal_id: str,
    user_id: str,
    request: UpdateCareerGoalRequest
) -> CareerGoalUpdatedResponse:
    """Handles PUT /career-goals/{id}"""
    update_data = request.model_dump()
    updated_goal = update_existing_goal(goal_id, user_id, update_data)
    return CareerGoalUpdatedResponse(
        message="Career goal updated successfully",
        career_goal=CareerGoalResponse(**updated_goal)
    )


def handle_delete_career_goal(
    goal_id: str,
    user_id: str
) -> CareerGoalDeletedResponse:
    """Handles DELETE /career-goals/{id}"""
    result = delete_existing_goal(goal_id, user_id)
    return CareerGoalDeletedResponse(
        message=result["message"],
        id=result["id"]
    )


def handle_update_progress(
    goal_id: str,
    user_id: str,
    request: UpdateCareerProgressRequest
) -> CareerGoalUpdatedResponse:
    """Handles PATCH /career-goals/{id}/progress"""
    updated_goal = update_goal_progress(goal_id, user_id, request.progress)
    return CareerGoalUpdatedResponse(
        message=f"Progress updated to {request.progress}%",
        career_goal=CareerGoalResponse(**updated_goal)
    )