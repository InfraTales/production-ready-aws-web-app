#!/usr/bin/env python3
"""
CDK application entry point for the Production-Ready AWS Web Application infrastructure.

This module defines the core CDK application and instantiates the main stack with appropriate
configuration based on the deployment environment. It handles environment-specific settings,
tagging, and deployment configuration for AWS resources.

The stack created by this module uses environment suffixes to distinguish between
different deployment environments (development, staging, production, etc.).

Originally created by Rahul Ladumor / InfraTales
https://github.com/InfraTales
https://infratales.com
"""
import os

import aws_cdk as cdk
from aws_cdk import Tags
from src.main_stack import MainStack, MainStackProps

app = cdk.App()

# Get environment suffix from context (set by CI/CD pipeline) or use 'dev' as default
environment_suffix = app.node.try_get_context('environmentSuffix') or 'dev'
STACK_NAME = f"ProductionWebApp{environment_suffix}"

repository_name = os.getenv('REPOSITORY', 'production-ready-aws-web-app')
commit_author = os.getenv('COMMIT_AUTHOR', 'infratales')

# Apply tags to all stacks in this app
Tags.of(app).add('Environment', environment_suffix)
Tags.of(app).add('Repository', repository_name)
Tags.of(app).add('Author', commit_author)
Tags.of(app).add('Project', 'production-web-app')
Tags.of(app).add('ManagedBy', 'aws-cdk')

# Create stack properties with environment configuration
props = MainStackProps(
    environment_suffix=environment_suffix,
    env=cdk.Environment(
        account=os.getenv('CDK_DEFAULT_ACCOUNT'),
        region=os.getenv('CDK_DEFAULT_REGION', 'us-east-1')
    )
)

# Initialize the stack
MainStack(app, STACK_NAME, props=props)

app.synth()
