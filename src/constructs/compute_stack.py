"""
ComputeStack - ALB, Auto Scaling, and EC2 instance configuration.

This construct creates the compute layer including:
- Application Load Balancer (internet-facing)
- Auto Scaling Group with launch template
- EC2 instances with user data script
- CPU-based scaling policy

Architecture:
    Internet → ALB (public subnets) → ASG/EC2 (private subnets)

Auto Scaling Configuration:
    Min: 2 instances (for high availability)
    Max: 6 instances (cost control)
    Scale up when CPU > 70%
    Cooldown: 5 minutes

Instance Configuration:
    Type: t3.micro (burstable, 2 vCPU, 1GB RAM)
    AMI: Amazon Linux 2023
    User Data: Apache HTTP server installation

Trade-offs:
    - t3.micro has limited CPU credits - upgrade for sustained workloads
    - HTTP only by default - SSL certificate requires domain validation
    - 5-minute cooldown may be slow for traffic spikes
    - Min 2 instances adds cost but provides availability

Security:
    - EC2 instances in private subnets (no direct internet access)
    - IAM role with CloudWatch and SSM permissions
    - Security group allows only ALB traffic
    - Detailed monitoring enabled

Cost Estimate (us-east-1):
    - ALB: ~$16/month + $0.008/LCU-hour
    - EC2 (2x t3.micro): ~$15/month
    - NAT Gateway: ~$32/month per AZ

Originally created by Rahul Ladumor / InfraTales
https://github.com/InfraTales
https://infratales.com
"""

import aws_cdk as cdk
from aws_cdk import (
    aws_ec2 as ec2,
    aws_elasticloadbalancingv2 as elbv2,
    aws_autoscaling as autoscaling,
    aws_iam as iam
)
from constructs import Construct


class ComputeStack(cdk.NestedStack):
    """Creates compute resources including ALB, ASG, and EC2 instances."""

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        vpc: ec2.Vpc,
        alb_security_group: ec2.SecurityGroup,
        web_security_group: ec2.SecurityGroup,
        environment_suffix: str,
        **kwargs
    ):
        super().__init__(scope, construct_id, **kwargs)

        # IAM Role for EC2 instances
        # Follows least-privilege principle with specific managed policies
        self.ec2_role = iam.Role(
            self, f"prod-ec2-role-{environment_suffix}",
            assumed_by=iam.ServicePrincipal("ec2.amazonaws.com"),
            role_name=f"prod-ec2-role-{environment_suffix}",
            managed_policies=[
                # CloudWatch agent for metrics and logs
                iam.ManagedPolicy.from_aws_managed_policy_name("CloudWatchAgentServerPolicy"),
                # SSM for secure instance management (no SSH needed)
                iam.ManagedPolicy.from_aws_managed_policy_name("AmazonSSMManagedInstanceCore")
            ]
        )

        # User data script for web server setup
        user_data = ec2.UserData.for_linux()
        user_data.add_commands(
            "#!/bin/bash",
            "yum update -y",
            "yum install -y httpd",
            "systemctl start httpd",
            "systemctl enable httpd",
            "echo '<h1>Production Web Server</h1>' > /var/www/html/index.html",
            "echo '<p>Environment: " + environment_suffix + "</p>' >> /var/www/html/index.html",
            # Install CloudWatch agent for monitoring
            "yum install -y amazon-cloudwatch-agent",
            "systemctl enable amazon-cloudwatch-agent"
        )

        # Launch template for ASG instances
        launch_template = ec2.LaunchTemplate(
            self, f"prod-launch-template-{environment_suffix}",
            launch_template_name=f"prod-launch-template-{environment_suffix}",
            instance_type=ec2.InstanceType.of(
                ec2.InstanceClass.BURSTABLE3,
                ec2.InstanceSize.MICRO
            ),
            machine_image=ec2.AmazonLinuxImage(
                generation=ec2.AmazonLinuxGeneration.AMAZON_LINUX_2023
            ),
            security_group=web_security_group,
            user_data=user_data,
            role=self.ec2_role,
            detailed_monitoring=True  # 1-minute CloudWatch metrics
        )

        # Auto Scaling Group
        self.auto_scaling_group = autoscaling.AutoScalingGroup(
            self, f"prod-asg-{environment_suffix}",
            auto_scaling_group_name=f"prod-asg-{environment_suffix}",
            vpc=vpc,
            launch_template=launch_template,
            min_capacity=2,  # Always at least 2 for availability
            max_capacity=6,  # Cap at 6 for cost control
            desired_capacity=2,
            vpc_subnets=ec2.SubnetSelection(
                subnet_type=ec2.SubnetType.PRIVATE_WITH_EGRESS
            ),
            health_check=autoscaling.HealthCheck.elb(
                grace=cdk.Duration.seconds(300)  # 5 min grace period
            ),
            update_policy=autoscaling.UpdatePolicy.rolling_update(
                min_instances_in_service=1,  # Always keep at least 1 healthy
                max_batch_size=1,
                pause_time=cdk.Duration.minutes(5)
            )
        )

        # CPU-based scaling policy
        # Scale out when average CPU exceeds 70%
        self.auto_scaling_group.scale_on_cpu_utilization(
            f"prod-cpu-scaling-{environment_suffix}",
            target_utilization_percent=70,
            cooldown=cdk.Duration.minutes(5)
        )

        # SSL Certificate - disabled for testing
        # In production, uncomment and configure with your domain:
        # from aws_cdk import aws_certificatemanager as acm
        # self.certificate = acm.Certificate(
        #     self, f"prod-ssl-cert-{environment_suffix}",
        #     domain_name=f"app-{environment_suffix}.example.com",
        #     subject_alternative_names=[f"*.app-{environment_suffix}.example.com"],
        #     validation=acm.CertificateValidation.from_dns()
        # )
        self.certificate = None  # For testing without SSL

        # Application Load Balancer
        self.load_balancer = elbv2.ApplicationLoadBalancer(
            self, f"prod-alb-{environment_suffix}",
            vpc=vpc,
            load_balancer_name=f"prod-alb-{environment_suffix}",
            internet_facing=True,
            security_group=alb_security_group,
            vpc_subnets=ec2.SubnetSelection(
                subnet_type=ec2.SubnetType.PUBLIC
            )
        )

        # Target Group with health checks
        target_group = elbv2.ApplicationTargetGroup(
            self, f"prod-tg-{environment_suffix}",
            target_group_name=f"prod-tg-{environment_suffix}",
            port=80,
            protocol=elbv2.ApplicationProtocol.HTTP,
            vpc=vpc,
            targets=[self.auto_scaling_group],
            health_check=elbv2.HealthCheck(
                path="/",
                healthy_http_codes="200",
                interval=cdk.Duration.seconds(30),
                timeout=cdk.Duration.seconds(5),
                healthy_threshold_count=2,
                unhealthy_threshold_count=3
            )
        )

        # HTTP Listener (for testing)
        # In production, redirect HTTP to HTTPS
        self.load_balancer.add_listener(
            f"prod-http-listener-{environment_suffix}",
            port=80,
            protocol=elbv2.ApplicationProtocol.HTTP,
            default_target_groups=[target_group]
        )

        # HTTPS Listener - uncomment for production with valid certificate:
        # self.load_balancer.add_listener(
        #     f"prod-https-listener-{environment_suffix}",
        #     port=443,
        #     protocol=elbv2.ApplicationProtocol.HTTPS,
        #     certificates=[self.certificate],
        #     default_target_groups=[target_group]
        # )
        #
        # Redirect HTTP to HTTPS:
        # self.load_balancer.add_redirect(
        #     source_port=80,
        #     source_protocol=elbv2.ApplicationProtocol.HTTP,
        #     target_port=443,
        #     target_protocol=elbv2.ApplicationProtocol.HTTPS
        # )
