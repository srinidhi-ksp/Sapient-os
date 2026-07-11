"""
Sapient OS — Study Goals Controller
Bridge between API layer and Study Goals Service.

Responsibilities:
  - Receive validated Pydantic objects from API layer
  - Convert them to plain dicts for the service layer
  - Call the correct service function
  - Wrap service results in the correct response schema

This layer does NOT:
  - Contain business logic
  - Access database directly
  - Validate input (Pydantic handles that)
"""

import logging
from typing import List
from app.services.study_goals_service import (
    create_new_study_goal,
    get_all_goals_for_user,
    get_single_goal,
    update_existing_goal,
    delete_existing_goal,
    update_goal_progress
)
from app.schemas.study_goals_schema import (
    CreateStudyGoalRequest,
    UpdateStudyGoalRequest,
    UpdateProgressRequest,
    StudyGoalResponse,
    StudyGoalCreatedResponse,
    StudyGoalUpdatedResponse,
    StudyGoalDeletedResponse,
    StudyGoalsListResponse
)

logger = logging.getLogger(__name__)


def handle_create_study_goal(
    user_id: str,
    request: CreateStudyGoalRequest
) -> StudyGoalCreatedResponse:
    logger.info(f"Create study goal for user: {user_id}")
    goal_data = request.model_dump()
    new_goal = create_new_study_goal(user_id, goal_data)
    return StudyGoalCreatedResponse(
        message="Study goal created successfully",
        study_goal=StudyGoalResponse(**new_goal)
    )


def handle_get_all_study_goals(user_id: str) -> StudyGoalsListResponse:
    logger.info(f"Get all study goals for user: {user_id}")
    goals = get_all_goals_for_user(user_id)
    return StudyGoalsListResponse(
        total=len(goals),
        study_goals=[StudyGoalResponse(**goal) for goal in goals]
    )


def handle_get_study_goal(
    goal_id: str,
    user_id: str
) -> StudyGoalResponse:
    logger.info(f"Get study goal {goal_id} for user: {user_id}")
    goal = get_single_goal(goal_id, user_id)
    return StudyGoalResponse(**goal)


def handle_update_study_goal(
    goal_id: str,
    user_id: str,
    request: UpdateStudyGoalRequest
) -> StudyGoalUpdatedResponse:
    logger.info(f"Update study goal {goal_id} for user: {user_id}")
    update_data = request.model_dump()
    updated_goal = update_existing_goal(goal_id, user_id, update_data)
    return StudyGoalUpdatedResponse(
        message="Study goal updated successfully",
        study_goal=StudyGoalResponse(**updated_goal)
    )


def handle_delete_study_goal(
    goal_id: str,
    user_id: str
) -> StudyGoalDeletedResponse:
    logger.info(f"Delete study goal {goal_id} for user: {user_id}")
    result = delete_existing_goal(goal_id, user_id)
    return StudyGoalDeletedResponse(
        message=result["message"],
        id=result["id"]
    )


def handle_update_progress(
    goal_id: str,
    user_id: str,
    request: UpdateProgressRequest
) -> StudyGoalUpdatedResponse:
    logger.info(
        f"Update progress to {request.completion_percentage}% "
        f"for goal {goal_id}"
    )
    updated_goal = update_goal_progress(
        goal_id,
        user_id,
        request.completion_percentage
    )
    return StudyGoalUpdatedResponse(
        message=f"Progress updated to {request.completion_percentage}%",
        study_goal=StudyGoalResponse(**updated_goal)
    )