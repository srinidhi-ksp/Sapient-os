"""
Sapient OS — Dashboard Schemas
Response models for the Dashboard API.

The dashboard returns aggregated, read-only data.
No request schemas needed — all endpoints are GET only.

Design decisions:
  - Every nested object uses Optional fields so that
    the dashboard works even if a student has not created
    any data in that module yet
  - Upcoming exams and deadlines are pre-sorted and limited
    to avoid overwhelming the frontend
  - The overall_completion_percentage is a weighted average
    across study goals and projects
  - No raw task lists are returned in the summary —
    only counts and highlights to keep the response lean
"""

from typing import Optional, List
from pydantic import BaseModel, Field
from datetime import date, datetime


# -------------------------------------------------------
# NESTED SUMMARY OBJECTS
# Each section of the dashboard has its own schema
# -------------------------------------------------------

class ProfileSummary(BaseModel):
    """Basic profile info shown at the top of the dashboard."""
    full_name: str = Field(..., description="Student name")
    email: str = Field(..., description="Student email")
    college: Optional[str] = Field(None, description="College name")
    department: Optional[str] = Field(None, description="Department")
    year_of_study: Optional[int] = Field(None, description="Year of study")
    cgpa: Optional[float] = Field(None, description="Current CGPA")
    career_goal: Optional[str] = Field(
        None,
        description="Primary career goal from profile"
    )
    daily_free_hours: Optional[int] = Field(
        None,
        description="Hours available per day"
    )


class UpcomingExam(BaseModel):
    """One upcoming exam shown in the study section."""
    id: str
    subject: str
    exam_name: str
    exam_date: date
    priority: Optional[str]
    status: str
    completion_percentage: int
    days_remaining: int = Field(
        ...,
        description="Days until the exam from today"
    )


class StudySummary(BaseModel):
    """Aggregated study goals and tasks data."""
    total_goals: int = Field(..., description="Total study goals")
    completed_goals: int = Field(..., description="Completed study goals")
    in_progress_goals: int = Field(..., description="In-progress study goals")
    pending_goals: int = Field(..., description="Pending study goals")
    total_tasks: int = Field(..., description="Total study tasks across all goals")
    completed_tasks: int = Field(..., description="Completed study tasks")
    overdue_tasks: int = Field(
        ...,
        description="Tasks past their deadline and not completed"
    )
    upcoming_exams: List[UpcomingExam] = Field(
        default=[],
        description="Next 3 upcoming exams ordered by date"
    )


class ActiveCareerGoal(BaseModel):
    """One active career goal shown in the career section."""
    id: str
    goal_title: str
    target_company: Optional[str]
    target_role: Optional[str]
    target_date: Optional[date]
    progress: int
    status: str


class CareerSummary(BaseModel):
    """Aggregated career goals data."""
    total_goals: int
    achieved_goals: int
    in_progress_goals: int
    not_started_goals: int
    active_goals: List[ActiveCareerGoal] = Field(
        default=[],
        description="Top 3 in-progress career goals"
    )


class RecentlyPracticedSkill(BaseModel):
    """One recently practiced skill."""
    id: str
    skill_name: str
    skill_level: Optional[str]
    proficiency_percentage: int
    last_practiced: Optional[date]


class SkillsSummary(BaseModel):
    """Aggregated skills data."""
    total_skills: int
    beginner_count: int
    intermediate_count: int
    advanced_count: int
    recently_practiced: List[RecentlyPracticedSkill] = Field(
        default=[],
        description="Top 3 most recently practiced skills"
    )


class ActiveProject(BaseModel):
    """One active project shown in the projects section."""
    id: str
    project_title: str
    domain: Optional[str]
    tech_stack: Optional[str]
    deadline: Optional[date]
    status: str
    completion_percentage: int
    total_tasks: int = Field(..., description="Total task count for this project")
    completed_tasks: int = Field(
        ...,
        description="Completed task count for this project"
    )


class ProjectsSummary(BaseModel):
    """Aggregated projects data."""
    total_projects: int
    planning_count: int
    in_progress_count: int
    completed_count: int
    on_hold_count: int
    active_projects: List[ActiveProject] = Field(
        default=[],
        description="In-progress projects with task counts"
    )


class OverallStats(BaseModel):
    """
    High-level stats computed across all modules.
    This is what goes in the header/hero section of the dashboard.
    """
    total_study_goals: int
    total_career_goals: int
    total_skills: int
    total_projects: int
    total_tasks_completed: int = Field(
        ...,
        description=(
            "Sum of completed study tasks and completed project tasks"
        )
    )
    overall_completion_percentage: float = Field(
        ...,
        description=(
            "Weighted average completion across study goals and projects. "
            "0.0 to 100.0"
        )
    )
    profile_complete: bool = Field(
        ...,
        description=(
            "True if profile has college, department, "
            "year_of_study, and cgpa filled in"
        )
    )


# -------------------------------------------------------
# MAIN RESPONSE SCHEMAS
# -------------------------------------------------------

class DashboardSummaryResponse(BaseModel):
    """
    Full dashboard snapshot.
    Returned by GET /dashboard/summary

    This is the primary dashboard response used by the
    React frontend and the AI agents.
    """
    generated_at: datetime = Field(
        ...,
        description="Timestamp when this summary was generated"
    )
    profile: Optional[ProfileSummary] = Field(
        None,
        description="Profile data — None if profile not created yet"
    )
    overall_stats: OverallStats
    study: StudySummary
    career: CareerSummary
    skills: SkillsSummary
    projects: ProjectsSummary


class QuickStatsResponse(BaseModel):
    """
    Lightweight stats for navbar or header widgets.
    Returned by GET /dashboard/quick-stats

    Contains only counts — no nested lists.
    Fast to generate and small to return.
    """
    generated_at: datetime
    total_study_goals: int
    total_career_goals: int
    total_skills: int
    total_projects: int
    upcoming_exams_count: int = Field(
        ...,
        description="Study goals with exam date in next 30 days"
    )
    tasks_due_this_week: int = Field(
        ...,
        description=(
            "Study tasks and project tasks due in next 7 days "
            "and not completed"
        )
    )
    has_profile: bool