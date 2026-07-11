"""
Sapient OS — Dashboard Repository
Aggregation queries for the dashboard API.

All functions in this file are read-only SELECT operations.
They aggregate data from multiple tables for a single user.

Design note:
  We do not use JOINs here because the Supabase Python client
  does not support cross-table JOINs easily at this level.
  Instead we make separate targeted queries and combine
  them in the service layer. This keeps each query simple,
  testable, and easy to explain.

  For a production system at scale you would use
  Supabase Edge Functions or PostgreSQL views for efficiency.
  For this project scope, separate queries are perfectly fine.
"""

import logging
from typing import Optional, List
from datetime import date, timedelta
from app.database.supabase import supabase

logger = logging.getLogger(__name__)


def fetch_profile(user_id: str) -> Optional[dict]:
    """
    Fetches the user's profile.
    Returns None if no profile exists yet.
    """
    try:
        response = (
            supabase
            .table("profiles")
            .select("*")
            .eq("user_id", user_id)
            .single()
            .execute()
        )
        return response.data

    except Exception as e:
        error_message = str(e).lower()
        if "pgrst116" in error_message or "no rows" in error_message:
            return None
        logger.error(f"Dashboard: error fetching profile: {str(e)}")
        raise


def fetch_study_goals_summary(user_id: str) -> dict:
    """
    Fetches all study goals for the user.
    Returns counts by status and the raw list
    for further processing in the service layer.
    """
    try:
        response = (
            supabase
            .table("study_goals")
            .select("*")
            .eq("user_id", user_id)
            .order("exam_date", desc=False)
            .execute()
        )

        goals = response.data or []
        return {
            "goals": goals,
            "total": len(goals),
            "completed": sum(
                1 for g in goals if g.get("status") == "Completed"
            ),
            "in_progress": sum(
                1 for g in goals if g.get("status") == "In Progress"
            ),
            "pending": sum(
                1 for g in goals if g.get("status") == "Pending"
            )
        }

    except Exception as e:
        logger.error(f"Dashboard: error fetching study goals: {str(e)}")
        raise


def fetch_study_tasks_for_goals(goal_ids: List[str]) -> List[dict]:
    """
    Fetches all study tasks for a list of goal IDs.
    Used to compute task counts and overdue counts.

    Args:
        goal_ids — list of study_goal UUIDs to fetch tasks for

    Returns:
        List of all tasks across these goals
    """
    if not goal_ids:
        return []

    try:
        response = (
            supabase
            .table("study_tasks")
            .select("id, study_goal_id, status, deadline")
            .in_("study_goal_id", goal_ids)
            .execute()
        )
        return response.data or []

    except Exception as e:
        logger.error(f"Dashboard: error fetching study tasks: {str(e)}")
        raise


def fetch_career_goals_summary(user_id: str) -> dict:
    """
    Fetches all career goals for the user.
    Returns counts and the raw list.
    """
    try:
        response = (
            supabase
            .table("career_goals")
            .select("*")
            .eq("user_id", user_id)
            .order("created_at", desc=True)
            .execute()
        )

        goals = response.data or []
        return {
            "goals": goals,
            "total": len(goals),
            "achieved": sum(
                1 for g in goals if g.get("status") == "Achieved"
            ),
            "in_progress": sum(
                1 for g in goals if g.get("status") == "In Progress"
            ),
            "not_started": sum(
                1 for g in goals if g.get("status") == "Not Started"
            )
        }

    except Exception as e:
        logger.error(f"Dashboard: error fetching career goals: {str(e)}")
        raise


def fetch_skills_summary(user_id: str) -> dict:
    """
    Fetches all skills for the user.
    Returns counts by level and recently practiced skills.
    """
    try:
        response = (
            supabase
            .table("skills")
            .select("*")
            .eq("user_id", user_id)
            .order("last_practiced", desc=True)            .execute()
        )

        skills = response.data or []
        return {
            "skills": skills,
            "total": len(skills),
            "beginner_count": sum(
                1 for s in skills if s.get("skill_level") == "Beginner"
            ),
            "intermediate_count": sum(
                1 for s in skills if s.get("skill_level") == "Intermediate"
            ),
            "advanced_count": sum(
                1 for s in skills if s.get("skill_level") == "Advanced"
            )
        }

    except Exception as e:
        logger.error(f"Dashboard: error fetching skills: {str(e)}")
        raise


def fetch_projects_summary(user_id: str) -> dict:
    """
    Fetches all projects for the user.
    Returns counts by status and the raw list.
    """
    try:
        response = (
            supabase
            .table("projects")
            .select("*")
            .eq("user_id", user_id)
            .order("created_at", desc=True)
            .execute()
        )

        projects = response.data or []
        return {
            "projects": projects,
            "total": len(projects),
            "planning": sum(
                1 for p in projects if p.get("status") == "Planning"
            ),
            "in_progress": sum(
                1 for p in projects if p.get("status") == "In Progress"
            ),
            "completed": sum(
                1 for p in projects if p.get("status") == "Completed"
            ),
            "on_hold": sum(
                1 for p in projects if p.get("status") == "On Hold"
            )
        }

    except Exception as e:
        logger.error(f"Dashboard: error fetching projects: {str(e)}")
        raise


def fetch_project_tasks_for_projects(project_ids: List[str]) -> List[dict]:
    """
    Fetches all project tasks for a list of project IDs.
    Used to compute task counts per project.

    Args:
        project_ids — list of project UUIDs

    Returns:
        List of all tasks across these projects
    """
    if not project_ids:
        return []

    try:
        response = (
            supabase
            .table("project_tasks")
            .select("id, project_id, status, deadline")
            .in_("project_id", project_ids)
            .execute()
        )
        return response.data or []

    except Exception as e:
        logger.error(f"Dashboard: error fetching project tasks: {str(e)}")
        raise


def fetch_upcoming_exam_count(user_id: str, days: int = 30) -> int:
    """
    Counts study goals with exam_date within the next N days.
    Used for the quick-stats endpoint.

    Args:
        user_id — the authenticated user
        days    — look-ahead window (default 30 days)

    Returns:
        int — count of upcoming exams
    """
    try:
        today = date.today()
        future = today + timedelta(days=days)

        response = (
            supabase
            .table("study_goals")
            .select("id")
            .eq("user_id", user_id)
            .gte("exam_date", str(today))
            .lte("exam_date", str(future))
            .execute()
        )

        return len(response.data or [])

    except Exception as e:
        logger.error(
            f"Dashboard: error counting upcoming exams: {str(e)}"
        )
        raise


def fetch_tasks_due_this_week(user_id: str) -> int:
    """
    Counts all incomplete tasks (study + project) due within 7 days.
    """
    try:
        today = date.today()
        week_end = today + timedelta(days=7)

        # Get user's study goal IDs first
        study_goal_ids_response = (
            supabase
            .table("study_goals")
            .select("id")
            .eq("user_id", user_id)
            .execute()
        )
        user_goal_ids = {
            g["id"] for g in (study_goal_ids_response.data or [])
        }

        study_tasks_count = 0
        if user_goal_ids:
            study_response = (
                supabase
                .table("study_tasks")
                .select("id, study_goal_id")
                .gte("deadline", str(today))
                .lte("deadline", str(week_end))
                .neq("status", "Completed")
                .execute()
            )
            study_tasks_count = sum(
                1 for t in (study_response.data or [])
                if t.get("study_goal_id") in user_goal_ids
            )

        # Get user's project IDs
        project_ids_response = (
            supabase
            .table("projects")
            .select("id")
            .eq("user_id", user_id)
            .execute()
        )
        user_project_ids = {
            p["id"] for p in (project_ids_response.data or [])
        }

        project_tasks_count = 0
        if user_project_ids:
            project_response = (
                supabase
                .table("project_tasks")
                .select("id, project_id")
                .gte("deadline", str(today))
                .lte("deadline", str(week_end))
                .neq("status", "Completed")
                .execute()
            )
            project_tasks_count = sum(
                1 for t in (project_response.data or [])
                if t.get("project_id") in user_project_ids
            )

        return study_tasks_count + project_tasks_count

    except Exception as e:
        logger.error(
            f"Dashboard: error counting tasks due this week: {str(e)}"
        )
        raise