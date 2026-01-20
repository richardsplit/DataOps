#!/usr/bin/env python3
"""
Unit tests for data pipeline components
"""

import pytest
import pandas as pd
from pathlib import Path
import sys

project_root = Path(__file__).parent.parent.parent
sys.path.append(str(project_root))

from python.src.data_generators import DataGenerator


class TestDataGenerator:
    """Test data generation functionality"""
    
    def setup_method(self):
        """Setup test fixtures"""
        self.generator = DataGenerator()
    
    def test_generate_customers(self):
        """Test customer data generation"""
        df = self.generator.generate_customers(100)
        
        assert len(df) == 100
        assert 'customer_id' in df.columns
        assert 'email' in df.columns
        assert 'first_name' in df.columns
        assert df['customer_id'].is_unique
        assert df['email'].is_unique
    
    def test_generate_products(self):
        """Test product data generation"""
        df = self.generator.generate_products(50)
        
        assert len(df) == 50
        assert 'product_id' in df.columns
        assert 'product_name' in df.columns
        assert 'price' in df.columns
        assert df['product_id'].is_unique
        assert (df['price'] > 0).all()
    
    def test_generate_orders(self):
        """Test order data generation"""
        customers_df = self.generator.generate_customers(10)
        products_df = self.generator.generate_products(5)
        orders_df = self.generator.generate_orders(50, customers_df, products_df)
        
        assert len(orders_df) == 50
        assert 'order_id' in orders_df.columns
        assert 'total_amount' in orders_df.columns
        assert orders_df['order_id'].is_unique
        assert (orders_df['total_amount'] > 0).all()
        assert orders_df['customer_id'].isin(customers_df['customer_id']).all()
    
    def test_generate_web_analytics(self):
        """Test web analytics data generation"""
        df = self.generator.generate_web_analytics(30)
        
        assert len(df) == 31  # 30 days inclusive
        assert 'date' in df.columns
        assert 'sessions' in df.columns
        assert 'page_views' in df.columns
        assert (df['sessions'] >= 0).all()
        assert (df['page_views'] >= 0).all()


class TestDataQuality:
    """Test data quality checks"""
    
    def test_null_check(self):
        """Test null value detection"""
        df = pd.DataFrame({
            'id': [1, 2, 3, None, 5],
            'value': [10, 20, 30, 40, 50]
        })
        
        null_count = df['id'].isna().sum()
        assert null_count == 1
    
    def test_duplicate_check(self):
        """Test duplicate detection"""
        df = pd.DataFrame({
            'id': [1, 2, 3, 2, 5],
            'value': [10, 20, 30, 20, 50]
        })
        
        duplicates = df.duplicated(subset=['id']).sum()
        assert duplicates == 1


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
