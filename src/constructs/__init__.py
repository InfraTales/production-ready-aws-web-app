"""
Infrastructure constructs for the Production-Ready AWS Web Application.

This package contains reusable CDK constructs organized by infrastructure layer:

- networking_stack: VPC, subnets, security groups, VPC endpoints
- storage_stack: S3 buckets with access logging and lifecycle policies
- database_stack: RDS MySQL with encryption and backup configuration
- compute_stack: ALB, Auto Scaling Group, EC2 launch templates
- monitoring_stack: CloudWatch alarms, SNS topics, dashboards
- apprunner_stack: AWS AppRunner service for containerized workloads
- lattice_stack: VPC Lattice for service-to-service networking

Originally created by Rahul Ladumor / InfraTales
https://github.com/InfraTales
https://infratales.com
"""

from .networking_stack import NetworkingStack
from .storage_stack import StorageStack
from .database_stack import DatabaseStack
from .compute_stack import ComputeStack
from .monitoring_stack import MonitoringStack
from .apprunner_stack import AppRunnerStack
from .lattice_stack import LatticeStack

__all__ = [
    'NetworkingStack',
    'StorageStack',
    'DatabaseStack',
    'ComputeStack',
    'MonitoringStack',
    'AppRunnerStack',
    'LatticeStack',
]
