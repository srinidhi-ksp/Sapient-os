"""
Sapient OS — Dashboard API Routes
Defines all /dashboard/* endpoints.

Routes:
  GET /dashboard/summary       Full dashboard snapshot
  GET /dashboard/quick-stats   Lightweight counts for navbar

Both routes are protected — valid JWT required.
The prefix "/dashboard" is applied in main.py.
"""

import logging
from fastapi import APIRouter, Depends, status

from app.schemas.dashboard_schema import (
    DashboardSummaryResponse,
    QuickStatsResponse
)
from app.controllers.dashboard_controller import (
    handle_get_dashboard_summary,
    handle_get_quick_stats
)
from app.dependencies.auth import get_current_user

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get(
    "/summary",
    response_model=DashboardSummaryResponse,
    status_code=status.HTTP_200_OK,
    summary="Get full dashboard summary",
    description=(
        "Returns a complete aggregated snapshot of the student's data "
        "across all modules: profile, study goals, career goals, "
        "skills, and projects. "
        "Use this endpoint to populate the main dashboard page. "
        "Also used by AI agents to get the student's full context."
    )
)
def get_dashboard_summary(
    current_user: dict = Depends(get_current_user)
):
    logger.info(
        f"GET /dashboard/summary by user: {current_user['user_id']}"
    )
    return handle_get_dashboard_summary(current_user["user_id"])


@router.get(
    "/quick-stats",
    response_model=QuickStatsResponse,
    status_code=status.HTTP_200_OK,
    summary="Get quick stats",
    description=(
        "Returns lightweight counts for navbar/header display. "
        "Much faster than /summary — use this for small widgets. "
        "Includes upcoming exams in next 30 days and "
        "tasks due this week."
    )
)
def get_quick_stats(
    current_user: dict = Depends(get_current_user)
):
    logger.info(
        f"GET /dashboard/quick-stats by user: {current_user['user_id']}"
    )
    return handle_get_quick_stats(current_user["user_id"])