# Institutional Memory Agent

An AI-powered institutional knowledge platform for engineering teams. Connect your GitHub, Jira, Slack, and internal runbooks — then ask questions about your project history with cited answers.

## Quick Start (Local Dev)

```bash
# 1. Start MongoDB locally
mongod --dbpath ./data/db

# 2. Run both services
chmod +x start.sh
./start.sh
```

- **Frontend**: http://localhost:5173
- **Backend API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs

## Docker (Production)

```bash
cp backend/.env.example backend/.env
# Edit backend/.env — set ENCRYPTION_KEY, JWT_SECRET

docker compose up --build
```

- **Frontend**: http://localhost:3000
- **Backend**: http://localhost:8000

## Project Structure

```
DSPY 2/
├── backend/          # FastAPI + DSPy + ChromaDB
│   ├── app/
│   │   ├── auth/         # JWT + bcrypt
│   │   ├── routes/       # API endpoints
│   │   ├── services/     # Business logic
│   │   ├── integrations/ # GitHub, Jira, Slack clients
│   │   ├── dspy_agent/   # DSPy ReAct agent
│   │   ├── vectorstore/  # ChromaDB + embeddings
│   │   └── utils/        # Encryption, text extraction
│   └── requirements.txt
├── frontend/         # React + TypeScript + Tailwind
│   └── src/
│       ├── pages/    # Login, Dashboard, Projects, Assistant, Settings
│       └── components/
├── docker-compose.yml
└── start.sh
```

## Features

- **Auth**: JWT, bcrypt password hashing
- **Projects**: Multi-project with full isolation
- **Integrations**: GitHub (PRs, commits, issues), Jira (tickets, comments), Slack (messages, threads)
- **Runbooks**: Upload PDF, DOCX, TXT, Markdown
- **Indexing**: Full pipeline → ChromaDB vector store with `sentence-transformers`
- **AI Query**: DSPy multi-step reasoning → answer + citations + confidence score
- **LLM Providers**: OpenAI, Anthropic, Groq, Ollama
- **Security**: Fernet encryption for all secrets, ownership validation on every API call

## Environment Variables (backend/.env)

| Variable | Description |
|----------|-------------|
| `MONGO_URI` | MongoDB connection string |
| `JWT_SECRET` | Secret for JWT signing |
| `ENCRYPTION_KEY` | Fernet key for encrypting API tokens |
| `CHROMA_PERSIST_DIR` | ChromaDB storage path |
| `UPLOAD_DIR` | Runbook upload directory |
