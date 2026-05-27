# RecForge

**RecForge** is a production-grade recommendation platform that demonstrates how to build, serve, evaluate, and operate personalized recommendations end to end.

It combines:

- Collaborative filtering (Surprise SVD)
- Content-based retrieval (TF-IDF + FAISS ANN)
- Hybrid ranking (PyTorch weighted linear scorer)
- Optional LLM reranking (OpenRouter)
- Explainable recommendations
- Deterministic A/B/C experimentation
- Admin analytics and model operations

The current implementation is **movie-first**, but the backend is built around a generic `Item` abstraction so the same platform can be adapted to **products**, **articles**, or other domains with minimal structural change.

---

## Table of Contents

- [Why This Project Stands Out](#why-this-project-stands-out)
- [Feature Highlights](#feature-highlights)
- [System Architecture](#system-architecture)
- [Tech Stack](#tech-stack)
- [Quick Start](#quick-start)
- [Demo Accounts](#demo-accounts)
- [Demo Walkthrough](#demo-walkthrough)
- [API Reference](#api-reference)
- [Recommendation Pipeline](#recommendation-pipeline)
- [Experiments](#experiments)
- [Project Structure](#project-structure)
- [Testing](#testing)
- [Deployment](#deployment)
- [Environment Variables](#environment-variables)
- [Troubleshooting](#troubleshooting)
- [Engineering Tradeoffs](#engineering-tradeoffs)
- [Extending RecForge](#extending-recforge)
- [Roadmap](#roadmap)
- [License](#license)

---

## Why This Project Stands Out

Many recommendation demos stop at notebooks and offline metrics. RecForge goes further and demonstrates the harder engineering work:

- Online recommendation serving APIs with caching
- Event logging for impressions, clicks, saves, ratings, and negative feedback
- Cold-start onboarding and fallback logic
- Experiment assignment and variant comparison
- Artifact management and retraining workflows
- User-facing explanations and admin-facing debugging surfaces
- A full frontend experience, not just backend code

This makes it useful both as a **portfolio project for ML / backend / full-stack roles** and a **reference architecture for recommendation MVPs**.

---

## Feature Highlights

### User-Facing

- Email/password authentication with JWT
- Personalized recommendation feed with four rails:
  - **Top Picks For You** - hybrid ranked recommendations
  - **Because You Liked** - content similarity driven
  - **Trending Now** - popularity weighted
  - **New For You** - recency weighted
- Item detail pages with similar-item recommendations
- Semantic + keyword catalog search
- Onboarding with genre selection and starter item likes/dislikes
- Full 1-5 star rating scale
- Save, rate, click, hide, not-interested, and show-less-like-this feedback
- On-demand "Why this?" recommendation explanations
- Token expiry handling with automatic session cleanup

### Admin-Facing

- Summary metrics: users, items, ratings, impressions, clicks, saves, hides
- CTR and funnel metrics by experiment variant (interactive charts)
- Experiment management: create, activate, pause experiments
- Variant weight editing with live updates
- Explanation inspector for specific user + item pairs
- Model registry view for trained artifacts
- Offline variant comparison for A/B/C strategies
- Training run history with metrics
- One-click seed, retrain, and FAISS rebuild controls

### Recommendation System

- Surprise SVD collaborative filtering
- TF-IDF metadata embeddings (overview, genres, tags, cast)
- FAISS approximate nearest neighbor retrieval
- PyTorch-based weighted hybrid scoring with 6 features
- Deterministic explanation generation from reason codes
- Optional OpenRouter LLM reranking on a narrowed top-K candidate set
- Cold-start handling via genre overlap and onboarding signals
- Negative feedback suppression (genre penalty decay)

---

## System Architecture

```mermaid
flowchart TD
    U["User App (Next.js)"] --> API["FastAPI API Layer"]
    A["Admin Dashboard"] --> API

    API --> AUTH["Auth + Users"]
    API --> CAT["Items + Search"]
    API --> FEED["Recommendations"]
    API --> EXP["Experiments"]
    API --> ANA["Analytics"]
    API --> JOBS["Admin Jobs"]

    AUTH --> PG["PostgreSQL 16"]
    CAT --> PG
    FEED --> PG
    EXP --> PG
    ANA --> PG
    JOBS --> PG

    FEED --> REDIS["Redis 7"]
    FEED --> ML["ML Package"]
    JOBS --> ML

    ML --> CF["Collaborative Model (Surprise SVD)"]
    ML --> EMB["TF-IDF Embeddings"]
    ML --> FAISS["FAISS Index"]
    ML --> HYBRID["Hybrid Ranker (PyTorch)"]
    ML --> LLM["OpenRouter Reranker"]
```

---

## Tech Stack

| Layer | Technologies |
|-------|-------------|
| **Backend** | Python 3.11, FastAPI, SQLAlchemy, Alembic, PostgreSQL 16, Redis 7 |
| **ML / Ranking** | PyTorch, Surprise, FAISS, scikit-learn, OpenRouter (optional) |
| **Frontend** | Next.js 14, React 18, TypeScript, Tailwind CSS, Recharts |
| **Infrastructure** | Docker, Docker Compose, GitHub Actions CI |
| **Testing** | pytest (backend), Vitest (frontend) |

---

## Quick Start

### Prerequisites

- [Docker](https://docs.docker.com/get-docker/) and Docker Compose v2+
- (Optional) [Make](https://www.gnu.org/software/make/) for shorthand commands

### 1. Clone and configure

```bash
git clone <your-repo-url> recforge
cd recforge
cp .env.example .env
```

### 2. Start the stack

```bash
make up
```

Or without Make:

```bash
docker compose -f infra/docker-compose.yml up --build
```

### 3. Seed demo data

In a separate terminal:

```bash
make seed
```

### 4. Train ML artifacts

```bash
make train
```

### 5. Open the application

| Service | URL |
|---------|-----|
| Web UI | http://localhost:3100 |
| API Docs (Swagger) | http://localhost:8000/docs |
| Health Check | http://localhost:8000/health |

### One-Command Setup

```bash
make setup
```

This starts all services in the background, seeds demo data, and trains models.

---

## Demo Accounts

| Role | Email | Password |
|------|-------|----------|
| Admin | `admin@recforge.dev` | `RecForge123!` |
| User | `maya@recforge.dev` | `RecForge123!` |
| User | `leo@recforge.dev` | `RecForge123!` |
| User | `nora@recforge.dev` | `RecForge123!` |
| User | `evan@recforge.dev` | `RecForge123!` |

---

## Demo Walkthrough

### End-User Flow

1. Sign in as `maya@recforge.dev`
2. Complete onboarding with preferred genres and a few starter likes/dislikes
3. Open the home feed and inspect personalized rails
4. Click **Why this?** on a recommendation to see explanation signals
5. Save, rate (1-5 stars), hide, or mark items as not interested
6. Refresh the feed and observe recommendation shifts

### Admin Flow

1. Sign in as `admin@recforge.dev`
2. Open the admin dashboard
3. Trigger seed / train / FAISS rebuild operations
4. Inspect CTR, save rate, and hide rate by experiment variant
5. Adjust variant weights and compare offline metrics
6. Inspect an explanation for a specific user and item
7. Review model registry entries and training runs

---

## API Reference

### Auth

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/auth/register` | Create account (min 8-char password) |
| `POST` | `/auth/login` | Sign in, receive JWT |

### Users & Feedback

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/users/me` | Current user profile |
| `PUT` | `/users/me/preferences` | Update genres and onboarding signals |
| `GET` | `/users/me/saved` | Saved items list |
| `POST` | `/ratings` | Upsert item rating (0.5-5.0) |
| `POST` | `/interactions` | Log click, save, hide, etc. |

### Catalog

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/items` | List/search items (`?q=query`) |
| `GET` | `/items/{item_id}` | Item detail |

### Recommendations

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/recommendations/home` | Personalized home feed rails |
| `GET` | `/recommendations/similar/{item_id}` | Similar items |
| `GET` | `/recommendations/explanations/{item_id}` | Explanation for a recommendation |

### Experiments & Analytics

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/experiments/current` | Active experiment details |
| `GET` | `/analytics/summary` | Aggregated analytics |

### Admin (requires admin role)

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/admin/seed` | Seed demo data |
| `POST` | `/admin/train/collaborative` | Train all models |
| `POST` | `/admin/rebuild/faiss` | Rebuild FAISS index |
| `POST` | `/admin/weights` | Update variant weights |
| `GET` | `/admin/experiments` | List experiments |
| `POST` | `/admin/experiments/create` | Create experiment |
| `POST` | `/admin/experiments/{key}/status` | Activate/pause experiment |
| `GET` | `/admin/explanations/{item_id}` | Admin explanation inspector |
| `GET` | `/admin/models` | Model registry |
| `GET` | `/admin/evaluation/variants` | Offline variant comparison |
| `GET` | `/admin/summary` | Admin analytics summary |

---

## Recommendation Pipeline

### Stage 1: Candidate Generation

Candidates are drawn from multiple sources and merged:

- **Collaborative filtering** - Surprise SVD predictions for unseen items
- **Content similarity** - FAISS nearest neighbors from TF-IDF embeddings of liked items
- **Popularity / trending priors** - weighted average of ratings and interaction counts

### Stage 2: Feature Building

Each candidate gets six features:

| Feature | Description |
|---------|-------------|
| `collaborative_score` | SVD prediction normalized to [0, 1] |
| `content_score` | FAISS cosine similarity to liked items |
| `popularity_score` | Normalized rating + click score |
| `recency_score` | Year-based recency |
| `genre_overlap_score` | Jaccard overlap with user preferred genres |
| `novelty_score` | Inverse popularity (1 - popularity) |

Negative feedback applies **suppression penalties** to content and genre overlap scores.

### Stage 3: Hybrid Ranking

A lightweight PyTorch `nn.Linear(6, 1)` scorer combines features using per-variant weights. Default weights:

| Weight | Value |
|--------|-------|
| Collaborative | 0.42 |
| Content | 0.28 |
| Popularity | 0.12 |
| Recency | 0.06 |
| Genre Overlap | 0.06 |
| Novelty | 0.06 |

### Stage 4: Optional LLM Reranking

Only the top 6 candidates are sent to OpenRouter for reranking. This keeps costs low and latency bounded. The LLM returns reordered IDs and short rationales.

### Stage 5: Explanation Generation

Explanations are **deterministic first** using reason codes (`cf_signal`, `similar_item`, `preferred_genre`, `trending`, `suppressed_genre`). LLM hints are appended only when available.

---

## Experiments

RecForge ships with a default active experiment (`home_feed_v1`):

| Variant | Strategy | Description |
|---------|----------|-------------|
| A | Collaborative-heavy | Higher weight on CF signals |
| B | Content-heavy | Higher weight on content similarity |
| C | Hybrid + LLM | Balanced weights with LLM reranking enabled |

Assignments are **deterministic** using a stable hash of `user_id + experiment_key`, so a user stays in the same variant unless the experiment changes.

---

## Project Structure

```
recforge/
├── apps/
│   ├── api/                    # FastAPI backend
│   │   ├── alembic/            # Database migrations
│   │   ├── app/
│   │   │   ├── api/routes/     # Route handlers
│   │   │   ├── core/           # Config, security, logging
│   │   │   ├── db/             # Database session and base
│   │   │   ├── models/         # SQLAlchemy models
│   │   │   ├── schemas/        # Pydantic request/response schemas
│   │   │   └── services/       # Business logic layer
│   │   ├── scripts/            # Seed and training scripts
│   │   └── tests/              # Backend tests
│   └── web/                    # Next.js 14 frontend
│       └── src/
│           ├── app/            # Next.js pages (App Router)
│           ├── components/     # React components
│           ├── lib/            # API client, auth, utils
│           └── types/          # TypeScript type definitions
├── packages/
│   ├── ml/                     # ML package (training, ranking, indexing)
│   │   └── recforge_ml/
│   │       ├── collaborative.py   # Surprise SVD trainer
│   │       ├── content.py         # TF-IDF content indexer
│   │       ├── faiss_index.py     # FAISS index builder
│   │       ├── hybrid.py          # PyTorch hybrid ranker
│   │       ├── llm_reranker.py    # OpenRouter LLM reranker
│   │       ├── evaluation.py      # Offline metrics
│   │       ├── explanations.py    # Explanation builder
│   │       └── artifacts.py       # Artifact path management
│   └── shared/                 # Shared domain config
├── data/
│   └── seeds/                  # Demo users, items, ratings
├── infra/
│   └── docker-compose.yml      # PostgreSQL, Redis, API, Web
├── .github/workflows/ci.yml   # CI: tests, typecheck, build
├── Makefile                    # Developer commands
├── .env.example                # Environment template
├── LICENSE                     # MIT License
└── README.md
```

---

## Testing

### Run Tests Locally

```bash
# Backend tests
make test-api

# Frontend tests
make test-web

# Frontend typecheck
docker compose -f infra/docker-compose.yml exec web npm run typecheck
```

### CI Pipeline

GitHub Actions runs on push to `main`, `master`, `feature/**`, `codex/**` and on pull requests:

- **Backend job**: Install Python dependencies, run pytest
- **Frontend job**: Install Node dependencies, run tests, typecheck, and build

---

## Deployment

### Production Checklist

1. **Set a strong `JWT_SECRET_KEY`** - the app will refuse to start in production with an insecure default:
   ```bash
   python -c "import secrets; print(secrets.token_urlsafe(64))"
   ```

2. **Set `APP_ENV=production`** in your environment - this enables:
   - Strict JWT secret validation
   - Restrictive CORS (only your frontend origin)

3. **Use a real PostgreSQL instance** - update `DATABASE_URL`

4. **Use a real Redis instance** - update `REDIS_URL`

5. **Configure OpenRouter** (optional) - set `OPENROUTER_API_KEY` for LLM reranking

6. **Set `NEXT_PUBLIC_API_URL`** to your production API URL

### Docker Production Build

The project includes production-ready Dockerfiles for both API and web services. For production, override the `command` in `docker-compose.yml`:

```yaml
# API: use gunicorn instead of uvicorn --reload
command: gunicorn apps.api.app.main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000

# Web: build and serve
command: sh -c "npm run build && npm start"
```

---

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `APP_ENV` | `development` | `development` or `production` |
| `DATABASE_URL` | `sqlite:///./recforge.db` | PostgreSQL connection string |
| `REDIS_URL` | `redis://localhost:6379/0` | Redis connection string |
| `JWT_SECRET_KEY` | (auto-generated in dev) | **Must be set in production** |
| `JWT_ALGORITHM` | `HS256` | JWT signing algorithm |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `1440` | Token TTL (24 hours) |
| `API_PORT` | `8000` | API server port |
| `WEB_PORT` | `3100` | Frontend server port |
| `OPENROUTER_API_KEY` | (empty) | OpenRouter API key for LLM reranking |
| `OPENROUTER_MODEL` | `openai/gpt-4o-mini` | Model for LLM reranking |
| `LLM_RERANK_ENABLED` | `true` | Toggle LLM reranking |
| `RECOMMENDATION_CACHE_TTL_SECONDS` | `300` | Cache TTL for home feed |
| `NEXT_PUBLIC_API_URL` | `http://localhost:8000` | API URL for frontend |

---

## Troubleshooting

### Login fails

Re-seed the demo dataset:

```bash
make seed
```

### Recommendations look stale

Retrain and restart the API:

```bash
make train
make restart-api
```

### Admin UI does not reflect recent code changes

Restart the frontend container:

```bash
make restart-web
```

### Web or API ports are busy

Update `API_PORT` and `WEB_PORT` in `.env` and restart:

```bash
make down && make up
```

### Health check shows degraded

```bash
make health
```

Check which service (database or redis) is down and restart it.

### Clean restart (removes all data)

```bash
make clean && make up
```

---

## Engineering Tradeoffs

- **TF-IDF instead of dense embeddings**: simpler local setup and easier artifact management for an MVP. Upgrade path to sentence-transformers is straightforward.
- **Lightweight PyTorch scorer instead of a full LTR stack**: easier to explain, tune, and experiment with. Six interpretable features, not hundreds.
- **Background operations kept simple**: avoids unnecessary queue complexity for the first version. Admin triggers training synchronously.
- **LLM reranking is optional and top-K only**: realistic cost control and better operational safety. Only 6 candidates sent to the LLM.
- **Deterministic explanations over LLM-generated ones**: prevents hallucinated reasons. LLM hints are supplementary, not primary.

---

## Extending RecForge

The backend is built around a generic `Item` model. To adapt from movies to products or articles:

1. Replace the seed dataset in `data/seeds/`
2. Adjust metadata fields and UI copy
3. Retrain the collaborative model (`make train`)
4. Rebuild embeddings and FAISS index
5. Update `packages/shared/domain-config.json`

Most of the system architecture stays the same.

---

## Roadmap

- Dense embedding retrieval (sentence-transformers) for stronger semantic similarity
- Learning-to-rank from online feedback signals
- Richer session modeling and dwell-time features
- Multi-experiment guardrails and rollout policies
- User preference management page (post-onboarding)
- Analytics time-series and date range filters

---

## License

This project is licensed under the [MIT License](LICENSE).
