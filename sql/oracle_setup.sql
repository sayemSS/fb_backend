-- ============================================================
-- FB Auto Reply — Oracle Table Setup Script
-- Run this in SQL*Plus / SQL Developer if you prefer
-- manual table creation instead of SQLAlchemy auto-create.
-- ============================================================

-- Users table
CREATE TABLE FAR_USERS (
    ID           VARCHAR2(36)  DEFAULT SYS_GUID() PRIMARY KEY,
    USERNAME     VARCHAR2(100) NOT NULL UNIQUE,
    PASSWORD     VARCHAR2(200) NOT NULL,
    ROLE         VARCHAR2(20)  DEFAULT 'page_owner' NOT NULL,
    ACTIVE       NUMBER(1)     DEFAULT 1 NOT NULL CHECK (ACTIVE IN (0,1)),
    CREATED_AT   TIMESTAMP     DEFAULT SYSTIMESTAMP NOT NULL
);

-- Pages table
CREATE TABLE FAR_PAGES (
    ID              VARCHAR2(36)  DEFAULT SYS_GUID() PRIMARY KEY,
    FB_ID           VARCHAR2(100) NOT NULL UNIQUE,
    NAME            VARCHAR2(255) NOT NULL,
    ACCESS_TOKEN    CLOB          NOT NULL,
    DESCRIPTION     CLOB,
    ABOUT           CLOB,
    CATEGORY        VARCHAR2(100) DEFAULT 'Other',
    PHONE           VARCHAR2(50),
    WEBSITE         VARCHAR2(500),
    ADDRESS         CLOB,
    PAYMENT_INFO    CLOB,
    ADDITIONAL_INFO CLOB,
    OWNER_ID        VARCHAR2(36)  REFERENCES FAR_USERS(ID) ON DELETE SET NULL,
    ACTIVE          NUMBER(1)     DEFAULT 1 NOT NULL CHECK (ACTIVE IN (0,1)),
    CREATED_AT      TIMESTAMP     DEFAULT SYSTIMESTAMP NOT NULL
);

-- User <-> Page (many-to-many)
CREATE TABLE FAR_USER_PAGES (
    USER_ID  VARCHAR2(36) NOT NULL REFERENCES FAR_USERS(ID) ON DELETE CASCADE,
    PAGE_ID  VARCHAR2(36) NOT NULL REFERENCES FAR_PAGES(ID) ON DELETE CASCADE,
    CONSTRAINT PK_USER_PAGES PRIMARY KEY (USER_ID, PAGE_ID)
);

-- Posts table
CREATE TABLE FAR_POSTS (
    ID              VARCHAR2(36)  DEFAULT SYS_GUID() PRIMARY KEY,
    FB_ID           VARCHAR2(100) NOT NULL,
    PAGE_ID         VARCHAR2(36)  NOT NULL REFERENCES FAR_PAGES(ID) ON DELETE CASCADE,
    CONTENT         CLOB,
    HAS_MEDIA       NUMBER(1)     DEFAULT 0 NOT NULL CHECK (HAS_MEDIA IN (0,1)),
    PHOTOS          CLOB,          -- JSON array stored as CLOB
    FAQS            CLOB,          -- JSON array stored as CLOB
    PAYMENT_INFO    CLOB,
    ADDITIONAL_INFO CLOB,
    CODE            VARCHAR2(3)   DEFAULT '200' NOT NULL,
    ACTIVE          NUMBER(1)     DEFAULT 1 NOT NULL CHECK (ACTIVE IN (0,1)),
    CREATED_AT      TIMESTAMP     DEFAULT SYSTIMESTAMP NOT NULL
);

-- Settings table (single row, id=1)
CREATE TABLE FAR_SETTINGS (
    ID           NUMBER(1)     DEFAULT 1 PRIMARY KEY,
    WEBHOOK_URL  VARCHAR2(500) DEFAULT 'https://yourdomain.com/webhook' NOT NULL,
    VERIFY_TOKEN VARCHAR2(100) DEFAULT 'mytoken123' NOT NULL,
    BOT_API_URL  VARCHAR2(500) DEFAULT 'http://localhost:8000/generate-reply' NOT NULL
);

-- Indexes
CREATE INDEX IDX_PAGES_OWNER   ON FAR_PAGES(OWNER_ID);
CREATE INDEX IDX_POSTS_PAGE    ON FAR_POSTS(PAGE_ID);
CREATE INDEX IDX_POSTS_ACTIVE  ON FAR_POSTS(ACTIVE);
CREATE INDEX IDX_PAGES_ACTIVE  ON FAR_PAGES(ACTIVE);

-- Seed default settings row
INSERT INTO FAR_SETTINGS (ID, WEBHOOK_URL, VERIFY_TOKEN, BOT_API_URL)
VALUES (1, 'https://yourdomain.com/webhook', 'mytoken123', 'http://localhost:8000/generate-reply');

COMMIT;

-- ============================================================
-- Note: Demo users are seeded automatically by FastAPI on
-- first startup (see main.py seed_db function).
-- demo_admin / admin123  →  super_admin
-- demo_owner / owner123  →  page_owner
-- ============================================================
