# Marketing Agency Platform - Cursor AI Development Rules

## 🎯 Project Overview
**Name**: Marketing Agency Platform (Local Social Toolkit)
**Type**: Multi-tenant SaaS for social media marketing automation
**Architecture**: Microservices with Docker containers

## 🏗️ Technology Stack (NEVER CHANGE)

### Backend
- **Framework**: Python 3.12 + FastAPI (async/await)
- **Database**: PostgreSQL 16 with Row-Level Security (RLS)
- **Cache/Queue**: Redis 7.2 + Celery 5.3
- **ORM**: SQLAlchemy 2.0 with Alembic migrations

### Frontend
- **Framework**: React 18 + Vite 5
- **Styling**: TailwindCSS 3 + shadcn/ui
- **State**: Zustand (NOT Redux)
- **Forms**: React Hook Form + Zod validation

### Infrastructure
- **Containerization**: Docker + Docker Compose
- **Monitoring**: Prometheus + Grafana + Loki
- **Error Tracking**: Sentry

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
```

### 2. Never Store Secrets in Code
```python
# ❌ WRONG
STRIPE_KEY = "sk_test_123456789"

# ✅ CORRECT
STRIPE_KEY = os.getenv("STRIPE_SECRET_KEY")
if not STRIPE_KEY:
    raise ValueError("STRIPE_SECRET_KEY environment variable not set")
```

### 3. Input Validation EVERYWHERE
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
```

### 4. Secrets Management (CRITICAL FOR PRODUCTION)
```python
# ❌ WRONG - Secrets in environment variables (development only)
SECRET_KEY = os.getenv("SECRET_KEY")

# ✅ CORRECT - Use secrets manager in production
from app.core.secrets import SecretsManager

# Development: fallback to env var
# Production: fetch from Vault/AWS Secrets Manager
SECRET_KEY = SecretsManager.get_secret("encryption_key") or os.getenv("SECRET_KEY")
if not SECRET_KEY:
    raise ValueError("Secret key not found in secrets manager or environment")
```

### 5. Health Checks Must Verify All Dependencies
```python
# ✅ CORRECT - Comprehensive health check
@app.get("/health")
async def health_check():
    checks = {
        "status": "healthy",
        "services": {}
    }
    
    # MUST check: Database, Redis, Storage
    # Return 503 if any critical service down
    # Use /ready for Kubernetes readiness probe
    # Use /live for Kubernetes liveness probe
```

### 6. Rate Limit Headers Required
```python
# ✅ CORRECT - Always include rate limit headers
response.headers["X-RateLimit-Limit"] = str(limit)
response.headers["X-RateLimit-Remaining"] = str(remaining)
response.headers["X-RateLimit-Reset"] = str(reset_time)
```

### 7. Request ID Correlation
```python
# ✅ CORRECT - Propagate request ID across services
# Use contextvars for request_id in FastAPI
# Pass request_id to Celery tasks
# Include in all log statements
logger.info("operation", request_id=request_id, ...)
```

### 8. Database Backups (OPERATIONAL REQUIREMENT)
```bash
# ✅ REQUIRED - Automated daily backups
# Must have: Encryption, off-site replication, tested restore procedure
# RTO: 4 hours, RPO: 1 hour targets
# Monthly backup restore testing mandatory
```

### 9. Database Indexes Required
```python
# ✅ REQUIRED - Indexes on tenant_id, foreign keys, composite keys
# Every table with tenant_id MUST have index: CREATE INDEX idx_table_tenant ON table(tenant_id)
# Foreign keys MUST be indexed
# Composite indexes for common query patterns
# Full-text search indexes for searchable content
```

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
│   │   │   ├── multi_tenant.py        # Tenant context management
│   │   │   ├── rate_limiter.py        # Rate limiting logic
│   │   │   ├── secrets.py             # Secrets management (Vault/AWS)
│   │   │   ├── circuit_breaker.py     # Circuit breaker for external APIs
│   │   │   ├── audit_log.py           # Audit logging service
│   │   │   └── monitoring/
│   │   │       └── db_monitoring.py   # Database connection pool monitoring
│   │   ├── models/                    # SQLAlchemy models (ONE FILE PER TABLE)
│   │   ├── schemas/                   # Pydantic schemas (request/response)
│   │   ├── api/v1/                    # API version 1
│   │   │   ├── health.py              # Health check endpoints (/health, /ready, /live)
│   │   ├── services/                  # Business logic (NO DB queries in routes!)
│   │   │   ├── dlq_manager.py         # Dead Letter Queue management
│   │   │   ├── cost_tracking.py       # Cost tracking per tenant
│   │   │   └── budget_alerts.py       # Budget alert system
│   │   ├── integrations/              # External API integrations
│   │   ├── workers/                   # Celery tasks
│   │   ├── middleware/                # FastAPI middleware
│   │   │   ├── request_correlation.py # Request ID propagation
│   │   └── websocket/                 # WebSocket handlers
│   ├── alembic/                       # Database migrations
│   ├── tests/                         # Tests (mirror app structure)
│   ├── templates/email/               # Email templates
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── features/                  # Feature-based structure
│   │   ├── components/ui/             # shadcn/ui components
│   │   ├── stores/                    # Zustand stores
│   │   ├── hooks/                     # Custom hooks
│   │   └── lib/                       # Utilities
│   ├── package.json
│   └── tailwind.config.js
├── docker/
│   ├── backend.Dockerfile
│   ├── frontend.Dockerfile
│   └── celery.Dockerfile
├── scripts/
│   ├── setup-dev.sh
│   ├── backup-db.sh              # Automated database backup with encryption
│   ├── restore-db.sh             # Disaster recovery script
│   └── seed_database.py
├── docs/
│   ├── ARCHITECTURE.md
│   ├── DEPLOYMENT.md
│   ├── DISASTER_RECOVERY.md      # RTO/RPO targets and procedures
│   ├── API_VERSIONING.md         # API versioning strategy
│   ├── INCIDENT_RUNBOOKS.md      # Common incident procedures
│   └── ADRs/                     # Architecture Decision Records
├── .github/
│   └── workflows/
│       ├── ci-cd.yml             # CI/CD pipeline
│       └── test-migrations.yml   # Migration rollback tests
├── docker-compose.yml
├── docker-compose.prod.yml
└── CURSOR_RULES.md                    # THIS FILE
```

## 📡 Integrations Policy (Free-first)

- Email: prefer SMTP (Hostinger) via environment variables; SendGrid optional.
  - SMTP settings: `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_TLS=true`.
- X (Twitter): adapter is optional. If API keys missing, skip X and log a warning; never crash flows.
- Link shortener: use YOURLS/self-hosted or internal slug redirect; avoid paid shorteners.
- Lighthouse/PSI: run local Lighthouse where possible; use PSI API within free quotas.
- GSC: use Search Console API (free) and respect request-indexing quotas with backoff.

## 🔎 SEO/Meta & Trends Rules (Platform-Aware)

### Per‑platform metadata (Google, Open Graph, Twitter/X)
- Always generate: title, meta description, canonical, OG image, Twitter Card.
- JSON‑LD required for content pages: Article, FAQ/HowTo when applicable.
- Enforce lengths: title 50–60 chars; description 120–155; truncate safely.
- Images: OG/Twitter 1200×630 (1.91:1) preferred; auto‑generate fallback if missing.
- hreflang for multi‑locale; update XML sitemap and ping GSC on publish.

### Hashtags & trends
- Caps: Instagram ≤30; LinkedIn ≤3; X ≤2–4; LinkedIn prefers sparse tagging.
- De‑duplicate, normalize case, and prioritize niche→broad.
- Cache trending topics/hashtags by platform in Redis; refresh hourly/daily.
- Best‑time‑to‑post computed per tenant timezone from engagement history.

### LinkedIn specifics
- Respect company/personal daily caps; prefer native aspect presets.
- Support Articles and document (PDF) posts; add UTM on all links.
- Analytics to ingest: impressions, clicks, CTR, engagement rate.

### Trending audio compliance (Reels/Shorts/TikTok)
- If account type disallows trending sounds (common for business), block or suggest royalty‑free alternative.
- When allowed, mix at low volume with voice‑over ducking; loudness normalization.
- Always store `trending_audio_id` for performance attribution.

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
    """
    pass

# 3. Use async/await for I/O operations
async def fetch_analytics(platform: str) -> dict:
    async with httpx.AsyncClient() as client:
        response = await client.get(f"{platform}/analytics")
        return response.json()

# 4. Structured logging (NO print statements!)
logger.info("post_created", post_id=post.id, tenant_id=tenant_id)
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

// 3. Zustand for state management (NOT Redux)
export const usePostStore = create((set) => ({
  posts: [],
  addPost: (post) => set((state) => ({ posts: [...state.posts, post] })),
}));
```

## 🚨 Common Pitfalls & How to Avoid

### 1. Tenant Data Leak (CRITICAL)
**Problem**: Query returns data from all tenants
**Solution**: ALWAYS use RLS context or tenant_id filter

### 2. N+1 Query Problem
**Problem**: Loading related data in a loop
**Solution**: Use eager loading
```python
# ✅ GOOD (2 queries total)
from sqlalchemy.orm import joinedload
posts = db.query(Post).options(joinedload(Post.comments)).all()
```

### 3. Blocking I/O in Async Functions
**Problem**: Using synchronous calls in async functions
**Solution**: Use async libraries
```python
# ✅ GOOD
async def fetch_data():
    async with httpx.AsyncClient() as client:
        response = await client.get(url)
        return response.json()
```

## 🧪 Testing Requirements

### Test Coverage Requirements
- **Overall**: 80%
- **Critical paths**: 95% (auth, tenant isolation, payment)
- **Business logic**: 85%
- **API endpoints**: 80%

### Test Types
1. **Unit Tests (70%)** - Individual functions
2. **Integration Tests (20%)** - API endpoints
3. **E2E Tests (10%)** - Complete user flows
4. **Security Tests** - XSS, SQL injection, tenant isolation

### Example Tests
```python
# Unit Test
def test_create_post():
    """Test post creation with valid data"""
    post_data = PostCreate(title="Test", content="Content")
    post = create_post(db, post_data, tenant_id="test_tenant")
    
    assert post.title == "Test"
    assert post.tenant_id == "test_tenant"

# Security Test
def test_tenant_isolation():
    """CRITICAL: Test tenant cannot access other tenant's posts"""
    # Create post for tenant A
    create_post(db, post_data, tenant_id="tenant_a")
    
    # Switch to tenant B
    TenantContext.set_tenant(db, "tenant_b")
    posts = db.query(Post).all()
    
    # Should see zero posts
    assert len(posts) == 0
```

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
- **"Tenant context not set" error**: Ensure TenantContext.set_tenant() called before query
- **Database connection pool exhausted**: Increase pool_size in database.py or fix connection leaks
- **Celery tasks not running**: Check if Celery worker is running: `docker-compose ps`
- **Frontend can't connect to backend**: Check CORS configuration in FastAPI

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
- [ ] Security headers configured
- [ ] Dependencies scanned for vulnerabilities
- [ ] Tenant isolation tested (test_tenant_isolation.py passing)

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
```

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
