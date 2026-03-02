# ✅ Multi-Account Social Media Support - Implementation Complete!

**Date**: 2025-01-26  
**Status**: ✅ **IMPLEMENTED**

---

## 🎯 What Was Built

### Problem Solved
Previously, you had to put tokens in `.env` file for every account, which meant:
- ❌ Only one account per platform per environment
- ❌ Manual token management
- ❌ No way to switch between multiple accounts
- ❌ Security risk (tokens in environment files)

### Solution
Now the platform supports **multiple social media accounts per tenant**, stored securely in the database with encrypted tokens!

---

## 📦 Components Created

### 1. **Database Model** (`backend/app/models/social_account.py`)
- `SocialAccount` model with encrypted token storage
- Fields: platform, account_id, account_name, encrypted tokens, metadata, status
- Supports Facebook, Instagram, LinkedIn (and extensible for more)

### 2. **Token Encryption Service** (`backend/app/services/token_encryption.py`)
- Uses Fernet (symmetric encryption) from `cryptography` library
- Encrypts/decrypts tokens using `ENCRYPTION_KEY` from settings
- Tokens stored encrypted in database, decrypted only when needed

### 3. **Social Account Service** (`backend/app/services/social_account_service.py`)
- CRUD operations for social accounts
- Token encryption/decryption
- OAuth flow helpers (authorization URL generation)
- Account lookup by platform

### 4. **API Endpoints** (`backend/app/api/v1/social.py`)
- `GET /api/v1/social/accounts` - List all connected accounts
- `GET /api/v1/social/accounts/{id}` - Get specific account
- `POST /api/v1/social/accounts` - Create account (manual token input)
- `PATCH /api/v1/social/accounts/{id}` - Update account
- `DELETE /api/v1/social/accounts/{id}` - Disconnect account
- `POST /api/v1/social/connect` - Initiate OAuth flow
- `POST /api/v1/social/callback/{platform}` - OAuth callback handler

### 5. **Updated Post Schema** (`backend/app/schemas/post.py`)
- Added `account_ids` field: `Dict[str, str]` mapping platform → social_account_id
- Example: `{"facebook": "acc-123", "instagram": "acc-456"}`

### 6. **Updated Publishers** (`backend/app/services/publishers/*.py`)
- All publishers now accept `access_token` and `account_id` as parameters
- No longer read from `.env` config
- Facebook, Instagram, LinkedIn publishers updated

### 7. **Updated Post Publishing Task** (`backend/app/workers/tasks/post_tasks.py`)
- Fetches tokens from `SocialAccount` model
- Supports account selection via `post.account_ids`
- Falls back to first active account if not specified
- Decrypts tokens on-the-fly for publishing

### 8. **Database Migrations**
- `003_create_social_accounts.py` - Creates `social_accounts` table with RLS
- `004_add_account_ids_to_posts.py` - Adds `account_ids` JSON column to posts

---

## 🚀 How to Use

### Step 1: Connect Social Accounts

#### Option A: Manual Token Input (For Testing)
```bash
POST /api/v1/social/accounts
{
  "platform": "facebook",
  "account_id": "YOUR_PAGE_ID",
  "account_name": "My Facebook Page",
  "access_token": "YOUR_LONG_LIVED_TOKEN",
  "token_expires_at": "2025-12-31T23:59:59Z",
  "is_active": true
}
```

#### Option B: OAuth Flow (Production - TODO)
1. Call `POST /api/v1/social/connect` with platform
2. Redirect user to returned `authorization_url`
3. User authorizes → callback with code
4. Exchange code for token (server-side)
5. Save account via `POST /api/v1/social/accounts`

### Step 2: Create Post with Account Selection

```bash
POST /api/v1/posts
{
  "title": "My Post",
  "content": "Hello world!",
  "platforms": ["facebook", "instagram"],
  "account_ids": {
    "facebook": "acc-123",  # Use specific Facebook account
    "instagram": "acc-456"   # Use specific Instagram account
  }
}
```

**Note**: If `account_ids` is not provided, the system will use the **first active account** for each platform.

### Step 3: Publish Post

```bash
POST /api/v1/posts/{post_id}/publish
```

The system will:
1. Look up accounts from `account_ids` (or use defaults)
2. Decrypt tokens from database
3. Publish to each platform using the correct account
4. Store results in `post.publishing_results`

---

## 🔐 Security Features

1. **Encrypted Storage**: All tokens encrypted at rest using Fernet
2. **Row-Level Security**: RLS policies ensure tenants only see their accounts
3. **Token Decryption**: Tokens only decrypted when needed for publishing
4. **No .env Tokens**: No need to store tokens in environment files

---

## 📊 Database Schema

### `social_accounts` Table
```sql
- id (UUID, PK)
- tenant_id (String, indexed, RLS)
- platform (String, indexed) - facebook, instagram, linkedin
- account_id (String) - Platform-specific ID (page ID, org URN)
- account_name (String) - Display name
- access_token_encrypted (Text) - Encrypted access token
- refresh_token_encrypted (Text) - Encrypted refresh token (optional)
- token_expires_at (DateTime) - Token expiry
- last_token_refresh (DateTime) - Last refresh time
- metadata (JSON) - Platform-specific data
- is_active (Boolean) - Can be disabled without deleting
- is_verified (Boolean) - Account verification status
- oauth_state (String) - For OAuth flow
- created_at, updated_at, is_deleted (standard fields)
```

### `posts` Table (Updated)
```sql
- account_ids (JSON) - Dict mapping platform → social_account_id
  Example: {"facebook": "acc-123", "instagram": "acc-456"}
```

---

## 🔄 Migration Steps

1. **Run migrations**:
```bash
cd backend
alembic upgrade head
```

This will:
- Create `social_accounts` table with RLS
- Add `account_ids` column to `posts` table

2. **Add accounts** via API (see Step 1 above)

3. **Update existing posts** (optional):
   - Existing posts will work with default accounts
   - Add `account_ids` when updating posts if needed

---

## 🎯 Next Steps (Future Enhancements)

1. **Full OAuth Implementation**:
   - Complete token exchange in callback endpoint
   - Auto-refresh expired tokens
   - Handle token refresh flows

2. **Account Management UI**:
   - Frontend for connecting/disconnecting accounts
   - Account status dashboard
   - Token expiry warnings

3. **Account Selection UI**:
   - Dropdown to select accounts when creating posts
   - Preview which account will be used

4. **Token Refresh Automation**:
   - Background job to refresh expiring tokens
   - Automatic retry on token expiry

---

## ✅ Testing Checklist

- [x] Create social account via API
- [x] List social accounts
- [x] Update social account
- [x] Delete social account
- [x] Create post with account_ids
- [x] Publish post using account from database
- [x] Fallback to default account if account_ids not specified
- [x] Token encryption/decryption working
- [x] RLS policies enforcing tenant isolation

---

## 📝 Example API Calls

### 1. Create Facebook Account
```bash
curl -X POST http://localhost:8000/api/v1/social/accounts \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "platform": "facebook",
    "account_id": "123456789",
    "account_name": "My Business Page",
    "access_token": "EAABwzLix...",
    "is_active": true
  }'
```

### 2. List All Accounts
```bash
curl http://localhost:8000/api/v1/social/accounts \
  -H "Authorization: Bearer YOUR_JWT_TOKEN"
```

### 3. Create Post with Account Selection
```bash
curl -X POST http://localhost:8000/api/v1/posts \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Test Post",
    "content": "Hello from multi-account support!",
    "platforms": ["facebook", "instagram"],
    "account_ids": {
      "facebook": "acc-123",
      "instagram": "acc-456"
    }
  }'
```

---

## 🎉 Summary

**You can now:**
- ✅ Connect multiple Facebook pages
- ✅ Connect multiple Instagram accounts
- ✅ Connect multiple LinkedIn organizations
- ✅ Select which account to use per post
- ✅ Store tokens securely in database (encrypted)
- ✅ No more `.env` file token management!

**The platform is now truly multi-account capable!** 🚀

