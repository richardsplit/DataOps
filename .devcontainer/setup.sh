#!/bin/bash
set -e

echo "Setting up DataOps development environment..."

# Install Python dependencies
echo "Installing Python dependencies..."
pip install --upgrade pip
pip install -r python/requirements.txt

# Install DBT dependencies
echo "Installing DBT packages..."
cd dbt
dbt deps
cd ..

# Create necessary directories
echo "Creating project directories..."
mkdir -p data/raw data/processed data/archive logs

# Set up pre-commit hooks
echo "Setting up git hooks..."
git config --global core.autocrlf input

# Initialize DuckDB database
echo "Initializing DuckDB database..."
python python/src/setup_database.py || echo "Database setup will be completed manually"

echo "Development environment setup complete!"
echo "Run 'dbt run' to execute transformations"
echo "Run 'python python/src/data_pipeline.py' to execute the data pipeline"
