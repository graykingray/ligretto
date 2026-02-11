# Ligretto - Card Game

Fast-paced Ligretto in the browser with a real-time backend.

## Features
- Real-time gameplay over WebSockets
- FastAPI backend with OpenAPI contracts
- Vue 3 + Vite frontend
- Drag-and-drop card interactions
- Session-based multiplayer

## Tech Stack
- Frontend: Vue 3, Vite, TypeScript
- Backend: FastAPI, Uvicorn
- Transport: WebSocket + REST

## Project Structure
- `ligretto-frontend/` Vue app (UI + interactions)
- `ligretto-api/` FastAPI service (game state + sessions)
- `LICENSE` OSS license

## Getting Started

### Prerequisites
- Node.js 20.19
- Python 3.9+

### Backend (API)
```bash
cd ligretto-api
python -m venv .venv
source .venv/bin/activate
pip install -e .
uvicorn app.main:app --reload --app-dir src --host 0.0.0.0 --port 8004
```

### Frontend (UI)
```bash
cd ligretto-frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

### API Docs
- Swagger UI: `http://localhost:8004/docs`
- OpenAPI: `http://localhost:8004/openapi.json`

## API Contracts
The frontend consumes the OpenAPI schema and generates types:
```bash
cd ligretto-frontend
npm run generate-api
```

### API Extension Workflow
1. Extend or add Pydantic models in `ligretto-api/src/app/api/schemas`.
2. Use those models in endpoints (request/response models) in `ligretto-api/src/app/main.py`.
3. Restart the API and regenerate frontend types:
```bash
cd ligretto-frontend
npm run generate-api
```

### Contract Safety Tips
- Validate outbound payloads with Pydantic (`model_validate`) before sending.
- Add API contract tests (schema endpoints + example payloads).
- Use semantic versioning for contracts when breaking changes are needed.
- Keep changes backward-compatible when possible; prefer additive fields.
- Run `npm run generate-api` in CI and fail if generated files change.

## Configuration
API base URLs are defined in `ligretto-frontend/src/composables/useGame.ts`.

## Testing
```bash
cd ligretto-api
pytest
```

## Local CI Commands (Makefile)
Install dev dependencies before running these targets:
```bash
python -m pip install -e ./ligretto-api[dev]
cd ligretto-frontend && npm install
```

```bash
make format-check
make lint
make typecheck
make test
make build
```

## Docker (Local Development)
```bash
make up
```

This starts:
- API on `http://localhost:8004`
- Frontend on `http://localhost:5173`

## Contributing
1. Fork the repo
2. Create a feature branch
3. Make your changes with tests where relevant
4. Open a PR with a clear description and screenshots for UI changes

## License
See `LICENSE`.
