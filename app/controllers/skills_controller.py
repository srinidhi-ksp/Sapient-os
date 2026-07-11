"""
Sapient OS — Skills Controller
Bridge between API layer and Skills Service.
"""

import logging
from app.services.skills_service import (
    add_new_skill,
    get_all_skills_for_user,
    get_single_skill,
    update_existing_skill,
    delete_existing_skill,
    practice_skill
)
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

logger = logging.getLogger(__name__)


def handle_create_skill(
    user_id: str,
    request: CreateSkillRequest
) -> SkillCreatedResponse:
    """Handles POST /skills/"""
    skill_data = request.model_dump()
    new_skill = add_new_skill(user_id, skill_data)
    return SkillCreatedResponse(
        message="Skill added successfully",
        skill=SkillResponse(**new_skill)
    )


def handle_get_all_skills(user_id: str) -> SkillsListResponse:
    """Handles GET /skills/"""
    result = get_all_skills_for_user(user_id)
    return SkillsListResponse(
        total=result["total"],
        beginner_count=result["beginner_count"],
        intermediate_count=result["intermediate_count"],
        advanced_count=result["advanced_count"],
        skills=[SkillResponse(**s) for s in result["skills"]]
    )


def handle_get_skill(
    skill_id: str,
    user_id: str
) -> SkillResponse:
    """Handles GET /skills/{id}"""
    skill = get_single_skill(skill_id, user_id)
    return SkillResponse(**skill)


def handle_update_skill(
    skill_id: str,
    user_id: str,
    request: UpdateSkillRequest
) -> SkillUpdatedResponse:
    """Handles PUT /skills/{id}"""
    update_data = request.model_dump()
    updated_skill = update_existing_skill(skill_id, user_id, update_data)
    return SkillUpdatedResponse(
        message="Skill updated successfully",
        skill=SkillResponse(**updated_skill)
    )


def handle_delete_skill(
    skill_id: str,
    user_id: str
) -> SkillDeletedResponse:
    """Handles DELETE /skills/{id}"""
    result = delete_existing_skill(skill_id, user_id)
    return SkillDeletedResponse(
        message=result["message"],
        id=result["id"]
    )


def handle_mark_practiced(
    skill_id: str,
    user_id: str,
    request: MarkPracticedRequest
) -> SkillUpdatedResponse:
    """Handles PATCH /skills/{id}/practiced"""
    updated_skill = practice_skill(
        skill_id=skill_id,
        user_id=user_id,
        increment_by=request.increment_by or 0,
        new_level=request.skill_level
    )
    return SkillUpdatedResponse(
        message="Skill marked as practiced today",
        skill=SkillResponse(**updated_skill)
    )