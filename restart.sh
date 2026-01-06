#!/bin/bash

# Sloka Course Management System - Restart Script

echo "🔄 Restarting Sloka Course Management System..."
echo ""

# Stop the application
./stop.sh

# Wait a moment
sleep 2

# Start the application
./start.sh
