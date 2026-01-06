#!/bin/bash

# Sloka Course Management System - Stop Script

echo "🛑 Stopping Sloka Course Management System..."

# Check if PID file exists
if [ ! -f app.pid ]; then
    echo "⚠️  No PID file found. Application may not be running."

    # Try to find and kill any Flask processes
    FLASK_PIDS=$(pgrep -f "flask run")
    if [ ! -z "$FLASK_PIDS" ]; then
        echo "Found Flask processes: $FLASK_PIDS"
        echo "Killing Flask processes..."
        kill $FLASK_PIDS
        sleep 1
        echo "✅ Flask processes stopped."
    else
        echo "No Flask processes found."
    fi
    exit 0
fi

# Read PID from file
PID=$(cat app.pid)

# Check if process is running
if ps -p $PID > /dev/null 2>&1; then
    echo "Stopping application (PID: $PID)..."
    kill $PID

    # Wait for process to stop
    for i in {1..10}; do
        if ! ps -p $PID > /dev/null 2>&1; then
            break
        fi
        sleep 1
    done

    # Force kill if still running
    if ps -p $PID > /dev/null 2>&1; then
        echo "Process still running, force killing..."
        kill -9 $PID
        sleep 1
    fi

    if ! ps -p $PID > /dev/null 2>&1; then
        echo "✅ Application stopped successfully."
        rm app.pid
    else
        echo "❌ Failed to stop application."
        exit 1
    fi
else
    echo "⚠️  Process (PID: $PID) is not running."
    rm app.pid
fi

# Clean up any other Flask processes
FLASK_PIDS=$(pgrep -f "flask run")
if [ ! -z "$FLASK_PIDS" ]; then
    echo "Cleaning up remaining Flask processes..."
    kill $FLASK_PIDS 2>/dev/null
fi

echo "Application stopped."
