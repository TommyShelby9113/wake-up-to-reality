#!/bin/bash
echo "Starting build process for SI-Medical-AI on Render..."

# نصب requirements
pip install --upgrade pip
pip install -r requirements.txt

# ایجاد پوشه‌های لازم
mkdir -p app/static/uploads
mkdir -p app/static/reports
mkdir -p logs
mkdir -p model

echo "Build completed successfully!"