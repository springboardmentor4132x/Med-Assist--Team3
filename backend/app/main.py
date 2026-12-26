"""FastAPI application entrypoint for MedAssist AI Authentication Service."""

from contextlib import asynccontextmanager


from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes.profile import router as profile_router
from app.api.routes.auth import router as auth_router
from app.api.routes.protected import router as protected_router
from app.api.routes.symptoms import router as symptoms_router
from app.api.routes.disease_prediction import router as predictions_router
from app.api.routes.severity import router as severity_router
from app.api.routes.emergency import router as emergency_router
from app.api.routes.risk_categorization import router as risk_categorization_router
from app.api.routes.recommendations import router as recommendations_router
from app.api.routes import medical_history
from app.api.routes.health_risk import router as health_risk_router
from app.api.routes.reports import router as reports_router
from app.api.routes.analytics import router as analytics_router
from app.api.routes.patient_access import router as patient_access_router

from app.core.config import Settings, get_settings
from app.core.exceptions import register_exception_handlers
from app.db.init_db import init_db
from app.db.session import engine
from app.core.performance import PerformanceMiddleware
from app.core.privacy import PrivateAPIMiddleware
from app.services.performance_service import PerformanceStore


def create_app(
    custom_settings: Settings | None = None,
    *,
    init_db_on_startup: bool = True,
) -> FastAPI:
    """Construct and configure the FastAPI application instance."""
    settings = custom_settings or get_settings()

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        """Validate security configuration and initialize database schema on startup."""
        settings.validate_security()
        if init_db_on_startup:
            init_db(engine, settings)
        yield

    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description=(
            "MedAssist AI — Medical Symptom Analysis & Disease Prediction System: "
            "JWT Authentication, RBAC Protected Routes, Credential Verification, and Audit Logging."
        ),
        lifespan=lifespan,
    )

    app.state.performance_monitor = PerformanceStore()
    app.add_middleware(PerformanceMiddleware, monitor=app.state.performance_monitor)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(PrivateAPIMiddleware)

    register_exception_handlers(app)

    @app.get("/health", tags=["Health"])
    def health_check() -> dict[str, str]:
        """Liveness check endpoint for Docker and load balancers."""
        return {"status": "healthy", "service": settings.APP_NAME}

    app.include_router(auth_router, prefix="/api/v1")
    app.include_router(protected_router, prefix="/api/v1")
    app.include_router(profile_router, prefix="/api/v1")
    app.include_router(symptoms_router, prefix="/api/v1")
    app.include_router(medical_history.router, prefix="/api/v1")
    app.include_router(predictions_router, prefix="/api/v1")
    app.include_router(severity_router, prefix="/api/v1")
    app.include_router(health_risk_router, prefix="/api/v1")
    app.include_router(emergency_router, prefix="/api/v1")
    app.include_router(risk_categorization_router, prefix="/api/v1")
    app.include_router(recommendations_router, prefix="/api/v1")
    app.include_router(reports_router, prefix="/api/v1")
    app.include_router(analytics_router, prefix="/api/v1")
    app.include_router(patient_access_router, prefix="/api/v1")
    return app


app = create_app()

