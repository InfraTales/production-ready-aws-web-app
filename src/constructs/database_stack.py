"""
DatabaseStack - RDS MySQL configuration with proper security and backup settings.

This construct creates an RDS MySQL 8.0 instance with:
- Encryption at rest (AWS-managed keys)
- Automated backups (7-day retention)
- Auto-generated credentials stored in Secrets Manager
- Deployment in isolated subnet (no internet access)

Configuration:
    Instance: db.t3.micro (burstable, cost-effective for dev/test)
    Engine: MySQL 8.0
    Storage: 20GB initial, auto-scales to 100GB
    Backups: 7-day retention, automated

Trade-offs:
    - Single-AZ deployment for cost savings (~$15/month vs ~$30/month for Multi-AZ)
    - db.t3.micro has limited performance - upgrade for production
    - No Performance Insights (not available on t3.micro)
    - Deletion protection disabled for testing (enable for production)

Security:
    - Deployed in PRIVATE_ISOLATED subnet (no internet access)
    - Credentials auto-generated and stored in Secrets Manager
    - Security group allows only web server access on port 3306
    - Storage encryption enabled

Cost Estimate (us-east-1):
    - db.t3.micro: ~$15/month (Single-AZ)
    - Storage: ~$2.30/month (20GB)
    - Backups: Free (up to 100% of provisioned storage)

Originally created by Rahul Ladumor / InfraTales
https://github.com/InfraTales
https://infratales.com
"""

import aws_cdk as cdk
from aws_cdk import aws_rds as rds, aws_ec2 as ec2
from constructs import Construct


class DatabaseStack(cdk.NestedStack):
    """Creates RDS database with production-ready configuration."""

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        vpc: ec2.Vpc,
        database_security_group: ec2.SecurityGroup,
        environment_suffix: str,
        **kwargs
    ):
        super().__init__(scope, construct_id, **kwargs)

        # Database subnet group - uses isolated subnets
        db_subnet_group = rds.SubnetGroup(
            self, f"prod-db-subnet-group-{environment_suffix}",
            description="Subnet group for RDS database",
            vpc=vpc,
            vpc_subnets=ec2.SubnetSelection(
                subnet_type=ec2.SubnetType.PRIVATE_ISOLATED
            ),
            subnet_group_name=f"prod-db-subnet-group-{environment_suffix}"
        )

        # Database credentials - auto-generated and stored in Secrets Manager
        # This avoids hardcoding passwords and provides automatic rotation capability
        db_credentials = rds.Credentials.from_generated_secret(
            username="admin",
            secret_name=f"prod-db-credentials-{environment_suffix}"
        )

        # RDS Instance
        self.database = rds.DatabaseInstance(
            self, f"prod-database-{environment_suffix}",
            engine=rds.DatabaseInstanceEngine.mysql(
                version=rds.MysqlEngineVersion.VER_8_0_42
            ),
            # Instance type: t3.micro for cost efficiency
            # Upgrade to t3.small/medium for production workloads
            instance_type=ec2.InstanceType.of(
                ec2.InstanceClass.BURSTABLE3,
                ec2.InstanceSize.MICRO
            ),
            credentials=db_credentials,
            vpc=vpc,
            subnet_group=db_subnet_group,
            security_groups=[database_security_group],
            database_name=f"prod_app_db_{environment_suffix}",
            # Storage configuration
            allocated_storage=20,  # Initial 20GB
            max_allocated_storage=100,  # Auto-scale up to 100GB
            storage_encrypted=True,  # Encryption at rest
            # Availability
            multi_az=False,  # Single AZ for cost optimization
            # Backup configuration
            backup_retention=cdk.Duration.days(7),
            delete_automated_backups=False,
            # Protection settings
            deletion_protection=False,  # Set to True for production!
            # Performance (not available on t3.micro)
            enable_performance_insights=False,
            # Maintenance
            auto_minor_version_upgrade=True,
            parameter_group=rds.ParameterGroup.from_parameter_group_name(
                self, f"prod-db-params-{environment_suffix}",
                "default.mysql8.0"
            )
        )

        # Export database credentials secret ARN
        # Applications can retrieve credentials using this ARN
        cdk.CfnOutput(
            self, "DatabaseCredentialsSecretArn",
            value=self.database.secret.secret_arn,
            description="ARN of the database credentials secret"
        )
