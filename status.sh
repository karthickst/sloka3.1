#!/bin/bash

# Sloka Course Management System - Status Script

echo "📊 Sloka Course Management System - Status"
echo "=========================================="

# Check if PID file exists
if [ -f app.pid ]; then
    PID=$(cat app.pid)

    # Check if process is running
    if ps -p $PID > /dev/null 2>&1; then
        echo "✅ Status: RUNNING"
        echo "   PID: $PID"
        echo "   URL: http://localhost:5001"
        echo ""

        # Show recent logs
        if [ -f app.log ]; then
            echo "📝 Recent logs (last 10 lines):"
            echo "----------------------------------------"
            tail -n 10 app.log
        fi
    else
        echo "❌ Status: STOPPED"
        echo "   PID file exists but process is not running"
        echo "   Cleaning up stale PID file..."
        rm app.pid
    fi
else
    # Check for any Flask processes
    FLASK_PIDS=$(pgrep -f "flask run")
    if [ ! -z "$FLASK_PIDS" ]; then
        echo "⚠️  Status: UNKNOWN"
        echo "   No PID file found, but Flask processes detected: $FLASK_PIDS"
    else
        echo "❌ Status: STOPPED"
        echo "   No PID file found"
        echo "   Use ./start.sh to start the application"
    fi
fi

echo ""
echo "Commands:"
echo "  ./start.sh   - Start the application"
echo "  ./stop.sh    - Stop the application"
echo "  ./restart.sh - Restart the application"
echo "  ./status.sh  - Show this status"
