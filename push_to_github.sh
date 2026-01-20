#!/bin/bash

echo "Initializing git repository and pushing to GitHub..."

# Initialize git
git init

# Configure git
git config user.name "Richard Georgiev"
git config user.email "richard.georgiev@example.com"

# Add all files
git add .

# Create initial commit
git commit -m "Initial commit: DataOps analytics platform

- DBT models for data transformation
- Python pipeline for data processing
- DuckDB and PostgreSQL support
- AWS infrastructure templates
- Docker and GitHub Codespaces configuration
- Comprehensive testing setup"

# Add remote repository
git remote add origin https://github.com/richardsplit/DataOps.git

# Push to GitHub
git branch -M main
git push -u origin main

echo "Successfully pushed to GitHub!"
