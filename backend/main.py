
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.core.config import settings
from backend.app.database.connection import create_tables
from backend.app.api.routes import router

# Import models so SQLAlchemy registers them before table creation
from backend.app.models.user import User


# ==========================================
# APPLICATION LIFESPAN
# ==========================================

@asynccontextmanager
async def lifespan(app: FastAPI):

    # Initialize database tables
    create_tables()

    yield


# ==========================================
# FASTAPI APPLICATION
# ==========================================

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=settings.APP_DESCRIPTION,
    debug=settings.DEBUG,
    lifespan=lifespan
)


# ==========================================
# CORS SECURITY
# ==========================================

ALLOWED_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173"
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=[
        "GET",
        "POST",
        "PUT",
        "PATCH",
        "DELETE"
    ],
    allow_headers=[
        "Authorization",
        "Content-Type",
        "Accept"
    ]
)


# ==========================================
# SECURITY HEADERS
# ==========================================

@app.middleware("http")
async def security_headers(request, call_next):

    response = await call_next(request)

    response.headers["X-Content-Type-Options"] = "nosniff"

    response.headers["X-Frame-Options"] = "DENY"

    response.headers["Referrer-Policy"] = (
        "strict-origin-when-cross-origin"
    )

    response.headers["Permissions-Policy"] = (
        "camera=(), microphone=(), geolocation=()"
    )

    return response


# ==========================================
# API ROUTES
# ==========================================

app.include_router(router)


# ==========================================
# ROOT
# ==========================================

@app.get("/")
def root():

    return {
        "message": "Welcome to ORION AI",
        "platform": settings.APP_DESCRIPTION,
        "version": settings.APP_VERSION,
        "status": "Running"
    }


# ==========================================
# HEALTH CHECK
# ==========================================

@app.get("/health")
def health_check():

    return {
        "status": "healthy",
        "platform": settings.APP_NAME
    }
