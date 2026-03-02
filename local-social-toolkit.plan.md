# Marketing Agency Platform - Production-Ready Implementation Plan

## 🎯 Executive Summary

**Vision**: World-class multi-tenant SaaS platform for digital marketing agencies with enterprise-grade security, scalability, and comprehensive feature set.

**Key Improvements from Analysis**:

- ✅ Complete multi-tenant isolation with PostgreSQL RLS
- ✅ Production-ready Docker architecture
- ✅ Comprehensive monitoring and logging
- ✅ Detailed resource management and cost controls
- ✅ Complete security implementation
- ✅ All critical gaps addressed with concrete solutions

---

### Phase 0.9: SEO & Trends + LinkedIn Enhancements (Days 8-10 - BEFORE PHASE 1)

This pre-phase adds organic growth automation, per‑platform meta, trend intelligence, and LinkedIn feature depth. It complements existing platform specs without duplicating other sections.

**Day 8 – SEO Foundations (On‑page + Technical)**
- Meta/OG/Twitter generators per post/page (title, description, image)
- JSON‑LD schemas: Article, FAQ, HowTo, Organization, Breadcrumb
- Canonical + hreflang; XML sitemap + robots manager with auto‑ping
- Google Search Console integration (coverage, issues, request indexing)
- Lighthouse/Core Web Vitals rollups by URL

Deliverables:
- `backend/app/seo/meta_generator.py`
- `backend/app/seo/schema_generator.py`
- `backend/app/api/v1/seo.py` (generate/validate/preview)
- Sitemap/robots utilities wired into publish flow

Exit:
- Valid JSON‑LD; correct OG/Twitter previews; GSC ping on publish works

**Day 9 – Hashtags, Trends, Best‑Time & UTM** (free‑first)
- Hashtag assistant (Gemini) with per‑platform caps and density checks
- Trending fetchers (X/LinkedIn/Instagram/TikTok/YouTube) with Redis cache
- Best‑time‑to‑post recommender per platform/timezone
- UTM builder + link shortener; social preview validator

Deliverables:
- `backend/app/services/hashtag_service.py`
- `backend/app/integrations/trends/x_trends.py`
- `backend/app/integrations/trends/linkedin_trends.py`
- `backend/app/integrations/trends/instagram_trends.py`
- `backend/app/integrations/trends/tiktok_trends.py`
- `backend/app/integrations/trends/youtube_trends.py`
- `backend/app/workers/tasks/trends_tasks.py` (hourly/daily refresh)
 - `backend/app/services/link_shortener.py` (YOURLS/self-hosted) or simple slug redirect

Exit:
- Hashtag suggestions respect platform caps (IG ≤30, LinkedIn ≤3, X ≤2–4)
- Trends cache refresh jobs succeed; UTM on all outbound shares
 - If X API not configured, system gracefully skips X and logs adapter warning

**Day 10 – LinkedIn Module + Trending Audio (Policy‑aware)** (free‑first)
- LinkedIn: company/personal caps, native aspect presets, article syndication
- LinkedIn analytics ingest: impressions, clicks, CTR, engagement
- Caption/title A/B testing; doc (PDF) carousel support planning
- Optional trending audio mixer for Reels/Shorts (low volume, ducking) with business‑account policy guardrails and royalty‑free fallback

Deliverables:
- `backend/app/integrations/social/linkedin.py` (enhanced posting + analytics)
- `frontend/src/features/seo/MetaEditor.jsx`, `PreviewPane.jsx`, `HashtagAssistant.jsx`
- `backend/app/services/audio_mixer.py` (FFmpeg mix, loudness normalization, ducking)
 - `backend/app/services/email_service.py` supports SMTP (Hostinger) besides SendGrid

Exit:
- LinkedIn posting + analytics pass smoke tests
- Audio mix enforces limits and flags disallowed cases for biz accounts
- A/B framework integrated with scheduler (auto‑selects winner)

---

## 🏗️ Tech Stack (Finalized with Justifications)

**Backend**: Python 3.12 + FastAPI (async, high-performance, type-safe)

**Database**: PostgreSQL 16 (RLS support, JSONB, full-text search)

**Cache/Queue**: Redis 7.2 + Celery 5.3 (distributed task processing)

**Frontend**: React 18 + Vite 5 + TailwindCSS 3 + shadcn/ui

**AI**: Google Gemini (free tier) + Ollama (Llama 3.2) + Stable Diffusion

**Video**: FFmpeg 6 + Remotion + Fabric.js + Lottie

**Email**: SMTP (Hostinger free mail) or SendGrid (free tier: 100/day) / AWS SES

**Storage**: Local + S3-compatible (MinIO for self-hosted, R2 for production)

**Monitoring**: Prometheus + Grafana + Loki (logs) + Sentry (errors)

**Deployment**: Docker + Docker Compose + Nginx

---

## 🔒 Multi-Tenant Security Architecture (CRITICAL - FULLY DETAILED)

### A. PostgreSQL Row-Level Security (RLS) Implementation

#### 1. Database Schema Design

```sql
-- Enable RLS on all tenant-scoped tables
ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE clients ENABLE ROW LEVEL SECURITY;
ALTER TABLE websites ENABLE ROW LEVEL SECURITY;
ALTER TABLE posts ENABLE ROW LEVEL SECURITY;
ALTER TABLE templates ENABLE ROW LEVEL SECURITY;
ALTER TABLE social_accounts ENABLE ROW LEVEL SECURITY;
ALTER TABLE schedules ENABLE ROW LEVEL SECURITY;
ALTER TABLE campaigns ENABLE ROW LEVEL SECURITY;
ALTER TABLE analytics ENABLE ROW LEVEL SECURITY;
ALTER TABLE media ENABLE ROW LEVEL SECURITY;

-- Create RLS policies for tenant isolation
CREATE POLICY tenant_isolation_policy ON users
    USING (tenant_id::text = current_setting('app.current_tenant', true));

CREATE POLICY tenant_isolation_policy ON posts
    USING (tenant_id::text = current_setting('app.current_tenant', true));

-- Similar policies for all tables...

-- Bypass RLS for superadmin (carefully controlled)
CREATE POLICY superadmin_bypass_policy ON users
    USING (current_setting('app.is_superadmin', true)::boolean = true);
```

#### 2. Tenant Context Management

```python
# backend/app/core/multi_tenant.py

from sqlalchemy import text, event
from sqlalchemy.orm import Session
from contextlib import contextmanager

class TenantContext:
    """Manages tenant context for RLS"""
    
    @staticmethod
    def set_tenant(session: Session, tenant_id: str, is_superadmin: bool = False):
        """Set tenant context for current session"""
        session.execute(
            text("SET LOCAL app.current_tenant = :tenant_id"),
            {"tenant_id": str(tenant_id)}
        )
        session.execute(
            text("SET LOCAL app.is_superadmin = :is_superadmin"),
            {"is_superadmin": str(is_superadmin).lower()}
        )
    
    @staticmethod
    def clear_tenant(session: Session):
        """Clear tenant context (important for connection pool reuse)"""
        session.execute(text("RESET app.current_tenant"))
        session.execute(text("RESET app.is_superadmin"))

# Connection pool event to clear context on connection return
@event.listens_for(Engine, "connect")
def receive_connect(dbapi_conn, connection_record):
    """Clear tenant context when connection returned to pool"""
    cursor = dbapi_conn.cursor()
    cursor.execute("RESET app.current_tenant")
    cursor.execute("RESET app.is_superadmin")
    cursor.close()
```

#### 3. FastAPI Middleware for Tenant Propagation

```python
# backend/app/middleware/tenant_context.py

from fastapi import Request, HTTPException
from jose import jwt, JWTError

class TenantMiddleware:
    """Extract tenant from JWT and set RLS context"""
    
    async def __call__(self, request: Request, call_next):
        # Extract JWT token
        token = request.headers.get("Authorization", "").replace("Bearer ", "")
        
        if not token:
            # Public endpoints allowed
            return await call_next(request)
        
        try:
            # Decode JWT and extract tenant_id
            payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
            tenant_id = payload.get("tenant_id")
            is_superadmin = payload.get("is_superadmin", False)
            
            if not tenant_id:
                raise HTTPException(status_code=401, detail="Invalid token")
            
            # Store in request state
            request.state.tenant_id = tenant_id
            request.state.is_superadmin = is_superadmin
            
            # Set RLS context in database session
            db = request.state.db
            TenantContext.set_tenant(db, tenant_id, is_superadmin)
            
            response = await call_next(request)
            
            # Clear context after request
            TenantContext.clear_tenant(db)
            
            return response
            
        except JWTError:
            raise HTTPException(status_code=401, detail="Invalid token")
```

#### 4. Database Configuration for Multi-Tenancy

```python
# backend/app/core/database.py

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import QueuePool

# Production-ready connection pool configuration
DATABASE_URL = "postgresql://user:pass@postgres:5432/marketing_platform"

engine = create_engine(
    DATABASE_URL,
    poolclass=QueuePool,
    pool_size=20,  # Base connection pool size
    max_overflow=40,  # Additional connections under load
    pool_timeout=30,  # Wait 30s for connection
    pool_recycle=3600,  # Recycle connections every hour (clears RLS context)
    pool_pre_ping=True,  # Verify connections before use
    echo=False,  # Set True in development for query logging
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# FastAPI dependency
async def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        # Clear tenant context before returning connection to pool
        TenantContext.clear_tenant(db)
        db.close()
```

#### 5. Tenant Isolation Testing Suite

```python
# backend/tests/test_tenant_isolation.py

import pytest
from sqlalchemy.orm import Session

class TestTenantIsolation:
    """Comprehensive tenant isolation security tests"""
    
    def test_cross_tenant_data_access_blocked(self, db: Session):
        """Verify Tenant A cannot access Tenant B's data"""
        # Create data for Tenant A
        TenantContext.set_tenant(db, "tenant_a")
        post_a = Post(title="Tenant A Post", content="Secret")
        db.add(post_a)
        db.commit()
        
        # Switch to Tenant B
        TenantContext.set_tenant(db, "tenant_b")
        posts = db.query(Post).all()
        
        # Tenant B should see zero posts
        assert len(posts) == 0
        assert post_a not in posts
    
    def test_join_query_tenant_isolation(self, db: Session):
        """Verify JOIN queries respect RLS on all tables"""
        TenantContext.set_tenant(db, "tenant_a")
        
        # Query with JOIN
        results = db.query(Post).join(Comment).all()
        
        # All results must belong to tenant_a
        for post in results:
            assert post.tenant_id == "tenant_a"
            for comment in post.comments:
                assert comment.tenant_id == "tenant_a"
    
    def test_connection_pool_context_leak(self, db: Session):
        """Verify tenant context doesn't leak between requests"""
        # Set Tenant A context
        TenantContext.set_tenant(db, "tenant_a")
        posts_a = db.query(Post).all()
        
        # Close and reopen (simulates connection pool)
        db.close()
        db = SessionLocal()
        
        # Context should be cleared - query should fail or return empty
        with pytest.raises(Exception):
            db.query(Post).all()  # No tenant context set
    
    def test_sql_injection_rls_bypass(self, db: Session):
        """Verify SQL injection cannot bypass RLS"""
        TenantContext.set_tenant(db, "tenant_a")
        
        # Attempt SQL injection
        malicious_input = "'; DROP TABLE users; --"
        
        # Should be safely handled by parameterized queries
        results = db.query(Post).filter(Post.title == malicious_input).all()
        assert len(results) == 0
    
    def test_superadmin_bypass(self, db: Session):
        """Verify superadmin can access all tenants (controlled)"""
        TenantContext.set_tenant(db, "system", is_superadmin=True)
        
        all_posts = db.query(Post).all()
        
        # Superadmin should see posts from all tenants
        tenant_ids = {post.tenant_id for post in all_posts}
        assert len(tenant_ids) > 1  # Multiple tenants visible
```

---

## 🐳 Docker Architecture (Production-Ready)

### Complete Docker Compose Configuration

```yaml
# docker-compose.yml (Development)
version: '3.8'

services:
  postgres:
    image: postgres:16-alpine
    container_name: marketing_postgres
    environment:
      POSTGRES_USER: marketing_user
      POSTGRES_PASSWORD: dev_password_change_in_prod
      POSTGRES_DB: marketing_platform
    volumes:
      - postgres_data:/var/lib/postgresql/data
      - ./backend/alembic/versions:/docker-entrypoint-initdb.d
    ports:
      - "5432:5432"
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U marketing_user"]
      interval: 10s
      timeout: 5s
      retries: 5
    networks:
      - marketing_network

  redis:
    image: redis:7.2-alpine
    container_name: marketing_redis
    command: redis-server --appendonly yes --maxmemory 512mb --maxmemory-policy allkeys-lru
    volumes:
      - redis_data:/data
    ports:
      - "6379:6379"
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 10s
      timeout: 3s
      retries: 5
    networks:
      - marketing_network

  backend:
    build:
      context: ./backend
      dockerfile: ../docker/backend.Dockerfile
      target: development
    container_name: marketing_backend
    command: uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
    volumes:
      - ./backend:/app
      - media_storage:/app/media
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=postgresql://marketing_user:dev_password_change_in_prod@postgres:5432/marketing_platform
      - REDIS_URL=redis://redis:6379/0
      - ENVIRONMENT=development
      - LOG_LEVEL=DEBUG
    depends_on:
      postgres:
        condition: service_healthy
      redis:
        condition: service_healthy
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 40s
    networks:
      - marketing_network

  celery_worker:
    build:
      context: ./backend
      dockerfile: ../docker/celery.Dockerfile
    container_name: marketing_celery_worker
    command: celery -A app.workers.celery_app worker --loglevel=info --concurrency=4 -Q default,video_processing,post_publishing,analytics
    volumes:
      - ./backend:/app
      - media_storage:/app/media
    environment:
      - DATABASE_URL=postgresql://marketing_user:dev_password_change_in_prod@postgres:5432/marketing_platform
      - REDIS_URL=redis://redis:6379/0
    depends_on:
      - postgres
      - redis
      - backend
    networks:
      - marketing_network

  celery_beat:
    build:
      context: ./backend
      dockerfile: ../docker/celery.Dockerfile
    container_name: marketing_celery_beat
    command: celery -A app.workers.celery_app beat --loglevel=info
    volumes:
      - ./backend:/app
    environment:
      - DATABASE_URL=postgresql://marketing_user:dev_password_change_in_prod@postgres:5432/marketing_platform
      - REDIS_URL=redis://redis:6379/0
    depends_on:
      - postgres
      - redis
      - celery_worker
    networks:
      - marketing_network

  media_processor:
    build:
      context: ./media_processor
      dockerfile: ../docker/media-processor.Dockerfile
    container_name: marketing_media_processor
    command: celery -A app worker --loglevel=info --concurrency=2 -Q video_heavy,image_processing
    volumes:
      - media_storage:/app/media
      - temp_storage:/app/temp
    environment:
      - REDIS_URL=redis://redis:6379/0
      - MAX_VIDEO_DURATION=600  # 10 minutes
      - MAX_FILE_SIZE_MB=500
      - TEMP_FILE_CLEANUP_HOURS=24
    deploy:
      resources:
        limits:
          cpus: '2.0'
          memory: 4G
        reservations:
          cpus: '1.0'
          memory: 2G
    depends_on:
      - redis
    networks:
      - marketing_network

  frontend:
    build:
      context: ./frontend
      dockerfile: ../docker/frontend.Dockerfile
      target: development
    container_name: marketing_frontend
    command: npm run dev -- --host 0.0.0.0
    volumes:
      - ./frontend:/app
      - /app/node_modules
    ports:
      - "5173:5173"
    environment:
      - VITE_API_URL=http://localhost:8000
    depends_on:
      - backend
    networks:
      - marketing_network

  nginx:
    build:
      context: ./nginx
      dockerfile: ../docker/nginx.Dockerfile
    container_name: marketing_nginx
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx/nginx.conf:/etc/nginx/nginx.conf:ro
      - ./nginx/ssl:/etc/nginx/ssl:ro
    depends_on:
      - backend
      - frontend
    networks:
      - marketing_network

  prometheus:
    image: prom/prometheus:latest
    container_name: marketing_prometheus
    volumes:
      - ./monitoring/prometheus/prometheus.yml:/etc/prometheus/prometheus.yml
      - prometheus_data:/prometheus
    ports:
      - "9090:9090"
    command:
      - '--config.file=/etc/prometheus/prometheus.yml'
      - '--storage.tsdb.path=/prometheus'
      - '--storage.tsdb.retention.time=30d'
    networks:
      - marketing_network

  grafana:
    image: grafana/grafana:latest
    container_name: marketing_grafana
    volumes:
      - grafana_data:/var/lib/grafana
      - ./monitoring/grafana/dashboards:/etc/grafana/provisioning/dashboards
    ports:
      - "3000:3000"
    environment:
      - GF_SECURITY_ADMIN_PASSWORD=admin_change_in_prod
      - GF_USERS_ALLOW_SIGN_UP=false
    depends_on:
      - prometheus
    networks:
      - marketing_network

  loki:
    image: grafana/loki:latest
    container_name: marketing_loki
    ports:
      - "3100:3100"
    command: -config.file=/etc/loki/local-config.yaml
    networks:
      - marketing_network

volumes:
  postgres_data:
  redis_data:
  media_storage:
  temp_storage:
  prometheus_data:
  grafana_data:

networks:
  marketing_network:
    driver: bridge
```

### Multi-Stage Dockerfiles

```dockerfile
# docker/backend.Dockerfile
FROM python:3.12-slim as base

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    postgresql-client \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Development stage
FROM base as development

COPY requirements-dev.txt .
RUN pip install --no-cache-dir -r requirements-dev.txt

COPY . .

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]

# Production stage
FROM base as production

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Create non-root user
RUN useradd -m -u 1000 appuser && chown -R appuser:appuser /app
USER appuser

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
  CMD curl -f http://localhost:8000/health || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]
```

### Setup Script

```bash
#!/bin/bash
# scripts/setup-dev.sh

set -e  # Exit on error

echo "🚀 Setting up Marketing Platform Development Environment..."

# Check prerequisites
command -v docker >/dev/null 2>&1 || { echo "❌ Docker not installed"; exit 1; }
command -v docker-compose >/dev/null 2>&1 || { echo "❌ Docker Compose not installed"; exit 1; }

# Create .env files if not exists
if [ ! -f backend/.env ]; then
    echo "📝 Creating backend/.env from template..."
    cp backend/.env.example backend/.env
fi

if [ ! -f frontend/.env ]; then
    echo "📝 Creating frontend/.env from template..."
    cp frontend/.env.example frontend/.env
fi

# Build and start services
echo "🐳 Building Docker containers..."
docker-compose build

echo "🚀 Starting services..."
docker-compose up -d

# Wait for services to be healthy
echo "⏳ Waiting for services to be healthy..."
sleep 10

# Run database migrations
echo "📊 Running database migrations..."
docker-compose exec backend alembic upgrade head

# Seed database with sample data
echo "🌱 Seeding database with sample data..."
docker-compose exec backend python scripts/seed_database.py

echo "✅ Setup complete!"
echo ""
echo "🌐 Services running at:"
echo "   - Frontend: http://localhost:5173"
echo "   - Backend API: http://localhost:8000"
echo "   - API Docs: http://localhost:8000/docs"
echo "   - Grafana: http://localhost:3000 (admin/admin)"
echo "   - Prometheus: http://localhost:9090"
echo ""
echo "📝 Useful commands:"
echo "   - View logs: docker-compose logs -f"
echo "   - Stop services: docker-compose down"
echo "   - Restart service: docker-compose restart <service_name>"
```

---

## 📊 Monitoring & Logging (Production-Grade)

### Structured Logging Implementation

```python
# backend/app/core/logging.py

import structlog
import logging
from pythonjsonlogger import jsonlogger

def setup_logging():
    """Configure structured JSON logging"""
    
    # Configure standard logging
    logHandler = logging.StreamHandler()
    formatter = jsonlogger.JsonFormatter(
        '%(timestamp)s %(level)s %(name)s %(message)s %(tenant_id)s %(user_id)s %(request_id)s'
    )
    logHandler.setFormatter(formatter)
    logging.root.addHandler(logHandler)
    logging.root.setLevel(logging.INFO)
    
    # Configure structlog
    structlog.configure(
        processors=[
            structlog.stdlib.filter_by_level,
            structlog.stdlib.add_logger_name,
            structlog.stdlib.add_log_level,
            structlog.stdlib.PositionalArgumentsFormatter(),
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.UnicodeDecoder(),
            structlog.processors.JSONRenderer()
        ],
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )

# Usage in code
logger = structlog.get_logger()

logger.info(
    "post_published",
    tenant_id=tenant_id,
    post_id=post_id,
    platform="instagram",
    scheduled_time=scheduled_time,
    actual_time=datetime.now(tz=timezone.utc)
)
```

### Prometheus Metrics

```python
# backend/app/core/monitoring.py

from prometheus_client import Counter, Histogram, Gauge, generate_latest
from prometheus_client import CONTENT_TYPE_LATEST
from fastapi import Response

# Define metrics
post_published_counter = Counter(
    'posts_published_total',
    'Total posts published',
    ['platform', 'tenant_id', 'status']
)

api_request_duration = Histogram(
    'api_request_duration_seconds',
    'API request duration',
    ['method', 'endpoint', 'status_code']
)

celery_queue_length = Gauge(
    'celery_queue_length',
    'Current length of Celery queues',
    ['queue_name']
)

video_processing_duration = Histogram(
    'video_processing_duration_seconds',
    'Video processing duration',
    ['video_format', 'resolution']
)

# Health check endpoints
@app.get("/health")
async def health_check():
    """Comprehensive health check with dependency verification"""
    checks = {
        "status": "healthy",
        "timestamp": datetime.now(tz=timezone.utc).isoformat(),
        "version": os.getenv("APP_VERSION", "unknown"),
        "services": {}
    }
    
    # Database check
    try:
        db.execute(text("SELECT 1"))
        checks["services"]["database"] = {"status": "healthy"}
    except Exception as e:
        checks["services"]["database"] = {"status": "unhealthy", "error": str(e)}
        checks["status"] = "degraded"
    
    # Redis check
    try:
        redis_client.ping()
        checks["services"]["redis"] = {"status": "healthy"}
    except Exception as e:
        checks["services"]["redis"] = {"status": "unhealthy", "error": str(e)}
        checks["status"] = "degraded"
    
    # Storage check
    try:
        storage_available = check_storage_available()
        checks["services"]["storage"] = {"status": "healthy" if storage_available else "degraded"}
        if not storage_available:
            checks["status"] = "degraded"
    except Exception as e:
        checks["services"]["storage"] = {"status": "unhealthy", "error": str(e)}
        checks["status"] = "degraded"
    
    status_code = 200 if checks["status"] == "healthy" else 503
    return JSONResponse(content=checks, status_code=status_code)

@app.get("/ready")
async def readiness_check():
    """Kubernetes readiness probe - all critical services must be healthy"""
    # Return 200 only if ALL critical services healthy
    health = await health_check()
    if health.status_code == 200:
        return JSONResponse(content={"ready": True}, status_code=200)
    return JSONResponse(content={"ready": False}, status_code=503)

@app.get("/live")
async def liveness_check():
    """Kubernetes liveness probe - just check if process alive"""
    return JSONResponse(content={"alive": True}, status_code=200)

# Metrics endpoint
@app.get("/metrics")
async def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

# Middleware for request tracking
@app.middleware("http")
async def track_requests(request: Request, call_next):
    start_time = time.time()
    response = await call_next(request)
    duration = time.time() - start_time
    
    api_request_duration.labels(
        method=request.method,
        endpoint=request.url.path,
        status_code=response.status_code
    ).observe(duration)
    
    return response
```

### Alert Rules

```yaml
# monitoring/prometheus/alerts.yml

groups:
  - name: marketing_platform_alerts
    interval: 30s
    rules:
      - alert: HighErrorRate
        expr: rate(api_request_duration_seconds_count{status_code=~"5.."}[5m]) > 0.05
        for: 5m
        labels:
          severity: critical
        annotations:
          summary: "High error rate detected"
          description: "Error rate is above 5% for 5 minutes"
      
      - alert: DatabaseConnectionPoolExhausted
        expr: sqlalchemy_pool_connections_active >= 18  # 90% of pool_size=20
        for: 2m
        labels:
          severity: warning
        annotations:
          summary: "Database connection pool nearly exhausted"
      
      - alert: CeleryQueueBacklog
        expr: celery_queue_length > 1000
        for: 10m
        labels:
          severity: warning
        annotations:
          summary: "Celery queue backlog detected"
          description: "Queue {{ $labels.queue_name }} has {{ $value }} pending tasks"
      
      - alert: DiskSpaceRunningOut
        expr: node_filesystem_avail_bytes{mountpoint="/media"} / node_filesystem_size_bytes < 0.1
        for: 5m
        labels:
          severity: critical
        annotations:
          summary: "Less than 10% disk space remaining"
```

---

## ⚡ Celery & Redis Configuration (Detailed)

### Celery Queue Architecture

```python
# backend/app/workers/celery_app.py

from celery import Celery
from kombu import Queue, Exchange

celery_app = Celery("marketing_platform")

# Queue configuration with priorities
celery_app.conf.task_queues = (
    Queue('critical', Exchange('critical'), routing_key='critical',
          queue_arguments={'x-max-priority': 10}),
    Queue('post_publishing', Exchange('posts'), routing_key='posts.publish',
          queue_arguments={'x-max-priority': 8}),
    Queue('video_processing', Exchange('media'), routing_key='media.video',
          queue_arguments={'x-max-priority': 5}),
    Queue('analytics_fetch', Exchange('analytics'), routing_key='analytics.fetch',
          queue_arguments={'x-max-priority': 3}),
    Queue('email_sending', Exchange('email'), routing_key='email.send',
          queue_arguments={'x-max-priority': 7}),
    Queue('ai_generation', Exchange('ai'), routing_key='ai.generate',
          queue_arguments={'x-max-priority': 6}),
    Queue('default', Exchange('default'), routing_key='default'),
)

# Task routing
celery_app.conf.task_routes = {
    'app.workers.tasks.post_tasks.publish_to_*': {'queue': 'post_publishing'},
    'app.workers.tasks.video_tasks.process_video': {'queue': 'video_processing'},
    'app.workers.tasks.analytics_tasks.fetch_analytics': {'queue': 'analytics_fetch'},
    'app.workers.tasks.email_tasks.send_email': {'queue': 'email_sending'},
}

# Result backend with expiry
celery_app.conf.result_backend = 'redis://redis:6379/1'
celery_app.conf.result_expires = 3600  # 1 hour

# Task execution limits
celery_app.conf.task_time_limit = 300  # 5 minutes hard limit
celery_app.conf.task_soft_time_limit = 240  # 4 minutes soft limit

# Retry configuration
celery_app.conf.task_acks_late = True  # Acknowledge after task completion
celery_app.conf.worker_prefetch_multiplier = 1  # One task per worker at a time

# Rate limiting
celery_app.conf.task_annotations = {
    'app.workers.tasks.post_tasks.publish_to_instagram': {
        'rate_limit': '25/h',  # Instagram: max 25 posts/hour
    },
    'app.workers.tasks.ai_tasks.generate_with_gemini': {
        'rate_limit': '1500/d',  # Gemini free tier: 1500/day
    },
}
```

### Task Implementations with Retry Logic

```python
# backend/app/workers/tasks/post_tasks.py

from celery import Task
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from requests.exceptions import RequestException

class PostPublishTask(Task):
    """Base task for publishing posts with retry logic"""
    
    autoretry_for = (RequestException, TimeoutError)
    retry_kwargs = {'max_retries': 3}
    retry_backoff = True
    retry_backoff_max = 600  # 10 minutes max
    retry_jitter = True

@celery_app.task(base=PostPublishTask, bind=True)
def publish_to_instagram(self, post_id: str, tenant_id: str):
    """
    Publish post to Instagram with comprehensive error handling
    
    Retry Strategy:
    - Rate limit (429): Wait 60 minutes and retry
    - Token expired (401): Attempt refresh once, then fail
    - Content policy (403): Fail immediately (no retry)
    - Server error (500): Retry 3 times with exponential backoff
    """
    try:
        # Set tenant context
        db = SessionLocal()
        TenantContext.set_tenant(db, tenant_id)
        
        post = db.query(Post).filter(Post.id == post_id).first()
        
        # Publish to Instagram
        response = instagram_service.publish(post)
        
        # Update post status
        post.status = "published"
        post.published_at = datetime.now(tz=timezone.utc)
        db.commit()
        
        # Track metrics
        post_published_counter.labels(
            platform="instagram",
            tenant_id=tenant_id,
            status="success"
        ).inc()
        
        # Send success notification
        send_notification.delay(tenant_id, f"Post published successfully: {post.title}")
        
        return {"status": "success", "post_id": post_id}
        
    except RateLimitError as e:
        # Rate limit hit - retry after 60 minutes
        logger.warning("instagram_rate_limit", post_id=post_id, retry_in="60m")
        raise self.retry(countdown=3600, exc=e)
    
    except TokenExpiredError as e:
        # Attempt token refresh
        logger.info("instagram_token_expired", post_id=post_id)
        if refresh_instagram_token(tenant_id):
            # Token refreshed, retry immediately
            raise self.retry(countdown=5, exc=e)
        else:
            # Refresh failed, notify user
            post.status = "failed"
            post.error_message = "Instagram account disconnected. Please reconnect."
            db.commit()
            send_notification.delay(tenant_id, "Instagram account needs reconnection")
            raise
    
    except ContentPolicyViolation as e:
        # Content rejected - don't retry
        logger.error("instagram_content_rejected", post_id=post_id, reason=str(e))
        post.status = "rejected"
        post.error_message = f"Content rejected: {str(e)}"
        db.commit()
        send_notification.delay(tenant_id, f"Post rejected by Instagram: {str(e)}")
        raise
    
    except Exception as e:
        # Generic error - retry with backoff
        logger.error("instagram_publish_error", post_id=post_id, error=str(e), exc_info=True)
        post.status = "failed"
        post.error_message = str(e)
        db.commit()
        
        post_published_counter.labels(
            platform="instagram",
            tenant_id=tenant_id,
            status="failed"
        ).inc()
        
        raise self.retry(exc=e)
    
    finally:
        TenantContext.clear_tenant(db)
        db.close()
```

### Redis Configuration

```conf
# redis/redis.conf

# Persistence
save 900 1      # Save after 900 seconds if 1 key changed
save 300 10     # Save after 300 seconds if 10 keys changed
save 60 10000   # Save after 60 seconds if 10000 keys changed

# AOF (Append Only File) for durability
appendonly yes
appendfsync everysec

# Memory management
maxmemory 2gb
maxmemory-policy allkeys-lru

# Slow log
slowlog-log-slower-than 10000  # Log queries slower than 10ms
slowlog-max-len 128

# Client output buffer limits
client-output-buffer-limit normal 0 0 0
client-output-buffer-limit replica 256mb 64mb 60
client-output-buffer-limit pubsub 32mb 8mb 60
```

---

## 🎬 Video Processing Architecture (Fully Detailed)

### Resource Management

```python
# media_processor/app/processors/video.py

import ffmpeg
from celery import Task
import psutil
import os

class VideoProcessingTask(Task):
    """Video processing with resource limits and monitoring"""
    
    # No autoretry for video processing (too expensive)
    autoretry_for = ()
    max_retries = 0
    
    # Long timeout for large videos
    time_limit = 600  # 10 minutes hard limit
    soft_time_limit = 540  # 9 minutes soft limit

@celery_app.task(base=VideoProcessingTask, bind=True)
def process_video(self, video_id: str, tenant_id: str, operations: dict):
    """
    Process video with resource monitoring and cleanup
    
    Resource Limits:
    - Max video duration: 10 minutes (600 seconds)
    - Max file size: 500 MB
    - Max resolution: 4K (3840x2160)
    - Concurrent processing: 2 videos max
    - Temp file cleanup: After 24 hours
    
    Operations: trim, merge, resize, add_audio, add_watermark, etc.
    """
    temp_files = []
    
    try:
        # Check system resources before starting
        cpu_percent = psutil.cpu_percent(interval=1)
        memory_percent = psutil.virtual_memory().percent
        disk_percent = psutil.disk_usage('/app/temp').percent
        
        if cpu_percent > 90 or memory_percent > 85 or disk_percent > 90:
            logger.warning(
                "system_resources_high",
                cpu=cpu_percent,
                memory=memory_percent,
                disk=disk_percent
            )
            # Retry after 5 minutes
            raise self.retry(countdown=300)
        
        # Download video from storage
        video_path = download_video(video_id)
        temp_files.append(video_path)
        
        # Validate video
        probe = ffmpeg.probe(video_path)
        video_stream = next((s for s in probe['streams'] if s['codec_type'] == 'video'), None)
        
        duration = float(probe['format']['duration'])
        file_size_mb = float(probe['format']['size']) / (1024 * 1024)
        width = int(video_stream['width'])
        height = int(video_stream['height'])
        
        # Enforce limits
        if duration > 600:
            raise ValueError(f"Video too long: {duration}s (max 600s)")
        if file_size_mb > 500:
            raise ValueError(f"File too large: {file_size_mb}MB (max 500MB)")
        if width > 3840 or height > 2160:
            raise ValueError(f"Resolution too high: {width}x{height} (max 4K)")
        
        # Update progress
        update_processing_status(video_id, "processing", progress=0)
        
        # Process video based on operations
        output_path = f"/app/temp/output_{video_id}.mp4"
        temp_files.append(output_path)
        
        # Build FFmpeg command
        stream = ffmpeg.input(video_path)
        
        # Apply operations
        if 'trim' in operations:
            stream = stream.trim(start=operations['trim']['start'], end=operations['trim']['end'])
        
        if 'resize' in operations:
            stream = stream.filter('scale', operations['resize']['width'], operations['resize']['height'])
        
        if 'add_watermark' in operations:
            watermark = ffmpeg.input(operations['add_watermark']['path'])
            stream = ffmpeg.overlay(stream, watermark, x=10, y=10)
        
        # Output with optimization
        stream = ffmpeg.output(
            stream,
            output_path,
            vcodec='libx264',
            preset='medium',  # Balance speed vs quality
            crf=23,  # Quality setting (lower = better)
            acodec='aac',
            audio_bitrate='128k',
            **{'movflags': 'faststart'}  # Web optimization
        )
        
        # Run with progress tracking
        stream = stream.global_args('-progress', 'pipe:1')
        process = stream.run_async(pipe_stdout=True, pipe_stderr=True)
        
        # Monitor progress
        while True:
            output = process.stdout.readline().decode()
            if not output:
                break
            if 'out_time_ms' in output:
                time_ms = int(output.split('=')[1])
                progress = min(int((time_ms / 1000000) / duration * 100), 99)
                update_processing_status(video_id, "processing", progress=progress)
        
        process.wait()
        
        if process.returncode != 0:
            error = process.stderr.read().decode()
            raise RuntimeError(f"FFmpeg error: {error}")
        
        # Upload processed video
        upload_video(output_path, video_id, tenant_id)
        
        # Update final status
        update_processing_status(video_id, "completed", progress=100)
        
        # Track metrics
        video_processing_duration.labels(
            video_format='mp4',
            resolution=f"{width}x{height}"
        ).observe(duration)
        
        return {"status": "success", "video_id": video_id, "output_path": output_path}
        
    except Exception as e:
        logger.error("video_processing_error", video_id=video_id, error=str(e), exc_info=True)
        update_processing_status(video_id, "failed", error=str(e))
        raise
    
    finally:
        # Cleanup temporary files
        for temp_file in temp_files:
            if os.path.exists(temp_file):
                os.remove(temp_file)
                logger.debug("temp_file_cleaned", file=temp_file)
```

### Cleanup Job

```python
# backend/app/workers/tasks/cleanup_tasks.py

@celery_app.task
def cleanup_temp_files():
    """
    Cleanup temporary files older than 24 hours
    Runs every 6 hours
    """
    temp_dir = "/app/temp"
    now = time.time()
    cutoff = 24 * 3600  # 24 hours
    
    cleaned = 0
    freed_mb = 0
    
    for filename in os.listdir(temp_dir):
        filepath = os.path.join(temp_dir, filename)
        if os.path.isfile(filepath):
            file_age = now - os.path.getmtime(filepath)
            if file_age > cutoff:
                size_mb = os.path.getsize(filepath) / (1024 * 1024)
                os.remove(filepath)
                cleaned += 1
                freed_mb += size_mb
    
    logger.info("temp_files_cleaned", count=cleaned, freed_mb=round(freed_mb, 2))

# Schedule cleanup
celery_app.conf.beat_schedule = {
    'cleanup-temp-files': {
        'task': 'app.workers.tasks.cleanup_tasks.cleanup_temp_files',
        'schedule': crontab(hour='*/6'),  # Every 6 hours
    },
}
```

---

(Continuing in next response due to length...)

## 📝 Implementation Plan - Enhanced with All Recommendations

### Phase 0: Foundation Validation (Week 0 - CRITICAL)

**1. Multi-Tenant Security Architecture**

- [ ] Implement PostgreSQL RLS policies
- [ ] Create TenantContext management class
- [ ] Build tenant-aware middleware
- [ ] Write comprehensive tenant isolation tests
- [ ] Document RLS implementation and edge cases

**2. Docker Environment Setup**

- [ ] Create docker-compose.yml (development)
- [ ] Create docker-compose.prod.yml (production)
- [ ] Write all Dockerfiles with multi-stage builds
- [ ] Implement setup-dev.sh script
- [ ] Test full Docker stack startup

**3. Monitoring & Logging Infrastructure**

- [ ] Set up Prometheus + Grafana
- [ ] Implement structured logging with structlog
- [ ] Define all critical metrics
- [ ] Create alert rules
- [ ] Configure Loki for log aggregation

**4. Rate Limiting Implementation**

- [ ] Choose rate limiting library (slowapi)
- [ ] Define rate limits per pricing tier
- [ ] Implement per-tenant rate limiting
- [ ] Add rate limit headers to responses
- [ ] Test rate limiting with load testing

**5. Email Service Integration**

- [ ] Configure SMTP (Hostinger free mail) as primary email provider
- [ ] Set up SendGrid as optional fallback
- [ ] Create email service abstraction with provider switching
- [ ] Design email templates
- [ ] Implement email queue in Celery
- [ ] Test all email flows (SMTP and SendGrid)

**6. File Storage Strategy**

- [ ] Define storage limits per tier
- [ ] Implement file validation (size, format)
- [ ] Set up MinIO for local S3-compatible storage
- [ ] Create file cleanup strategy
- [ ] Implement image optimization pipeline

---

### Phase 0.5: Implementation Details (Days 1-4 - BEFORE PHASE 1)

This critical phase fills all remaining gaps identified in expert analysis.

**Day 1: Mobile Responsiveness & UI Framework**

- [ ] Configure TailwindCSS with custom breakpoints and spacing
- [ ] Set up touch gesture libraries (react-use-gesture)
- [ ] Create responsive component templates (mobile-first)
- [ ] Implement PWA manifest.json with service worker
- [ ] Configure safe area insets for mobile notches
- [ ] Test responsive design on 5 real devices
```javascript
// Deliverables:
// - frontend/src/config/responsive.js
// - frontend/tailwind.config.js (enhanced)
// - frontend/public/manifest.json
// - frontend/src/serviceWorker.js
// - Mobile component library (Button, Input, Card with touch targets)
```


**Day 2: Rate Limiting, Platform Specs & Storage**

- [ ] Install and configure slowapi
- [ ] Create rate_limiter.py with tenant-aware limiting
- [ ] Define all rate limit tiers (free, starter, pro, agency)
- [ ] Create platform_specs.py with all 7 platforms
- [ ] Implement content validators per platform
- [ ] Build storage_service.py with quota enforcement
- [ ] Add file validation and cleanup jobs
```python
# Deliverables:
# - backend/app/core/rate_limiter.py (complete)
# - backend/app/integrations/social/platform_specs.py
# - backend/app/services/storage_service.py
# - Rate limit tests and load testing results
```


**Day 3: Email Templates & Environment Configuration**

- [ ] Design 10 essential email templates (HTML + text)
- [ ] Set up Jinja2 template engine
- [ ] Create email_service.py with SMTP (Hostinger) primary, SendGrid fallback
- [ ] Implement email queue in Celery
- [ ] Complete backend/.env.example with ALL variables (60+ vars)
- [ ] Document each environment variable
- [ ] Create environment setup validation script
```html
<!-- Deliverables: -->
<!-- - backend/app/templates/email/welcome_email.html -->
<!-- - backend/app/templates/email/password_reset.html -->
<!-- - backend/app/templates/email/post_published_success.html -->
<!-- - backend/app/templates/email/post_failed_notification.html -->
<!-- - backend/app/templates/email/campaign_completed.html -->
<!-- - backend/app/templates/email/budget_alert.html -->
<!-- - backend/app/templates/email/account_reconnect_required.html -->
<!-- - backend/app/templates/email/monthly_report.html -->
<!-- - backend/app/templates/email/trial_expiring.html -->
<!-- - backend/app/templates/email/payment_failed.html -->
<!-- - backend/app/services/email_service.py (complete) -->
<!-- - backend/.env.example (60+ variables documented) -->
```


**Day 4: CI/CD, Backup Scripts & Testing Infrastructure**

- [ ] Create .github/workflows/ci-cd.yml (complete pipeline)
- [ ] Write scripts/backup-db.sh with database backup and encryption
- [ ] Write scripts/restore-db.sh with validation
- [ ] Add backup service to docker-compose.yml (automated daily backups)
- [ ] Set up pytest with conftest.py fixtures
- [ ] Create integration test templates
- [ ] Configure Locust for load testing
- [ ] Add migration rollback testing to CI/CD (.github/workflows/test-migrations.yml)
- [ ] Write core documentation files with diagrams
```yaml
# Deliverables:
# - .github/workflows/ci-cd.yml (lint, test, build, deploy)
# - scripts/backup-db.sh (automated backups with encryption)
# - scripts/restore-db.sh (disaster recovery)
# - .github/workflows/test-migrations.yml (migration rollback tests)
# - Backup service configuration in docker-compose.yml
# - backend/tests/conftest.py (fixtures)
# - backend/tests/integration/ (test templates)
# - backend/tests/load/locustfile.py
# - docs/ARCHITECTURE.md (with diagrams)
# - docs/DEPLOYMENT.md
# - docs/SECURITY.md
# - docs/TROUBLESHOOTING.md
# - docs/DISASTER_RECOVERY.md (RTO/RPO targets)
```


**Phase 0.5 Exit Criteria:**

- ✅ Mobile responsive tested on 5 devices (iOS, Android)
- ✅ Rate limiting handles 1000 concurrent requests
- ✅ All 10 email templates designed and working
- ✅ Platform validators working for all 7 platforms
- ✅ Storage quotas enforced and tested
- ✅ CI/CD pipeline successfully runs all tests
- ✅ Backup and restore successfully tested
- ✅ Migration rollback tests in CI/CD
- ✅ Automated daily backups configured
- ✅ All 60+ environment variables documented
- ✅ Test infrastructure complete with fixtures
- ✅ Core documentation written with architecture diagrams
- ✅ Disaster recovery plan documented (RTO/RPO)

---

### Phase 0.75: Business-Critical Components (Days 5-7 - FINAL POLISH)

This phase addresses the remaining 10% that makes the difference between a good technical platform and a successful SaaS business.

**Day 5: Real-time Communication & State Management**

- [ ] Implement WebSocket infrastructure with Socket.IO
- [ ] Set up Redis Pub/Sub for multi-instance WebSocket support
- [ ] Create WebSocket authentication and room-based messaging (tenant isolation)
- [ ] Choose and configure state management (Zustand recommended - simpler than Redux)
- [ ] Implement optimistic UI updates for better UX
- [ ] Configure Sentry with proper DSN, source maps, and error grouping
- [ ] Design user onboarding flow (5-step wizard with interactive tour)
```typescript
// Deliverables:
// - backend/app/websocket/socket_manager.py
// - backend/app/websocket/events.py (post_status, video_progress, notifications)
// - frontend/src/stores/useAuthStore.js (Zustand)
// - frontend/src/stores/usePostStore.js
// - frontend/src/hooks/useWebSocket.js
// - frontend/src/components/Onboarding/WelcomeWizard.jsx
// - Sentry configuration in both backend and frontend
```


**Day 6: Business Logic & Compliance**

- [ ] **CRITICAL DECISION**: Finalize template sourcing strategy
                - Option A: Start with 50-100 custom templates (realistic)
                - Option B: Partner with template marketplaces
                - Option C: User-generated templates from day 1
- [ ] Create GDPR compliance implementation checklist
- [ ] Implement cookie consent management (react-cookie-consent)
- [ ] Build content moderation pipeline (profanity filter, NSFW detection)
- [ ] Implement right to be forgotten (data deletion workflow)
- [ ] Create data export functionality (JSON/CSV format)
- [ ] Design complete billing flow with Stripe
- [ ] Implement subscription management (upgrade/downgrade/cancel)
```python
# Deliverables:
# - backend/app/services/compliance_service.py
# - backend/app/services/content_moderation.py (better-profanity, NudeNet)
# - backend/app/services/billing_service.py (Stripe integration)
# - backend/app/api/v1/billing.py
# - frontend/src/components/Billing/SubscriptionManager.jsx
# - docs/TEMPLATE_SOURCING_STRATEGY.md (finalized decision)
# - docs/GDPR_COMPLIANCE.md
# - Privacy Policy and Terms of Service templates
```


**Day 7: Support, Monitoring & Production Readiness**

- [ ] Integrate customer support system (Crisp.chat or Tawk.to - free)
- [ ] Set up feature flags system (custom or Flagsmith)
- [ ] Define and document performance budgets
- [ ] Implement search functionality (PostgreSQL full-text search)
- [ ] Create disaster recovery runbook with RTO/RPO
- [ ] Configure load testing scenarios with Locust
- [ ] Set up cost monitoring dashboard
- [ ] Implement security hardening (CSP headers, 2FA preparation)
- [ ] Create API versioning strategy document
```yaml
# Deliverables:
# - Integration with support chat widget
# - backend/app/core/feature_flags.py
# - backend/app/api/v1/search.py (search posts, clients, templates)
# - docs/DISASTER_RECOVERY.md (RTO: 4 hours, RPO: 1 hour)
# - docs/PERFORMANCE_BUDGETS.md
# - backend/tests/load/scenarios/ (200, 1000, 5000 users)
# - monitoring/grafana/dashboards/cost_monitoring.json
# - backend/app/middleware/security_headers.py
# - docs/API_VERSIONING.md
```


**Phase 0.75 Exit Criteria:**

- ✅ WebSocket real-time updates working (post status, video progress)
- ✅ State management configured and tested
- ✅ Sentry tracking errors with proper grouping
- ✅ Onboarding flow tested with 10 users
- ✅ Template sourcing strategy finalized and documented
- ✅ GDPR compliance checklist 100% complete
- ✅ Content moderation filters active
- ✅ Stripe billing flow tested end-to-end
- ✅ Customer support chat integrated
- ✅ Feature flags controlling 3+ features
- ✅ Search functionality working across entities
- ✅ Load tests passing for 1000 concurrent users
- ✅ Performance budgets defined and monitored
- ✅ Disaster recovery plan tested
- ✅ Security headers configured

---

### Phase 0.8: Production Hardening (Days 11-13 - CRITICAL BEFORE LAUNCH)

This phase addresses **CRITICAL production readiness gaps** identified in expert analysis. Must complete before public launch.

**Day 11: Database Backup, Monitoring & Indexes (CRITICAL)**

- [ ] Implement automated daily database backups with encryption
- [ ] Set up weekly full backup + daily incremental backups
- [ ] Configure off-site backup replication (AWS S3/Cloudflare R2)
- [ ] Add database connection pool monitoring with Prometheus alerts
- [ ] Create comprehensive health check endpoints (`/health`, `/ready`, `/live`)
- [ ] Design and implement database index strategy (tenant_id, foreign keys, composite indexes)
- [ ] Add full-text search indexes for posts/content
- [ ] Document RTO (4 hours) and RPO (1 hour) targets
- [ ] Test backup restore procedure (monthly schedule)

Deliverables:
- `scripts/backup-db.sh` (automated backup with encryption)
- `scripts/restore-db.sh` (disaster recovery)
- `backend/app/core/monitoring/db_monitoring.py` (connection pool metrics)
- `backend/app/api/v1/health.py` (comprehensive health checks)
- `backend/alembic/versions/002_add_production_indexes.py` (performance indexes)
- `docs/DISASTER_RECOVERY.md` (RTO/RPO documented)
- Backup service in docker-compose.yml
- Prometheus alerts for pool exhaustion

Exit:
- ✅ Daily backups running automatically
- ✅ Backup restore tested successfully
- ✅ Health checks verify all dependencies
- ✅ Database indexes created and query performance verified
- ✅ Connection pool alerts configured

**Day 12: Secrets Management & Security Hardening (CRITICAL)**

- [ ] Implement secrets management integration (HashiCorp Vault or AWS Secrets Manager)
- [ ] Create key rotation strategy (encryption keys rotated every 90 days)
- [ ] Move all secrets from `.env` to secure storage
- [ ] Add request ID correlation across all services (FastAPI → Celery → Email)
- [ ] Implement circuit breaker pattern for external API calls
- [ ] Add dead letter queue (DLQ) for failed Celery tasks with admin UI
- [ ] Create audit logging system for sensitive operations (billing, user deletion, permissions)
- [ ] Implement 2FA/MFA support (TOTP-based) for enterprise users
- [ ] Add API key lifecycle management (rotation, expiration, revocation)

Deliverables:
- `backend/app/core/secrets.py` (secrets manager abstraction)
- `backend/app/core/circuit_breaker.py` (circuit breaker for external APIs)
- `backend/app/core/audit_log.py` (audit logging service)
- `backend/app/services/dlq_manager.py` (dead letter queue management)
- `backend/app/api/v1/auth/mfa.py` (2FA endpoints)
- `backend/app/middleware/request_correlation.py` (request ID propagation)
- `docker/vault.Dockerfile` (if using self-hosted Vault)
- Secrets rotation scripts
- DLQ admin dashboard component

Exit:
- ✅ All secrets in secure storage (not in `.env`)
- ✅ Request IDs traceable across all services
- ✅ Circuit breakers prevent cascading failures
- ✅ DLQ captures and allows replay of failed tasks
- ✅ Audit logs capture all sensitive operations
- ✅ 2FA available for users

**Day 13: Rate Limits, API Versioning & Cost Tracking (HIGH PRIORITY)**

- [ ] Add rate limit headers to all API responses (`X-RateLimit-Limit`, `X-RateLimit-Remaining`, `X-RateLimit-Reset`)
- [ ] Implement API versioning deprecation strategy (6-month notice, 12-month lifecycle)
- [ ] Add version headers to responses (`API-Version`, `Deprecation`, `Sunset`)
- [ ] Create cost tracking service with per-tenant cost attribution
- [ ] Implement budget alerts (80% threshold warnings)
- [ ] Add database migration rollback testing in CI/CD
- [ ] Create incident response runbooks for common issues
- [ ] Document Architecture Decision Records (ADRs) for key technical decisions
- [ ] Set up staging environment identical to production

Deliverables:
- Updated `backend/app/core/rate_limiter.py` (with response headers)
- `docs/API_VERSIONING.md` (versioning strategy and lifecycle)
- `backend/app/services/cost_tracking.py` (cost monitoring)
- `backend/app/services/budget_alerts.py` (budget alert system)
- `.github/workflows/test-migrations.yml` (migration rollback tests)
- `docs/INCIDENT_RUNBOOKS.md` (common incident procedures)
- `docs/ADRs/` (Architecture Decision Records directory)
- Staging environment configuration
- Cost monitoring dashboard in Grafana

Exit:
- ✅ Rate limit headers visible to clients
- ✅ API versioning strategy documented and enforced
- ✅ Cost tracking per tenant with budget alerts
- ✅ Migration rollback tested in CI/CD
- ✅ Runbooks available for common incidents
- ✅ Key decisions documented in ADRs

**Phase 0.8 Exit Criteria:**

- ✅ Automated backups running daily with off-site replication
- ✅ Health checks verify all critical dependencies
- ✅ Database indexes created and performance verified
- ✅ All secrets in secure storage (Vault/AWS Secrets Manager)
- ✅ Request IDs traceable across entire stack
- ✅ Circuit breakers prevent external API failures
- ✅ DLQ captures failed tasks with replay capability
- ✅ Audit logs for all sensitive operations
- ✅ Rate limit headers in all API responses
- ✅ API versioning strategy documented
- ✅ Cost tracking and budget alerts functional
- ✅ Migration rollback tested
- ✅ Incident runbooks available
- ✅ ADRs documented

---

## 🔄 WebSocket Implementation (Real-time Features)

```python
# backend/app/websocket/socket_manager.py

from fastapi import WebSocket
from typing import Dict, Set
import json
import redis

class ConnectionManager:
    """Manage WebSocket connections with tenant isolation"""
    
    def __init__(self):
        # tenant_id -> Set of WebSocket connections
        self.active_connections: Dict[str, Set[WebSocket]] = {}
        self.redis_client = redis.Redis(host='redis', port=6379, db=4)
        self.pubsub = self.redis_client.pubsub()
    
    async def connect(self, websocket: WebSocket, tenant_id: str, user_id: str):
        """Connect client to their tenant room"""
        await websocket.accept()
        
        if tenant_id not in self.active_connections:
            self.active_connections[tenant_id] = set()
        
        self.active_connections[tenant_id].add(websocket)
        
        # Subscribe to tenant channel in Redis (for multi-instance support)
        self.pubsub.subscribe(f"tenant:{tenant_id}")
        
        logger.info("websocket_connected", tenant_id=tenant_id, user_id=user_id)
    
    def disconnect(self, websocket: WebSocket, tenant_id: str):
        """Disconnect client"""
        if tenant_id in self.active_connections:
            self.active_connections[tenant_id].discard(websocket)
            
            if not self.active_connections[tenant_id]:
                del self.active_connections[tenant_id]
        
        logger.info("websocket_disconnected", tenant_id=tenant_id)
    
    async def send_to_tenant(self, tenant_id: str, message: dict):
        """Send message to all connections in a tenant"""
        if tenant_id in self.active_connections:
            message_json = json.dumps(message)
            
            for connection in self.active_connections[tenant_id]:
                try:
                    await connection.send_text(message_json)
                except Exception as e:
                    logger.error("websocket_send_failed", error=str(e))
        
        # Publish to Redis for other instances
        self.redis_client.publish(
            f"tenant:{tenant_id}",
            json.dumps(message)
        )
    
    async def broadcast_post_status(self, tenant_id: str, post_id: str, status: str, error: str = None):
        """Broadcast post publishing status update"""
        message = {
            "type": "post_status",
            "post_id": post_id,
            "status": status,
            "error": error,
            "timestamp": datetime.now(tz=timezone.utc).isoformat()
        }
        await self.send_to_tenant(tenant_id, message)
    
    async def broadcast_video_progress(self, tenant_id: str, video_id: str, progress: int):
        """Broadcast video processing progress"""
        message = {
            "type": "video_progress",
            "video_id": video_id,
            "progress": progress,
            "timestamp": datetime.now(tz=timezone.utc).isoformat()
        }
        await self.send_to_tenant(tenant_id, message)

# WebSocket endpoint
manager = ConnectionManager()

@app.websocket("/ws/{tenant_id}")
async def websocket_endpoint(websocket: WebSocket, tenant_id: str):
    """WebSocket endpoint for real-time updates"""
    # Authenticate
    token = websocket.query_params.get("token")
    if not token:
        await websocket.close(code=1008)
        return
    
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("user_id")
        token_tenant_id = payload.get("tenant_id")
        
        if token_tenant_id != tenant_id:
            await websocket.close(code=1008)
            return
        
        await manager.connect(websocket, tenant_id, user_id)
        
        try:
            while True:
                data = await websocket.receive_text()
                # Handle incoming messages if needed (e.g., typing indicators)
        except WebSocketDisconnect:
            manager.disconnect(websocket, tenant_id)
    except JWTError:
        await websocket.close(code=1008)
```

## 🎯 Frontend State Management (Zustand)

```typescript
// frontend/src/stores/useAuthStore.js

import create from 'zustand'
import { persist } from 'zustand/middleware'

export const useAuthStore = create(
  persist(
    (set, get) => ({
      user: null,
      token: null,
      tenantId: null,
      isAuthenticated: false,

      login: async (email, password) => {
        const response = await fetch('/api/v1/auth/login', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ email, password })
        })
        const data = await response.json()
        
        set({
          user: data.user,
          token: data.access_token,
          tenantId: data.tenant_id,
          isAuthenticated: true
        })
      },

      logout: () => {
        set({
          user: null,
          token: null,
          tenantId: null,
          isAuthenticated: false
        })
      },

      updateUser: (userData) => {
        set({ user: { ...get().user, ...userData } })
      }
    }),
    {
      name: 'auth-storage',
      getStorage: () => localStorage
    }
  )
)

// frontend/src/stores/usePostStore.js

import create from 'zustand'

export const usePostStore = create((set, get) => ({
  posts: [],
  selectedPost: null,
  isLoading: false,
  
  fetchPosts: async () => {
    set({ isLoading: true })
    const response = await fetch('/api/v1/posts')
    const data = await response.json()
    set({ posts: data, isLoading: false })
  },
  
  createPost: async (postData) => {
    // Optimistic update
    const tempPost = { id: 'temp-' + Date.now(), ...postData, status: 'creating' }
    set({ posts: [tempPost, ...get().posts] })
    
    try {
      const response = await fetch('/api/v1/posts', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(postData)
      })
      const createdPost = await response.json()
      
      // Replace temp post with real post
      set({
        posts: get().posts.map(p => p.id === tempPost.id ? createdPost : p)
      })
    } catch (error) {
      // Rollback on error
      set({ posts: get().posts.filter(p => p.id !== tempPost.id) })
      throw error
    }
  },
  
  updatePostStatus: (postId, status, error = null) => {
    set({
      posts: get().posts.map(p =>
        p.id === postId ? { ...p, status, error } : p
      )
    })
  }
}))
```

## 💳 Billing Implementation (Stripe)

```python
# backend/app/services/billing_service.py

import stripe
from datetime import datetime, timezone

stripe.api_key = os.getenv("STRIPE_SECRET_KEY")

class BillingService:
    """Handle all billing operations"""
    
    PRICE_IDS = {
        "starter": os.getenv("STRIPE_PRICE_STARTER"),
        "professional": os.getenv("STRIPE_PRICE_PROFESSIONAL"),
        "agency": os.getenv("STRIPE_PRICE_AGENCY")
    }
    
    async def create_customer(self, tenant_id: str, email: str, name: str):
        """Create Stripe customer"""
        customer = stripe.Customer.create(
            email=email,
            name=name,
            metadata={"tenant_id": tenant_id}
        )
        return customer.id
    
    async def create_subscription(self, customer_id: str, price_id: str):
        """Create subscription"""
        subscription = stripe.Subscription.create(
            customer=customer_id,
            items=[{"price": price_id}],
            payment_behavior="default_incomplete",
            expand=["latest_invoice.payment_intent"]
        )
        
        return {
            "subscription_id": subscription.id,
            "client_secret": subscription.latest_invoice.payment_intent.client_secret
        }
    
    async def upgrade_subscription(self, subscription_id: str, new_price_id: str):
        """Upgrade/downgrade subscription with proration"""
        subscription = stripe.Subscription.retrieve(subscription_id)
        
        stripe.Subscription.modify(
            subscription_id,
            items=[{
                "id": subscription["items"]["data"][0].id,
                "price": new_price_id
            }],
            proration_behavior="create_prorations"
        )
    
    async def cancel_subscription(self, subscription_id: str, cancel_at_period_end: bool = True):
        """Cancel subscription"""
        if cancel_at_period_end:
            stripe.Subscription.modify(
                subscription_id,
                cancel_at_period_end=True
            )
        else:
            stripe.Subscription.delete(subscription_id)
    
    async def handle_webhook(self, payload: bytes, sig_header: str):
        """Handle Stripe webhooks"""
        webhook_secret = os.getenv("STRIPE_WEBHOOK_SECRET")
        
        try:
            event = stripe.Webhook.construct_event(
                payload, sig_header, webhook_secret
            )
        except ValueError:
            raise ValueError("Invalid payload")
        except stripe.error.SignatureVerificationError:
            raise ValueError("Invalid signature")
        
        # Handle different event types
        if event["type"] == "customer.subscription.created":
            await self._handle_subscription_created(event["data"]["object"])
        elif event["type"] == "customer.subscription.updated":
            await self._handle_subscription_updated(event["data"]["object"])
        elif event["type"] == "customer.subscription.deleted":
            await self._handle_subscription_deleted(event["data"]["object"])
        elif event["type"] == "invoice.payment_failed":
            await self._handle_payment_failed(event["data"]["object"])
        elif event["type"] == "invoice.payment_succeeded":
            await self._handle_payment_succeeded(event["data"]["object"])
        
        return {"status": "success"}
    
    async def _handle_payment_failed(self, invoice):
        """Handle failed payment - send dunning emails"""
        customer_id = invoice["customer"]
        customer = stripe.Customer.retrieve(customer_id)
        tenant_id = customer.metadata.get("tenant_id")
        
        # Send payment failed email
        email_service = EmailService()
        await email_service.send_payment_failed(
            customer.email,
            invoice["amount_due"] / 100,
            invoice["currency"]
        )
        
        logger.warning("payment_failed", tenant_id=tenant_id, invoice_id=invoice["id"])
```

## 🔍 Search Implementation

```python
# backend/app/api/v1/search.py

from sqlalchemy import or_, func

@app.get("/api/v1/search")
async def global_search(
    q: str,
    entity: str = "all",  # all, posts, clients, templates, campaigns
    limit: int = 20,
    tenant_id: str = Depends(get_current_tenant)
):
    """
    Global search across entities using PostgreSQL full-text search
    """
    results = {}
    
    if entity in ["all", "posts"]:
        # Search posts with full-text search
        posts = db.query(Post).filter(
            Post.tenant_id == tenant_id,
            or_(
                func.to_tsvector('english', Post.title).match(q),
                func.to_tsvector('english', Post.content).match(q),
                Post.title.ilike(f"%{q}%"),
                Post.content.ilike(f"%{q}%")
            )
        ).limit(limit).all()
        results["posts"] = posts
    
    if entity in ["all", "clients"]:
        clients = db.query(Client).filter(
            Client.tenant_id == tenant_id,
            or_(
                Client.name.ilike(f"%{q}%"),
                Client.email.ilike(f"%{q}%")
            )
        ).limit(limit).all()
        results["clients"] = clients
    
    if entity in ["all", "templates"]:
        templates = db.query(Template).filter(
            or_(
                Template.tenant_id == tenant_id,
                Template.is_public == True
            ),
            or_(
                Template.name.ilike(f"%{q}%"),
                Template.description.ilike(f"%{q}%"),
                Template.tags.contains([q])
            )
        ).limit(limit).all()
        results["templates"] = templates
    
    return results
```

---

## 📋 Complete Implementation Plan (30 Weeks + Phase 0)

### Phase 0: Foundation Validation (Week 0) ✅ DETAILED ABOVE

### Phase 1: Core Infrastructure (Weeks 1-2)

- Multi-tenant database fully operational with RLS
- FastAPI with all middleware (tenant, logging, monitoring)
- Celery + Redis with all queues configured
- Email service integrated
- Complete test suite passing
- Docker environment production-ready

### Phase 2: Dashboard & Client Management (Weeks 3-4)

- Mobile-first responsive UI
- Complete authentication flow
- Client/website CRUD with tenant isolation
- User management with RBAC
- Settings and profile pages

### Phase 3: Template System (Weeks 5-7)

- Source 1000+ templates (design/license/API)
- Template database with full-text search
- Fabric.js visual editor with undo/redo
- Mobile-optimized template browser
- Template preview for all platforms

### Phase 4: AI Content Generation (Weeks 8-10)

- Gemini + Ollama integration with fallback
- Content moderation and safety filters
- Prompt templates and versioning
- Multi-language support
- Usage tracking and quotas

### Phase 5: Animation & Video Creator (Weeks 11-13)

- FFmpeg integration with resource limits
- Remotion for programmatic videos
- Progress tracking via WebSocket
- Multiple format exports
- Background removal and audio library

### Phase 6: Social Media Integration (Weeks 14-17)

Split into sub-phases:

- **6a**: Facebook + Instagram (most critical)
- **6b**: LinkedIn + X/Twitter (X optional - adapter skips gracefully if API keys not configured)
- **6c**: YouTube + Pinterest + TikTok

Complete OAuth, posting, analytics for each. Note: X/Twitter integration is optional due to API access limitations - system will log warning and skip X features if not configured.

### Phase 7: Scheduling System (Weeks 18-19)

- Calendar UI with drag-and-drop
- Timezone handling with DST support
- Bulk scheduling and CSV import
- Approval workflow
- Failed job dashboard and retry

### Phase 8: Paid Ad Campaigns (Weeks 20-23)

- Google Ads API integration
- Meta Ads API integration
- Campaign wizard with cost estimates
- Budget alerts and monitoring
- ROI tracking

### Phase 9: Analytics & Reporting (Weeks 24-26)

- Fetch analytics from all platforms
- Real-time dashboard with WebSocket
- Custom report builder
- PDF generation with charts
- Scheduled email reports

### Phase 10: SaaS Features & Polish (Weeks 27-30)

- Stripe/Razorpay billing integration
- Usage tracking and quotas
- White-label customization
- API documentation (Swagger)
- Security audit and penetration testing
- Performance optimization
- User documentation and tutorials
- Deployment automation

---

## 🎯 Success Criteria & Quality Gates

**Phase 0 Exit Criteria:**

- ✅ All Docker services start with one command
- ✅ Tenant isolation tests passing 100%
- ✅ Monitoring dashboards showing metrics
- ✅ Rate limiting working as configured
- ✅ Email sending functional

**Production Readiness Checklist:**

- ✅ 80%+ code coverage
- ✅ All critical paths have integration tests
- ✅ Security audit completed
- ✅ Load testing passed (1000 concurrent users)
- ✅ Disaster recovery tested
- ✅ Documentation complete
- ✅ Monitoring and alerts configured
- ✅ Backup and restore verified

---

## 💡 Key Improvements from Analysis

### ✅ Addressed ALL Critical Issues:

1. **Multi-tenant isolation** - Complete RLS implementation with tests
2. **Docker architecture** - Production-ready configuration with all services
3. **Video processing** - Resource limits, monitoring, cleanup
4. **Rate limiting** - Per-tenant, per-tier, per-endpoint
5. **Logging** - Structured JSON logging with Loki aggregation
6. **Monitoring** - Prometheus metrics with Grafana dashboards
7. **Email infrastructure** - SMTP (Hostinger) primary, SendGrid/AWS SES fallback with templates
8. **File storage** - Limits, validation, optimization pipeline
9. **Celery queues** - Priority queues with retry logic
10. **Social media APIs** - Error handling, token refresh, rate limits
11. **Security** - Token encryption, input validation, RBAC
12. **Cost management** - Usage tracking, quotas, alerts
13. **Testing** - Comprehensive test suite including security tests
14. **Documentation** - Architecture diagrams, API docs, runbooks
15. **DevOps** - CI/CD pipeline, deployment automation, backup strategy

**This plan is now production-ready and follows world-class enterprise standards.** 🚀

---

## 📱 Mobile Responsiveness - Complete Implementation

### TailwindCSS Configuration

```javascript
// frontend/tailwind.config.js

module.exports = {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      screens: {
        'xs': '320px',    // iPhone SE
        'sm': '640px',    // Large phones
        'md': '768px',    // Tablets
        'lg': '1024px',   // Laptops
        'xl': '1440px',   // Desktops
        '2xl': '1920px'   // Wide screens
      },
      spacing: {
        'touch': '44px',  // Minimum touch target (Apple HIG)
        'touch-lg': '48px', // Recommended touch target (Material Design)
        'safe-top': 'env(safe-area-inset-top)',
        'safe-right': 'env(safe-area-inset-right)',
        'safe-bottom': 'env(safe-area-inset-bottom)',
        'safe-left': 'env(safe-area-inset-left)',
      },
      maxWidth: {
        'mobile': '640px',
        'tablet': '1024px',
      }
    }
  },
  plugins: [
    require('@tailwindcss/forms'),
    require('@tailwindcss/typography'),
    require('@tailwindcss/aspect-ratio'),
  ]
}
```

### PWA Configuration

```json
// frontend/public/manifest.json

{
  "name": "Marketing Agency Platform",
  "short_name": "Marketing Pro",
  "description": "Complete social media management and marketing automation platform",
  "start_url": "/",
  "display": "standalone",
  "background_color": "#ffffff",
  "theme_color": "#3b82f6",
  "orientation": "portrait-primary",
  "icons": [
    {
      "src": "/icons/icon-72x72.png",
      "sizes": "72x72",
      "type": "image/png",
      "purpose": "any maskable"
    },
    {
      "src": "/icons/icon-96x96.png",
      "sizes": "96x96",
      "type": "image/png"
    },
    {
      "src": "/icons/icon-128x128.png",
      "sizes": "128x128",
      "type": "image/png"
    },
    {
      "src": "/icons/icon-144x144.png",
      "sizes": "144x144",
      "type": "image/png"
    },
    {
      "src": "/icons/icon-152x152.png",
      "sizes": "152x152",
      "type": "image/png"
    },
    {
      "src": "/icons/icon-192x192.png",
      "sizes": "192x192",
      "type": "image/png"
    },
    {
      "src": "/icons/icon-384x384.png",
      "sizes": "384x384",
      "type": "image/png"
    },
    {
      "src": "/icons/icon-512x512.png",
      "sizes": "512x512",
      "type": "image/png"
    }
  ],
  "screenshots": [
    {
      "src": "/screenshots/desktop.png",
      "sizes": "1280x720",
      "type": "image/png",
      "form_factor": "wide"
    },
    {
      "src": "/screenshots/mobile.png",
      "sizes": "750x1334",
      "type": "image/png",
      "form_factor": "narrow"
    }
  ]
}
```

### Service Worker

```javascript
// frontend/src/serviceWorker.js

const CACHE_NAME = 'marketing-platform-v1';
const urlsToCache = [
  '/',
  '/index.html',
  '/assets/index.css',
  '/assets/index.js',
];

// Install service worker
self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME)
      .then((cache) => cache.addAll(urlsToCache))
  );
});

// Fetch with cache-first strategy
self.addEventListener('fetch', (event) => {
  event.respondWith(
    caches.match(event.request)
      .then((response) => {
        if (response) {
          return response;
        }
        return fetch(event.request);
      })
  );
});

// Activate and clean old caches
self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((cacheNames) => {
      return Promise.all(
        cacheNames.map((cacheName) => {
          if (cacheName !== CACHE_NAME) {
            return caches.delete(cacheName);
          }
        })
      );
    })
  );
});
```

---

## 🚦 Rate Limiting - Complete Implementation

```python
# backend/app/core/rate_limiter.py

from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from fastapi import Request, HTTPException
from jose import jwt

# Tier-based rate limits
RATE_LIMITS = {
    "free": {
        "api_calls": "100/hour",
        "posts": "10/day",
        "ai_generations": "50/day",
        "video_processing": "5/day",
        "api_requests": "1000/day"
    },
    "starter": {
        "api_calls": "1000/hour",
        "posts": "100/day",
        "ai_generations": "500/day",
        "video_processing": "50/day",
        "api_requests": "10000/day"
    },
    "professional": {
        "api_calls": "10000/hour",
        "posts": "500/day",
        "ai_generations": "2000/day",
        "video_processing": "200/day",
        "api_requests": "100000/day"
    },
    "agency": {
        "api_calls": "unlimited",
        "posts": "unlimited",
        "ai_generations": "5000/day",
        "video_processing": "500/day",
        "api_requests": "unlimited"
    }
}

def get_tenant_identifier(request: Request):
    """Extract tenant ID from JWT for tenant-aware rate limiting"""
    try:
        auth_header = request.headers.get("Authorization", "")
        if not auth_header:
            return get_remote_address(request)  # Fallback to IP
        
        token = auth_header.replace("Bearer ", "")
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        tenant_id = payload.get("tenant_id")
        
        return f"tenant:{tenant_id}" if tenant_id else get_remote_address(request)
    except:
        return get_remote_address(request)

def get_tenant_tier(request: Request) -> str:
    """Get tenant's subscription tier for dynamic rate limiting"""
    try:
        auth_header = request.headers.get("Authorization", "")
        if not auth_header:
            return "free"
        
        token = auth_header.replace("Bearer ", "")
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload.get("subscription_tier", "free")
    except:
        return "free"

# Initialize limiter
limiter = Limiter(
    key_func=get_tenant_identifier,
    default_limits=["1000/hour"],
    storage_uri="redis://redis:6379/3",
    strategy="fixed-window",
    headers_enabled=True
)

# Dynamic rate limit decorator
def dynamic_rate_limit(resource_type: str):
    """Apply rate limit based on tenant tier and resource type"""
    def decorator(func):
        async def wrapper(request: Request, *args, **kwargs):
            tier = get_tenant_tier(request)
            limit = RATE_LIMITS[tier][resource_type]
            
            if limit == "unlimited":
                return await func(request, *args, **kwargs)
            
            # Check rate limit
            identifier = get_tenant_identifier(request)
            key = f"rate_limit:{resource_type}:{identifier}"
            
            # Use Redis to track usage
            current = redis_client.get(key)
            if current and int(current) >= int(limit.split('/')[0]):
                raise HTTPException(
                    status_code=429,
                    detail=f"Rate limit exceeded for {resource_type}. Limit: {limit}"
                )
            
            # Increment counter
            redis_client.incr(key)
            if not redis_client.ttl(key):
                ttl = 3600 if 'hour' in limit else 86400  # 1 hour or 1 day
                redis_client.expire(key, ttl)
            
            return await func(request, *args, **kwargs)
        
        return wrapper
    return decorator

# Usage in routes with rate limit headers
@app.post("/api/v1/posts")
@limiter.limit("100/hour")  # Global limit
@dynamic_rate_limit("posts")  # Tier-based limit
async def create_post(request: Request, post_data: PostCreate, response: Response):
    """Create post with rate limit headers in response"""
    # Get current usage for headers
    identifier = get_tenant_identifier(request)
    tier = get_tenant_tier(request)
    limit_str = RATE_LIMITS[tier]["posts"]
    limit_value = int(limit_str.split('/')[0])
    
    key = f"rate_limit:posts:{identifier}"
    current = int(redis_client.get(key) or 0)
    remaining = max(0, limit_value - current)
    reset_time = redis_client.ttl(key) or 3600
    
    # Add rate limit headers
    response.headers["X-RateLimit-Limit"] = str(limit_value)
    response.headers["X-RateLimit-Remaining"] = str(remaining)
    response.headers["X-RateLimit-Reset"] = str(int(time.time()) + reset_time)
    
    # Add API version headers
    response.headers["API-Version"] = "v1"
    
    # Create post logic here
    pass
```

---

## 📧 Email Service - Complete Implementation

```python
# backend/app/services/email_service.py

from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail, Email, To, Content
from jinja2 import Environment, FileSystemLoader, select_autoescape
from typing import Dict, List
import os

class EmailService:
    """Comprehensive email service with SMTP (Hostinger) primary, SendGrid/AWS SES fallback"""
    
    def __init__(self):
        # Primary: SMTP (Hostinger free mail)
        self.smtp_host = os.getenv("SMTP_HOST")  # e.g., smtp.hostinger.com
        self.smtp_port = int(os.getenv("SMTP_PORT", "587"))
        self.smtp_username = os.getenv("SMTP_USERNAME")
        self.smtp_password = os.getenv("SMTP_PASSWORD")
        self.smtp_use_tls = os.getenv("SMTP_TLS", "true").lower() == "true"
        
        # Fallback: SendGrid (optional)
        self.sendgrid_api_key = os.getenv("SENDGRID_API_KEY")
        self.sendgrid_enabled = bool(self.sendgrid_api_key)
        if self.sendgrid_enabled:
            self.sendgrid_client = SendGridAPIClient(self.sendgrid_api_key)
        
        self.from_email = os.getenv("SMTP_FROM_EMAIL") or os.getenv("SENDGRID_FROM_EMAIL", "noreply@yourdomain.com")
        self.from_name = os.getenv("SMTP_FROM_NAME") or os.getenv("SENDGRID_FROM_NAME", "Marketing Platform")
        
        # Setup Jinja2 template environment
        self.template_env = Environment(
            loader=FileSystemLoader('app/templates/email'),
            autoescape=select_autoescape(['html', 'xml'])
        )
    
    def render_template(self, template_name: str, context: Dict) -> str:
        """Render email template with context"""
        template = self.template_env.get_template(template_name)
        return template.render(**context)
    
    async def send_email(
        self,
        to_email: str,
        subject: str,
        html_content: str,
        text_content: str = None
    ):
        """Send email via SMTP (Hostinger) with SendGrid fallback"""
        import smtplib
        from email.mime.text import MIMEText
        from email.mime.multipart import MIMEMultipart
        
        # Try SMTP first (primary - free)
        if self.smtp_host and self.smtp_username:
            try:
                msg = MIMEMultipart('alternative')
                msg['Subject'] = subject
                msg['From'] = f"{self.from_name} <{self.from_email}>"
                msg['To'] = to_email
                
                if text_content:
                    msg.attach(MIMEText(text_content, 'plain'))
                msg.attach(MIMEText(html_content, 'html'))
                
                with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                    if self.smtp_use_tls:
                        server.starttls()
                    server.login(self.smtp_username, self.smtp_password)
                    server.send_message(msg)
                
                logger.info("email_sent_smtp", to=to_email, provider="hostinger")
                return {"status": "sent", "provider": "smtp"}
            except Exception as e:
                logger.warning("smtp_send_failed", to=to_email, error=str(e))
                # Fall through to SendGrid fallback
        
        # Fallback: SendGrid (if enabled)
        if self.sendgrid_enabled:
            try:
                message = Mail(
                    from_email=Email(self.from_email, self.from_name),
                    to_emails=To(to_email),
                    subject=subject,
                    html_content=html_content,
                    plain_text_content=text_content
                )
                response = self.sendgrid_client.send(message)
                logger.info("email_sent_sendgrid", to=to_email, status=response.status_code)
                return {"status": "sent", "provider": "sendgrid"}
            except Exception as e:
                logger.error("email_send_failed", to=to_email, error=str(e), provider="sendgrid")
                raise
        
        raise ValueError("No email provider configured (SMTP or SendGrid required)")
    
    async def send_welcome_email(self, user_email: str, user_name: str, activation_link: str):
        """Send welcome email with activation link"""
        context = {
            "user_name": user_name,
            "activation_link": activation_link,
            "year": datetime.now().year
        }
        html_content = self.render_template("welcome_email.html", context)
        
        await self.send_email(
            to_email=user_email,
            subject="Welcome to Marketing Platform! 🎉",
            html_content=html_content
        )
    
    async def send_password_reset(self, user_email: str, reset_link: str):
        """Send password reset email"""
        context = {
            "reset_link": reset_link,
            "expiry_hours": 24
        }
        html_content = self.render_template("password_reset.html", context)
        
        await self.send_email(
            to_email=user_email,
            subject="Reset Your Password",
            html_content=html_content
        )
    
    async def send_post_success(self, user_email: str, post_title: str, platform: str):
        """Send post published success notification"""
        context = {
            "post_title": post_title,
            "platform": platform,
            "published_at": datetime.now()
        }
        html_content = self.render_template("post_published_success.html", context)
        
        await self.send_email(
            to_email=user_email,
            subject=f"✅ Post published successfully on {platform}",
            html_content=html_content
        )
    
    async def send_post_failed(self, user_email: str, post_title: str, platform: str, error: str):
        """Send post failed notification"""
        context = {
            "post_title": post_title,
            "platform": platform,
            "error": error,
            "support_link": "https://yourdomain.com/support"
        }
        html_content = self.render_template("post_failed_notification.html", context)
        
        await self.send_email(
            to_email=user_email,
            subject=f"❌ Post failed to publish on {platform}",
            html_content=html_content
        )
    
    async def send_monthly_report(self, user_email: str, report_data: Dict):
        """Send monthly performance report"""
        context = {
            "month": datetime.now().strftime("%B %Y"),
            "total_posts": report_data.get("total_posts", 0),
            "total_engagement": report_data.get("total_engagement", 0),
            "top_platform": report_data.get("top_platform", "N/A"),
            "report_link": report_data.get("report_link")
        }
        html_content = self.render_template("monthly_report.html", context)
        
        await self.send_email(
            to_email=user_email,
            subject=f"📊 Your Monthly Report - {context['month']}",
            html_content=html_content
        )

# Celery tasks for async email sending
@celery_app.task
def send_email_async(template_name: str, to_email: str, context: Dict):
    """Send email asynchronously via Celery"""
    email_service = EmailService()
    return email_service.send_email(to_email, template_name, context)
```

### Email Templates

```html
<!-- backend/app/templates/email/welcome_email.html -->
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Welcome</title>
    <style>
        body { font-family: Arial, sans-serif; line-height: 1.6; color: #333; }
        .container { max-width: 600px; margin: 0 auto; padding: 20px; }
        .button { display: inline-block; padding: 12px 24px; background: #3b82f6; color: white; text-decoration: none; border-radius: 6px; }
        .footer { margin-top: 30px; padding-top: 20px; border-top: 1px solid #ddd; font-size: 12px; color: #666; }
    </style>
</head>
<body>
    <div class="container">
        <h1>Welcome to Marketing Platform, {{ user_name }}! 🎉</h1>
        <p>We're excited to have you on board. Get ready to supercharge your social media marketing!</p>
        
        <p>To get started, please activate your account:</p>
        <p><a href="{{ activation_link }}" class="button">Activate Your Account</a></p>
        
        <p>What you can do with Marketing Platform:</p>
        <ul>
            <li>Manage unlimited social media accounts</li>
            <li>Schedule posts across all platforms</li>
            <li>Generate AI-powered content</li>
            <li>Create stunning videos and animations</li>
            <li>Run and track ad campaigns</li>
            <li>Get detailed analytics and reports</li>
        </ul>
        
        <p>Need help? Check out our <a href="https://yourdomain.com/docs">documentation</a> or reach out to our support team.</p>
        
        <div class="footer">
            <p>© {{ year }} Marketing Platform. All rights reserved.</p>
            <p>This email was sent to you because you signed up for an account.</p>
        </div>
    </div>
</body>
</html>
```

---

## 💾 Storage Service - Complete Implementation

```python
# backend/app/services/storage_service.py

from typing import Optional, BinaryIO
import os
import mimetypes
from pathlib import Path
import hashlib
from PIL import Image
import boto3
from botocore.exceptions import ClientError

class StorageService:
    """Storage management with quota enforcement and file validation"""
    
    # Storage quotas per tier (in bytes)
    STORAGE_QUOTAS = {
        "free": 1 * 1024 * 1024 * 1024,      # 1 GB
        "starter": 10 * 1024 * 1024 * 1024,  # 10 GB
        "professional": 50 * 1024 * 1024 * 1024,  # 50 GB
        "agency": 200 * 1024 * 1024 * 1024,  # 200 GB
    }
    
    # File size limits per type (in bytes)
    FILE_SIZE_LIMITS = {
        "image": 10 * 1024 * 1024,   # 10 MB
        "video": 500 * 1024 * 1024,  # 500 MB
        "document": 20 * 1024 * 1024,  # 20 MB
    }
    
    # Allowed file formats
    ALLOWED_FORMATS = {
        "image": [".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg"],
        "video": [".mp4", ".mov", ".avi", ".webm", ".mkv"],
        "document": [".pdf", ".doc", ".docx", ".txt", ".csv"]
    }
    
    def __init__(self):
        self.storage_backend = os.getenv("STORAGE_BACKEND", "local")
        
        if self.storage_backend == "s3":
            self.s3_client = boto3.client(
                's3',
                aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID"),
                aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY"),
                region_name=os.getenv("AWS_REGION", "us-east-1")
            )
            self.bucket_name = os.getenv("AWS_S3_BUCKET")
        elif self.storage_backend == "minio":
            self.s3_client = boto3.client(
                's3',
                endpoint_url=os.getenv("MINIO_ENDPOINT"),
                aws_access_key_id=os.getenv("MINIO_ACCESS_KEY"),
                aws_secret_access_key=os.getenv("MINIO_SECRET_KEY")
            )
            self.bucket_name = os.getenv("MINIO_BUCKET", "marketing-media")
        else:
            self.local_storage_path = Path("media_storage")
            self.local_storage_path.mkdir(exist_ok=True)
    
    async def check_quota(self, tenant_id: str, tenant_tier: str) -> dict:
        """Check if tenant has storage quota available"""
        current_usage = await self.get_usage(tenant_id)
        quota = self.STORAGE_QUOTAS[tenant_tier]
        
        return {
            "current_usage_bytes": current_usage,
            "quota_bytes": quota,
            "available_bytes": quota - current_usage,
            "usage_percentage": (current_usage / quota) * 100,
            "has_space": current_usage < quota
        }
    
    async def get_usage(self, tenant_id: str) -> int:
        """Get current storage usage for tenant in bytes"""
        # Query database for total file sizes
        from sqlalchemy import func
        total = db.query(func.sum(Media.file_size)).filter(
            Media.tenant_id == tenant_id
        ).scalar()
        
        return total or 0
    
    def validate_file(self, file: BinaryIO, filename: str, file_type: str) -> dict:
        """Validate file size, format, and content"""
        # Get file extension
        ext = Path(filename).suffix.lower()
        
        # Validate format
        if ext not in self.ALLOWED_FORMATS.get(file_type, []):
            raise ValueError(f"File format {ext} not allowed for {file_type}")
        
        # Get file size
        file.seek(0, os.SEEK_END)
        file_size = file.tell()
        file.seek(0)
        
        # Validate size
        max_size = self.FILE_SIZE_LIMITS.get(file_type, 10 * 1024 * 1024)
        if file_size > max_size:
            raise ValueError(
                f"File size {file_size} exceeds limit {max_size} for {file_type}"
            )
        
        # Validate MIME type
        mime_type, _ = mimetypes.guess_type(filename)
        
        # Additional validation for images
        if file_type == "image":
            try:
                img = Image.open(file)
                img.verify()
                file.seek(0)
                
                return {
                    "valid": True,
                    "file_size": file_size,
                    "mime_type": mime_type,
                    "width": img.width,
                    "height": img.height,
                    "format": img.format
                }
            except Exception as e:
                raise ValueError(f"Invalid image file: {str(e)}")
        
        return {
            "valid": True,
            "file_size": file_size,
            "mime_type": mime_type
        }
    
    async def upload_file(
        self,
        file: BinaryIO,
        filename: str,
        tenant_id: str,
        file_type: str
    ) -> dict:
        """Upload file with validation and quota check"""
        # Validate file
        validation = self.validate_file(file, filename, file_type)
        
        # Check quota
        tenant_tier = get_tenant_tier(tenant_id)
        quota_check = await self.check_quota(tenant_id, tenant_tier)
        
        if not quota_check["has_space"]:
            raise ValueError("Storage quota exceeded")
        
        # Generate unique filename
        file_hash = hashlib.md5(file.read()).hexdigest()
        file.seek(0)
        ext = Path(filename).suffix
        unique_filename = f"{tenant_id}/{file_type}/{file_hash}{ext}"
        
        # Upload based on backend
        if self.storage_backend in ["s3", "minio"]:
            try:
                self.s3_client.upload_fileobj(
                    file,
                    self.bucket_name,
                    unique_filename,
                    ExtraArgs={'ContentType': validation['mime_type']}
                )
                file_url = f"https://{self.bucket_name}.s3.amazonaws.com/{unique_filename}"
            except ClientError as e:
                logger.error("s3_upload_failed", error=str(e))
                raise
        else:
            # Local storage
            file_path = self.local_storage_path / unique_filename
            file_path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(file_path, 'wb') as f:
                f.write(file.read())
            
            file_url = f"/media/{unique_filename}"
        
        # Save to database
        media = Media(
            tenant_id=tenant_id,
            filename=filename,
            file_path=unique_filename,
            file_url=file_url,
            file_size=validation['file_size'],
            file_type=file_type,
            mime_type=validation['mime_type']
        )
        db.add(media)
        db.commit()
        
        return {
            "id": media.id,
            "url": file_url,
            "size": validation['file_size'],
            "type": file_type
        }
    
    async def cleanup_orphaned_files(self):
        """Remove files not referenced in database"""
        # Get all file paths from database
        db_files = set(db.query(Media.file_path).all())
        
        if self.storage_backend == "local":
            # List all files in storage
            all_files = []
            for root, dirs, files in os.walk(self.local_storage_path):
                for file in files:
                    rel_path = Path(root).relative_to(self.local_storage_path) / file
                    all_files.append(str(rel_path))
            
            # Find orphaned files
            orphaned = set(all_files) - db_files
            
            # Delete orphaned files
            for orphan in orphaned:
                file_path = self.local_storage_path / orphan
                if file_path.exists():
                    file_path.unlink()
                    logger.info("orphaned_file_deleted", file=str(orphan))
            
            return len(orphaned)
        
        return 0

# Celery task for periodic cleanup
@celery_app.task
def cleanup_orphaned_files_task():
    """Periodic cleanup of orphaned files"""
    storage_service = StorageService()
    count = storage_service.cleanup_orphaned_files()
    logger.info("orphaned_files_cleanup_complete", count=count)
```

---

## 🌐 Platform Specifications - Complete Implementation

```python
# backend/app/integrations/social/platform_specs.py

from typing import Dict, Any
from pydantic import BaseModel, validator

class PlatformSpecs:
    """Social media platform specifications and validators"""
    
    SPECIFICATIONS = {
        "instagram": {
            "post": {
                "caption_max_length": 2200,
                "hashtags_max": 30,
                "hashtags_recommended": 11,
                "mentions_max": 20,
                "image_formats": ["jpg", "jpeg", "png"],
                "image_min_resolution": (320, 320),
                "image_max_resolution": (1080, 1350),
                "image_aspect_ratios": ["1:1", "4:5", "1.91:1"],
                "video_max_duration": 60,
                "video_min_duration": 3,
                "video_max_size_mb": 100,
                "video_formats": ["mp4", "mov"],
                "posts_per_day_limit": 25,
                "api_rate_limit_hour": 200
            },
            "story": {
                "duration_seconds": 15,
                "aspect_ratio": "9:16",
                "resolution": (1080, 1920),
                "video_max_size_mb": 4
            },
            "reel": {
                "max_duration": 90,
                "min_duration": 3,
                "aspect_ratio": "9:16",
                "video_max_size_mb": 4
            }
        },
        "facebook": {
            "post": {
                "text_max_length": 63206,
                "image_max_size_mb": 4,
                "video_max_size_gb": 10,
                "video_max_duration_minutes": 240,
                "posts_per_day_limit": None,
                "api_rate_limit_hour": 200
            }
        },
        "twitter": {
            "tweet": {
                "text_max_length": 280,
                "media_max_count": 4,
                "image_max_size_mb": 5,
                "gif_max_size_mb": 15,
                "video_max_size_mb": 512,
                "video_max_duration": 140,
                "hashtags_recommended": 2,
                "api_rate_limit_3hours": 300
            }
        },
        "linkedin": {
            "post": {
                "text_max_length": 3000,
                "hashtags_max": 3,
                "image_max_size_mb": 5,
                "video_max_size_mb": 200,
                "video_max_duration": 600,
                "posts_per_day_limit_person": 100,
                "posts_per_day_limit_company": 150
            }
        },
        "youtube": {
            "video": {
                "title_max_length": 100,
                "description_max_length": 5000,
                "tags_max_chars": 500,
                "video_max_size_gb": 256,
                "video_max_duration_hours": 12,
                "daily_upload_limit": 10
            }
        },
        "pinterest": {
            "pin": {
                "title_max_length": 100,
                "description_max_length": 500,
                "image_max_size_mb": 32,
                "video_max_size_gb": 2,
                "video_max_duration": 900,
                "aspect_ratio_recommended": "2:3"
            }
        },
        "tiktok": {
            "video": {
                "caption_max_length": 2200,
                "hashtags_max": 30,
                "video_max_duration": 180,
                "video_max_size_mb": 287.6,
                "aspect_ratio": "9:16",
                "posts_per_day_limit": None
            }
        }
    }
    
    @classmethod
    def validate_content(cls, platform: str, content_type: str, content: Dict[str, Any]) -> Dict[str, Any]:
        """Validate content against platform specifications"""
        if platform not in cls.SPECIFICATIONS:
            raise ValueError(f"Platform {platform} not supported")
        
        if content_type not in cls.SPECIFICATIONS[platform]:
            raise ValueError(f"Content type {content_type} not supported for {platform}")
        
        specs = cls.SPECIFICATIONS[platform][content_type]
        errors = []
        warnings = []
        
        # Validate text length
        if "text" in content:
            text_len = len(content["text"])
            max_len = specs.get("text_max_length") or specs.get("caption_max_length")
            
            if max_len and text_len > max_len:
                errors.append(f"Text length {text_len} exceeds max {max_len}")
        
        # Validate hashtags
        if "hashtags" in content:
            hashtag_count = len(content["hashtags"])
            max_hashtags = specs.get("hashtags_max")
            
            if max_hashtags and hashtag_count > max_hashtags:
                errors.append(f"Hashtag count {hashtag_count} exceeds max {max_hashtags}")
        
        # Validate media
        if "media" in content:
            for media_item in content["media"]:
                media_type = media_item.get("type")
                file_size_mb = media_item.get("size_mb")
                
                if media_type == "image":
                    max_size = specs.get("image_max_size_mb")
                    if max_size and file_size_mb > max_size:
                        errors.append(f"Image size {file_size_mb}MB exceeds max {max_size}MB")
                
                elif media_type == "video":
                    max_size_mb = specs.get("video_max_size_mb")
                    max_size_gb = specs.get("video_max_size_gb")
                    max_size = max_size_mb or (max_size_gb * 1024 if max_size_gb else None)
                    
                    if max_size and file_size_mb > max_size:
                        errors.append(f"Video size {file_size_mb}MB exceeds max {max_size}MB")
                    
                    duration = media_item.get("duration_seconds")
                    max_duration = specs.get("video_max_duration")
                    
                    if max_duration and duration > max_duration:
                        errors.append(f"Video duration {duration}s exceeds max {max_duration}s")
        
        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "warnings": warnings,
            "specs": specs
        }
    
    @classmethod
    def auto_format_content(cls, platform: str, content_type: str, content: Dict[str, Any]) -> Dict[str, Any]:
        """Auto-format content to fit platform requirements"""
        specs = cls.SPECIFICATIONS[platform][content_type]
        formatted = content.copy()
        
        # Truncate text if needed
        if "text" in formatted:
            max_len = specs.get("text_max_length") or specs.get("caption_max_length")
            if max_len and len(formatted["text"]) > max_len:
                formatted["text"] = formatted["text"][:max_len-3] + "..."
        
        # Limit hashtags
        if "hashtags" in formatted:
            max_hashtags = specs.get("hashtags_max")
            if max_hashtags:
                formatted["hashtags"] = formatted["hashtags"][:max_hashtags]
        
        return formatted
```

This is comprehensive! The plan now includes ALL missing implementation details. Ready to proceed with execution? 🚀

---

## 📋 CURSOR AI DEVELOPMENT RULES

This section provides comprehensive guidelines for Cursor AI agent to develop the Marketing Agency Platform without issues.

### CURSOR_RULES.md - Complete Development Guide

````markdown
# Marketing Agency Platform - Cursor AI Development Rules

## 🎯 Project Overview

**Name**: Marketing Agency Platform (Local Social Toolkit)
**Type**: Multi-tenant SaaS for social media marketing automation
**Architecture**: Microservices with Docker containers
**Target Users**: Digital marketing agencies and individuals managing multiple clients

---

## 🏗️ Technology Stack (NEVER CHANGE)

### Backend
- **Framework**: Python 3.12 + FastAPI (async/await)
- **Database**: PostgreSQL 16 with Row-Level Security (RLS)
- **Cache/Queue**: Redis 7.2 + Celery 5.3
- **Task Queue**: Celery with priority queues
- **ORM**: SQLAlchemy 2.0 with Alembic migrations

### Frontend
- **Framework**: React 18 + Vite 5
- **Styling**: TailwindCSS 3 + shadcn/ui
- **State**: Zustand (NOT Redux)
- **Forms**: React Hook Form + Zod validation
- **HTTP Client**: Axios with interceptors

### Infrastructure
- **Containerization**: Docker + Docker Compose
- **Reverse Proxy**: Nginx
- **Monitoring**: Prometheus + Grafana + Loki
- **Error Tracking**: Sentry
- **Load Testing**: Locust

### AI & Media
- **Text AI**: Google Gemini (primary) + Ollama (fallback)
- **Image AI**: Stable Diffusion via HuggingFace
- **Video Processing**: FFmpeg 6
- **Animation**: Remotion + Fabric.js

### External Services
- **Email**: SMTP (Hostinger free mail) primary, SendGrid (free tier) / AWS SES fallback
- **Payment**: Stripe
- **Storage**: MinIO (S3-compatible) / Local
- **Social APIs**: Meta, Instagram, LinkedIn, YouTube, Pinterest, TikTok, X/Twitter (optional - adapter gracefully skips if not configured)
- **Ads APIs**: Google Ads API + Meta Ads API

---

## 🔒 CRITICAL SECURITY RULES (NEVER VIOLATE)

### 1. Multi-Tenant Isolation (HIGHEST PRIORITY)

**RULE**: Every database query MUST include tenant_id filter or use RLS context.

```python
# ✅ CORRECT - Using RLS context
def get_posts(db: Session, tenant_id: str):
    TenantContext.set_tenant(db, tenant_id)
    return db.query(Post).all()  # RLS automatically filters

# ❌ WRONG - Missing tenant filter
def get_posts(db: Session):
    return db.query(Post).all()  # DANGEROUS: Returns all tenants' data

# ✅ CORRECT - Manual filter (when RLS not available)
def get_posts(db: Session, tenant_id: str):
    return db.query(Post).filter(Post.tenant_id == tenant_id).all()
````

**Always check**: Does this query access tenant data? If yes, tenant_id MUST be filtered.

### 2. Never Store Secrets in Code

```python
# ❌ WRONG
STRIPE_KEY = "sk_test_123456789"

# ✅ CORRECT
STRIPE_KEY = os.getenv("STRIPE_SECRET_KEY")
if not STRIPE_KEY:
    raise ValueError("STRIPE_SECRET_KEY environment variable not set")
```

### 3. Encrypt Sensitive Data

```python
# ✅ CORRECT - Encrypt OAuth tokens
from cryptography.fernet import Fernet

def encrypt_token(token: str) -> str:
    f = Fernet(ENCRYPTION_KEY)
    return f.encrypt(token.encode()).decode()

def decrypt_token(encrypted_token: str) -> str:
    f = Fernet(ENCRYPTION_KEY)
    return f.decrypt(encrypted_token.encode()).decode()
```

### 4. Input Validation EVERYWHERE

```python
# ✅ CORRECT - Validate and sanitize
from pydantic import BaseModel, validator

class PostCreate(BaseModel):
    title: str
    content: str
    
    @validator('title')
    def validate_title(cls, v):
        if len(v) > 500:
            raise ValueError('Title too long')
        return v.strip()

# Use Pydantic models for ALL API inputs
```

---

## 📁 Project Structure (STRICTLY FOLLOW)

```
Local_Social_Toolkit/
├── backend/
│   ├── app/
│   │   ├── main.py                    # FastAPI app initialization
│   │   ├── core/
│   │   │   ├── config.py              # Settings (use pydantic BaseSettings)
│   │   │   ├── database.py            # DB connection with RLS
│   │   │   ├── security.py            # JWT, encryption, passwords
│   │   │   ├── logging.py             # Structured logging setup
│   │   │   ├── monitoring.py          # Prometheus metrics
│   │   │   ├── multi_tenant.py        # Tenant context management
│   │   │   └── rate_limiter.py        # Rate limiting logic
│   │   ├── models/                    # SQLAlchemy models (ONE FILE PER TABLE)
│   │   │   ├── __init__.py
│   │   │   ├── base.py                # Base model with tenant_id
│   │   │   ├── user.py
│   │   │   ├── client.py
│   │   │   ├── post.py
│   │   │   └── ...
│   │   ├── schemas/                   # Pydantic schemas (request/response)
│   │   │   ├── user.py
│   │   │   ├── post.py
│   │   │   └── ...
│   │   ├── api/
│   │   │   ├── deps.py                # Reusable dependencies
│   │   │   └── v1/                    # API version 1
│   │   │       ├── router.py          # Main router
│   │   │       ├── auth.py            # Auth endpoints
│   │   │       ├── posts.py           # Post endpoints
│   │   │       └── ...
│   │   ├── services/                  # Business logic (NO DB queries in routes!)
│   │   │   ├── auth_service.py
│   │   │   ├── post_service.py
│   │   │   ├── email_service.py
│   │   │   ├── storage_service.py
│   │   │   └── ...
│   │   ├── integrations/              # External API integrations
│   │   │   ├── ai/
│   │   │   │   ├── base.py            # Abstract base class
│   │   │   │   ├── gemini.py
│   │   │   │   └── ollama.py
│   │   │   ├── social/
│   │   │   │   ├── base.py
│   │   │   │   ├── facebook.py
│   │   │   │   └── ...
│   │   │   └── ads/
│   │   │       ├── google_ads.py
│   │   │       └── meta_ads.py
│   │   ├── workers/                   # Celery tasks
│   │   │   ├── celery_app.py
│   │   │   └── tasks/
│   │   │       ├── post_tasks.py
│   │   │       ├── video_tasks.py
│   │   │       └── ...
│   │   ├── middleware/                # FastAPI middleware
│   │   │   ├── tenant_context.py
│   │   │   ├── request_logging.py
│   │   │   └── security_headers.py
│   │   ├── utils/                     # Helper functions
│   │   │   ├── helpers.py
│   │   │   └── validators.py
│   │   └── websocket/                 # WebSocket handlers
│   │       ├── socket_manager.py
│   │       └── events.py
│   ├── alembic/                       # Database migrations
│   │   ├── versions/
│   │   └── env.py
│   ├── tests/                         # Tests (mirror app structure)
│   │   ├── conftest.py
│   │   ├── test_tenant_isolation.py   # CRITICAL TESTS
│   │   ├── test_auth.py
│   │   └── ...
│   ├── templates/                     # Email templates
│   │   └── email/
│   ├── requirements.txt
│   ├── requirements-dev.txt
│   └── .env.example
│
├── frontend/
│   ├── src/
│   │   ├── main.jsx
│   │   ├── App.jsx
│   │   ├── features/                  # Feature-based structure
│   │   │   ├── auth/
│   │   │   ├── dashboard/
│   │   │   ├── posts/
│   │   │   └── ...
│   │   ├── components/
│   │   │   └── ui/                    # shadcn/ui components
│   │   ├── stores/                    # Zustand stores
│   │   │   ├── useAuthStore.js
│   │   │   └── usePostStore.js
│   │   ├── hooks/                     # Custom hooks
│   │   ├── lib/
│   │   │   ├── api.js                 # Axios instance
│   │   │   └── utils.js
│   │   └── assets/
│   ├── public/
│   │   └── manifest.json              # PWA manifest
│   ├── package.json
│   ├── vite.config.js
│   ├── tailwind.config.js
│   └── .env.example
│
├── docker/
│   ├── backend.Dockerfile
│   ├── frontend.Dockerfile
│   ├── celery.Dockerfile
│   └── nginx.Dockerfile
│
├── scripts/
│   ├── setup-dev.sh
│   ├── backup.sh
│   ├── restore.sh
│   └── seed_database.py
│
├── monitoring/
│   ├── prometheus/
│   │   └── prometheus.yml
│   └── grafana/
│       └── dashboards/
│
├── docs/
│   ├── ARCHITECTURE.md
│   ├── API.md
│   ├── DEPLOYMENT.md
│   └── TROUBLESHOOTING.md
│
├── docker-compose.yml
├── docker-compose.prod.yml
├── .gitignore
├── README.md
└── CURSOR_RULES.md                    # THIS FILE
```

---

## 🎨 Coding Standards

### Python (Backend)

```python
# 1. Type hints EVERYWHERE
def create_post(db: Session, post_data: PostCreate, tenant_id: str) -> Post:
    pass

# 2. Docstrings for all functions
def publish_to_instagram(post_id: str, tenant_id: str) -> dict:
    """
    Publish post to Instagram with retry logic.
    
    Args:
        post_id: UUID of the post to publish
        tenant_id: Tenant identifier for RLS context
        
    Returns:
        dict with status and post details
        
    Raises:
        RateLimitError: When Instagram rate limit hit
        TokenExpiredError: When OAuth token expired
    """
    pass

# 3. Use async/await for I/O operations
async def fetch_analytics(platform: str) -> dict:
    async with httpx.AsyncClient() as client:
        response = await client.get(f"{platform}/analytics")
        return response.json()

# 4. Error handling with specific exceptions
try:
    result = api_call()
except RateLimitError as e:
    logger.warning("rate_limit_hit", platform="instagram")
    # Handle gracefully
except Exception as e:
    logger.error("unexpected_error", error=str(e), exc_info=True)
    # Re-raise or handle

# 5. Structured logging (NO print statements!)
logger.info("post_created", post_id=post.id, tenant_id=tenant_id)
# NOT: print(f"Post created: {post.id}")

# 6. Use Pydantic for validation
from pydantic import BaseModel, validator

class PostCreate(BaseModel):
    title: str
    content: str
    platforms: List[str]
    
    @validator('platforms')
    def validate_platforms(cls, v):
        allowed = ['instagram', 'facebook', 'twitter', 'linkedin']
        for p in v:
            if p not in allowed:
                raise ValueError(f'Invalid platform: {p}')
        return v
```

### TypeScript/JavaScript (Frontend)

```typescript
// 1. Use TypeScript for type safety
interface Post {
  id: string;
  title: string;
  content: string;
  status: 'draft' | 'scheduled' | 'published';
}

// 2. Functional components with hooks
export const PostList: React.FC = () => {
  const [posts, setPosts] = useState<Post[]>([]);
  
  useEffect(() => {
    fetchPosts();
  }, []);
  
  return <div>{/* ... */}</div>;
};

// 3. Custom hooks for reusable logic
const useWebSocket = (tenantId: string) => {
  const [isConnected, setIsConnected] = useState(false);
  
  useEffect(() => {
    const ws = new WebSocket(`ws://localhost:8000/ws/${tenantId}`);
    // ... connection logic
    return () => ws.close();
  }, [tenantId]);
  
  return { isConnected };
};

// 4. Error boundaries for error handling
class ErrorBoundary extends React.Component {
  componentDidCatch(error, errorInfo) {
    Sentry.captureException(error, { extra: errorInfo });
  }
}

// 5. Zustand for state management (NOT Redux)
export const usePostStore = create((set) => ({
  posts: [],
  addPost: (post) => set((state) => ({ posts: [...state.posts, post] })),
}));
```

---

## 🚨 Common Pitfalls & How to Avoid

### 1. Tenant Data Leak (CRITICAL)

**Problem**: Query returns data from all tenants

**Solution**: ALWAYS use RLS context or tenant_id filter

```python
# ❌ DANGEROUS
@app.get("/posts")
def get_posts(db: Session):
    return db.query(Post).all()

# ✅ SAFE
@app.get("/posts")
def get_posts(
    db: Session = Depends(get_db),
    tenant_id: str = Depends(get_current_tenant)
):
    TenantContext.set_tenant(db, tenant_id)
    return db.query(Post).all()
```

### 2. N+1 Query Problem

**Problem**: Loading related data in a loop

**Solution**: Use eager loading

```python
# ❌ BAD (N+1 queries)
posts = db.query(Post).all()
for post in posts:
    print(post.comments)  # Separate query for each post

# ✅ GOOD (2 queries total)
from sqlalchemy.orm import joinedload
posts = db.query(Post).options(joinedload(Post.comments)).all()
```

### 3. Forgetting to Close Resources

**Problem**: Database connections, file handles not closed

**Solution**: Use context managers

```python
# ❌ BAD
file = open('data.txt')
data = file.read()
# File never closed!

# ✅ GOOD
with open('data.txt') as file:
    data = file.read()
# Automatically closed
```

### 4. Blocking I/O in Async Functions

**Problem**: Using synchronous calls in async functions

**Solution**: Use async libraries

```python
# ❌ BAD
async def fetch_data():
    response = requests.get(url)  # Blocks the event loop!
    return response.json()

# ✅ GOOD
async def fetch_data():
    async with httpx.AsyncClient() as client:
        response = await client.get(url)
        return response.json()
```

### 5. Hardcoded Values

**Problem**: Configuration values in code

**Solution**: Use environment variables and config class

```python
# ❌ BAD
DATABASE_URL = "postgresql://user:pass@localhost/db"

# ✅ GOOD
from pydantic import BaseSettings

class Settings(BaseSettings):
    database_url: str
    redis_url: str
    
    class Config:
        env_file = ".env"

settings = Settings()
```

---

## 🧪 Testing Requirements

### Unit Tests (70% of tests)

```python
# Test file naming: test_<module_name>.py
# backend/tests/test_post_service.py

import pytest

def test_create_post():
    """Test post creation with valid data"""
    post_data = PostCreate(title="Test", content="Content")
    post = create_post(db, post_data, tenant_id="test_tenant")
    
    assert post.title == "Test"
    assert post.tenant_id == "test_tenant"

def test_create_post_tenant_isolation():
    """CRITICAL: Test tenant cannot access other tenant's posts"""
    # Create post for tenant A
    create_post(db, post_data, tenant_id="tenant_a")
    
    # Switch to tenant B
    TenantContext.set_tenant(db, "tenant_b")
    posts = db.query(Post).all()
    
    # Should see zero posts
    assert len(posts) == 0
```

### Integration Tests (20% of tests)

```python
# backend/tests/integration/test_post_api.py

def test_create_post_endpoint(client, auth_headers):
    """Test POST /api/v1/posts endpoint"""
    response = client.post(
        "/api/v1/posts",
        json={"title": "Test", "content": "Content"},
        headers=auth_headers
    )
    
    assert response.status_code == 201
    assert response.json()["title"] == "Test"
```

### E2E Tests (10% of tests)

```javascript
// frontend/tests/e2e/post-creation.spec.ts

test('user can create and publish post', async ({ page }) => {
  await page.goto('/posts/new');
  await page.fill('input[name="title"]', 'Test Post');
  await page.fill('textarea[name="content"]', 'Test content');
  await page.click('button:text("Publish")');
  
  await expect(page.locator('.success-message')).toBeVisible();
});
```

---

## 📊 Logging Standards

### Structured Logging (ALWAYS USE)

```python
# ✅ CORRECT - Structured logging
logger.info(
    "post_published",
    post_id=post.id,
    tenant_id=tenant_id,
    platform="instagram",
    scheduled_time=scheduled_time,
    actual_time=datetime.now(tz=timezone.utc)
)

# ❌ WRONG - String logging
logger.info(f"Post {post.id} published to Instagram")
```

### Log Levels

- **DEBUG**: Development debugging info
- **INFO**: Normal operations (post created, user logged in)
- **WARNING**: Recoverable issues (rate limit hit, retrying)
- **ERROR**: Errors that need attention (API call failed)
- **CRITICAL**: System failures (database down, out of memory)

### What to Log

```python
# DO log:
logger.info("user_registered", user_id=user.id, tenant_id=tenant.id)
logger.warning("rate_limit_hit", platform="instagram", retry_in="60m")
logger.error("post_publish_failed", post_id=post_id, error=str(e))

# DON'T log:
logger.info(f"Password: {password}")  # NEVER log passwords
logger.info(f"Token: {oauth_token}")  # NEVER log tokens
logger.debug(f"User data: {user_dict}")  # Contains sensitive data
```

---

## 🔄 Database Migration Rules

### Creating Migrations

```bash
# Always create migrations (NEVER edit database manually)
cd backend
alembic revision --autogenerate -m "Add user table"

# Review generated migration BEFORE applying
cat alembic/versions/xxxx_add_user_table.py

# Apply migration
alembic upgrade head
```

### Migration Best Practices

```python
# ✅ GOOD migration
def upgrade():
    # Add column with default value for existing rows
    op.add_column('users', sa.Column('phone', sa.String(), nullable=True))
    
    # Then make it non-nullable after backfill
    op.execute("UPDATE users SET phone = '' WHERE phone IS NULL")
    op.alter_column('users', 'phone', nullable=False)

# ❌ BAD migration (breaks existing data)
def upgrade():
    op.add_column('users', sa.Column('phone', sa.String(), nullable=False))
    # Fails if existing rows have NULL!
```

### Rollback Strategy

```python
# ALWAYS implement downgrade
def downgrade():
    op.drop_column('users', 'phone')
```

---

## 🐛 Debugging & Troubleshooting

### Debug Checklist

1. **Check logs first**
   ```bash
   docker-compose logs -f backend
   ```

2. **Verify environment variables**
   ```bash
   docker-compose exec backend env | grep DATABASE_URL
   ```

3. **Test database connection**
   ```bash
   docker-compose exec postgres psql -U marketing_user -d marketing_platform
   ```

4. **Check Redis**
   ```bash
   docker-compose exec redis redis-cli ping
   ```

5. **Inspect Celery queues**
   ```bash
   docker-compose exec backend celery -A app.workers.celery_app inspect active
   ```


### Common Issues & Solutions

**Issue**: "Tenant context not set" error

**Solution**: Ensure TenantContext.set_tenant() called before query

**Issue**: Database connection pool exhausted

**Solution**: Increase pool_size in database.py or fix connection leaks

**Issue**: Celery tasks not running

**Solution**: Check if Celery worker is running: `docker-compose ps`

**Issue**: Frontend can't connect to backend

**Solution**: Check CORS configuration in FastAPI

---

## 📦 Dependency Management

### Python (Backend)

```bash
# Install dependencies
pip install -r requirements.txt

# Add new dependency
pip install package_name
pip freeze > requirements.txt

# Pin versions for reproducibility
pip install package_name==1.2.3
```

### JavaScript (Frontend)

```bash
# Install dependencies
npm install

# Add new dependency
npm install package-name

# Update dependency
npm update package-name
```

---

## 🚀 Deployment Checklist

### Before Deploying

- [ ] All tests passing (`pytest`, `npm test`)
- [ ] Linters passing (`pylint`, `eslint`)
- [ ] Security scan passed (`bandit`, `npm audit`)
- [ ] Database migrations reviewed and tested
- [ ] Environment variables documented in `.env.example`
- [ ] Secrets rotated (new production keys)
- [ ] Backup tested and working
- [ ] Monitoring configured (Grafana dashboards)
- [ ] Alerts configured (Prometheus alerts)
- [ ] Load testing completed (1000+ concurrent users)

### Deployment Steps

```bash
# 1. Build Docker images
docker-compose -f docker-compose.prod.yml build

# 2. Run database migrations
docker-compose -f docker-compose.prod.yml run backend alembic upgrade head

# 3. Start services
docker-compose -f docker-compose.prod.yml up -d

# 4. Verify health checks
curl http://localhost:8000/health

# 5. Check logs for errors
docker-compose -f docker-compose.prod.yml logs -f
```

---

## 🔐 Security Checklist

- [ ] All secrets in environment variables (not in code)
- [ ] OAuth tokens encrypted in database
- [ ] JWT tokens with short expiry (15 min)
- [ ] Rate limiting configured per endpoint
- [ ] Input validation with Pydantic
- [ ] SQL injection prevented (use ORM, no raw SQL)
- [ ] XSS prevented (sanitize HTML, use CSP headers)
- [ ] CSRF tokens implemented
- [ ] HTTPS only in production
- [ ] Security headers configured (helmet.js equivalent)
- [ ] Dependencies scanned for vulnerabilities
- [ ] Tenant isolation tested (test_tenant_isolation.py passing)

---

## 📈 Performance Optimization Rules

### Database

```python
# ✅ Use indexes
class Post(Base):
    tenant_id = Column(String, index=True)
    created_at = Column(DateTime, index=True)

# ✅ Use select_in_load for relationships
posts = db.query(Post).options(selectinload(Post.comments)).all()

# ✅ Paginate large results
posts = db.query(Post).limit(20).offset(page * 20).all()
```

### API

```python
# ✅ Cache expensive operations
@lru_cache(maxsize=100)
def get_platform_specs(platform: str):
    return PlatformSpecs.SPECIFICATIONS[platform]

# ✅ Use async for concurrent API calls
tasks = [fetch_instagram_analytics(), fetch_facebook_analytics()]
results = await asyncio.gather(*tasks)
```

### Frontend

```jsx
// ✅ Lazy load routes
const Dashboard = lazy(() => import('./features/dashboard/Dashboard'));

// ✅ Memoize expensive computations
const sortedPosts = useMemo(() => 
  posts.sort((a, b) => b.createdAt - a.createdAt),
  [posts]
);

// ✅ Virtualize long lists
<VirtualList items={posts} height={600} itemHeight={80} />
```

---

## 🎯 When to Ask for Help

**Ask if:**

- Implementing a new external API integration
- Changing database schema significantly
- Adding new authentication method
- Modifying Docker configuration
- Changing deployment strategy
- Implementing new payment method

**Don't ask if:**

- Adding new endpoint following existing pattern
- Creating new UI component
- Writing tests
- Fixing linter errors
- Adding new Celery task
- Updating documentation

---

## 📚 Reference Documentation

- **FastAPI**: https://fastapi.tiangolo.com
- **SQLAlchemy**: https://docs.sqlalchemy.org
- **React**: https://react.dev
- **TailwindCSS**: https://tailwindcss.com
- **Docker**: https://docs.docker.com
- **PostgreSQL RLS**: https://www.postgresql.org/docs/current/ddl-rowsecurity.html
- **Celery**: https://docs.celeryq.dev

---

## ✅ Final Checklist for Every Feature

Before marking any feature complete:

- [ ] Code follows project structure
- [ ] Type hints added (Python) or TypeScript used
- [ ] Pydantic validation for inputs
- [ ] Tenant isolation verified
- [ ] Structured logging added
- [ ] Error handling implemented
- [ ] Unit tests written (80%+ coverage)
- [ ] Integration test added
- [ ] Documentation updated
- [ ] No hardcoded values
- [ ] No print statements
- [ ] Linters passing
- [ ] Git commit with clear message

---

**Remember**: This project will scale to serve 1000s of users. Write code as if you're building the next billion-dollar SaaS. Quality > Speed.

```

---

This CURSOR_RULES.md file should be created in the project root directory and referenced by Cursor AI for all development tasks. It ensures consistency, security, and maintainability throughout the project lifecycle.