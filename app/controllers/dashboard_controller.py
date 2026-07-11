"""
Sapient OS — Dashboard Controller
Bridge between API layer and Dashboard Service.

No request schemas needed — all dashboard endpoints are GET.
The controller receives user_id from the API layer
and passes it to the service.
"""

import logging
from app.services.dashboard_service import (
    get_dashboard_summary,
    get_quick_stats
)
from app.schemas.dashboard_schema import (
    DashboardSummaryResponse,
    QuickStatsResponse,
    ProfileSummary,
    StudySummary,
    CareerSummary,
    SkillsSummary,
    ProjectsSummary,
    OverallStats,
    UpcomingExam,
    ActiveCareerGoal,
    RecentlyPracticedSkill,
    ActiveProject
)

logger = logging.getLogger(__name__)


def handle_get_dashboard_summary(user_id: str) -> DashboardSummaryResponse:
    """Handles GET /dashboard/summary"""
    logger.info(f"Dashboard summary requested for user: {user_id}")

    data = get_dashboard_summary(user_id)

    # Build profile summary if profile exists
    profile_summary = None
    if data["profile"]:
        p = data["profile"]
        profile_summary = ProfileSummary(
            full_name=p["full_name"],
            email=p["email"],
            college=p.get("college"),
            department=p.get("department"),
            year_of_study=p.get("year_of_study"),
            cgpa=float(p["cgpa"]) if p.get("cgpa") is not None else None,
            career_goal=p.get("career_goal"),
            daily_free_hours=p.get("daily_free_hours")
        )

    # Build study summary
    study = data["study"]
    study_summary = StudySummary(
        total_goals=study["total_goals"],
        completed_goals=study["completed_goals"],
        in_progress_goals=study["in_progress_goals"],
        pending_goals=study["pending_goals"],
        total_tasks=study["total_tasks"],
        completed_tasks=study["completed_tasks"],
        overdue_tasks=study["overdue_tasks"],
        upcoming_exams=[
            UpcomingExam(**exam)
            for exam in study["upcoming_exams"]
        ]
    )

    # Build career summary
    career = data["career"]
    career_summary = CareerSummary(
        total_goals=career["total_goals"],
        achieved_goals=career["achieved_goals"],
        in_progress_goals=career["in_progress_goals"],
        not_started_goals=career["not_started_goals"],
        active_goals=[
            ActiveCareerGoal(**g)
            for g in career["active_goals"]
        ]
    )

    # Build skills summary
    skills = data["skills"]
    skills_summary = SkillsSummary(
        total_skills=skills["total_skills"],
        beginner_count=skills["beginner_count"],
        intermediate_count=skills["intermediate_count"],
        advanced_count=skills["advanced_count"],
        recently_practiced=[
            RecentlyPracticedSkill(**s)
            for s in skills["recently_practiced"]
        ]
    )

    # Build projects summary
    projects = data["projects"]
    projects_summary = ProjectsSummary(
        total_projects=projects["total_projects"],
        planning_count=projects["planning_count"],
        in_progress_count=projects["in_progress_count"],
        completed_count=projects["completed_count"],
        on_hold_count=projects["on_hold_count"],
        active_projects=[
            ActiveProject(**p)
            for p in projects["active_projects"]
        ]
    )

    # Build overall stats
    overall = data["overall_stats"]
    overall_stats = OverallStats(
        total_study_goals=overall["total_study_goals"],
        total_career_goals=overall["total_career_goals"],
        total_skills=overall["total_skills"],
        total_projects=overall["total_projects"],
        total_tasks_completed=overall["total_tasks_completed"],
        overall_completion_percentage=overall[
            "overall_completion_percentage"
        ],
        profile_complete=overall["profile_complete"]
    )

    return DashboardSummaryResponse(
        generated_at=data["generated_at"],
        profile=profile_summary,
        overall_stats=overall_stats,
        study=study_summary,
        career=career_summary,
        skills=skills_summary,
        projects=projects_summary
    )


def handle_get_quick_stats(user_id: str) -> QuickStatsResponse:
    """Handles GET /dashboard/quick-stats"""
    logger.info(f"Quick stats requested for user: {user_id}")
    data = get_quick_stats(user_id)
    return QuickStatsResponse(**data)