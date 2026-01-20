@echo off
echo Initializing git repository and pushing to GitHub...

git init

git config user.name "Richard Georgiev"
git config user.email "richard.georgiev@example.com"

git add .

git commit -m "Initial commit: DataOps analytics platform - DBT models for data transformation - Python pipeline for data processing - DuckDB and PostgreSQL support - AWS infrastructure templates - Docker and GitHub Codespaces configuration - Comprehensive testing setup"

git remote add origin https://github.com/richardsplit/DataOps.git

git branch -M main
git push -u origin main

echo Successfully pushed to GitHub!
pause
