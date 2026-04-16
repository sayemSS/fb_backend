# Engage360 — FastAPI + Oracle Backend

## Stack
| | |
|---|---|
| Framework | FastAPI |
| Database  | Oracle DB (via `oracledb` + SQLAlchemy 2.0) |
| Auth      | JWT (python-jose) |
| Password  | bcrypt (passlib) |
| Validation| Pydantic v2 |

---

## Project Structure

```
backend/
├── main.py                     # FastAPI app entry + lifespan (startup/seed)
├── requirements.txt
├── .env.example
├── sql/
│   └── oracle_setup.sql        # Manual table creation (optional)
└── app/
    ├── database.py             # Oracle engine + SessionLocal + Base
    ├── models.py               # SQLAlchemy ORM models (Oracle types)
    ├── schemas.py              # Pydantic request/response schemas
    ├── dependencies.py         # JWT auth guards (get_current_user, require_super_admin)
    ├── core/
    │   ├── config.py           # Settings from .env (pydantic-settings)
    │   └── security.py         # hash_password, verify_password, JWT encode/decode
    └── routes/
        ├── auth.py             # POST /api/auth/login
        ├── dashboard.py        # GET  /api/dashboard/stats
        ├── pages.py            # CRUD /api/pages
        ├── posts.py            # CRUD /api/posts
        ├── users.py            # CRUD /api/users  (super admin)
        └── settings.py         # GET/PUT /api/settings (super admin)
```

---

## Setup

### 1. Oracle DB
```sql
-- Option A: Let SQLAlchemy auto-create tables on startup (recommended)
-- Just set the correct .env values below.

-- Option B: Run manually
-- sqlplus user/pass@dsn @sql/oracle_setup.sql
```

### 2. Environment
```bash
cp .env.example .env
```

Edit `.env`:
```env
ORACLE_USER=your_db_user
ORACLE_PASSWORD=your_db_password
ORACLE_DSN=localhost:1521/XEPDB1
SECRET_KEY=your_secret_key_min_32_chars
```

### 3. Install & Run
```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

pip install -r requirements.txt

uvicorn main:app --reload --port 5000
```

### 4. Swagger UI
Open: **http://localhost:5000/docs**

---

## API Endpoints

```
POST   /api/auth/login

GET    /api/dashboard/stats

GET    /api/pages
POST   /api/pages             (super admin)
GET    /api/pages/{id}
PUT    /api/pages/{id}
PATCH  /api/pages/{id}/toggle
DELETE /api/pages/{id}        (super admin)

GET    /api/posts
POST   /api/posts
GET    /api/posts/{id}
PUT    /api/posts/{id}
PATCH  /api/posts/{id}/toggle
DELETE /api/posts/{id}

GET    /api/users             (super admin)
POST   /api/users             (super admin)
GET    /api/users/{id}        (super admin)
PUT    /api/users/{id}        (super admin)
DELETE /api/users/{id}        (super admin)

GET    /api/settings          (super admin)
PUT    /api/settings          (super admin)
```

---

## Oracle Notes

- Uses `oracledb` **Thin mode** — no Oracle Instant Client required
- `NUMBER(1)` for booleans (0/1) — Oracle has no BOOLEAN column type
- `CLOB` for long text (access_token, description, JSON arrays)
- `JSON` columns (photos, faqs) stored as CLOB via SQLAlchemy JSON type
- Tables prefixed with `FAR_` (Engage360)

## Frontend
Keep using the existing **React TypeScript frontend** — no changes needed.
The API URLs are identical (`/api/...`).
