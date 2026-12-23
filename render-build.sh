#!/usr/bin/env bash
set -o errexit

# --- Frontend ---
cd frontend
npm install
npm run build
cd ..

# Move built frontend into backend/static so FastAPI can serve it
rm -rf backend/static
mv frontend/dist backend/static

# --- Backend ---
cd backend
pip install -r requirements.txt
