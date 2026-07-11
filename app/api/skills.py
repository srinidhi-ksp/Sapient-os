"""
Sapient OS — Skills API Routes
Defines all /skills/* endpoints.

Routes:
  POST   /skills/                Create a new skill
  GET    /skills/                Get all skills with summary
  GET    /skills/{skill_id}      Get one skill
  PUT    /skills/{skill_id}      Update a skill
  DELETE /skills/{skill_id}      Delete a skill
  PATCH  /skills/{skill_id}/practiced   Mark as practiced today

All routes protected — valid JWT required.
Prefix "/skills" applied in main.py.
"""

import logging
from fastapi import APIRouter, Depends, status

from app.schemas.skills_schema import (
    CreateSkillRequest,
    UpdateSkillRequest,
    MarkPracticedRequest,
    SkillResponse,
    SkillCreatedResponse,
    SkillUpdatedResponse,
    SkillDeletedResponse,
    SkillsListResponse
)
from app.controllers.skills_controller import (
    handle_create_skill,
    handle_get_all_skills,
    handle_get_skill,
    handle_update_skill,
    handle_delete_skill,
    handle_mark_practiced
)
from app.dependencies.auth import get_current_user

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post(
    "/",
    response_model=SkillCreatedResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add a new skill",
    description=(
        "Adds a skill to the student's inventory. "
        "skill_name is required. "
        "Duplicate skill names (case-insensitive) are rejected with 409."
    )
)
def create_skill(
    request: CreateSkillRequest,
    current_user: dict = Depends(get_current_user)
):
    logger.info(f"POST /skills/ by user: {current_user['user_id']}")
    return handle_create_skill(current_user["user_id"], request)


@router.get(
    "/",
    response_model=SkillsListResponse,
    status_code=status.HTTP_200_OK,
    summary="Get all skills",
    description=(
        "Returns all skills alphabetically with a summary breakdown "
        "by skill level. Returns empty list if no skills added yet."
    )
)
def get_all_skills(
    current_user: dict = Depends(get_current_user)
):
    logger.info(f"GET /skills/ by user: {current_user['user_id']}")
    return handle_get_all_skills(current_user["user_id"])


@router.get(
    "/{skill_id}",
    response_model=SkillResponse,
    status_code=status.HTTP_200_OK,
    summary="Get a specific skill",
    description=(
        "Returns one skill by its ID. "
        "Returns 404 if not found or belongs to a different user."
    )
)
def get_skill(
    skill_id: str,
    current_user: dict = Depends(get_current_user)
):
    logger.info(
        f"GET /skills/{skill_id} by user: {current_user['user_id']}"
    )
    return handle_get_skill(skill_id, current_user["user_id"])


@router.put(
    "/{skill_id}",
    response_model=SkillUpdatedResponse,
    status_code=status.HTTP_200_OK,
    summary="Update a skill",
    description=(
        "Updates an existing skill. All fields optional. "
        "If changing skill_name, new name must not conflict with "
        "another skill in your inventory."
    )
)
def update_skill(
    skill_id: str,
    request: UpdateSkillRequest,
    current_user: dict = Depends(get_current_user)
):
    logger.info(
        f"PUT /skills/{skill_id} by user: {current_user['user_id']}"
    )
    return handle_update_skill(skill_id, current_user["user_id"], request)


@router.delete(
    "/{skill_id}",
    response_model=SkillDeletedResponse,
    status_code=status.HTTP_200_OK,
    summary="Delete a skill",
    description=(
        "Permanently removes a skill from the inventory. "
        "Returns 404 if not found or belongs to different user."
    )
)
def delete_skill(
    skill_id: str,
    current_user: dict = Depends(get_current_user)
):
    logger.info(
        f"DELETE /skills/{skill_id} by user: {current_user['user_id']}"
    )
    return handle_delete_skill(skill_id, current_user["user_id"])


@router.patch(
    "/{skill_id}/practiced",
    response_model=SkillUpdatedResponse,
    status_code=status.HTTP_200_OK,
    summary="Mark skill as practiced today",
    description=(
        "Sets last_practiced to today's date. "
        "Optionally increases proficiency_percentage by increment_by "
        "(max 50 per session, capped at 100 total). "
        "Optionally updates skill_level if student has levelled up. "
        "Safe to call with empty body — just updates last_practiced."
    )
)
def mark_practiced(
    skill_id: str,
    request: MarkPracticedRequest = None,
    current_user: dict = Depends(get_current_user)
):
    logger.info(
        f"PATCH /skills/{skill_id}/practiced "
        f"by user: {current_user['user_id']}"
    )
    if request is None:
        request = MarkPracticedRequest()
    return handle_mark_practiced(skill_id, current_user["user_id"], request)