#!/bin/bash

# Career & Doc Copilot - Run Script
# Usage: ./run.sh [streamlit|api|all]

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Load environment variables
if [ -f .env ]; then
    export $(cat .env | grep -v '^#' | xargs)
fi

# Default port
API_PORT="${API_PORT:-8601}"

show_usage() {
    echo "Usage: $0 [streamlit|api|all]"
    echo ""
    echo "Options:"
    echo "  streamlit  - Run Streamlit web UI (default)"
    echo "  api        - Run FastAPI server"
    echo "  all        - Run both Streamlit and API in parallel"
    exit 1
}

run_streamlit() {
    echo "Starting Streamlit on port 8501..."
    streamlit run app.py --server.port 8501
}

run_api() {
    echo "Starting FastAPI on port $API_PORT..."
    uvicorn api:app --host 0.0.0.0 --port "$API_PORT"
}

case "${1:-streamlit}" in
    streamlit)
        run_streamlit
        ;;
    api)
        run_api
        ;;
    all)
        echo "Starting both Streamlit and API..."
        run_api &
        API_PID=$!
        sleep 2
        run_streamlit
        kill $API_PID 2>/dev/null || true
        ;;
    *)
        show_usage
        ;;
esac
