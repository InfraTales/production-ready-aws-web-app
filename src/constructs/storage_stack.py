"""
StorageStack - S3 storage configuration with access logging and encryption.

This construct creates S3 buckets for:
- Access logs: Stores access logs from application bucket (90-day retention)
- Application: Main bucket with versioning and lifecycle transitions
- Backup: Database backups with long-term retention (Glacier/Deep Archive)

Storage Lifecycle:
    Application Bucket:
        0-30 days   → Standard Storage
        30-90 days  → Infrequent Access (IA)
        90+ days    → Glacier

    Backup Bucket:
        0-30 days   → Standard Storage
        30-365 days → Glacier
        365+ days   → Deep Archive

Cost Optimization:
    - Lifecycle rules automatically transition objects to cheaper storage
    - Access logs bucket has 90-day expiration (no versioning)
    - All buckets use S3-managed encryption (free)

Security:
    - All buckets block public access
    - Server-side encryption enabled
    - Access logs enabled for application bucket

Originally created by Rahul Ladumor / InfraTales
https://github.com/InfraTales
https://infratales.com
"""

import aws_cdk as cdk
from aws_cdk import aws_s3 as s3
from constructs import Construct


class StorageStack(cdk.NestedStack):
    """Creates S3 buckets with proper security and logging configuration."""

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        environment_suffix: str,
        **kwargs
    ):
        super().__init__(scope, construct_id, **kwargs)

        # Access logs bucket - stores logs from application bucket
        # No versioning needed for logs, 90-day retention for compliance
        self.access_logs_bucket = s3.Bucket(
            self, f"prod-access-logs-{environment_suffix}",
            bucket_name=f"prod-access-logs-{environment_suffix}-{cdk.Aws.ACCOUNT_ID}-{cdk.Aws.REGION}-primary-4",
            encryption=s3.BucketEncryption.S3_MANAGED,
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            versioned=False,
            lifecycle_rules=[
                s3.LifecycleRule(
                    id="DeleteOldAccessLogs",
                    expiration=cdk.Duration.days(90),
                    enabled=True
                )
            ]
        )

        # Main application bucket - stores application data
        # Versioning enabled, lifecycle transitions for cost optimization
        self.app_bucket = s3.Bucket(
            self, f"prod-app-bucket-{environment_suffix}",
            bucket_name=f"prod-app-bucket-{environment_suffix}-{cdk.Aws.ACCOUNT_ID}-{cdk.Aws.REGION}-primary-4",
            encryption=s3.BucketEncryption.S3_MANAGED,
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            versioned=True,
            server_access_logs_bucket=self.access_logs_bucket,
            server_access_logs_prefix="access-logs/",
            lifecycle_rules=[
                s3.LifecycleRule(
                    id="TransitionToIA",
                    transitions=[
                        # Move to Infrequent Access after 30 days
                        s3.Transition(
                            storage_class=s3.StorageClass.INFREQUENT_ACCESS,
                            transition_after=cdk.Duration.days(30)
                        ),
                        # Move to Glacier after 90 days
                        s3.Transition(
                            storage_class=s3.StorageClass.GLACIER,
                            transition_after=cdk.Duration.days(90)
                        )
                    ],
                    enabled=True
                )
            ]
        )

        # Backup bucket for database backups - long-term retention
        # Uses Glacier and Deep Archive for cost-effective long-term storage
        self.backup_bucket = s3.Bucket(
            self, f"prod-backup-bucket-{environment_suffix}",
            bucket_name=f"prod-backup-bucket-{environment_suffix}-{cdk.Aws.ACCOUNT_ID}-{cdk.Aws.REGION}-primary-4",
            encryption=s3.BucketEncryption.S3_MANAGED,
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            versioned=True,
            lifecycle_rules=[
                s3.LifecycleRule(
                    id="BackupRetention",
                    transitions=[
                        # Move to Glacier after 30 days
                        s3.Transition(
                            storage_class=s3.StorageClass.GLACIER,
                            transition_after=cdk.Duration.days(30)
                        ),
                        # Move to Deep Archive after 1 year
                        s3.Transition(
                            storage_class=s3.StorageClass.DEEP_ARCHIVE,
                            transition_after=cdk.Duration.days(365)
                        )
                    ],
                    enabled=True
                )
            ]
        )

        # Outputs
        cdk.CfnOutput(
            self, "AppBucketName",
            value=self.app_bucket.bucket_name,
            description="Main application S3 bucket name"
        )

        cdk.CfnOutput(
            self, "BackupBucketName",
            value=self.backup_bucket.bucket_name,
            description="Backup S3 bucket name"
        )
