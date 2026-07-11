"""
Sapient OS — Dashboard Service
Assembles the complete dashboard response.

This service does not write anything to the database.
It only reads, aggregates, and computes derived values.

Computed values:
  - days_remaining for each upcoming exam
  - overdue_tasks count (deadline < today and status != Completed)
  - overall_completion_percentage (weighted average)
  - profile_complete boolean
  - task counts per project
  - recently_practiced skills (top 3 by last_practiced date)
  - active career goals (top 3 in-progress)
  - active projects (in-progress only)
"""

import logging
from datetime import date, datetime, timezone
from typing import List, Optional
from app.repositories.dashboard_repository import (
    fetch_profile,
    fetch_study_goals_summary,
    fetch_study_tasks_for_goals,
    fetch_career_goals_summary,
    fetch_skills_summary,
    fetch_projects_summary,
    fetch_project_tasks_for_projects,
    fetch_upcoming_exam_count,
    fetch_tasks_due_this_week
)
from app.utils.exceptions import internal_error

logger = logging.getLogger(__name__)


def _compute_days_remaining(exam_date_str: str) -> int:
    """
    Computes number of days from today until the exam date.
    Returns negative number if exam is in the past.
    """
    try:
        if isinstance(exam_date_str, str):
            exam_date = date.fromisoformat(exam_date_str)
        else:
            exam_date = exam_date_str
        return (exam_date - date.today()).days
    except Exception:
        return 0


def _is_profile_complete(profile: Optional[dict]) -> bool:
    """
    A profile is considered complete if it has:
    college, department, year_of_study, and cgpa filled in.
    """
    if profile is None:
        return False
    return all([
        profile.get("college"),
        profile.get("department"),
        profile.get("year_of_study"),
        profile.get("cgpa") is not None
    ])


def _compute_overall_completion(
    study_goals: List[dict],
    projects: List[dict]
) -> float:
    """
    Computes a weighted average completion percentage
    across all study goals and projects.

    Formula:
      Sum of all completion_percentage values
      divided by total count of goals + projects.

    Returns 0.0 if no data exists.
    Returns float rounded to 1 decimal place.
    """
    all_items = study_goals + projects
    if not all_items:
        return 0.0

    total = sum(
        item.get("completion_percentage", 0) or 0
        for item in all_items
    )
    return round(total / len(all_items), 1)


def get_dashboard_summary(user_id: str) -> dict:
    """
    Assembles the complete dashboard summary.

    Called by: GET /dashboard/summary

    Flow:
      1. Fetch profile
      2. Fetch study goals + their tasks
      3. Fetch career goals
      4. Fetch skills
      5. Fetch projects + their tasks
      6. Compute derived values
      7. Return assembled response dict

    Returns:
        dict matching DashboardSummaryResponse schema

    Raises:
        500 — if any database call fails
    """
    try:
        today = date.today()

        # -----------------------------------------------
        # 1. PROFILE
        # -----------------------------------------------
        profile = fetch_profile(user_id)

        # -----------------------------------------------
        # 2. STUDY GOALS + TASKS
        # -----------------------------------------------
        study_data = fetch_study_goals_summary(user_id)
        study_goals = study_data["goals"]

        # Fetch all study tasks for these goals
        goal_ids = [g["id"] for g in study_goals]
        study_tasks = fetch_study_tasks_for_goals(goal_ids)

        # Compute study task counts
        total_study_tasks = len(study_tasks)
        completed_study_tasks = sum(
            1 for t in study_tasks if t.get("status") == "Completed"
        )
        overdue_study_tasks = sum(
            1 for t in study_tasks
            if (
                t.get("deadline")
                and str(t["deadline"]) < str(today)
                and t.get("status") != "Completed"
            )
        )

        # Build upcoming exams list (next 3 by exam_date, not completed)
        upcoming_exams = []
        for goal in study_goals:
            exam_date_str = goal.get("exam_date")
            if not exam_date_str:
                continue

            days_remaining = _compute_days_remaining(exam_date_str)

            # Include if exam is in the future and goal not completed
            if (
                days_remaining >= 0
                and goal.get("status") != "Completed"
            ):
                upcoming_exams.append({
                    "id": goal["id"],
                    "subject": goal["subject"],
                    "exam_name": goal["exam_name"],
                    "exam_date": goal["exam_date"],
                    "priority": goal.get("priority"),
                    "status": goal.get("status", "Pending"),
                    "completion_percentage": goal.get(
                        "completion_percentage", 0
                    ) or 0,
                    "days_remaining": days_remaining
                })

        # Sort by days_remaining ascending, take first 3
        upcoming_exams.sort(key=lambda x: x["days_remaining"])
        upcoming_exams = upcoming_exams[:3]

        # -----------------------------------------------
        # 3. CAREER GOALS
        # -----------------------------------------------
        career_data = fetch_career_goals_summary(user_id)
        career_goals = career_data["goals"]

        # Take top 3 in-progress career goals for display
        active_career_goals = [
            {
                "id": g["id"],
                "goal_title": g["goal_title"],
                "target_company": g.get("target_company"),
                "target_role": g.get("target_role"),
                "target_date": g.get("target_date"),
                "progress": g.get("progress", 0) or 0,
                "status": g.get("status", "Not Started")
            }
            for g in career_goals
            if g.get("status") == "In Progress"
        ][:3]

        # -----------------------------------------------
        # 4. SKILLS
        # -----------------------------------------------
        skills_data = fetch_skills_summary(user_id)
        all_skills = skills_data["skills"]

        # Recently practiced: top 3 with a last_practiced date
        recently_practiced = [
            {
                "id": s["id"],
                "skill_name": s["skill_name"],
                "skill_level": s.get("skill_level"),
                "proficiency_percentage": s.get(
                    "proficiency_percentage", 0
                ) or 0,
                "last_practiced": s.get("last_practiced")
            }
            for s in all_skills
            if s.get("last_practiced") is not None
        ][:3]

        # -----------------------------------------------
        # 5. PROJECTS + TASKS
        # -----------------------------------------------
        projects_data = fetch_projects_summary(user_id)
        all_projects = projects_data["projects"]

        # Fetch all project tasks
        project_ids = [p["id"] for p in all_projects]
        project_tasks = fetch_project_tasks_for_projects(project_ids)

        # Build task count lookup per project
        task_counts = {}
        for task in project_tasks:
            pid = task.get("project_id")
            if pid not in task_counts:
                task_counts[pid] = {"total": 0, "completed": 0}
            task_counts[pid]["total"] += 1
            if task.get("status") == "Completed":
                task_counts[pid]["completed"] += 1

        # Build active projects list (in-progress only)
        active_projects = [
            {
                "id": p["id"],
                "project_title": p["project_title"],
                "domain": p.get("domain"),
                "tech_stack": p.get("tech_stack"),
                "deadline": p.get("deadline"),
                "status": p.get("status", "Planning"),
                "completion_percentage": p.get(
                    "completion_percentage", 0
                ) or 0,
                "total_tasks": task_counts.get(
                    p["id"], {}
                ).get("total", 0),
                "completed_tasks": task_counts.get(
                    p["id"], {}
                ).get("completed", 0)
            }
            for p in all_projects
            if p.get("status") == "In Progress"
        ]

        # -----------------------------------------------
        # 6. OVERALL STATS
        # -----------------------------------------------
        total_completed_project_tasks = sum(
            1 for t in project_tasks if t.get("status") == "Completed"
        )
        total_tasks_completed = (
            completed_study_tasks + total_completed_project_tasks
        )

        overall_completion = _compute_overall_completion(
            study_goals, all_projects
        )

        # -----------------------------------------------
        # 7. ASSEMBLE RESPONSE
        # -----------------------------------------------
        return {
            "generated_at": datetime.now(timezone.utc),
            "profile": profile,
            "overall_stats": {
                "total_study_goals": study_data["total"],
                "total_career_goals": career_data["total"],
                "total_skills": skills_data["total"],
                "total_projects": projects_data["total"],
                "total_tasks_completed": total_tasks_completed,
                "overall_completion_percentage": overall_completion,
                "profile_complete": _is_profile_complete(profile)
            },
            "study": {
                "total_goals": study_data["total"],
                "completed_goals": study_data["completed"],
                "in_progress_goals": study_data["in_progress"],
                "pending_goals": study_data["pending"],
                "total_tasks": total_study_tasks,
                "completed_tasks": completed_study_tasks,
                "overdue_tasks": overdue_study_tasks,
                "upcoming_exams": upcoming_exams
            },
            "career": {
                "total_goals": career_data["total"],
                "achieved_goals": career_data["achieved"],
                "in_progress_goals": career_data["in_progress"],
                "not_started_goals": career_data["not_started"],
                "active_goals": active_career_goals
            },
            "skills": {
                "total_skills": skills_data["total"],
                "beginner_count": skills_data["beginner_count"],
                "intermediate_count": skills_data["intermediate_count"],
                "advanced_count": skills_data["advanced_count"],
                "recently_practiced": recently_practiced
            },
            "projects": {
                "total_projects": projects_data["total"],
                "planning_count": projects_data["planning"],
                "in_progress_count": projects_data["in_progress"],
                "completed_count": projects_data["completed"],
                "on_hold_count": projects_data["on_hold"],
                "active_projects": active_projects
            }
        }

    except Exception as e:
        from fastapi import HTTPException
        if isinstance(e, HTTPException):
            raise e
        logger.error(
            f"Error assembling dashboard for user {user_id}: {str(e)}"
        )
        raise internal_error("Failed to generate dashboard summary.")


def get_quick_stats(user_id: str) -> dict:
    """
    Returns lightweight stats for header/navbar display.

    Called by: GET /dashboard/quick-stats

    Only fetches counts — no lists, no nested data.
    Much faster than the full summary.

    Returns:
        dict matching QuickStatsResponse schema
    """
    try:
        study_data = fetch_study_goals_summary(user_id)
        career_data = fetch_career_goals_summary(user_id)
        skills_data = fetch_skills_summary(user_id)
        projects_data = fetch_projects_summary(user_id)
        profile = fetch_profile(user_id)
        upcoming_count = fetch_upcoming_exam_count(user_id, days=30)
        due_this_week = fetch_tasks_due_this_week(user_id)

        return {
            "generated_at": datetime.now(timezone.utc),
            "total_study_goals": study_data["total"],
            "total_career_goals": career_data["total"],
            "total_skills": skills_data["total"],
            "total_projects": projects_data["total"],
            "upcoming_exams_count": upcoming_count,
            "tasks_due_this_week": due_this_week,
            "has_profile": profile is not None
        }

    except Exception as e:
        from fastapi import HTTPException
        if isinstance(e, HTTPException):
            raise e
        logger.error(
            f"Error fetching quick stats for user {user_id}: {str(e)}"
        )
        raise internal_error("Failed to fetch quick stats.")