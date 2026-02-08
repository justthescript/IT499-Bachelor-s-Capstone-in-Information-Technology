from fastapi import APIRouter

from app.api.v1.endpoints import (
    auth,
    users,
    applications,
    fosters,
    assignments,
    tasks,
    admin,
    dashboard,
    public,
    sync,
    pets,
    roles,
    foster_profile_questions,
    application_questions,
)

api_router = APIRouter()

api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(users.router, prefix="/users", tags=["users"])
api_router.include_router(applications.router, prefix="/applications", tags=["applications"])
api_router.include_router(fosters.router, prefix="/fosters", tags=["fosters"])
api_router.include_router(assignments.router, prefix="/assignments", tags=["assignments"])
api_router.include_router(tasks.router, prefix="/tasks", tags=["tasks"])
api_router.include_router(admin.router, prefix="/admin", tags=["admin"])
api_router.include_router(dashboard.router, prefix="/dashboard", tags=["dashboard"])
api_router.include_router(public.router, prefix="/public", tags=["public"])
api_router.include_router(sync.router, prefix="/sync", tags=["sync"])
api_router.include_router(pets.router, prefix="/pets", tags=["pets"])
api_router.include_router(roles.router, prefix="/roles", tags=["roles"])
api_router.include_router(foster_profile_questions.router, prefix="/foster-profile-questions", tags=["foster-profile-questions"])
api_router.include_router(application_questions.router, prefix="/application-questions", tags=["application-questions"])
