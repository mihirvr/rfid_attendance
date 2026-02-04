#!/bin/bash
echo "Starting NFC Attendance System..."
echo ""
echo "Installing Python dependencies..."
pip install -r requirements.txt

echo ""
echo "Starting Flask server..."
echo "Open your browser to http://localhost:5000"
echo "Press Ctrl+C to stop the server"
echo ""

python app.py