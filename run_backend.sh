#!/bin/bash
# Script to run the backend server

cd "$(dirname "$0")"
export PYTHONPATH="${PYTHONPATH}:$(pwd)"

if [ -f ".env" ]; then
  set -a
  . ./.env
  set +a
fi

uvicorn backend.app:app --reload --host 0.0.0.0 --port 8000

