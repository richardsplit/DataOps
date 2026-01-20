# Setup Instructions

## Quick Start

### 1. Clone Repository
```bash
git clone https://github.com/richardsplit/DataOps.git
cd DataOps
```

### 2. Environment Setup
```bash
cp .env.example .env
# Edit .env with your configuration
```

### 3. Install Dependencies
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r python/requirements.txt
```

### 4. Initialize Database
```bash
python python/src/setup_database.py
```

### 5. Run DBT
```bash
cd dbt
dbt deps
dbt seed
dbt run
dbt test
```

### 6. Execute Pipeline
```bash
python python/src/data_pipeline.py
```

## Docker Setup

```bash
docker-compose up -d
```

Access Adminer at http://localhost:8081

## AWS Deployment

```bash
cd aws
bash deploy.sh dev
```

## GitHub Codespaces

Click "Code" > "Open with Codespaces" in GitHub. The environment will auto-configure.
