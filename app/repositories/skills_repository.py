"""
Sapient OS — Skills Repository
Direct database operations for the skills table.

Pattern is identical to career_goals_repository:
  - Always filter by user_id to enforce ownership
  - Return raw dict/list/None
  - Never raise HTTP exceptions
  - Log and re-raise DB errors for service to handle

Additional function specific to Skills:
  get_skill_by_name_and_user — used for duplicate checking
  get_skills_by_category     — used for filtering by category
  mark_practiced             — sets last_practiced and updates proficiency
"""

import logging
from typing import Optional, List
from datetime import date
from app.database.supabase import supabase

logger = logging.getLogger(__name__)


def create_skill(user_id: str, skill_data: dict) -> dict:
    """
    Inserts a new skill row for the user.

    Args:
        user_id    — from JWT token
        skill_data — validated fields from CreateSkillRequest

    Returns:
        dict — the newly created skill row
    """
    try:
        data_to_insert = {
            "user_id": user_id,
            **skill_data
        }

        response = (
            supabase
            .table("skills")
            .insert(data_to_insert)
            .execute()
        )

        if not response.data:
            raise Exception("Insert returned no data")

        logger.info(f"Skill created for user: {user_id}")
        return response.data[0]

    except Exception as e:
        logger.error(f"DB error creating skill for {user_id}: {str(e)}")
        raise


def get_all_skills(user_id: str) -> List[dict]:
    """
    Fetches all skills for a user.
    Ordered by skill_name alphabetically for consistent display.

    Args:
        user_id — filters results to only this user's skills

    Returns:
        List of dicts — empty list if no skills exist
    """
    try:
        response = (
            supabase
            .table("skills")
            .select("*")
            .eq("user_id", user_id)
            .order("skill_name", desc=False)
            .execute()
        )

        logger.info(
            f"Fetched {len(response.data)} skills for user: {user_id}"
        )
        return response.data or []

    except Exception as e:
        logger.error(f"DB error fetching skills for {user_id}: {str(e)}")
        raise


def get_skill_by_id(skill_id: str, user_id: str) -> Optional[dict]:
    """
    Fetches a single skill by its ID.
    Always filters by BOTH skill_id AND user_id.

    Returns:
        dict — the skill if found and belongs to user
        None — if not found or belongs to different user
    """
    try:
        response = (
            supabase
            .table("skills")
            .select("*")
            .eq("id", skill_id)
            .eq("user_id", user_id)
            .single()
            .execute()
        )

        return response.data

    except Exception as e:
        error_message = str(e).lower()

        if "pgrst116" in error_message or "no rows" in error_message:
            logger.info(
                f"Skill {skill_id} not found for user: {user_id}"
            )
            return None

        logger.error(f"DB error fetching skill {skill_id}: {str(e)}")
        raise


def get_skill_by_name_and_user(
    skill_name: str,
    user_id: str
) -> Optional[dict]:
    """
    Checks if a skill with this name already exists for this user.
    Used for soft duplicate checking in the service layer.

    The check is case-insensitive at the application level
    (we use .lower() comparison in the service, not at DB level,
    to avoid needing a DB function).

    Returns:
        dict — if a skill with this name exists
        None — if no duplicate found
    """
    try:
        response = (
            supabase
            .table("skills")
            .select("id, skill_name")
            .eq("user_id", user_id)
            .ilike("skill_name", skill_name)
            .execute()
        )

        if response.data:
            return response.data[0]
        return None

    except Exception as e:
        logger.error(
            f"DB error checking skill name duplicate for {user_id}: {str(e)}"
        )
        raise


def update_skill(
    skill_id: str,
    user_id: str,
    update_data: dict
) -> Optional[dict]:
    """
    Updates fields of an existing skill.
    Always filters by BOTH skill_id AND user_id.

    Returns:
        dict — the updated skill
        None — if not found or belongs to different user
    """
    try:
        response = (
            supabase
            .table("skills")
            .update(update_data)
            .eq("id", skill_id)
            .eq("user_id", user_id)
            .execute()
        )

        if not response.data:
            logger.warning(f"Update returned no data for skill {skill_id}")
            return None

        logger.info(f"Skill {skill_id} updated for user: {user_id}")
        return response.data[0]

    except Exception as e:
        logger.error(f"DB error updating skill {skill_id}: {str(e)}")
        raise


def delete_skill(skill_id: str, user_id: str) -> bool:
    """
    Deletes a skill row.
    Always filters by BOTH skill_id AND user_id.

    Returns:
        True  — deletion successful
        False — not found or wrong user
    """
    try:
        response = (
            supabase
            .table("skills")
            .delete()
            .eq("id", skill_id)
            .eq("user_id", user_id)
            .execute()
        )

        if not response.data:
            logger.warning(f"Delete returned no data for skill {skill_id}")
            return False

        logger.info(f"Skill {skill_id} deleted for user: {user_id}")
        return True

    except Exception as e:
        logger.error(f"DB error deleting skill {skill_id}: {str(e)}")
        raise


def mark_skill_practiced(
    skill_id: str,
    user_id: str,
    new_proficiency: int,
    new_level: Optional[str] = None
) -> Optional[dict]:
    """
    Sets last_practiced to today and updates proficiency.
    Optionally updates skill_level if provided.

    This is a targeted update operation called only
    by the /practiced endpoint.

    Args:
        skill_id        — UUID of the skill
        user_id         — must match skill's user_id
        new_proficiency — already computed by service (capped at 100)
        new_level       — optional new skill_level string

    Returns:
        dict — the updated skill
        None — if not found
    """
    try:
        update_data = {
            "last_practiced": str(date.today()),
            "proficiency_percentage": new_proficiency
        }

        if new_level is not None:
            update_data["skill_level"] = new_level

        response = (
            supabase
            .table("skills")
            .update(update_data)
            .eq("id", skill_id)
            .eq("user_id", user_id)
            .execute()
        )

        if not response.data:
            return None

        logger.info(
            f"Skill {skill_id} marked practiced. "
            f"Proficiency: {new_proficiency}%"
        )
        return response.data[0]

    except Exception as e:
        logger.error(
            f"DB error marking skill {skill_id} practiced: {str(e)}"
        )
        raise


def get_skill_level_counts(user_id: str) -> dict:
    """
    Returns counts of skills by level for the summary
    in SkillsListResponse.

    Returns:
        dict with keys: beginner_count, intermediate_count, advanced_count
    """
    try:
        response = (
            supabase
            .table("skills")
            .select("skill_level")
            .eq("user_id", user_id)
            .execute()
        )

        skills = response.data or []
        beginner = sum(
            1 for s in skills
            if s.get("skill_level") == "Beginner"
        )
        intermediate = sum(
            1 for s in skills
            if s.get("skill_level") == "Intermediate"
        )
        advanced = sum(
            1 for s in skills
            if s.get("skill_level") == "Advanced"
        )

        return {
            "beginner_count": beginner,
            "intermediate_count": intermediate,
            "advanced_count": advanced
        }

    except Exception as e:
        logger.error(
            f"DB error getting skill counts for {user_id}: {str(e)}"
        )
        raise