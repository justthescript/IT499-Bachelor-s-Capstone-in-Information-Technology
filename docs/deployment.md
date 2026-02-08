# RescueOps Deployment Guide

This guide covers deploying RescueOps to production using Railway/Render for the backend and Vercel for the frontend.

## Prerequisites

- GitHub account
- Railway or Render account
- Vercel account
- PostgreSQL database (provided by Railway/Render)

## Backend Deployment (Railway)

### Option 1: Railway

1. **Create a new project on Railway**
   - Visit [railway.app](https://railway.app)
   - Click "New Project"
   - Select "Deploy from GitHub repo"
   - Select your RescueOps repository

2. **Add PostgreSQL database**
   - Click "New" -> "Database" -> "Add PostgreSQL"
   - Railway will automatically create a database and set DATABASE_URL

3. **Configure environment variables**
   Go to your service settings and add:
   ```
   SECRET_KEY=<generate-a-strong-32+-char-secret>
   ALGORITHM=HS256
   ACCESS_TOKEN_EXPIRE_MINUTES=30
   REFRESH_TOKEN_EXPIRE_DAYS=7
   PAWLYTICS_API_URL=https://api.pawlytics.com/v1
   PAWLYTICS_API_KEY=<your-pawlytics-api-key>
   PAWLYTICS_SYNC_INTERVAL_MINUTES=15
   SMTP_HOST=smtp.gmail.com
   SMTP_PORT=587
   SMTP_USER=<your-email>
   SMTP_PASSWORD=<your-app-password>
   SMTP_FROM_EMAIL=noreply@rescueops.org
   SMTP_FROM_NAME=RescueOps
   ENVIRONMENT=production
   BACKEND_CORS_ORIGINS=["https://your-frontend-domain.vercel.app"]
   FRONTEND_URL=https://your-frontend-domain.vercel.app
   ```

4. **Set root directory**
   - In settings, set root directory to `/backend`

5. **Configure start command**
   - Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`

6. **Run migrations**
   - Use Railway CLI or run command in dashboard:
   ```bash
   alembic upgrade head
   ```

7. **Seed initial data**
   ```bash
   python seed_data.py
   ```

### Option 2: Render

1. **Create a new Web Service**
   - Visit [render.com](https://render.com)
   - Click "New +" -> "Web Service"
   - Connect your GitHub repository

2. **Configure service**
   - Name: rescueops-api
   - Environment: Python 3.12
   - Root Directory: `backend`
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`

3. **Add PostgreSQL database**
   - Click "New +" -> "PostgreSQL"
   - Connect it to your web service

4. **Set environment variables** (same as Railway above)

5. **Deploy and run migrations**
   - After first deploy, use Render shell to run:
   ```bash
   alembic upgrade head
   python seed_data.py
   ```

## Frontend Deployment (Vercel)

1. **Import project to Vercel**
   - Visit [vercel.com](https://vercel.com)
   - Click "Add New" -> "Project"
   - Import your RescueOps repository

2. **Configure build settings**
   - Framework Preset: Vite
   - Root Directory: `frontend`
   - Build Command: `npm run build`
   - Output Directory: `dist`

3. **Set environment variables**
   ```
   VITE_API_URL=https://your-backend-domain.railway.app/api/v1
   ```

4. **Deploy**
   - Click "Deploy"
   - Vercel will automatically deploy on every push to main

## Post-Deployment Steps

1. **Update CORS origins**
   - Update BACKEND_CORS_ORIGINS in backend to include your Vercel domain

2. **Test the application**
   - Visit your Vercel URL
   - Login with admin credentials
   - Verify all features work

3. **Set up custom domain** (optional)
   - In Vercel: Add custom domain for frontend
   - In Railway/Render: Add custom domain for backend
   - Update environment variables with new domains

## Monitoring and Maintenance

### Health Checks
- Backend health: `https://your-backend-domain.railway.app/health`
- Pawlytics sync health: `https://your-backend-domain.railway.app/api/v1/sync/health`

### Logs
- Railway: View logs in dashboard
- Render: View logs in dashboard
- Vercel: View function logs in dashboard

### Database Backups
- Railway: Automatic backups included
- Render: Configure automatic backups in database settings

### Monitoring
- Set up uptime monitoring (UptimeRobot, Better Uptime)
- Configure error tracking (Sentry)
- Monitor API response times

## Troubleshooting

### Database Connection Issues
- Verify DATABASE_URL is set correctly
- Check if database is running
- Verify network connectivity

### CORS Errors
- Ensure frontend URL is in BACKEND_CORS_ORIGINS
- Check that URLs don't have trailing slashes

### Email Not Sending
- Verify SMTP credentials
- Check if Gmail app password is correct
- Ensure "Less secure app access" is enabled (if using Gmail)

### Pawlytics Sync Failing
- Check PAWLYTICS_API_KEY is valid
- Verify API endpoint is correct
- Check sync logs for error messages

## Security Checklist

- [ ] Strong SECRET_KEY set (min 32 characters)
- [ ] Environment variables not committed to Git
- [ ] HTTPS enabled for all domains
- [ ] CORS properly configured
- [ ] Database backups enabled
- [ ] Error tracking configured
- [ ] Rate limiting active
- [ ] Security headers enabled
- [ ] Admin passwords changed from defaults
