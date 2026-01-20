#!/usr/bin/env python3
"""
Data quality validation framework
Provides comprehensive data quality checks and reporting
"""

import pandas as pd
from typing import Dict, List, Tuple, Optional, Any
from datetime import datetime, timedelta
from dataclasses import dataclass
from enum import Enum
import duckdb
from loguru import logger


class CheckStatus(Enum):
    """Data quality check status"""
    PASSED = "PASSED"
    FAILED = "FAILED"
    WARNING = "WARNING"
    SKIPPED = "SKIPPED"


@dataclass
class QualityCheckResult:
    """Result of a data quality check"""
    check_name: str
    status: CheckStatus
    description: str
    expected_value: Any
    actual_value: Any
    threshold: Optional[float] = None
    details: Optional[Dict] = None
    timestamp: datetime = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now()


class DataQualityChecker:
    """Comprehensive data quality validation framework"""
    
    def __init__(self):
        self.check_results = []
        self.logger = logger
    
    def check_nulls(self, conn: duckdb.DuckDBPyConnection, table: str, 
                   column: str, description: str, threshold: float = 0.0) -> QualityCheckResult:
        """Check for null values in a column"""
        try:
            query = f"""
                SELECT 
                    COUNT(*) as total_rows,
                    COUNT({column}) as non_null_rows,
                    COUNT(*) - COUNT({column}) as null_count,
                    (COUNT(*) - COUNT({column})) * 100.0 / COUNT(*) as null_percentage
                FROM {table}
            """
            
            result = conn.execute(query).fetchone()
            total_rows, non_null_rows, null_count, null_percentage = result
            
            status = CheckStatus.PASSED if null_percentage <= threshold else CheckStatus.FAILED
            
            check_result = QualityCheckResult(
                check_name=f"null_check_{table}_{column}",
                status=status,
                description=description,
                expected_value=f"Null percentage <= {threshold}%",
                actual_value=f"{null_percentage:.2f}%",
                threshold=threshold,
                details={
                    "total_rows": total_rows,
                    "null_count": null_count,
                    "non_null_rows": non_null_rows
                }
            )
            
            self.check_results.append(check_result)
            self.logger.info(f"Null check {table}.{column}: {status.value}")
            
            return check_result
            
        except Exception as e:
            self.logger.error(f"Null check failed for {table}.{column}: {e}")
            return QualityCheckResult(
                check_name=f"null_check_{table}_{column}",
                status=CheckStatus.FAILED,
                description=description,
                expected_value="No errors",
                actual_value=f"Error: {str(e)}"
            )
    
    def check_duplicates(self, conn: duckdb.DuckDBPyConnection, table: str, 
                        columns: List[str]) -> QualityCheckResult:
        """Check for duplicate records based on specified columns"""
        try:
            columns_str = ", ".join(columns)
            query = f"""
                SELECT 
                    COUNT(*) as total_rows,
                    COUNT(DISTINCT ({columns_str})) as unique_rows,
                    COUNT(*) - COUNT(DISTINCT ({columns_str})) as duplicate_count
                FROM {table}
            """
            
            result = conn.execute(query).fetchone()
            total_rows, unique_rows, duplicate_count = result
            
            status = CheckStatus.PASSED if duplicate_count == 0 else CheckStatus.WARNING
            
            check_result = QualityCheckResult(
                check_name=f"duplicate_check_{table}_{'_'.join(columns)}",
                status=status,
                description=f"Duplicate check for {table} on {', '.join(columns)}",
                expected_value="0 duplicates",
                actual_value=f"{duplicate_count} duplicates",
                details={
                    "total_rows": total_rows,
                    "unique_rows": unique_rows,
                    "duplicate_percentage": (duplicate_count / total_rows * 100) if total_rows > 0 else 0
                }
            )
            
            self.check_results.append(check_result)
            self.logger.info(f"Duplicate check {table}: {status.value}")
            
            return check_result
            
        except Exception as e:
            self.logger.error(f"Duplicate check failed for {table}: {e}")
            return QualityCheckResult(
                check_name=f"duplicate_check_{table}",
                status=CheckStatus.FAILED,
                description=f"Duplicate check for {table}",
                expected_value="No errors",
                actual_value=f"Error: {str(e)}"
            )
    
    def check_data_freshness(self, conn: duckdb.DuckDBPyConnection, table: str, 
                           timestamp_column: str, max_age_days: int = 7) -> QualityCheckResult:
        """Check if data is fresh (not too old)"""
        try:
            query = f"""
                SELECT 
                    MAX({timestamp_column}) as latest_timestamp,
                    MIN({timestamp_column}) as earliest_timestamp,
                    CURRENT_DATE - DATE(MAX({timestamp_column})) as days_since_latest
                FROM {table}
                WHERE {timestamp_column} IS NOT NULL
            """
            
            result = conn.execute(query).fetchone()
            latest_timestamp, earliest_timestamp, days_since_latest = result
            
            status = CheckStatus.PASSED if days_since_latest <= max_age_days else CheckStatus.WARNING
            
            check_result = QualityCheckResult(
                check_name=f"freshness_check_{table}",
                status=status,
                description=f"Data freshness check for {table}",
                expected_value=f"Data no older than {max_age_days} days",
                actual_value=f"Data is {days_since_latest} days old",
                threshold=max_age_days,
                details={
                    "latest_timestamp": latest_timestamp,
                    "earliest_timestamp": earliest_timestamp,
                    "days_since_latest": days_since_latest
                }
            )
            
            self.check_results.append(check_result)
            self.logger.info(f"Freshness check {table}: {status.value}")
            
            return check_result
            
        except Exception as e:
            self.logger.error(f"Freshness check failed for {table}: {e}")
            return QualityCheckResult(
                check_name=f"freshness_check_{table}",
                status=CheckStatus.FAILED,
                description=f"Data freshness check for {table}",
                expected_value="No errors",
                actual_value=f"Error: {str(e)}"
            )
    
    def check_data_range(self, conn: duckdb.DuckDBPyConnection, table: str, 
                        column: str, min_value: Any, max_value: Any) -> QualityCheckResult:
        """Check if values are within expected range"""
        try:
            query = f"""
                SELECT 
                    COUNT(*) as total_rows,
                    COUNT(*) - COUNT(CASE WHEN {column} >= {min_value} AND {column} <= {max_value} THEN 1 END) as out_of_range_count
                FROM {table}
                WHERE {column} IS NOT NULL
            """
            
            result = conn.execute(query).fetchone()
            total_rows, out_of_range_count = result
            
            status = CheckStatus.PASSED if out_of_range_count == 0 else CheckStatus.WARNING
            
            check_result = QualityCheckResult(
                check_name=f"range_check_{table}_{column}",
                status=status,
                description=f"Range check for {table}.{column}",
                expected_value=f"Values between {min_value} and {max_value}",
                actual_value=f"{out_of_range_count} values out of range",
                details={
                    "total_rows": total_rows,
                    "out_of_range_count": out_of_range_count,
                    "min_value": min_value,
                    "max_value": max_value
                }
            )
            
            self.check_results.append(check_result)
            self.logger.info(f"Range check {table}.{column}: {status.value}")
            
            return check_result
            
        except Exception as e:
            self.logger.error(f"Range check failed for {table}.{column}: {e}")
            return QualityCheckResult(
                check_name=f"range_check_{table}_{column}",
                status=CheckStatus.FAILED,
                description=f"Range check for {table}.{column}",
                expected_value="No errors",
                actual_value=f"Error: {str(e)}"
            )
    
    def check_referential_integrity(self, conn: duckdb.DuckDBPyConnection, 
                                  fact_table: str, fact_column: str,
                                  dim_table: str, dim_column: str) -> QualityCheckResult:
        """Check referential integrity between fact and dimension tables"""
        try:
            query = f"""
                SELECT 
                    COUNT(*) as total_fact_rows,
                    COUNT(CASE WHEN {fact_column} IN (SELECT {dim_column} FROM {dim_table}) THEN 1 END) as valid_references,
                    COUNT(*) - COUNT(CASE WHEN {fact_column} IN (SELECT {dim_column} FROM {dim_table}) THEN 1 END) as orphaned_records
                FROM {fact_table}
                WHERE {fact_column} IS NOT NULL
            """
            
            result = conn.execute(query).fetchone()
            total_fact_rows, valid_references, orphaned_records = result
            
            status = CheckStatus.PASSED if orphaned_records == 0 else CheckStatus.FAILED
            
            check_result = QualityCheckResult(
                check_name=f"referential_integrity_{fact_table}_{dim_table}",
                status=status,
                description=f"Referential integrity check between {fact_table} and {dim_table}",
                expected_value="0 orphaned records",
                actual_value=f"{orphaned_records} orphaned records",
                details={
                    "total_fact_rows": total_fact_rows,
                    "valid_references": valid_references,
                    "orphaned_records": orphaned_records,
                    "integrity_percentage": (valid_references / total_fact_rows * 100) if total_fact_rows > 0 else 0
                }
            )
            
            self.check_results.append(check_result)
            self.logger.info(f"Referential integrity check {fact_table}->{dim_table}: {status.value}")
            
            return check_result
            
        except Exception as e:
            self.logger.error(f"Referential integrity check failed: {e}")
            return QualityCheckResult(
                check_name=f"referential_integrity_{fact_table}_{dim_table}",
                status=CheckStatus.FAILED,
                description=f"Referential integrity check between {fact_table} and {dim_table}",
                expected_value="No errors",
                actual_value=f"Error: {str(e)}"
            )
    
    def check_row_count(self, conn: duckdb.DuckDBPyConnection, table: str, 
                       expected_min_rows: int = 1) -> QualityCheckResult:
        """Check if table has minimum expected rows"""
        try:
            query = f"SELECT COUNT(*) as row_count FROM {table}"
            result = conn.execute(query).fetchone()
            row_count = result[0]
            
            status = CheckStatus.PASSED if row_count >= expected_min_rows else CheckStatus.FAILED
            
            check_result = QualityCheckResult(
                check_name=f"row_count_check_{table}",
                status=status,
                description=f"Row count check for {table}",
                expected_value=f">= {expected_min_rows} rows",
                actual_value=f"{row_count} rows",
                details={
                    "row_count": row_count,
                    "expected_min_rows": expected_min_rows
                }
            )
            
            self.check_results.append(check_result)
            self.logger.info(f"Row count check {table}: {status.value}")
            
            return check_result
            
        except Exception as e:
            self.logger.error(f"Row count check failed for {table}: {e}")
            return QualityCheckResult(
                check_name=f"row_count_check_{table}",
                status=CheckStatus.FAILED,
                description=f"Row count check for {table}",
                expected_value="No errors",
                actual_value=f"Error: {str(e)}"
            )
    
    def check_data_distribution(self, conn: duckdb.DuckDBPyConnection, table: str, 
                              column: str, expected_categories: List[str]) -> QualityCheckResult:
        """Check if categorical data contains expected values"""
        try:
            query = f"""
                SELECT DISTINCT {column} as unique_values
                FROM {table}
                WHERE {column} IS NOT NULL
            """
            
            result = conn.execute(query).fetchall()
            actual_values = [row[0] for row in result]
            
            unexpected_values = set(actual_values) - set(expected_categories)
            missing_values = set(expected_categories) - set(actual_values)
            
            status = CheckStatus.PASSED if not unexpected_values and not missing_values else CheckStatus.WARNING
            
            check_result = QualityCheckResult(
                check_name=f"distribution_check_{table}_{column}",
                status=status,
                description=f"Distribution check for {table}.{column}",
                expected_value=f"Values: {expected_categories}",
                actual_value=f"Values: {actual_values}",
                details={
                    "expected_categories": expected_categories,
                    "actual_values": actual_values,
                    "unexpected_values": list(unexpected_values),
                    "missing_values": list(missing_values)
                }
            )
            
            self.check_results.append(check_result)
            self.logger.info(f"Distribution check {table}.{column}: {status.value}")
            
            return check_result
            
        except Exception as e:
            self.logger.error(f"Distribution check failed for {table}.{column}: {e}")
            return QualityCheckResult(
                check_name=f"distribution_check_{table}_{column}",
                status=CheckStatus.FAILED,
                description=f"Distribution check for {table}.{column}",
                expected_value="No errors",
                actual_value=f"Error: {str(e)}"
            )
    
    def run_comprehensive_checks(self, conn: duckdb.DuckDBPyConnection) -> List[QualityCheckResult]:
        """Run a comprehensive set of data quality checks"""
        self.logger.info("Running comprehensive data quality checks...")
        
        # Define table configurations for checks
        table_configs = {
            "analytics.dim_customers": {
                "null_checks": ["customer_id", "email"],
                "duplicate_checks": [["customer_id"], ["email"]],
                "row_count_min": 1
            },
            "analytics.fact_orders": {
                "null_checks": ["order_id", "customer_key", "total_amount"],
                "duplicate_checks": [["order_id"]],
                "range_checks": [("total_amount", 0, 10000)],
                "row_count_min": 1
            },
            "staging.stg_customers": {
                "null_checks": ["customer_id", "email"],
                "duplicate_checks": [["customer_id"]],
                "freshness_check": ("updated_at", 30),
                "row_count_min": 1
            }
        }
        
        # Run checks for each table
        for table, config in table_configs.items():
            try:
                # Row count check
                if "row_count_min" in config:
                    self.check_row_count(conn, table, config["row_count_min"])
                
                # Null checks
                if "null_checks" in config:
                    for column in config["null_checks"]:
                        self.check_nulls(conn, table, column, f"Null check for {column}")
                
                # Duplicate checks
                if "duplicate_checks" in config:
                    for columns in config["duplicate_checks"]:
                        self.check_duplicates(conn, table, columns)
                
                # Range checks
                if "range_checks" in config:
                    for column, min_val, max_val in config["range_checks"]:
                        self.check_data_range(conn, table, column, min_val, max_val)
                
                # Freshness check
                if "freshness_check" in config:
                    column, max_days = config["freshness_check"]
                    self.check_data_freshness(conn, table, column, max_days)
                
            except Exception as e:
                self.logger.error(f"Failed to run checks for table {table}: {e}")
        
        # Referential integrity checks
        self.check_referential_integrity(conn, "analytics.fact_orders", "customer_key", 
                                       "analytics.dim_customers", "customer_key")
        
        self.logger.info(f"Completed {len(self.check_results)} data quality checks")
        return self.check_results
    
    def generate_quality_report(self) -> Dict:
        """Generate a comprehensive data quality report"""
        if not self.check_results:
            return {"error": "No quality checks performed"}
        
        # Calculate summary statistics
        total_checks = len(self.check_results)
        passed_checks = len([r for r in self.check_results if r.status == CheckStatus.PASSED])
        failed_checks = len([r for r in self.check_results if r.status == CheckStatus.FAILED])
        warning_checks = len([r for r in self.check_results if r.status == CheckStatus.WARNING])
        
        # Group results by status
        results_by_status = {
            "passed": [r for r in self.check_results if r.status == CheckStatus.PASSED],
            "failed": [r for r in self.check_results if r.status == CheckStatus.FAILED],
            "warning": [r for r in self.check_results if r.status == CheckStatus.WARNING]
        }
        
        # Create detailed results
        detailed_results = []
        for result in self.check_results:
            detailed_results.append({
                "check_name": result.check_name,
                "status": result.status.value,
                "description": result.description,
                "expected_value": result.expected_value,
                "actual_value": result.actual_value,
                "threshold": result.threshold,
                "details": result.details,
                "timestamp": result.timestamp.isoformat()
            })
        
        report = {
            "summary": {
                "total_checks": total_checks,
                "passed": passed_checks,
                "failed": failed_checks,
                "warning": warning_checks,
                "pass_rate": (passed_checks / total_checks * 100) if total_checks > 0 else 0,
                "generated_at": datetime.now().isoformat()
            },
            "results_by_status": {
                status: len(results) for status, results in results_by_status.items()
            },
            "detailed_results": detailed_results
        }
        
        self.logger.info(f"Generated quality report: {passed_checks}/{total_checks} checks passed")
        return report
    
    def save_report_to_file(self, filepath: str):
        """Save quality report to JSON file"""
        import json
        
        report = self.generate_quality_report()
        
        with open(filepath, 'w') as f:
            json.dump(report, f, indent=2, default=str)
        
        self.logger.info(f"Quality report saved to {filepath}")
    
    def clear_results(self):
        """Clear all check results"""
        self.check_results = []
        self.logger.info("Cleared quality check results")


if __name__ == "__main__":
    # Example usage
    import os
    from pathlib import Path
    
    # Initialize checker
    checker = DataQualityChecker()
    
    # Connect to DuckDB
    db_path = Path(__file__).parent.parent.parent / "data" / "analytics.duckdb"
    conn = duckdb.connect(str(db_path))
    
    try:
        # Run comprehensive checks
        results = checker.run_comprehensive_checks(conn)
        
        # Generate and save report
        report = checker.generate_quality_report()
        print(f"Quality Report Summary:")
        print(f"Total checks: {report['summary']['total_checks']}")
        print(f"Passed: {report['summary']['passed']}")
        print(f"Failed: {report['summary']['failed']}")
        print(f"Warnings: {report['summary']['warning']}")
        print(f"Pass rate: {report['summary']['pass_rate']:.1f}%")
        
        # Save report
        checker.save_report_to_file("data_quality_report.json")
        
    finally:
        conn.close()
