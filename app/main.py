"""
Sapient OS — Application Entry Point
FastAPI application setup with CORS, metadata, and router registration.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config.settings import settings
from app.api.auth import router as auth_router
from app.api.profile import router as profile_router
from app.api.study_goals import router as study_goals_router
from app.api.study_tasks import router as study_tasks_router
from app.api.career_goals import router as career_goals_router
from app.api.skills import router as skills_router
from app.api.project_tasks import router as project_tasks_router
from app.api.projects import router as projects_router
from app.api.dashboard import router as dashboard_router

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "Sapient OS — An Agentic Student Operating System. "
        "Backend API for managing student goals, tasks, "
        "skills, and AI agents."
    ),
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# -------------------------------------------------------
# Router Registration
# RULE: Nested routers MUST be registered BEFORE parents.
# study_tasks BEFORE study_goals (both use /study-goals)
# project_tasks BEFORE projects (both use /projects)
# -------------------------------------------------------
app.include_router(auth_router, prefix="/auth", tags=["Authentication"])
app.include_router(profile_router, prefix="/profile", tags=["Profile"])

# Study Tasks BEFORE Study Goals
app.include_router(study_tasks_router, prefix="/study-goals", tags=["Study Tasks"])
app.include_router(study_goals_router, prefix="/study-goals", tags=["Study Goals"])

app.include_router(career_goals_router, prefix="/career-goals", tags=["Career Goals"])
app.include_router(skills_router, prefix="/skills", tags=["Skills"])

# Project Tasks BEFORE Projects
app.include_router(project_tasks_router, prefix="/projects", tags=["Project Tasks"])
app.include_router(projects_router, prefix="/projects", tags=["Projects"])

app.include_router(dashboard_router, prefix="/dashboard", tags=["Dashboard"])


@app.get("/", tags=["Health"])
def root():
    return {
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "running",
        "docs": "/docs"
    }


@app.get("/health", tags=["Health"])
def health_check():
    return {"status": "healthy"}