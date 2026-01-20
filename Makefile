.PHONY: help setup install test clean run-pipeline dbt-run docker-up docker-down deploy

help:
	@echo "DataOps Project - Available Commands"
	@echo "===================================="
	@echo "setup          - Initial project setup"
	@echo "install        - Install dependencies"
	@echo "test           - Run tests"
	@echo "clean          - Clean generated files"
	@echo "run-pipeline   - Execute data pipeline"
	@echo "dbt-run        - Run DBT transformations"
	@echo "dbt-test       - Run DBT tests"
	@echo "docker-up      - Start Docker containers"
	@echo "docker-down    - Stop Docker containers"
	@echo "deploy-aws     - Deploy to AWS"

setup:
	@echo "Setting up project..."
	python -m venv venv
	@echo "Virtual environment created. Activate with: source venv/bin/activate (Linux/Mac) or venv\\Scripts\\activate (Windows)"

install:
	@echo "Installing Python dependencies..."
	pip install --upgrade pip
	pip install -r python/requirements.txt
	@echo "Installing DBT packages..."
	cd dbt && dbt deps

test:
	@echo "Running Python tests..."
	pytest python/tests/ -v
	@echo "Running DBT tests..."
	cd dbt && dbt test

clean:
	@echo "Cleaning generated files..."
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.pyo" -delete
	rm -rf dbt/target dbt/dbt_packages
	rm -rf .pytest_cache
	@echo "Clean complete"

run-pipeline:
	@echo "Running data pipeline..."
	python python/src/setup_database.py
	python python/src/data_pipeline.py

dbt-run:
	@echo "Running DBT transformations..."
	cd dbt && dbt seed && dbt run

dbt-test:
	@echo "Running DBT tests..."
	cd dbt && dbt test

docker-up:
	@echo "Starting Docker containers..."
	docker-compose up -d
	@echo "Containers started. Access Adminer at http://localhost:8081"

docker-down:
	@echo "Stopping Docker containers..."
	docker-compose down

deploy-aws:
	@echo "Deploying to AWS..."
	cd aws && bash deploy.sh dev
