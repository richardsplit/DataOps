#!/usr/bin/env python3
"""
Data generation utilities for creating realistic sample data
Supports customers, orders, products, and other entities
"""

import random
import pandas as pd
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from faker import Faker
from loguru import logger


class DataGenerator:
    """Generates realistic sample data for testing and development"""
    
    def __init__(self, locale: str = 'en_US'):
        self.fake = Faker(locale)
        random.seed(42)  # For reproducible data
        Faker.seed(42)
    
    def generate_customers(self, count: int = 1000) -> pd.DataFrame:
        """Generate customer records with realistic data"""
        logger.info(f"Generating {count} customer records...")
        
        customers = []
        for i in range(1, count + 1):
            # Generate realistic customer data
            first_name = self.fake.first_name()
            last_name = self.fake.last_name()
            email = f"{first_name.lower()}.{last_name.lower()}{random.randint(1,999)}@{self.fake.free_email_domain()}"
            
            # Generate phone number in realistic format
            phone = self.fake.phone_number()
            
            # Random creation date within last 2 years
            created_at = self.fake.date_time_between(start_date='-2y', end_date='now')
            updated_at = self.fake.date_time_between(start_date=created_at, end_date='now')
            
            customers.append({
                'customer_id': i,
                'first_name': first_name,
                'last_name': last_name,
                'email': email,
                'phone': phone,
                'created_at': created_at,
                'updated_at': updated_at
            })
        
        df = pd.DataFrame(customers)
        logger.info(f"Generated {len(df)} customer records")
        return df
    
    def generate_products(self, count: int = 100) -> pd.DataFrame:
        """Generate product records with categories and pricing"""
        logger.info(f"Generating {count} product records...")
        
        # Product categories and price ranges
        categories = {
            'Electronics': (10.00, 500.00),
            'Office Supplies': (5.00, 100.00),
            'Furniture': (50.00, 1000.00),
            'Books': (10.00, 50.00),
            'Software': (25.00, 500.00),
            'Accessories': (5.00, 75.00)
        }
        
        products = []
        for i in range(1, count + 1):
            category = random.choice(list(categories.keys()))
            price_range = categories[category]
            
            # Generate realistic product name
            product_name = f"{self.fake.company()} {random.choice(['Pro', 'Plus', 'Max', 'Standard', 'Premium'])}"
            
            # Random price within category range
            price = round(random.uniform(price_range[0], price_range[1]), 2)
            
            # Random creation date
            created_at = self.fake.date_time_between(start_date='-3y', end_date='now')
            
            products.append({
                'product_id': i,
                'product_name': product_name,
                'category': category,
                'price': price,
                'created_at': created_at
            })
        
        df = pd.DataFrame(products)
        logger.info(f"Generated {len(df)} product records")
        return df
    
    def generate_orders(self, count: int = 5000, customers_df: Optional[pd.DataFrame] = None, 
                       products_df: Optional[pd.DataFrame] = None) -> pd.DataFrame:
        """Generate order records with realistic distribution"""
        logger.info(f"Generating {count} order records...")
        
        if customers_df is None:
            customers_df = self.generate_customers(1000)
        
        if products_df is None:
            products_df = self.generate_products(100)
        
        orders = []
        customer_ids = customers_df['customer_id'].tolist()
        product_ids = products_df['product_id'].tolist()
        product_prices = dict(zip(products_df['product_id'], products_df['price']))
        
        # Order status distribution (more completed orders)
        statuses = ['completed'] * 70 + ['pending'] * 20 + ['cancelled'] * 10
        
        for i in range(1, count + 1):
            customer_id = random.choice(customer_ids)
            product_id = random.choice(product_ids)
            unit_price = product_prices[product_id]
            quantity = random.randint(1, 10)  # Most orders have 1-10 items
            
            # Apply occasional bulk discount
            if quantity >= 5:
                unit_price = round(unit_price * 0.9, 2)  # 10% discount for bulk
            
            total_amount = round(quantity * unit_price, 2)
            
            # Random order date within last year
            order_date = self.fake.date_time_between(start_date='-1y', end_date='now')
            status = random.choice(statuses)
            
            orders.append({
                'order_id': i,
                'customer_id': customer_id,
                'product_id': product_id,
                'quantity': quantity,
                'unit_price': unit_price,
                'total_amount': total_amount,
                'order_date': order_date,
                'status': status
            })
        
        df = pd.DataFrame(orders)
        logger.info(f"Generated {len(df)} order records")
        return df
    
    def generate_time_series_data(self, start_date: datetime, end_date: datetime, 
                                 metric_name: str, frequency: str = 'D') -> pd.DataFrame:
        """Generate time series data with trends and seasonality"""
        logger.info(f"Generating time series data for {metric_name}...")
        
        date_range = pd.date_range(start=start_date, end=end_date, freq=frequency)
        
        # Base value with trend and seasonality
        base_value = 1000
        trend_factor = 0.01  # 1% growth per period
        seasonal_amplitude = 0.2  # 20% seasonal variation
        
        values = []
        for i, date in enumerate(date_range):
            # Trend component
            trend = base_value * (1 + trend_factor) ** i
            
            # Seasonal component (sinusoidal)
            seasonal = seasonal_amplitude * base_value * (2 * 3.14159 * i / 365)
            
            # Random noise
            noise = random.gauss(0, 0.1 * base_value)
            
            value = max(0, trend + seasonal + noise)
            values.append(round(value, 2))
        
        df = pd.DataFrame({
            'date': date_range,
            metric_name: values
        })
        
        logger.info(f"Generated {len(df)} time series records")
        return df
    
    def generate_web_analytics(self, days: int = 30) -> pd.DataFrame:
        """Generate web analytics data (page views, sessions, users)"""
        logger.info(f"Generating {days} days of web analytics data...")
        
        start_date = datetime.now() - timedelta(days=days)
        end_date = datetime.now()
        
        # Generate base metrics
        dates = pd.date_range(start=start_date, end=end_date, freq='D')
        
        data = []
        for date in dates:
            # Weekend effect (lower traffic)
            weekend_factor = 0.7 if date.weekday() >= 5 else 1.0
            
            # Base values with random variation
            sessions = int(random.gauss(1000, 200) * weekend_factor)
            page_views = int(sessions * random.uniform(2.5, 4.0))
            unique_users = int(sessions * random.uniform(0.6, 0.8))
            bounce_rate = random.uniform(0.3, 0.7)
            avg_session_duration = random.uniform(120, 480)  # seconds
            
            data.append({
                'date': date,
                'sessions': max(0, sessions),
                'page_views': max(0, page_views),
                'unique_users': max(0, unique_users),
                'bounce_rate': round(bounce_rate, 3),
                'avg_session_duration': round(avg_session_duration, 1)
            })
        
        df = pd.DataFrame(data)
        logger.info(f"Generated {len(df)} days of web analytics")
        return df
    
    def generate_inventory_data(self, product_count: int = 100) -> pd.DataFrame:
        """Generate inventory tracking data"""
        logger.info(f"Generating inventory data for {product_count} products...")
        
        inventory = []
        for product_id in range(1, product_count + 1):
            # Random inventory levels
            current_stock = random.randint(0, 1000)
            reorder_point = random.randint(10, 100)
            max_stock = random.randint(100, 2000)
            
            # Random last restock date
            last_restocked = self.fake.date_time_between(start_date='-90d', end_date='now')
            
            # Calculate days since restock
            days_since_restock = (datetime.now() - last_restocked).days
            
            # Random warehouse location
            warehouse = random.choice(['North', 'South', 'East', 'West', 'Central'])
            
            inventory.append({
                'product_id': product_id,
                'current_stock': current_stock,
                'reorder_point': reorder_point,
                'max_stock': max_stock,
                'last_restocked': last_restocked,
                'days_since_restock': days_since_restock,
                'warehouse': warehouse,
                'needs_reorder': current_stock <= reorder_point
            })
        
        df = pd.DataFrame(inventory)
        logger.info(f"Generated inventory data for {len(df)} products")
        return df
    
    def export_to_csv(self, df: pd.DataFrame, filepath: str):
        """Export DataFrame to CSV file"""
        df.to_csv(filepath, index=False)
        logger.info(f"Exported data to {filepath}")
    
    def generate_all_data(self, output_dir: str = "data/raw") -> Dict[str, pd.DataFrame]:
        """Generate all sample data types and return as dictionary"""
        logger.info("Generating complete sample dataset...")
        
        # Generate all data types
        customers_df = self.generate_customers(1000)
        products_df = self.generate_products(100)
        orders_df = self.generate_orders(5000, customers_df, products_df)
        inventory_df = self.generate_inventory_data(100)
        web_analytics_df = self.generate_web_analytics(30)
        
        # Time series data
        time_series_df = self.generate_time_series_data(
            datetime.now() - timedelta(days=365),
            datetime.now(),
            'daily_revenue'
        )
        
        data_dict = {
            'customers': customers_df,
            'products': products_df,
            'orders': orders_df,
            'inventory': inventory_df,
            'web_analytics': web_analytics_df,
            'time_series': time_series_df
        }
        
        # Export to files if directory specified
        if output_dir:
            import os
            os.makedirs(output_dir, exist_ok=True)
            
            for name, df in data_dict.items():
                filepath = os.path.join(output_dir, f"{name}.csv")
                self.export_to_csv(df, filepath)
        
        logger.info("Complete sample dataset generated successfully")
        return data_dict


if __name__ == "__main__":
    # Example usage
    generator = DataGenerator()
    
    # Generate individual datasets
    customers = generator.generate_customers(100)
    print(f"Generated {len(customers)} customers")
    
    # Generate all data
    all_data = generator.generate_all_data()
    print(f"Generated datasets: {list(all_data.keys())}")
