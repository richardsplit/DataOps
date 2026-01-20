#!/bin/bash

set -e

ENVIRONMENT=${1:-dev}
STACK_NAME="dataops-infrastructure-${ENVIRONMENT}"
REGION=${AWS_REGION:-us-east-1}

echo "Deploying DataOps infrastructure to AWS..."
echo "Environment: ${ENVIRONMENT}"
echo "Region: ${REGION}"
echo "Stack Name: ${STACK_NAME}"

read -sp "Enter RDS database password: " DB_PASSWORD
echo

aws cloudformation deploy \
  --template-file cloudformation/data-pipeline-infrastructure.yml \
  --stack-name ${STACK_NAME} \
  --parameter-overrides \
    EnvironmentName=${ENVIRONMENT} \
    DatabasePassword=${DB_PASSWORD} \
  --capabilities CAPABILITY_IAM \
  --region ${REGION} \
  --tags \
    Project=DataOps \
    Environment=${ENVIRONMENT}

echo "Deployment complete!"
echo "Retrieving stack outputs..."

aws cloudformation describe-stacks \
  --stack-name ${STACK_NAME} \
  --region ${REGION} \
  --query 'Stacks[0].Outputs' \
  --output table

echo "Infrastructure deployed successfully!"
