#!/bin/bash

# Sloka Course Management System - Start Script

echo "🚀 Starting Sloka Course Management System..."

# Check if .env file exists
if [ ! -f .env ]; then
    echo "❌ Error: .env file not found!"
    echo "Please create a .env file with your database credentials."
    exit 1
fi

# Check and install dependencies if needed
echo "📦 Checking Python dependencies..."
if ! python3 -c "import psycopg2" 2>/dev/null; then
    echo "Installing required Python packages..."
    pip3 install -r requirements.txt
    if [ $? -ne 0 ]; then
        echo "❌ Failed to install dependencies!"
        exit 1
    fi
fi

# Check if already running
if [ -f app.pid ]; then
    PID=$(cat app.pid)
    if ps -p $PID > /dev/null 2>&1; then
        echo "⚠️  Application is already running (PID: $PID)"
        echo "Use ./stop.sh to stop it first."
        exit 1
    else
        # PID file exists but process is not running, clean it up
        rm app.pid
    fi
fi

# Create uploads directory if it doesn't exist
mkdir -p uploads

# Load environment variables from .env file
echo "🔧 Loading environment variables..."
export $(grep -v '^#' .env | xargs)

# Initialize database if needed
echo "📦 Checking database..."
python3 -m backend.database

if [ $? -ne 0 ]; then
    echo "❌ Database initialization failed!"
    exit 1
fi

# Start the Flask application
echo "🌐 Starting Flask application..."
export FLASK_APP=backend.app
export FLASK_ENV=development

# Use port 5001 to avoid conflict with macOS AirPlay Receiver
PORT=5001

# Start Flask in the background
nohup python3 -m flask run --host=0.0.0.0 --port=$PORT > app.log 2>&1 &

# Save the PID
echo $! > app.pid

# Wait a moment for the server to start
sleep 2

# Check if it's running
if ps -p $(cat app.pid) > /dev/null 2>&1; then
    echo "✅ Application started successfully!"
    echo "   PID: $(cat app.pid)"
    echo "   URL: http://localhost:$PORT"
    echo "   Logs: tail -f app.log"
    echo ""
    echo "👨‍💼 Admin Login:"
    echo "   Email: admin@saikalpataru.com"
    echo "   Password: admin!123"
    echo ""
    echo "Use ./stop.sh to stop the application."
else
    echo "❌ Failed to start application. Check app.log for errors."
    cat app.log
    rm app.pid
    exit 1
fi
