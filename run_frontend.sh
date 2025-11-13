#!/bin/bash
# Script to run the frontend server

cd "$(dirname "$0")"
streamlit run frontend/app.py --server.headless true

