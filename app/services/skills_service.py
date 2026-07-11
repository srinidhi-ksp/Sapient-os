"""
Sapient OS — Skills Service
Business logic for all skill operations.

Business Rules:
  1. A user can only access their own skills
     (enforced by passing user_id to every repository call)
  2. Duplicate skill names are not allowed for the same user
     (soft check — case-insensitive comparison)
  3. proficiency_percentage is capped at 100 when practicing
  4. increment_by from MarkPracticedRequest is bounded at 50
     per session to prevent artificial inflation
  5. skill_level auto-suggestion:
       0  - 33%  → typically Beginner
       34 - 66%  → typically Intermediate
       67 - 100% → typically Advanced
     However, we do NOT auto-change skill_level during practice
     unless the student explicitly requests it via the request body.
     Skill level is a self-assessment, not auto-computed.
  6. last_practiced cannot be in the future
     (enforced at schema level by Pydantic)
  7. Getting all skills returns empty list when none — never 404
"""

import logging
from typing import List
from app.repositories.skills_repository import (
    create_skill,
    get_all_skills,
    get_skill_by_id,
    get_skill_by_name_and_user,
    update_skill,
    delete_skill,
    mark_skill_practiced,
    get_skill_level_counts
)
from app.utils.exceptions import not_found, conflict, internal_error

logger = logging.getLogger(__name__)


def add_new_skill(user_id: str, skill_data: dict) -> dict:
    """
    Adds a new skill to the student's inventory.

    Called by: POST /skills/

    Business Rule:
      Duplicate check — if a skill with the same name (case-insensitive)
      already exists for this user, raise 409 Conflict.

    Args:
        user_id    — from JWT token
        skill_data — validated dict from CreateSkillRequest

    Returns:
        dict — the newly created skill

    Raises:
        409 — if skill name already exists for this user
        500 — if database error
    """
    try:
        skill_name = skill_data.get("skill_name", "")

        # Business rule: soft duplicate check (case-insensitive)
        existing = get_skill_by_name_and_user(skill_name, user_id)
        if existing:
            raise conflict(
                f"A skill named '{skill_name}' already exists in your inventory. "
                "Use PUT /skills/{id} to update it."
            )

        # Remove None values — use DB defaults
        clean_data = {
            key: value
            for key, value in skill_data.items()
            if value is not None
        }

        # Convert date to string for Supabase
        if "last_practiced" in clean_data:
            clean_data["last_practiced"] = str(clean_data["last_practiced"])

        new_skill = create_skill(user_id, clean_data)

        logger.info(f"Skill '{skill_name}' added for user: {user_id}")
        return new_skill

    except Exception as e:
        from fastapi import HTTPException
        if isinstance(e, HTTPException):
            raise e
        logger.error(f"Error adding skill: {str(e)}")
        raise internal_error("Failed to add skill.")


def get_all_skills_for_user(user_id: str) -> dict:
    """
    Retrieves all skills with level counts summary.

    Called by: GET /skills/

    Returns:
        dict with total, beginner_count, intermediate_count,
              advanced_count, and skills list

    Raises:
        500 — if database error
    """
    try:
        skills = get_all_skills(user_id)
        counts = get_skill_level_counts(user_id)

        return {
            "total": len(skills),
            "beginner_count": counts["beginner_count"],
            "intermediate_count": counts["intermediate_count"],
            "advanced_count": counts["advanced_count"],
            "skills": skills
        }

    except Exception as e:
        from fastapi import HTTPException
        if isinstance(e, HTTPException):
            raise e
        logger.error(f"Error fetching skills for user {user_id}: {str(e)}")
        raise internal_error("Failed to retrieve skills.")


def get_single_skill(skill_id: str, user_id: str) -> dict:
    """
    Retrieves a single skill by ID.
    Enforces ownership.

    Called by: GET /skills/{id}

    Raises:
        404 — if not found or belongs to different user
    """
    try:
        skill = get_skill_by_id(skill_id, user_id)

        if skill is None:
            raise not_found(
                "Skill not found. "
                "It may not exist or you may not have permission to access it."
            )

        return skill

    except Exception as e:
        from fastapi import HTTPException
        if isinstance(e, HTTPException):
            raise e
        logger.error(f"Error fetching skill {skill_id}: {str(e)}")
        raise internal_error("Failed to retrieve skill.")


def update_existing_skill(
    skill_id: str,
    user_id: str,
    update_data: dict
) -> dict:
    """
    Updates an existing skill.
    PATCH behaviour — only updates provided fields.
    Enforces ownership and checks for duplicate name if name is being changed.

    Called by: PUT /skills/{id}

    Business Rule:
      If skill_name is being updated, check it does not clash
      with another skill the same user already has.

    Raises:
        404 — if not found
        409 — if new skill_name conflicts with existing skill
    """
    try:
        # Verify ownership
        existing_skill = get_skill_by_id(skill_id, user_id)
        if existing_skill is None:
            raise not_found(
                "Skill not found or you do not have permission to update it."
            )

        # If skill_name is being changed, check for duplicates
        new_name = update_data.get("skill_name")
        if new_name and new_name.lower() != existing_skill["skill_name"].lower():
            duplicate = get_skill_by_name_and_user(new_name, user_id)
            if duplicate:
                raise conflict(
                    f"A skill named '{new_name}' already exists. "
                    "Please choose a different name."
                )

        # Strip None values
        clean_update = {
            key: value
            for key, value in update_data.items()
            if value is not None
        }

        if not clean_update:
            logger.info(f"No fields to update for skill {skill_id}")
            return existing_skill

        # Convert date to string
        if "last_practiced" in clean_update:
            clean_update["last_practiced"] = str(
                clean_update["last_practiced"]
            )

        updated_skill = update_skill(skill_id, user_id, clean_update)

        if updated_skill is None:
            raise not_found("Skill not found after update.")

        logger.info(f"Skill {skill_id} updated for user: {user_id}")
        return updated_skill

    except Exception as e:
        from fastapi import HTTPException
        if isinstance(e, HTTPException):
            raise e
        logger.error(f"Error updating skill {skill_id}: {str(e)}")
        raise internal_error("Failed to update skill.")


def delete_existing_skill(skill_id: str, user_id: str) -> dict:
    """
    Deletes a skill.
    Enforces ownership before deletion.

    Called by: DELETE /skills/{id}

    Raises:
        404 — if not found
    """
    try:
        existing_skill = get_skill_by_id(skill_id, user_id)
        if existing_skill is None:
            raise not_found(
                "Skill not found or you do not have permission to delete it."
            )

        success = delete_skill(skill_id, user_id)

        if not success:
            raise not_found("Skill could not be deleted.")

        logger.info(f"Skill {skill_id} deleted for user: {user_id}")
        return {
            "message": "Skill deleted successfully",
            "id": skill_id
        }

    except Exception as e:
        from fastapi import HTTPException
        if isinstance(e, HTTPException):
            raise e
        logger.error(f"Error deleting skill {skill_id}: {str(e)}")
        raise internal_error("Failed to delete skill.")


def practice_skill(
    skill_id: str,
    user_id: str,
    increment_by: int,
    new_level: str = None
) -> dict:
    """
    Marks a skill as practiced today.
    Sets last_practiced to today's date.
    Increases proficiency_percentage by increment_by (capped at 100).
    Optionally updates skill_level.

    Called by: PATCH /skills/{id}/practiced

    Business Rules:
      1. Skill must exist and belong to the user
      2. New proficiency = min(current + increment_by, 100)
      3. If student provides new_level, update it
      4. last_practiced always set to today

    Args:
        skill_id     — UUID from URL path
        user_id      — from JWT token
        increment_by — how much to increase proficiency (0 to 50)
        new_level    — optional new skill level string

    Returns:
        dict — updated skill

    Raises:
        404 — if skill not found
    """
    try:
        # Verify ownership and get current state
        existing_skill = get_skill_by_id(skill_id, user_id)
        if existing_skill is None:
            raise not_found(
                "Skill not found or you do not have permission to update it."
            )

        # Compute new proficiency — cap at 100
        current_proficiency = existing_skill.get(
            "proficiency_percentage", 0
        ) or 0
        new_proficiency = min(current_proficiency + increment_by, 100)

        updated_skill = mark_skill_practiced(
            skill_id,
            user_id,
            new_proficiency,
            new_level
        )

        if updated_skill is None:
            raise not_found("Skill not found after practice update.")

        logger.info(
            f"Skill {skill_id} practiced. "
            f"Proficiency: {current_proficiency}% → {new_proficiency}%"
        )
        return updated_skill

    except Exception as e:
        from fastapi import HTTPException
        if isinstance(e, HTTPException):
            raise e
        logger.error(f"Error marking skill practiced {skill_id}: {str(e)}")
        raise internal_error("Failed to mark skill as practiced.")