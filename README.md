# DataOps Analytics Platform

Modern data pipeline implementation using DBT, DuckDB/PostgreSQL, Python, and AWS.

## Project Overview

End-to-end data platform for analytics workloads:
- Data ingestion via Python scripts
- SQL transformations with DBT
- DuckDB for local analytics, PostgreSQL for production
- AWS infrastructure deployment
- Containerized development environment

## Project Structure

```
dataops-project/
├── dbt/                    # DBT project
│   ├── models/            # SQL transformation models
│   ├── seeds/             # Raw data files
│   ├── tests/             # Data quality tests
│   └── macros/            # Reusable SQL functions
├── python/                # Python data processing
│   ├── src/               # Source code
│   ├── tests/             # Unit tests
│   └── requirements.txt   # Dependencies
├── sql/                   # Raw SQL scripts
├── aws/                   # AWS infrastructure
│   ├── cloudformation/    # CFN templates
│   └── lambda/            # Lambda functions
├── airflow/               # DAG definitions
├── docker/                # Container configurations
└── docs/                  # Documentation
```

## Getting Started

### Prerequisites
- Python 3.9+
- Docker
- AWS CLI configured
- Git

### Local Development Setup

1. **Clone and setup environment**
```bash
git clone https://github.com/richardsplit/DataOps.git
cd DataOps
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r python/requirements.txt
```

2. **Start DuckDB database**
```bash
python python/src/setup_database.py
```

3. **Run DBT transformations**
```bash
cd dbt
dbt deps
dbt seed
dbt run
dbt test
```

4. **Run Python data pipeline**
```bash
python python/src/data_pipeline.py
```

### Docker Setup
```bash
docker-compose up -d
```

## Data Models

### Core Entities
- **Customers**: Customer master data
- **Orders**: Transaction records
- **Products**: Product catalog
- **Analytics**: Aggregated metrics

### DBT Models
- `stg_customers`: Raw customer staging
- `stg_orders`: Raw order staging
- `dim_customers`: Customer dimension
- `fact_orders`: Order fact table
- `mart_daily_sales`: Daily sales analytics

## Technology Stack

| Component | Technology | Purpose |
|-----------|------------|---------|
| **Data Warehouse** | DuckDB/PostgreSQL | Analytics storage |
| **Transformation** | DBT | SQL-based data modeling |
| **Processing** | Python | ETL/ELT pipelines |
| **Orchestration** | Airflow | Pipeline scheduling |
| **Infrastructure** | AWS CloudFormation | IaC deployment |
| **Containerization** | Docker | Environment consistency |
| **Version Control** | Git + GitHub | Code management |

## AWS Deployment

The AWS deployment includes:
- **S3**: Data lake storage
- **Lambda**: Serverless data processing
- **RDS**: PostgreSQL database
- **Glue**: ETL job orchestration
- **CloudWatch**: Monitoring and logging

## Testing

### DBT Tests
```bash
cd dbt
dbt test
```

### Python Tests
```bash
cd python
pytest tests/ -v
```

## Monitoring

- **Data Quality**: DBT tests + Great Expectations
- **Pipeline Health**: Airflow monitoring
- **Infrastructure**: CloudWatch metrics
- **Performance**: DuckDB query optimization

## Security

- **IAM Roles**: Least privilege access
- **Encryption**: Data at rest and in transit
- **Secrets Management**: AWS Secrets Manager
- **Network Security**: VPC configuration

## Documentation

- [DBT Documentation](docs/dbt.md)
- [Python API Reference](docs/python.md)
- [AWS Deployment Guide](docs/aws.md)
- [Data Model Diagram](docs/data-model.md)

## Contributing

1. Fork the repository
2. Create feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open Pull Request

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Author

Richard Georgiev
