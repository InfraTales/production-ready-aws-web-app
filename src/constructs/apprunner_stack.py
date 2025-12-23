"""
AppRunnerStack - AWS AppRunner service configuration for containerized applications.

AWS AppRunner (launched May 2021) is a fully managed container service that makes it
easy to deploy containerized web applications and APIs at scale without managing
infrastructure.

This construct creates:
- AppRunner service from a public ECR image
- VPC Connector for private network access
- Auto-scaling configuration
- IAM instance role

Use Cases:
    - Quick deployment of containerized applications
    - APIs that need to scale automatically
    - Applications that don't need persistent storage
    - Microservices that need VPC access

Configuration:
    CPU: 0.25 vCPU (minimum)
    Memory: 0.5 GB (minimum)
    Scaling: 1-10 instances, 100 concurrent requests per instance

Trade-offs:
    - Less control than ECS/EKS but simpler to manage
    - Limited to HTTP/HTTPS workloads
    - Cold starts possible (use min instances = 1 for warm start)
    - VPC Connector adds latency but enables private resource access

Cost Estimate (us-east-1):
    - Compute: $0.064/vCPU-hour + $0.007/GB-hour
    - Automatic scaling (charges only for active instances)
    - ~$5-15/month for light workloads

Security:
    - VPC Connector allows access to private resources
    - Instance role has CloudWatch Logs access
    - Health checks enabled

Originally created by Rahul Ladumor / InfraTales
https://github.com/InfraTales
https://infratales.com
"""

import aws_cdk as cdk
from aws_cdk import aws_apprunner as apprunner, aws_iam as iam, aws_ec2 as ec2
from constructs import Construct


class AppRunnerStack(cdk.NestedStack):
    """Creates AWS AppRunner service for containerized workloads."""

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        vpc: ec2.Vpc,
        environment_suffix: str,
        **kwargs
    ):
        super().__init__(scope, construct_id, **kwargs)

        # Instance role for AppRunner
        # This role is assumed by the running container
        apprunner_instance_role = iam.Role(
            self, f"prod-apprunner-instance-role-{environment_suffix}",
            assumed_by=iam.ServicePrincipal("tasks.apprunner.amazonaws.com"),
            role_name=f"prod-apprunner-instance-role-{environment_suffix}",
            managed_policies=[
                iam.ManagedPolicy.from_aws_managed_policy_name("CloudWatchLogsFullAccess")
            ]
        )

        # VPC Connector for AppRunner
        # Allows AppRunner service to access VPC resources (RDS, ElastiCache, etc.)
        vpc_connector = apprunner.CfnVpcConnector(
            self, f"prod-apprunner-vpc-connector-{environment_suffix}",
            subnets=vpc.select_subnets(
                subnet_type=ec2.SubnetType.PRIVATE_WITH_EGRESS
            ).subnet_ids,
            vpc_connector_name=f"prod-apprunner-vpc-connector-{environment_suffix}"
        )

        # Auto-scaling configuration
        # Controls how the service scales based on concurrent requests
        auto_scaling_config = apprunner.CfnAutoScalingConfiguration(
            self, f"prod-apprunner-scaling-{environment_suffix}",
            auto_scaling_configuration_name=f"prod-apprunner-scaling-{environment_suffix}",
            max_concurrency=100,  # Max concurrent requests per instance
            max_size=10,  # Maximum number of instances
            min_size=1   # Minimum instances (1 for warm start)
        )

        # AppRunner Service
        self.apprunner_service = apprunner.CfnService(
            self, f"prod-apprunner-service-{environment_suffix}",
            service_name=f"prod-apprunner-service-{environment_suffix}",
            source_configuration=apprunner.CfnService.SourceConfigurationProperty(
                auto_deployments_enabled=False,  # Manual deployments
                # Using a public sample image - replace with your ECR image
                image_repository=apprunner.CfnService.ImageRepositoryProperty(
                    image_identifier="public.ecr.aws/aws-containers/hello-app-runner:latest",
                    image_configuration=apprunner.CfnService.ImageConfigurationProperty(
                        port="8000"
                    ),
                    image_repository_type="ECR_PUBLIC"
                )
            ),
            instance_configuration=apprunner.CfnService.InstanceConfigurationProperty(
                cpu="0.25 vCPU",   # Minimum: 0.25 vCPU
                memory="0.5 GB",   # Minimum: 0.5 GB
                instance_role_arn=apprunner_instance_role.role_arn
            ),
            network_configuration=apprunner.CfnService.NetworkConfigurationProperty(
                egress_configuration=apprunner.CfnService.EgressConfigurationProperty(
                    egress_type="VPC",
                    vpc_connector_arn=vpc_connector.attr_vpc_connector_arn
                )
            ),
            health_check_configuration=apprunner.CfnService.HealthCheckConfigurationProperty(
                protocol="HTTP",
                path="/",
                interval=10,
                timeout=5,
                healthy_threshold=1,
                unhealthy_threshold=5
            ),
            auto_scaling_configuration_arn=auto_scaling_config.attr_auto_scaling_configuration_arn
        )

        # Output the AppRunner service URL
        cdk.CfnOutput(
            self, "AppRunnerServiceUrl",
            value=f"https://{self.apprunner_service.attr_service_url}",
            description="AppRunner service URL"
        )
