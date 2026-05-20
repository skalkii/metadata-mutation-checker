# Local setup

## Requirements

- Python 3.11 or 3.12 (3.14 is too new for the pinned `pikepdf`/`pydantic-core` wheels)
- Node 18+ / npm 9+

## Backend

```bash
cd backend
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Serves at `http://localhost:8000`. Swagger docs at `/docs`.

### Backend env vars (optional)

| Var | Purpose | Default |
|---|---|---|
| `ALLOWED_ORIGINS` | Comma-separated CORS allowlist | `http://localhost:5173,http://127.0.0.1:5173` |
| `ALLOWED_ORIGIN_REGEX` | Regex for ephemeral previews (e.g. Vercel branch URLs) | unset |

## Frontend

```bash
cd frontend
cp .env.example .env.local         # set VITE_API_BASE if backend is not on :8000
npm install
npm run dev
```

Serves at `http://localhost:5173`.

### Frontend env vars

| Var | Purpose | Default |
|---|---|---|
| `VITE_API_BASE` | Backend base URL (no trailing slash) | empty → same-origin |

For local development point it at `http://localhost:8000`. For deployment leave it empty if a reverse proxy/Vercel rewrite routes `/analyze` to the backend, or set it to the deployed backend URL.

## Tests

```bash
cd backend
source .venv/bin/activate
pytest          # 119 tests, ~9s
```

Frontend type check + production build:

```bash
cd frontend
npx tsc --noEmit
npm run build
```

## Test corpus

Two ready-to-use corpora live in `samples/`:

```bash
# Synthetic (19 PDFs covering every rule, plus rejection cases):
python scripts/generate_corpus.py

# Real-world (IRS, NIST, CFPB, arXiv, etc.):
bash scripts/download_real_corpus.sh
```

Each `samples/*/README.md` documents the expected analyzer output per file.

## Deployment

### Frontend → Vercel

1. Import the repo into Vercel.
2. **Root Directory** = `frontend`.
3. Environment variable: `VITE_API_BASE=https://your-backend.example.com`.
4. Deploy. `frontend/vercel.json` handles framework + SPA fallback.

### Backend → any container/PaaS

Render, Fly.io, Railway, Cloud Run — anywhere a single ASGI app fits.

```bash
uvicorn app.main:app --host 0.0.0.0 --port $PORT
```

Set `ALLOWED_ORIGINS=https://your-app.vercel.app` so browser uploads pass CORS.
For Vercel preview deployments, set `ALLOWED_ORIGIN_REGEX=^https://your-app-.*\.vercel\.app$`.

## Stop local servers

```bash
pkill -f "uvicorn app.main"
pkill -f vite
```
