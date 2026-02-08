# RescueOps

A production-ready web application for foster-based animal rescue organizations. RescueOps manages rescue applications, foster assignments, and integrates with Pawlytics as the system of record.

## Features

- **Application Management**: Import and sync applications from Pawlytics with custom internal statuses, tasks, and notes
- **Foster Profiles**: Track foster capacity, availability, and preferences with automatic availability computation
- **Assignments**: Manage foster-to-pet assignments with automatic capacity updates
- **Task Automation**: Create task templates that auto-generate tasks when applications change status
- **Secure Forms**: Send foster profile forms via signed, time-limited links
- **Role-Based Access**: Admin, Coordinator, and Volunteer roles with appropriate permissions
- **Audit Logging**: Track all critical changes with before/after snapshots
- **Dashboard**: Real-time KPIs for applications, fosters, and tasks
- **Email Notifications**: SMTP integration for foster profile forms
- **Background Sync**: Scheduled polling job to sync applications from Pawlytics

## Tech Stack

### Backend
- **FastAPI** (Python 3.12) - Modern async web framework
- **SQLAlchemy 2.x** - ORM with async support
- **Alembic** - Database migrations
- **PostgreSQL** - Primary database
- **JWT** - Authentication with access and refresh tokens
- **APScheduler** - Background job scheduling
- **Pydantic** - Data validation

### Frontend
- **React 18** - UI library
- **TypeScript** - Type safety
- **Vite** - Build tool
- **Tailwind CSS** - Styling
- **React Query** - Server state management
- **React Router** - Client-side routing
- **Axios** - HTTP client

### DevOps
- **Docker & Docker Compose** - Containerization
- **GitHub Actions** - CI/CD
- **Railway/Render** - Backend hosting
- **Vercel** - Frontend hosting

## Quick Start

### Prerequisites

- Docker and Docker Compose
- Node.js 20+ (for local frontend development)
- Python 3.12+ (for local backend development)

### Running Locally with Docker Compose

1. **Clone the repository**
   ```bash
   git clone https://github.com/yourusername/BDDC-Interface.git
   cd BDDC-Interface
   ```

2. **Copy environment file**
   ```bash
   cp .env.example .env
   ```

3. **Update environment variables in `.env`**
   - Set a strong SECRET_KEY
   - Configure SMTP settings for email
   - Add Pawlytics API credentials

4. **Start all services**
   ```bash
   docker-compose up -d
   ```

5. **Run database migrations**
   ```bash
   docker-compose exec api alembic upgrade head
   ```

6. **Seed initial data**
   ```bash
   docker-compose exec api python seed_data.py
   ```

7. **Access the application**
   - Frontend: http://localhost:5173
   - Backend API: http://localhost:8000
   - API Docs: http://localhost:8000/api/v1/docs

8. **Login with demo credentials**
   - Admin: `admin@rescueops.org` / `admin123`
   - Coordinator: `coordinator@rescueops.org` / `coord123`
   - Volunteer: `volunteer@rescueops.org` / `volunteer123`

### Running Backend Locally (Development)

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set up environment variables
cp ../.env.example .env
# Edit .env with your settings

# Run migrations
alembic upgrade head

# Seed data
python seed_data.py

# Start development server
uvicorn app.main:app --reload --port 8000
```

### Running Frontend Locally (Development)

```bash
cd frontend

# Install dependencies
npm install

# Set up environment variables
cp .env.example .env
# Edit .env if needed

# Start development server
npm run dev
```

The frontend will be available at http://localhost:5173

## Development Commands

### Backend

```bash
# Format code
black .

# Lint code
ruff check .

# Type check
mypy app --ignore-missing-imports

# Run tests
pytest

# Run tests with coverage
pytest --cov=app --cov-report=html

# Create new migration
alembic revision --autogenerate -m "description"

# Apply migrations
alembic upgrade head

# Rollback migration
alembic downgrade -1
```

### Frontend

```bash
# Format code
npm run format

# Lint code
npm run lint

# Type check
npm run typecheck

# Build for production
npm run build

# Preview production build
npm run preview
```

## Project Structure

```
.
├── backend/
│   ├── alembic/              # Database migrations
│   ├── app/
│   │   ├── api/              # API endpoints
│   │   ├── core/             # Core functionality (config, security)
│   │   ├── db/               # Database configuration
│   │   ├── models/           # SQLAlchemy models
│   │   ├── schemas/          # Pydantic schemas
│   │   ├── services/         # Business logic
│   │   └── tests/            # Backend tests
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/       # React components
│   │   ├── contexts/         # React contexts
│   │   ├── hooks/            # Custom hooks
│   │   ├── lib/              # Utilities and API client
│   │   ├── pages/            # Page components
│   │   └── types/            # TypeScript types
│   ├── Dockerfile
│   └── package.json
├── docs/
│   ├── deployment.md         # Deployment guide
│   ├── threat-model.md       # Security threat model
│   └── production-checklist.md
├── docker-compose.yml
└── README.md
```

## API Documentation

Once the backend is running, access the interactive API documentation:
- **Swagger UI**: http://localhost:8000/api/v1/docs
- **ReDoc**: http://localhost:8000/api/v1/redoc
- **Overview**: http://localhost:8000/docs/overview

## Core Workflows

### Application Management
1. Applications are synced from Pawlytics on a schedule (default: every 15 minutes)
2. Coordinators can assign applications to users and update statuses
3. Status changes trigger task template creation
4. Internal notes and summaries can be added

### Foster Approval Flow
1. Admin/Coordinator approves a foster application
2. System creates a foster record
3. Secure form link is generated and emailed to foster
4. Foster completes profile form (capacity, preferences, notes)
5. Availability is automatically computed based on status and assignments

### Availability Computation
- **Unavailable**: Foster status is not Active
- **Empty Foster**: Active with 0 assignments
- **Available Foster**: Active with capacity remaining
- **At Capacity**: Active with assignments >= capacity_max

### Task Automation
1. Admin creates task templates linked to application statuses
2. When application status changes, matching templates create tasks
3. Tasks can have due dates (calculated from days_until_due)
4. Overdue tasks are highlighted on dashboard

## Environment Variables

### Backend
```bash
DATABASE_URL=postgresql://user:password@host:port/database
SECRET_KEY=your-secret-key-min-32-chars
PAWLYTICS_API_URL=https://api.pawlytics.com/v1
PAWLYTICS_USERNAME=your-pawlytics-username
PAWLYTICS_PASSWORD=your-pawlytics-password
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your-email@example.com
SMTP_PASSWORD=your-app-password
SMTP_FROM_EMAIL=noreply@rescueops.org
FRONTEND_URL=http://localhost:5173
```

### Frontend
```bash
VITE_API_URL=http://localhost:8000/api/v1
```

## Testing

### Backend Tests
```bash
cd backend
pytest --cov=app
```

Tests cover:
- Password hashing and JWT tokens
- Foster availability computation
- Task template automation
- Signed form tokens

### CI/CD
GitHub Actions runs on every push:
- Backend: lint (black, ruff, mypy), tests with coverage
- Frontend: lint (eslint, prettier), typecheck, build

## Deployment

See [docs/deployment.md](docs/deployment.md) for detailed deployment instructions for:
- Railway (backend + database)
- Render (backend + database)
- Vercel (frontend)

## Security

- **Authentication**: JWT with refresh tokens, bcrypt password hashing
- **Authorization**: Role-based access control (Admin, Coordinator, Volunteer)
- **Rate Limiting**: Auth endpoints limited to 5 requests per 5 minutes
- **Security Headers**: HSTS, X-Frame-Options, X-Content-Type-Options, X-XSS-Protection
- **Input Validation**: Pydantic models validate all inputs
- **SQL Injection Protection**: SQLAlchemy ORM with parameterized queries
- **CORS**: Configurable origins
- **Audit Logging**: All critical actions logged with before/after state

See [docs/threat-model.md](docs/threat-model.md) for comprehensive security analysis.

## Production Checklist

Before deploying to production, review [docs/production-checklist.md](docs/production-checklist.md).

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Run tests and linting
5. Submit a pull request

## License

This project is proprietary software. All rights reserved.

## Support

For issues and questions:
- GitHub Issues: https://github.com/yourusername/BDDC-Interface/issues
- Email: support@rescueops.org

## Acknowledgments

Built with modern, production-grade technologies for foster-based animal rescue organizations.
