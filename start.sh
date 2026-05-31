#!/usr/bin/env bash
set -e

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND="$ROOT/backend"
FRONTEND="$ROOT/frontend"

# ── Setup backend .env ──────────────────────────────────────────────────────
if [ ! -f "$BACKEND/.env" ]; then
  echo "📋 Creating backend/.env from .env.example..."
  cp "$BACKEND/.env.example" "$BACKEND/.env"
  # Auto-generate an encryption key
  FERNET_KEY=$(python3 -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())" 2>/dev/null || echo "")
  if [ -n "$FERNET_KEY" ]; then
    sed -i "s|your-fernet-encryption-key-here|$FERNET_KEY|" "$BACKEND/.env"
    echo "✅ Generated Fernet encryption key"
  fi
fi

# ── Install backend dependencies ────────────────────────────────────────────
if [ ! -d "$BACKEND/venv" ]; then
  echo "🐍 Creating Python virtual environment..."
  python3 -m venv "$BACKEND/venv"
fi

echo "📦 Installing backend dependencies..."
"$BACKEND/venv/bin/pip" install -q --upgrade pip
"$BACKEND/venv/bin/pip" install -q -r "$BACKEND/requirements.txt"

# ── Install frontend dependencies ───────────────────────────────────────────
echo "📦 Installing frontend dependencies..."
cd "$FRONTEND" && npm install --silent

# ── Start services ──────────────────────────────────────────────────────────
echo ""
echo "🚀 Starting services..."
echo "   Backend  → http://localhost:8000"
echo "   Frontend → http://localhost:5173"
echo "   API Docs → http://localhost:8000/docs"
echo ""

# Start backend
cd "$BACKEND"
"$BACKEND/venv/bin/uvicorn" app.main:app --host 0.0.0.0 --port 8000 --reload &
BACKEND_PID=$!

# Start frontend
cd "$FRONTEND"
npm run dev &
FRONTEND_PID=$!

echo "✅ Both services running. Press Ctrl+C to stop."

trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; echo 'Stopped.'" EXIT
wait
