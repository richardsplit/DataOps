#!/usr/bin/env python3
"""
AWS service handlers for S3, Lambda, and other AWS integrations
Provides simplified interfaces for common AWS operations
"""

import os
import json
import boto3
from typing import Dict, List, Optional, Any
from datetime import datetime
from pathlib import Path
from loguru import logger
from botocore.exceptions import ClientError, NoCredentialsError


class S3Handler:
    """Handles S3 operations for data storage and retrieval"""
    
    def __init__(self, bucket_name: str, region: str = 'us-east-1'):
        self.bucket_name = bucket_name
        self.region = region
        
        try:
            self.s3_client = boto3.client('s3', region_name=region)
            self.s3_resource = boto3.resource('s3', region_name=region)
            
            # Test connection
            self.s3_client.head_bucket(Bucket=bucket_name)
            logger.info(f"Connected to S3 bucket: {bucket_name}")
            
        except NoCredentialsError:
            logger.error("AWS credentials not found")
            raise
        except ClientError as e:
            if e.response['Error']['Code'] == '404':
                logger.warning(f"Bucket {bucket_name} does not exist, creating...")
                self._create_bucket()
            else:
                logger.error(f"S3 connection error: {e}")
                raise
    
    def _create_bucket(self):
        """Create S3 bucket if it doesn't exist"""
        try:
            if self.region == 'us-east-1':
                self.s3_client.create_bucket(Bucket=self.bucket_name)
            else:
                self.s3_client.create_bucket(
                    Bucket=self.bucket_name,
                    CreateBucketConfiguration={'LocationConstraint': self.region}
                )
            logger.info(f"Created S3 bucket: {self.bucket_name}")
        except ClientError as e:
            logger.error(f"Failed to create bucket: {e}")
            raise
    
    def upload_file(self, file_path: str, s3_key: str, metadata: Optional[Dict] = None) -> bool:
        """Upload file to S3"""
        try:
            extra_args = {}
            if metadata:
                extra_args['Metadata'] = metadata
            
            self.s3_client.upload_file(
                file_path, 
                self.bucket_name, 
                s3_key,
                ExtraArgs=extra_args
            )
            logger.info(f"Uploaded {file_path} to s3://{self.bucket_name}/{s3_key}")
            return True
            
        except ClientError as e:
            logger.error(f"Failed to upload {file_path}: {e}")
            return False
    
    def download_file(self, s3_key: str, file_path: str) -> bool:
        """Download file from S3"""
        try:
            # Ensure directory exists
            Path(file_path).parent.mkdir(parents=True, exist_ok=True)
            
            self.s3_client.download_file(self.bucket_name, s3_key, file_path)
            logger.info(f"Downloaded s3://{self.bucket_name}/{s3_key} to {file_path}")
            return True
            
        except ClientError as e:
            logger.error(f"Failed to download {s3_key}: {e}")
            return False
    
    def list_objects(self, prefix: str = '', max_keys: int = 1000) -> List[Dict]:
        """List objects in S3 bucket with optional prefix"""
        try:
            response = self.s3_client.list_objects_v2(
                Bucket=self.bucket_name,
                Prefix=prefix,
                MaxKeys=max_keys
            )
            
            objects = response.get('Contents', [])
            logger.info(f"Found {len(objects)} objects with prefix '{prefix}'")
            return objects
            
        except ClientError as e:
            logger.error(f"Failed to list objects: {e}")
            return []
    
    def delete_object(self, s3_key: str) -> bool:
        """Delete object from S3"""
        try:
            self.s3_client.delete_object(Bucket=self.bucket_name, Key=s3_key)
            logger.info(f"Deleted s3://{self.bucket_name}/{s3_key}")
            return True
            
        except ClientError as e:
            logger.error(f"Failed to delete {s3_key}: {e}")
            return False
    
    def get_object_metadata(self, s3_key: str) -> Optional[Dict]:
        """Get object metadata"""
        try:
            response = self.s3_client.head_object(Bucket=self.bucket_name, Key=s3_key)
            return response
            
        except ClientError as e:
            logger.error(f"Failed to get metadata for {s3_key}: {e}")
            return None
    
    def copy_object(self, source_key: str, dest_key: str) -> bool:
        """Copy object within S3"""
        try:
            copy_source = {'Bucket': self.bucket_name, 'Key': source_key}
            self.s3_client.copy_object(
                CopySource=copy_source,
                Bucket=self.bucket_name,
                Key=dest_key
            )
            logger.info(f"Copied {source_key} to {dest_key}")
            return True
            
        except ClientError as e:
            logger.error(f"Failed to copy {source_key}: {e}")
            return False


class LambdaHandler:
    """Handles Lambda function operations"""
    
    def __init__(self, region: str = 'us-east-1'):
        self.region = region
        self.lambda_client = boto3.client('lambda', region_name=region)
        logger.info(f"Initialized Lambda client for region: {region}")
    
    def invoke_function(self, function_name: str, payload: Dict, 
                       invocation_type: str = 'RequestResponse') -> Optional[Dict]:
        """Invoke Lambda function"""
        try:
            response = self.lambda_client.invoke(
                FunctionName=function_name,
                InvocationType=invocation_type,
                Payload=json.dumps(payload)
            )
            
            if invocation_type == 'RequestResponse':
                result = json.loads(response['Payload'].read())
                logger.info(f"Lambda {function_name} executed successfully")
                return result
            else:
                logger.info(f"Lambda {function_name} invoked asynchronously")
                return None
                
        except ClientError as e:
            logger.error(f"Failed to invoke Lambda {function_name}: {e}")
            return None
    
    def create_function(self, function_name: str, handler: str, role_arn: str,
                       runtime: str = 'python3.9', code: Dict = None,
                       environment: Dict = None) -> bool:
        """Create Lambda function"""
        try:
            create_params = {
                'FunctionName': function_name,
                'Runtime': runtime,
                'Role': role_arn,
                'Handler': handler,
                'Code': code or {'ZipFile': b''},
                'Description': f'DataOps Lambda function: {function_name}',
                'Timeout': 300,  # 5 minutes
                'MemorySize': 512,  # 512 MB
                'PackageType': 'Zip'
            }
            
            if environment:
                create_params['Environment'] = {'Variables': environment}
            
            self.lambda_client.create_function(**create_params)
            logger.info(f"Created Lambda function: {function_name}")
            return True
            
        except ClientError as e:
            logger.error(f"Failed to create Lambda function {function_name}: {e}")
            return False
    
    def update_function_code(self, function_name: str, zip_file_path: str) -> bool:
        """Update Lambda function code"""
        try:
            with open(zip_file_path, 'rb') as f:
                self.lambda_client.update_function_code(
                    FunctionName=function_name,
                    ZipFile=f.read()
                )
            logger.info(f"Updated code for Lambda function: {function_name}")
            return True
            
        except ClientError as e:
            logger.error(f"Failed to update code for {function_name}: {e}")
            return False
    
    def list_functions(self) -> List[Dict]:
        """List all Lambda functions"""
        try:
            response = self.lambda_client.list_functions()
            functions = response.get('Functions', [])
            logger.info(f"Found {len(functions)} Lambda functions")
            return functions
            
        except ClientError as e:
            logger.error(f"Failed to list Lambda functions: {e}")
            return []


class GlueHandler:
    """Handles AWS Glue operations for ETL jobs"""
    
    def __init__(self, region: str = 'us-east-1'):
        self.region = region
        self.glue_client = boto3.client('glue', region_name=region)
        logger.info(f"Initialized Glue client for region: {region}")
    
    def start_job_run(self, job_name: str, arguments: Optional[Dict] = None) -> Optional[str]:
        """Start Glue job run"""
        try:
            response = self.glue_client.start_job_run(
                JobName=job_name,
                Arguments=arguments or {}
            )
            run_id = response['JobRunId']
            logger.info(f"Started Glue job {job_name} with run ID: {run_id}")
            return run_id
            
        except ClientError as e:
            logger.error(f"Failed to start Glue job {job_name}: {e}")
            return None
    
    def get_job_run(self, job_name: str, run_id: str) -> Optional[Dict]:
        """Get Glue job run status"""
        try:
            response = self.glue_client.get_job_run(
                JobName=job_name,
                RunId=run_id
            )
            return response['JobRun']
            
        except ClientError as e:
            logger.error(f"Failed to get job run {run_id}: {e}")
            return None
    
    def create_job(self, job_name: str, role_arn: str, script_location: str,
                   max_capacity: float = 2.0) -> bool:
        """Create Glue job"""
        try:
            self.glue_client.create_job(
                Name=job_name,
                Role=role_arn,
                Command={
                    'Name': 'glueetl',
                    'ScriptLocation': script_location,
                    'PythonVersion': '3'
                },
                DefaultArguments={
                    '--job-language': 'python',
                    '--extra-py-files': 's3://aws-data-analytics-workshops/emr-eks/scripts/glue-python-libs.zip'
                },
                MaxCapacity=max_capacity,
                GlueVersion='3.0'
            )
            logger.info(f"Created Glue job: {job_name}")
            return True
            
        except ClientError as e:
            logger.error(f"Failed to create Glue job {job_name}: {e}")
            return False


class CloudWatchHandler:
    """Handles CloudWatch operations for monitoring and logging"""
    
    def __init__(self, region: str = 'us-east-1'):
        self.region = region
        self.cloudwatch = boto3.client('cloudwatch', region_name=region)
        self.logs = boto3.client('logs', region_name=region)
        logger.info(f"Initialized CloudWatch client for region: {region}")
    
    def put_metric(self, namespace: str, metric_name: str, value: float,
                   dimensions: Optional[List[Dict]] = None, unit: str = 'Count'):
        """Publish custom metric to CloudWatch"""
        try:
            metric_data = [{
                'MetricName': metric_name,
                'Value': value,
                'Unit': unit,
                'Timestamp': datetime.now()
            }]
            
            if dimensions:
                metric_data[0]['Dimensions'] = dimensions
            
            self.cloudwatch.put_metric_data(
                Namespace=namespace,
                MetricData=metric_data
            )
            logger.info(f"Published metric {metric_name}={value} to {namespace}")
            
        except ClientError as e:
            logger.error(f"Failed to publish metric {metric_name}: {e}")
    
    def create_log_group(self, log_group_name: str) -> bool:
        """Create CloudWatch log group"""
        try:
            self.logs.create_log_group(logGroupName=log_group_name)
            logger.info(f"Created log group: {log_group_name}")
            return True
            
        except ClientError as e:
            if e.response['Error']['Code'] == 'ResourceAlreadyExistsException':
                logger.info(f"Log group {log_group_name} already exists")
                return True
            else:
                logger.error(f"Failed to create log group {log_group_name}: {e}")
                return False
    
    def put_log_event(self, log_group_name: str, log_stream_name: str, 
                      message: str, level: str = 'INFO') -> bool:
        """Put log event to CloudWatch Logs"""
        try:
            # Ensure log group and stream exist
            self.create_log_group(log_group_name)
            
            try:
                self.logs.create_log_stream(
                    logGroupName=log_group_name,
                    logStreamName=log_stream_name
                )
            except ClientError as e:
                if e.response['Error']['Code'] != 'ResourceAlreadyExistsException':
                    raise
            
            # Put log event
            self.logs.put_log_events(
                logGroupName=log_group_name,
                logStreamName=log_stream_name,
                logEvents=[{
                    'timestamp': int(datetime.now().timestamp() * 1000),
                    'message': f"[{level}] {message}"
                }]
            )
            return True
            
        except ClientError as e:
            logger.error(f"Failed to put log event: {e}")
            return False


class AWSManager:
    """Unified AWS service manager"""
    
    def __init__(self, region: str = 'us-east-1', s3_bucket: Optional[str] = None):
        self.region = region
        
        # Initialize handlers
        self.s3 = S3Handler(s3_bucket, region) if s3_bucket else None
        self.lambda_handler = LambdaHandler(region)
        self.glue = GlueHandler(region)
        self.cloudwatch = CloudWatchHandler(region)
        
        logger.info("AWS Manager initialized")
    
    def archive_data_to_s3(self, data_path: str, s3_prefix: str = 'data-archive/') -> bool:
        """Archive local data to S3"""
        if not self.s3:
            logger.error("S3 handler not initialized")
            return False
        
        try:
            data_path = Path(data_path)
            
            if data_path.is_file():
                # Archive single file
                s3_key = f"{s3_prefix}{data_path.name}"
                return self.s3.upload_file(str(data_path), s3_key)
            
            elif data_path.is_dir():
                # Archive directory
                success_count = 0
                total_count = 0
                
                for file_path in data_path.rglob('*'):
                    if file_path.is_file():
                        relative_path = file_path.relative_to(data_path)
                        s3_key = f"{s3_prefix}{relative_path}"
                        
                        if self.s3.upload_file(str(file_path), s3_key):
                            success_count += 1
                        total_count += 1
                
                logger.info(f"Archived {success_count}/{total_count} files to S3")
                return success_count == total_count
            
            else:
                logger.error(f"Path {data_path} does not exist")
                return False
                
        except Exception as e:
            logger.error(f"Failed to archive data to S3: {e}")
            return False
    
    def publish_pipeline_metrics(self, metrics: Dict[str, float], 
                               namespace: str = 'DataOps/Pipeline'):
        """Publish pipeline metrics to CloudWatch"""
        for metric_name, value in metrics.items():
            self.cloudwatch.put_metric(
                namespace=namespace,
                metric_name=metric_name,
                value=value
            )


if __name__ == "__main__":
    # Example usage
    from dotenv import load_dotenv
    load_dotenv()
    
    # Initialize AWS manager
    aws_manager = AWSManager(
        region=os.getenv('AWS_REGION', 'us-east-1'),
        s3_bucket=os.getenv('AWS_S3_BUCKET')
    )
    
    # Example: Archive data to S3
    if aws_manager.s3:
        aws_manager.archive_data_to_s3('data/', 'analytics/')
