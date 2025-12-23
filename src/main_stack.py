"""
MainStack - Orchestrating all infrastructure components for a production-ready AWS environment.

This is the primary CDK stack that coordinates all nested stacks including networking,
storage, database, compute, monitoring, and modern AWS services like AppRunner and VPC Lattice.

Architecture Overview:
    1. Networking Layer - VPC, Subnets, Security Groups
    2. Storage Layer - S3 buckets with logging
    3. Database Layer - RDS with proper security
    4. Compute Layer - ALB, ASG, EC2
    5. Modern AWS Services - AppRunner, VPC Lattice
    6. Monitoring Layer - CloudWatch alarms, dashboards

Originally created by Rahul Ladumor / InfraTales
https://github.com/InfraTales
https://infratales.com
"""

from typing import Optional
import aws_cdk as cdk
from constructs import Construct

from .constructs.networking_stack import NetworkingStack
from .constructs.database_stack import DatabaseStack
from .constructs.compute_stack import ComputeStack
from .constructs.storage_stack import StorageStack
from .constructs.monitoring_stack import MonitoringStack
from .constructs.apprunner_stack import AppRunnerStack
from .constructs.lattice_stack import LatticeStack


class MainStackProps(cdk.StackProps):
    """Properties for the MainStack CDK stack."""

    def __init__(self, environment_suffix: Optional[str] = None, **kwargs):
        super().__init__(**kwargs)
        self.environment_suffix = environment_suffix


class MainStack(cdk.Stack):
    """
    Main CDK stack orchestrating all infrastructure components
    for a production-ready AWS environment.

    This stack creates the following infrastructure layers:
    - Networking: VPC with public, private, and isolated subnets across multiple AZs
    - Storage: S3 buckets with access logging, encryption, and lifecycle policies
    - Database: RDS MySQL with encryption at rest and automated backups
    - Compute: Application Load Balancer with Auto Scaling Group
    - Monitoring: CloudWatch alarms for 5xx errors, CPU, and response time
    - Modern Services: AWS AppRunner for containers, VPC Lattice for service mesh

    Trade-offs:
    - Uses t3.micro instances for cost optimization (upgrade for production load)
    - Single-AZ RDS for cost savings (enable Multi-AZ for production HA)
    - SSL certificate disabled by default (requires domain validation)
    """

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        props: Optional[MainStackProps] = None,
        **kwargs
    ):
        super().__init__(scope, construct_id, **kwargs)

        # Get environment suffix with fallback to 'dev'
        environment_suffix = (
            props.environment_suffix if props else None
        ) or self.node.try_get_context('environmentSuffix') or 'dev'

        # 1. Networking Layer - VPC, Subnets, Security Groups
        # Creates a VPC with 3 subnet tiers across multiple AZs
        self.networking = NetworkingStack(
            self, f"prod-networking-{environment_suffix}",
            environment_suffix=environment_suffix
        )

        # 2. Storage Layer - S3 buckets with logging
        # Creates access logs, application, and backup buckets
        self.storage = StorageStack(
            self, f"prod-storage-{environment_suffix}",
            environment_suffix=environment_suffix
        )

        # 3. Database Layer - RDS with proper security
        # Creates MySQL 8.0 instance in isolated subnet
        self.database = DatabaseStack(
            self, f"prod-database-{environment_suffix}",
            vpc=self.networking.vpc,
            database_security_group=self.networking.database_sg,
            environment_suffix=environment_suffix
        )

        # 4. Compute Layer - ALB, ASG, EC2
        # Creates internet-facing ALB with Auto Scaling Group
        self.compute = ComputeStack(
            self, f"prod-compute-{environment_suffix}",
            vpc=self.networking.vpc,
            alb_security_group=self.networking.alb_sg,
            web_security_group=self.networking.web_sg,
            environment_suffix=environment_suffix
        )

        # 5. Modern AWS Services
        # AppRunner for containerized application deployment (launched 2021)
        self.apprunner = AppRunnerStack(
            self, f"prod-apprunner-{environment_suffix}",
            vpc=self.networking.vpc,
            environment_suffix=environment_suffix
        )

        # VPC Lattice for service-to-service networking (launched 2022)
        self.lattice = LatticeStack(
            self, f"prod-lattice-{environment_suffix}",
            vpc=self.networking.vpc,
            environment_suffix=environment_suffix
        )

        # 6. Monitoring Layer - CloudWatch alarms
        # Creates alarms for 5xx errors, CPU utilization, and response time
        self.monitoring = MonitoringStack(
            self, f"prod-monitoring-{environment_suffix}",
            load_balancer=self.compute.load_balancer,
            auto_scaling_group=self.compute.auto_scaling_group,
            environment_suffix=environment_suffix
        )

        # Stack Outputs - Key infrastructure endpoints
        cdk.CfnOutput(
            self, "VPCId",
            value=self.networking.vpc.vpc_id,
            description="VPC ID for the production environment"
        )

        cdk.CfnOutput(
            self, "LoadBalancerDNS",
            value=self.compute.load_balancer.load_balancer_dns_name,
            description="Application Load Balancer DNS name"
        )

        cdk.CfnOutput(
            self, "DatabaseEndpoint",
            value=self.database.database.instance_endpoint.hostname,
            description="RDS database endpoint"
        )
