#!/bin/bash
# Deploy script for Production-Ready AWS Web Application
#
# Usage:
#   ./scripts/deploy.sh [environment]
#
# Examples:
#   ./scripts/deploy.sh        # Deploy to dev
#   ./scripts/deploy.sh prod   # Deploy to prod
#
# Originally created by Rahul Ladumor / InfraTales
# https://github.com/InfraTales
# https://infratales.com

set -e

ENVIRONMENT=${1:-dev}
STACK_NAME="ProductionWebApp${ENVIRONMENT}"

echo "=========================================="
echo "  Deploying to environment: ${ENVIRONMENT}"
echo "=========================================="

# Check prerequisites
echo "Checking prerequisites..."

if ! command -v cdk &> /dev/null; then
    echo "Error: AWS CDK CLI not found. Install with: npm install -g aws-cdk"
    exit 1
fi

if ! command -v python3 &> /dev/null; then
    echo "Error: Python 3 not found."
    exit 1
fi

if ! aws sts get-caller-identity &> /dev/null; then
    echo "Error: AWS credentials not configured."
    exit 1
fi

# Activate virtual environment if exists
if [ -d ".venv" ]; then
    echo "Activating virtual environment..."
    source .venv/bin/activate
fi

# Install dependencies
echo "Installing dependencies..."
pip install -q -r requirements.txt

# Synthesize
echo "Synthesizing CloudFormation template..."
cdk synth -c environmentSuffix=${ENVIRONMENT} > /dev/null

# Show diff
echo "Changes to be deployed:"
cdk diff -c environmentSuffix=${ENVIRONMENT} || true

# Confirm deployment
read -p "Do you want to proceed with deployment? (y/n) " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo "Deployment cancelled."
    exit 0
fi

# Deploy
echo "Deploying stack..."
cdk deploy -c environmentSuffix=${ENVIRONMENT} --require-approval never

# Get outputs
echo ""
echo "=========================================="
echo "  Deployment Complete!"
echo "=========================================="
echo ""
echo "Stack Outputs:"
aws cloudformation describe-stacks \
    --stack-name ${STACK_NAME} \
    --query 'Stacks[0].Outputs[*].{Key:OutputKey,Value:OutputValue}' \
    --output table

echo ""
echo "Test the deployment:"
ALB_DNS=$(aws cloudformation describe-stacks \
    --stack-name ${STACK_NAME} \
    --query 'Stacks[0].Outputs[?OutputKey==`LoadBalancerDNS`].OutputValue' \
    --output text)
echo "  curl http://${ALB_DNS}"
