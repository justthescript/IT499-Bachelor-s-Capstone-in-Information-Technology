from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from contextlib import asynccontextmanager
import logging

from app.core.config import settings
from app.api.v1.api import api_router
from app.db.session import AsyncSessionLocal
from app.services.sync.pawlytics_sync import sync_applications

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

# Initialize scheduler
scheduler = AsyncIOScheduler()


async def scheduled_sync():
    """Background job to sync applications from Pawlytics."""
    async with AsyncSessionLocal() as db:
        try:
            result = await sync_applications(db)
            logger.info(f"Scheduled sync completed: {result}")
        except Exception as e:
            logger.error(f"Scheduled sync failed: {e}")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for startup and shutdown events."""
    # Startup
    logger.info("Starting RescueSync application")

    # Start background scheduler for Pawlytics sync
    scheduler.add_job(
        scheduled_sync,
        "interval",
        minutes=settings.PAWLYTICS_SYNC_INTERVAL_MINUTES,
        id="pawlytics_sync",
        replace_existing=True,
    )
    scheduler.start()
    logger.info(
        f"Pawlytics sync scheduler started (interval: {settings.PAWLYTICS_SYNC_INTERVAL_MINUTES} minutes)"
    )

    yield

    # Shutdown
    scheduler.shutdown()
    logger.info("RescueSync application shutdown")


app = FastAPI(
    title=settings.PROJECT_NAME,
    openapi_url=f"{settings.API_V1_PREFIX}/openapi.json",
    lifespan=lifespan,
)

# Set up CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Security headers middleware
@app.middleware("http")
async def add_security_headers(request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return response


# Include API router
app.include_router(api_router, prefix=settings.API_V1_PREFIX)


@app.get("/", response_class=HTMLResponse)
async def root():
    """Root endpoint with API information."""
    return """
    <!DOCTYPE html>
    <html>
    <head>
        <title>RescueSync API</title>
        <style>
            body { font-family: Arial, sans-serif; max-width: 800px; margin: 50px auto; padding: 20px; }
            h1 { color: #4F46E5; }
            a { color: #4F46E5; text-decoration: none; }
            a:hover { text-decoration: underline; }
            .section { margin: 20px 0; }
        </style>
    </head>
    <body>
        <h1>RescueSync API</h1>
        <p>Welcome to the RescueSync API - Foster-Based Animal Rescue Management System</p>
        <div class="section">
            <h2>Documentation</h2>
            <ul>
                <li><a href="/api/v1/docs">Interactive API Documentation (Swagger UI)</a></li>
                <li><a href="/api/v1/redoc">ReDoc Documentation</a></li>
                <li><a href="/docs/overview">Human-Friendly Overview</a></li>
            </ul>
        </div>
        <div class="section">
            <h2>API Endpoints</h2>
            <p>Base URL: <code>/api/v1</code></p>
            <ul>
                <li><strong>/auth</strong> - Authentication</li>
                <li><strong>/users</strong> - User management</li>
                <li><strong>/applications</strong> - Application management</li>
                <li><strong>/fosters</strong> - Foster management</li>
                <li><strong>/assignments</strong> - Foster assignments</li>
                <li><strong>/tasks</strong> - Task management</li>
                <li><strong>/admin</strong> - Admin functions</li>
                <li><strong>/dashboard</strong> - Dashboard KPIs</li>
                <li><strong>/sync</strong> - Pawlytics sync</li>
            </ul>
        </div>
    </body>
    </html>
    """


@app.get("/docs/overview", response_class=HTMLResponse)
async def docs_overview():
    """Human-friendly API overview documentation."""
    return """
    <!DOCTYPE html>
    <html>
    <head>
        <title>RescueSync API Overview</title>
        <style>
            body { font-family: Arial, sans-serif; max-width: 900px; margin: 50px auto; padding: 20px;
                   line-height: 1.6; color: #333; }
            h1 { color: #4F46E5; border-bottom: 2px solid #4F46E5; padding-bottom: 10px; }
            h2 { color: #6366F1; margin-top: 30px; }
            h3 { color: #818CF8; }
            code { background: #f4f4f4; padding: 2px 6px; border-radius: 3px; font-size: 14px; }
            pre { background: #f4f4f4; padding: 15px; border-radius: 5px; overflow-x: auto; }
            .endpoint { margin: 15px 0; padding: 10px; border-left: 3px solid #4F46E5; }
            .method { font-weight: bold; color: #4F46E5; }
        </style>
    </head>
    <body>
        <h1>RescueSync API Overview</h1>
        <p>This API manages foster-based animal rescue operations, integrating with Pawlytics as the system of record.</p>

        <h2>Authentication</h2>
        <p>The API uses JWT (JSON Web Tokens) for authentication with access and refresh tokens.</p>
        <div class="endpoint">
            <div><span class="method">POST</span> <code>/api/v1/auth/login</code></div>
            <p>Login with email and password to receive access and refresh tokens.</p>
        </div>
        <div class="endpoint">
            <div><span class="method">POST</span> <code>/api/v1/auth/refresh</code></div>
            <p>Refresh access token using refresh token.</p>
        </div>

        <h2>Core Entities</h2>

        <h3>Applications</h3>
        <p>Applications are imported from Pawlytics and enriched with internal data.</p>
        <ul>
            <li>View and search applications</li>
            <li>Assign to users and update statuses</li>
            <li>Add internal notes and summaries</li>
            <li>Approve foster applications (creates foster record and sends form)</li>
        </ul>

        <h3>Fosters</h3>
        <p>Foster profiles with capacity management and availability tracking.</p>
        <ul>
            <li>Automatic availability computation (Unavailable, Empty, Available, At Capacity)</li>
            <li>Profile forms sent via secure signed links</li>
            <li>Capacity updated automatically based on assignments</li>
        </ul>

        <h3>Tasks</h3>
        <p>Tasks can be created manually or auto-generated from templates.</p>
        <ul>
            <li>Task templates trigger on status changes</li>
            <li>Track progress with status and due dates</li>
            <li>Assign to users</li>
        </ul>

        <h3>Assignments</h3>
        <p>Foster-to-pet assignments that automatically update foster availability.</p>

        <h2>Admin Functions</h2>
        <p>Admins can customize the application workflow:</p>
        <ul>
            <li>Manage application statuses (CRUD)</li>
            <li>Create task templates that auto-create tasks</li>
            <li>Manage users and roles</li>
        </ul>

        <h2>Pawlytics Integration</h2>
        <p>Applications are synced from Pawlytics on a scheduled interval.</p>
        <div class="endpoint">
            <div><span class="method">POST</span> <code>/api/v1/sync/sync-now</code></div>
            <p>Manually trigger sync (Admin/Coordinator only).</p>
        </div>
        <div class="endpoint">
            <div><span class="method">GET</span> <code>/api/v1/sync/health</code></div>
            <p>Check Pawlytics API health.</p>
        </div>

        <h2>Dashboard</h2>
        <div class="endpoint">
            <div><span class="method">GET</span> <code>/api/v1/dashboard/kpis</code></div>
            <p>Get key performance indicators for the dashboard.</p>
        </div>

        <h2>Public Endpoints</h2>
        <p>Foster profile forms use signed tokens (no authentication required):</p>
        <div class="endpoint">
            <div><span class="method">GET</span> <code>/api/v1/public/foster-form/{token}</code></div>
            <p>Get foster form data.</p>
        </div>
        <div class="endpoint">
            <div><span class="method">POST</span> <code>/api/v1/public/foster-form/{token}</code></div>
            <p>Submit foster profile form.</p>
        </div>

        <h2>Rate Limiting</h2>
        <p>Auth endpoints are rate limited (5 requests per 5 minutes).</p>

        <h2>Audit Logging</h2>
        <p>All critical actions are logged in the audit_logs table with before/after snapshots.</p>

        <p style="margin-top: 40px; padding-top: 20px; border-top: 1px solid #ddd; color: #666;">
            For interactive API testing, visit <a href="/api/v1/docs">/api/v1/docs</a>
        </p>
    </body>
    </html>
    """


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "rescuesync-api"}
