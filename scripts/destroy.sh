#!/bin/bash
# Destroy script for Production-Ready AWS Web Application
#
# Usage:
#   ./scripts/destroy.sh [environment]
#
# Examples:
#   ./scripts/destroy.sh        # Destroy dev
#   ./scripts/destroy.sh prod   # Destroy prod
#
# Originally created by Rahul Ladumor / InfraTales
# https://github.com/InfraTales
# https://infratales.com

set -e

ENVIRONMENT=${1:-dev}
STACK_NAME="ProductionWebApp${ENVIRONMENT}"

echo "=========================================="
echo "  WARNING: Destroying environment: ${ENVIRONMENT}"
echo "=========================================="

# Confirm destruction
echo ""
echo "This will destroy the following stack: ${STACK_NAME}"
echo "All resources will be permanently deleted!"
echo ""
read -p "Are you sure you want to proceed? (type 'yes' to confirm) " -r
if [[ ! $REPLY == "yes" ]]; then
    echo "Destruction cancelled."
    exit 0
fi

# Activate virtual environment if exists
if [ -d ".venv" ]; then
    echo "Activating virtual environment..."
    source .venv/bin/activate
fi

# Destroy
echo "Destroying stack..."
cdk destroy -c environmentSuffix=${ENVIRONMENT} --force

echo ""
echo "=========================================="
echo "  Stack Destroyed"
echo "=========================================="
echo ""
echo "Note: Some resources may need manual cleanup:"
echo "  - S3 buckets (if not empty)"
echo "  - CloudWatch Log Groups"
echo "  - Secrets Manager secrets"
