# AI SDR Agent - Implementation Plan

> **For Hermes:** Use parallel subagent-driven-development to implement this product.

**Goal:** Build an AI Sales Development Representative that automates lead generation, personalized outreach, follow-up scheduling, and meeting booking for B2B companies — starting with insurance industry vertical.

**Architecture:** FastAPI backend + React frontend + PostgreSQL + Redis (task queue). AI-powered message generation via OpenAI/Claude API. Multi-channel outreach (email + WeChat/Feishu). Dashboard with real-time analytics.

**Tech Stack:** FastAPI, SQLAlchemy, Alembic, Pydantic v2, pytest, React + Vite + TailwindCSS, PostgreSQL, Redis

---

## Product Name: SalesForge AI

## Core Modules

### 1. Lead Management (线索管理)
- Import leads (CSV, manual, API)
- Lead scoring (AI-based)
- Lead status pipeline (new → contacted → interested → meeting_booked → closed)

### 2. AI Message Engine (AI话术引擎)
- Personalized email/message generation per lead
- Multiple tone templates (professional, casual, aggressive)
- A/B testing support
- Multi-language (Chinese primary, English secondary)

### 3. Outreach Engine (触达引擎)
- Email sending (SMTP)
- Feishu/WeChat message sending
- Rate limiting to avoid spam detection
- Send scheduling (optimal time detection)

### 4. Follow-up Scheduler (跟进调度器)
- Automatic follow-up sequence (Day 1, 3, 7, 14...)
- Response detection (positive/negative/neutral)
- Smart retry on no-response
- Escalation rules

### 5. Meeting Booking (会议预约)
- Calendar integration
- Auto-suggest meeting times
- Booking confirmation flow
- CRM sync

### 6. Analytics Dashboard (数据看板)
- Outreach volume & response rate
- Lead funnel conversion
- Revenue attribution
- Agent performance metrics

---

## Database Schema

### leads table
- id, company_name, contact_name, email, phone, industry, source
- score (AI-generated), status (enum), owner_id
- created_at, updated_at

### campaigns table
- id, name, description, status, industry_target
- message_template, tone, channel (email/feishu/wechat)
- created_by, created_at

### outreach_logs table
- id, lead_id, campaign_id, channel, direction (outbound/inbound)
- content, ai_generated (bool), sent_at, delivered_at
- opened (bool), opened_at, replied (bool), replied_at
- response_sentiment (positive/negative/neutral)

### follow_up_sequences table
- id, campaign_id, step_number, delay_days, message_template
- condition (no_response/opened/not_opened)

### meetings table
- id, lead_id, campaign_id, scheduled_at, duration_minutes
- status (scheduled/completed/cancelled), notes
- calendar_event_id

### analytics_events table
- id, event_type, lead_id, campaign_id, metadata (JSON)
- created_at

---

## API Endpoints

### Leads
- GET/POST /api/leads
- GET/PUT/DELETE /api/leads/{id}
- POST /api/leads/import (CSV upload)
- POST /api/leads/{id}/score (AI scoring)

### Campaigns
- GET/POST /api/campaigns
- GET/PUT/DELETE /api/campaigns/{id}
- POST /api/campaigns/{id}/start
- POST /api/campaigns/{id}/pause

### Outreach
- GET /api/outreach/logs
- POST /api/outreach/send (manual send)
- POST /api/outreach/generate-message (AI generate preview)

### Follow-ups
- GET /api/followups/sequences
- POST /api/followups/sequences
- GET /api/followups/pending

### Meetings
- GET/POST /api/meetings
- GET/PUT/DELETE /api/meetings/{id}

### Analytics
- GET /api/analytics/dashboard
- GET /api/analytics/funnel
- GET /api/analytics/campaigns/{id}/performance

---

## Project Structure

```
ai-sdr/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py              # FastAPI app + create_app()
│   │   ├── config.py            # Settings
│   │   ├── database.py          # SQLAlchemy engine/session
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   ├── lead.py
│   │   │   ├── campaign.py
│   │   │   ├── outreach.py
│   │   │   ├── followup.py
│   │   │   ├── meeting.py
│   │   │   └── analytics.py
│   │   ├── schemas/
│   │   │   ├── __init__.py
│   │   │   ├── lead.py
│   │   │   ├── campaign.py
│   │   │   ├── outreach.py
│   │   │   └── meeting.py
│   │   ├── routers/
│   │   │   ├── __init__.py
│   │   │   ├── leads.py
│   │   │   ├── campaigns.py
│   │   │   ├── outreach.py
│   │   │   ├── followups.py
│   │   │   ├── meetings.py
│   │   │   └── analytics.py
│   │   ├── services/
│   │   │   ├── __init__.py
│   │   │   ├── ai_engine.py    # LLM integration
│   │   │   ├── lead_scorer.py  # AI scoring
│   │   │   ├── outreach_sender.py  # Multi-channel sending
│   │   │   └── followup_scheduler.py
│   │   └── seed.py             # Seed data
│   ├── tests/
│   │   ├── __init__.py
│   │   ├── conftest.py
│   │   ├── test_leads.py
│   │   ├── test_campaigns.py
│   │   ├── test_outreach.py
│   │   ├── test_followups.py
│   │   ├── test_meetings.py
│   │   ├── test_analytics.py
│   │   └── test_ai_engine.py
│   ├── alembic/
│   │   └── ...
│   ├── alembic.ini
│   ├── pyproject.toml
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── main.jsx
│   │   ├── pages/
│   │   │   ├── Dashboard.jsx
│   │   │   ├── Leads.jsx
│   │   │   ├── Campaigns.jsx
│   │   │   ├── Outreach.jsx
│   │   │   └── Meetings.jsx
│   │   └── components/
│   │       ├── Layout.jsx
│   │       ├── LeadTable.jsx
│   │       ├── CampaignForm.jsx
│   │       └── StatsCard.jsx
│   ├── package.json
│   └── vite.config.js
└── docker-compose.yml
```

---

## Implementation Tasks (Ordered)

### Phase 1: Backend Core
1. Project setup (venv, deps, FastAPI skeleton)
2. Database models (all 6 tables)
3. Schemas (Pydantic v2)
4. Seed data
5. Lead CRUD API
6. Campaign CRUD API
7. Outreach log API + AI message generation
8. Follow-up sequence API
9. Meeting CRUD API
10. Analytics dashboard API

### Phase 2: AI Services
11. AI message generation service (LLM integration)
12. Lead scoring service
13. Follow-up scheduler logic

### Phase 3: Frontend
14. React app setup (Vite + TailwindCSS)
15. Layout + Navigation
16. Dashboard page
17. Leads management page
18. Campaign management page
19. Outreach log page
20. Meeting calendar page

### Phase 4: Integration
21. End-to-end outreach flow
22. Full test suite
23. Docker setup

---

## Key Design Decisions

1. **Factory pattern** for FastAPI app (testability)
2. **SQLite for dev**, PostgreSQL for production
3. **Background tasks** via FastAPI BackgroundTasks (MVP), upgrade to Celery later
4. **AI calls** via abstract interface, support OpenAI/Claude/local models
5. **Multi-tenant ready** but single-tenant for MVP

---

## Test Strategy

- Unit tests for all services
- Integration tests for all API endpoints
- TDD: write test first, then implement
- Target: 200+ tests, 80%+ coverage
