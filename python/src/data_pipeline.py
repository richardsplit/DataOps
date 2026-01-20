#!/usr/bin/env python3
"""
Main data pipeline orchestrator
Handles ETL/ELT processes for the data engineering project
"""

import os
import sys
import time
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import pandas as pd
import duckdb
import boto3
from loguru import logger
from dotenv import load_dotenv
from pydantic import BaseModel, validator

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.append(str(project_root))

from src.data_generators import DataGenerator
from src.aws_handlers import S3Handler, LambdaHandler
from src.data_quality import DataQualityChecker

load_dotenv()


class PipelineConfig(BaseModel):
    """Configuration for data pipeline"""
    
    # Database settings
    duckdb_path: str
    pg_host: Optional[str] = None
    pg_port: Optional[str] = None
    pg_user: Optional[str] = None
    pg_password: Optional[str] = None
    pg_database: Optional[str] = None
    
    # AWS settings
    aws_region: str = "us-east-1"
    s3_bucket: Optional[str] = None
    use_aws: bool = False
    
    # Pipeline settings
    batch_size: int = 1000
    max_retries: int = 3
    generate_sample_data: bool = True
    
    @validator('duckdb_path')
    def validate_duckdb_path(cls, v):
        path = Path(v)
        path.parent.mkdir(parents=True, exist_ok=True)
        return str(path)


class DataPipeline:
    """Main data pipeline orchestrator"""
    
    def __init__(self, config: PipelineConfig):
        self.config = config
        self.logger = logger
        self.duckdb_conn = None
        self.s3_handler = None
        self.lambda_handler = None
        self.data_generator = DataGenerator()
        self.quality_checker = DataQualityChecker()
        
        # Initialize connections
        self._initialize_connections()
    
    def _initialize_connections(self):
        """Initialize database and AWS connections"""
        try:
            # DuckDB connection
            self.duckdb_conn = duckdb.connect(self.config.duckdb_path)
            self.logger.info("Connected to DuckDB")
            
            # AWS connections (if configured)
            if self.config.use_aws and self.config.s3_bucket:
                self.s3_handler = S3Handler(
                    bucket_name=self.config.s3_bucket,
                    region=self.config.aws_region
                )
                self.lambda_handler = LambdaHandler(region=self.config.aws_region)
                self.logger.info("Initialized AWS connections")
                
        except Exception as e:
            self.logger.error(f"Connection initialization failed: {e}")
            raise
    
    def run_full_pipeline(self) -> bool:
        """Execute the complete data pipeline"""
        start_time = time.time()
        self.logger.info("Starting full data pipeline execution")
        
        try:
            # Step 1: Generate sample data (if enabled)
            if self.config.generate_sample_data:
                self._generate_sample_data()
            
            # Step 2: Extract data from sources
            extracted_data = self._extract_data()
            
            # Step 3: Load data into staging
            self._load_staging_data(extracted_data)
            
            # Step 4: Transform data
            self._transform_data()
            
            # Step 5: Load to analytics tables
            self._load_analytics_data()
            
            # Step 6: Run data quality checks
            quality_results = self._run_quality_checks()
            
            # Step 7: Archive data to S3 (if AWS enabled)
            if self.s3_handler:
                self._archive_to_s3()
            
            # Step 8: Update metadata
            self._update_metadata()
            
            duration = time.time() - start_time
            self.logger.success(f"Pipeline completed successfully in {duration:.2f} seconds")
            
            # Log pipeline run
            self._log_pipeline_run("SUCCESS", duration, quality_results)
            
            return True
            
        except Exception as e:
            duration = time.time() - start_time
            self.logger.error(f"Pipeline failed after {duration:.2f} seconds: {e}")
            self._log_pipeline_run("FAILED", duration, {"error": str(e)})
            return False
    
    def _generate_sample_data(self):
        """Generate sample data for demonstration"""
        self.logger.info("Generating sample data...")
        
        # Generate customers
        customers_df = self.data_generator.generate_customers(1000)
        self._save_dataframe_to_duckdb(customers_df, "raw.customers")
        
        # Generate products
        products_df = self.data_generator.generate_products(100)
        self._save_dataframe_to_duckdb(products_df, "raw.products")
        
        # Generate orders
        orders_df = self.data_generator.generate_orders(5000, customers_df, products_df)
        self._save_dataframe_to_duckdb(orders_df, "raw.orders")
        
        self.logger.info("Sample data generation completed")
    
    def _extract_data(self) -> Dict[str, pd.DataFrame]:
        """Extract data from various sources"""
        self.logger.info("Extracting data from sources...")
        
        extracted_data = {}
        
        # Extract from DuckDB raw tables
        tables = ["customers", "orders", "products"]
        for table in tables:
            df = self.duckdb_conn.execute(f"SELECT * FROM raw.{table}").fetchdf()
            extracted_data[table] = df
            self.logger.info(f"Extracted {len(df)} records from {table}")
        
        return extracted_data
    
    def _load_staging_data(self, data: Dict[str, pd.DataFrame]):
        """Load data into staging tables"""
        self.logger.info("Loading data into staging...")
        
        # Load to staging tables
        staging_mappings = {
            "customers": "staging.stg_customers",
        }
        
        for source_table, staging_table in staging_mappings.items():
            if source_table in data:
                self._save_dataframe_to_duckdb(data[source_table], staging_table)
                self.logger.info(f"Loaded {len(data[source_table])} records to {staging_table}")
    
    def _transform_data(self):
        """Apply business transformations"""
        self.logger.info("Applying data transformations...")
        
        # Transform customers - create full name, derive customer status
        self.duckdb_conn.execute("""
            INSERT OR REPLACE INTO analytics.dim_customers (
                customer_key, customer_id, full_name, email, phone, 
                customer_since, is_active, created_at, updated_at
            )
            SELECT 
                ROW_NUMBER() OVER (ORDER BY customer_id) as customer_key,
                customer_id,
                first_name || ' ' || last_name as full_name,
                email,
                phone,
                DATE(created_at) as customer_since,
                TRUE as is_active,
                created_at,
                updated_at
            FROM staging.stg_customers
            WHERE customer_id IS NOT NULL
        """)
        
        # Transform orders - create fact table
        self.duckdb_conn.execute("""
            INSERT OR REPLACE INTO analytics.fact_orders (
                order_key, order_id, customer_key, product_key,
                quantity, unit_price, total_amount, order_date,
                order_timestamp, status, created_at
            )
            SELECT 
                ROW_NUMBER() OVER (ORDER BY o.order_id) as order_key,
                o.order_id,
                dc.customer_key,
                ROW_NUMBER() OVER (ORDER BY p.product_id) as product_key,
                o.quantity,
                o.unit_price,
                o.total_amount,
                DATE(o.order_date) as order_date,
                o.order_date as order_timestamp,
                o.status,
                CURRENT_TIMESTAMP as created_at
            FROM raw.orders o
            LEFT JOIN raw.customers c ON o.customer_id = c.customer_id
            LEFT JOIN analytics.dim_customers dc ON c.customer_id = dc.customer_id
            LEFT JOIN raw.products p ON o.product_id = p.product_id
            WHERE o.order_id IS NOT NULL
        """)
        
        self.logger.info("Data transformations completed")
    
    def _load_analytics_data(self):
        """Load data into final analytics tables"""
        self.logger.info("Loading analytics data...")
        
        # Create daily sales summary
        self.duckdb_conn.execute("""
            CREATE OR REPLACE VIEW analytics.daily_sales AS
            SELECT 
                order_date,
                COUNT(*) as order_count,
                SUM(quantity) as total_quantity,
                SUM(total_amount) as total_revenue,
                AVG(total_amount) as avg_order_value
            FROM analytics.fact_orders
            GROUP BY order_date
            ORDER BY order_date DESC
        """)
        
        # Create customer metrics
        self.duckdb_conn.execute("""
            CREATE OR REPLACE VIEW analytics.customer_metrics AS
            SELECT 
                dc.customer_key,
                dc.customer_id,
                dc.full_name,
                dc.customer_since,
                COUNT(fo.order_key) as total_orders,
                COALESCE(SUM(fo.total_amount), 0) as lifetime_value,
                COALESCE(AVG(fo.total_amount), 0) as avg_order_value,
                MIN(fo.order_date) as first_order_date,
                MAX(fo.order_date) as last_order_date
            FROM analytics.dim_customers dc
            LEFT JOIN analytics.fact_orders fo ON dc.customer_key = fo.customer_key
            GROUP BY dc.customer_key, dc.customer_id, dc.full_name, dc.customer_since
            ORDER BY lifetime_value DESC
        """)
        
        self.logger.info("Analytics data loading completed")
    
    def _run_quality_checks(self) -> Dict:
        """Execute data quality checks"""
        self.logger.info("Running data quality checks...")
        
        results = {}
        
        # Check for null values in key columns
        null_checks = [
            ("analytics.dim_customers", "customer_id", "customer_id should not be null"),
            ("analytics.fact_orders", "order_id", "order_id should not be null"),
            ("analytics.fact_orders", "total_amount", "total_amount should not be null")
        ]
        
        for table, column, description in null_checks:
            result = self.quality_checker.check_nulls(
                self.duckdb_conn, table, column, description
            )
            results[f"{table}.{column}_null_check"] = result
        
        # Check for duplicate records
        duplicate_checks = [
            ("analytics.dim_customers", "customer_id"),
            ("analytics.fact_orders", "order_id")
        ]
        
        for table, column in duplicate_checks:
            result = self.quality_checker.check_duplicates(
                self.duckdb_conn, table, column
            )
            results[f"{table}.{column}_duplicate_check"] = result
        
        # Check data freshness
        freshness_result = self.quality_checker.check_freshness(
            self.duckdb_conn, "analytics.fact_orders", "order_timestamp", days=7
        )
        results["freshness_check"] = freshness_result
        
        self.logger.info(f"Data quality checks completed: {len(results)} checks")
        return results
    
    def _archive_to_s3(self):
        """Archive data to S3"""
        if not self.s3_handler:
            return
            
        self.logger.info("Archiving data to S3...")
        
        # Export analytics tables to Parquet and upload to S3
        tables_to_archive = [
            "analytics.dim_customers",
            "analytics.fact_orders"
        ]
        
        for table in tables_to_archive:
            # Export to Parquet
            parquet_path = f"/tmp/{table.replace('.', '_')}.parquet"
            df = self.duckdb_conn.execute(f"SELECT * FROM {table}").fetchdf()
            df.to_parquet(parquet_path)
            
            # Upload to S3
            s3_key = f"analytics/{datetime.now().strftime('%Y/%m/%d')}/{table.replace('.', '_')}.parquet"
            self.s3_handler.upload_file(parquet_path, s3_key)
            
            # Clean up local file
            os.remove(parquet_path)
            
            self.logger.info(f"Archived {table} to S3: {s3_key}")
    
    def _update_metadata(self):
        """Update pipeline metadata"""
        self.logger.info("Updating metadata...")
        
        # Record table statistics
        tables = ["analytics.dim_customers", "analytics.fact_orders"]
        
        for table in tables:
            stats = self.duckdb_conn.execute(f"""
                SELECT 
                    COUNT(*) as row_count,
                    COUNT(DISTINCT *) as unique_rows,
                    MIN(created_at) as min_created_at,
                    MAX(created_at) as max_created_at
                FROM {table}
            """).fetchone()
            
            self.logger.info(f"{table} stats: {stats[0]} rows")
    
    def _log_pipeline_run(self, status: str, duration: float, metadata: Dict):
        """Log pipeline execution details"""
        if not self.duckdb_conn:
            return
            
        try:
            # Create pipeline_runs table if not exists
            self.duckdb_conn.execute("""
                CREATE TABLE IF NOT EXISTS logs.pipeline_runs (
                    run_id INTEGER PRIMARY KEY,
                    pipeline_name VARCHAR,
                    status VARCHAR,
                    start_time TIMESTAMP,
                    end_time TIMESTAMP,
                    duration_seconds FLOAT,
                    metadata JSON,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Insert run record
            self.duckdb_conn.execute("""
                INSERT INTO logs.pipeline_runs 
                (pipeline_name, status, start_time, end_time, duration_seconds, metadata)
                VALUES (?, ?, ?, ?, ?, ?)
            """, [
                "main_data_pipeline",
                status,
                datetime.now() - timedelta(seconds=duration),
                datetime.now(),
                duration,
                str(metadata)
            ])
            
        except Exception as e:
            self.logger.error(f"Failed to log pipeline run: {e}")
    
    def _save_dataframe_to_duckdb(self, df: pd.DataFrame, table_name: str):
        """Save DataFrame to DuckDB table"""
        self.duckdb_conn.execute(f"INSERT OR REPLACE INTO {table_name} SELECT * FROM df")
    
    def close(self):
        """Close connections"""
        if self.duckdb_conn:
            self.duckdb_conn.close()
        self.logger.info("Pipeline connections closed")


def main():
    """Main execution function"""
    logger.add("logs/pipeline.log", rotation="10 MB", level="INFO")
    
    # Load configuration
    config = PipelineConfig(
        duckdb_path=str(project_root / "data" / "analytics.duckdb"),
        use_aws=bool(os.getenv("AWS_S3_BUCKET")),
        s3_bucket=os.getenv("AWS_S3_BUCKET"),
        aws_region=os.getenv("AWS_REGION", "us-east-1"),
        generate_sample_data=os.getenv("GENERATE_SAMPLE_DATA", "true").lower() == "true"
    )
    
    # Run pipeline
    pipeline = DataPipeline(config)
    
    try:
        success = pipeline.run_full_pipeline()
        if success:
            logger.success("Data pipeline completed successfully!")
            sys.exit(0)
        else:
            logger.error("Data pipeline failed!")
            sys.exit(1)
    except KeyboardInterrupt:
        logger.warning("Pipeline interrupted by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        sys.exit(1)
    finally:
        pipeline.close()


if __name__ == "__main__":
    main()
