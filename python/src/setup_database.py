#!/usr/bin/env python3

import os
import sys
from pathlib import Path
import duckdb
import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
from loguru import logger
from dotenv import load_dotenv

project_root = Path(__file__).parent.parent.parent
sys.path.append(str(project_root))

load_dotenv()

class DatabaseSetup:
    
    def __init__(self):
        self.duckdb_path = project_root / "data" / "analytics.duckdb"
        self.pg_host = os.getenv("PG_HOST", "localhost")
        self.pg_port = os.getenv("PG_PORT", "5432")
        self.pg_user = os.getenv("PG_USER", "postgres")
        self.pg_password = os.getenv("PG_PASSWORD", "password")
        self.pg_database = os.getenv("PG_DATABASE", "dataops")
        self.duckdb_path.parent.mkdir(parents=True, exist_ok=True)
    
    def setup_duckdb(self):
        logger.info("Setting up DuckDB database...")
        
        try:
            conn = duckdb.connect(str(self.duckdb_path))
            
            conn.execute("INSTALL httpfs;")
            conn.execute("LOAD httpfs;")
            conn.execute("INSTALL parquet;")
            conn.execute("LOAD parquet;")
            schemas = ["raw", "staging", "analytics", "logs"]
            for schema in schemas:
                conn.execute(f"CREATE SCHEMA IF NOT EXISTS {schema};")
                logger.info(f"Created schema: {schema}")
            
            self._create_duckdb_tables(conn)
            
            conn.close()
            logger.success("DuckDB setup completed successfully")
            
        except Exception as e:
            logger.error(f"DuckDB setup failed: {e}")
            raise
    
    def setup_postgresql(self):
        logger.info("Setting up PostgreSQL database...")
        
        try:
            conn = psycopg2.connect(
                host=self.pg_host,
                port=self.pg_port,
                user=self.pg_user,
                password=self.pg_password
            )
            conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
            
            with conn.cursor() as cursor:
                cursor.execute(f"SELECT 1 FROM pg_database WHERE datname = '{self.pg_database}'")
                if not cursor.fetchone():
                    cursor.execute(f"CREATE DATABASE {self.pg_database};")
                    logger.info(f"Created database: {self.pg_database}")
            
            conn.close()
            
            conn = psycopg2.connect(
                host=self.pg_host,
                port=self.pg_port,
                user=self.pg_user,
                password=self.pg_password,
                database=self.pg_database
            )
            
            with conn.cursor() as cursor:
                schemas = ["operations", "metadata", "audit"]
                for schema in schemas:
                    cursor.execute(f"CREATE SCHEMA IF NOT EXISTS {schema};")
                    logger.info(f"Created schema: {schema}")
                
                self._create_postgresql_tables(cursor)
            
            conn.commit()
            conn.close()
            logger.success("PostgreSQL setup completed successfully")
            
        except Exception as e:
            logger.error(f"PostgreSQL setup failed: {e}")
            raise
    
    def _create_duckdb_tables(self, conn):
        tables = {
            "raw.customers": """
                CREATE TABLE IF NOT EXISTS raw.customers (
                    customer_id INTEGER PRIMARY KEY,
                    first_name VARCHAR,
                    last_name VARCHAR,
                    email VARCHAR UNIQUE,
                    phone VARCHAR,
                    created_at TIMESTAMP,
                    updated_at TIMESTAMP
                );
            """,
            "raw.orders": """
                CREATE TABLE IF NOT EXISTS raw.orders (
                    order_id INTEGER PRIMARY KEY,
                    customer_id INTEGER,
                    product_id INTEGER,
                    quantity INTEGER,
                    unit_price DECIMAL(10,2),
                    total_amount DECIMAL(10,2),
                    order_date TIMESTAMP,
                    status VARCHAR
                );
            """,
            "raw.products": """
                CREATE TABLE IF NOT EXISTS raw.products (
                    product_id INTEGER PRIMARY KEY,
                    product_name VARCHAR,
                    category VARCHAR,
                    price DECIMAL(10,2),
                    created_at TIMESTAMP
                );
            """,
            "staging.stg_customers": """
                CREATE TABLE IF NOT EXISTS staging.stg_customers (
                    customer_id INTEGER,
                    first_name VARCHAR,
                    last_name VARCHAR,
                    email VARCHAR,
                    phone VARCHAR,
                    created_at TIMESTAMP,
                    updated_at TIMESTAMP,
                    processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """,
            "analytics.dim_customers": """
                CREATE TABLE IF NOT EXISTS analytics.dim_customers (
                    customer_key INTEGER PRIMARY KEY,
                    customer_id INTEGER UNIQUE,
                    full_name VARCHAR,
                    email VARCHAR,
                    phone VARCHAR,
                    customer_since DATE,
                    is_active BOOLEAN DEFAULT TRUE,
                    created_at TIMESTAMP,
                    updated_at TIMESTAMP
                );
            """,
            "analytics.fact_orders": """
                CREATE TABLE IF NOT EXISTS analytics.fact_orders (
                    order_key INTEGER PRIMARY KEY,
                    order_id INTEGER UNIQUE,
                    customer_key INTEGER,
                    product_key INTEGER,
                    quantity INTEGER,
                    unit_price DECIMAL(10,2),
                    total_amount DECIMAL(10,2),
                    order_date DATE,
                    order_timestamp TIMESTAMP,
                    status VARCHAR,
                    created_at TIMESTAMP
                );
            """
        }
        
        for table_name, sql in tables.items():
            conn.execute(sql)
            logger.info(f"Created DuckDB table: {table_name}")
    
    def _create_postgresql_tables(self, cursor):
        tables = {
            "operations.job_runs": """
                CREATE TABLE IF NOT EXISTS operations.job_runs (
                    run_id SERIAL PRIMARY KEY,
                    job_name VARCHAR NOT NULL,
                    job_type VARCHAR NOT NULL,
                    status VARCHAR NOT NULL,
                    start_time TIMESTAMP,
                    end_time TIMESTAMP,
                    duration_seconds INTEGER,
                    records_processed INTEGER,
                    error_message TEXT,
                    metadata JSONB,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """,
            "operations.data_quality": """
                CREATE TABLE IF NOT EXISTS operations.data_quality (
                    check_id SERIAL PRIMARY KEY,
                    table_name VARCHAR NOT NULL,
                    check_name VARCHAR NOT NULL,
                    status VARCHAR NOT NULL,
                    expected_value VARCHAR,
                    actual_value VARCHAR,
                    threshold_value VARCHAR,
                    check_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    details JSONB
                );
            """,
            "metadata.schemas": """
                CREATE TABLE IF NOT EXISTS metadata.schemas (
                    schema_id SERIAL PRIMARY KEY,
                    schema_name VARCHAR UNIQUE NOT NULL,
                    schema_version VARCHAR,
                    description TEXT,
                    columns JSONB,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """,
            "audit.data_lineage": """
                CREATE TABLE IF NOT EXISTS audit.data_lineage (
                    lineage_id SERIAL PRIMARY KEY,
                    source_table VARCHAR NOT NULL,
                    target_table VARCHAR NOT NULL,
                    transformation_type VARCHAR,
                    job_name VARCHAR,
                    run_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    records_count INTEGER,
                    metadata JSONB
                );
            """
        }
        
        for table_name, sql in tables.items():
            cursor.execute(sql)
            logger.info(f"Created PostgreSQL table: {table_name}")
    
    def validate_setup(self):
        logger.info("Validating database setup...")
        
        try:
            conn = duckdb.connect(str(self.duckdb_path))
            result = conn.execute("SHOW TABLES;").fetchall()
            duckdb_tables = [row[0] for row in result]
            conn.close()
            logger.info(f"DuckDB tables found: {len(duckdb_tables)}")
        except Exception as e:
            logger.error(f"DuckDB validation failed: {e}")
            return False
        
        try:
            conn = psycopg2.connect(
                host=self.pg_host,
                port=self.pg_port,
                user=self.pg_user,
                password=self.pg_password,
                database=self.pg_database
            )
            with conn.cursor() as cursor:
                cursor.execute("""
                    SELECT table_schema, table_name 
                    FROM information_schema.tables 
                    WHERE table_schema IN ('operations', 'metadata', 'audit');
                """)
                pg_tables = cursor.fetchall()
            conn.close()
            logger.info(f"PostgreSQL tables found: {len(pg_tables)}")
        except Exception as e:
            logger.error(f"PostgreSQL validation failed: {e}")
            return False
        
        logger.success("Database setup validation completed")
        return True


def main():
    logger.add("logs/setup.log", rotation="10 MB", level="INFO")
    logger.info("Starting database setup...")
    
    setup = DatabaseSetup()
    
    try:
        setup.setup_duckdb()
        
        if os.getenv("SKIP_POSTGRES", "false").lower() != "true":
            setup.setup_postgresql()
        else:
            logger.info("Skipping PostgreSQL setup (SKIP_POSTGRES=true)")
        
        if setup.validate_setup():
            logger.success("Database setup completed successfully!")
        else:
            logger.error("Database setup validation failed!")
            sys.exit(1)
            
    except Exception as e:
        logger.error(f"Setup failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
