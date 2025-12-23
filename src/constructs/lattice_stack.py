"""
LatticeStack - Amazon VPC Lattice configuration for service-to-service networking.

Amazon VPC Lattice (launched March 2023) is an application networking service that
simplifies service-to-service connectivity, security, and monitoring across VPCs
and accounts.

This construct creates:
- Service Network (logical boundary for services)
- VPC Association (connects VPC to service network)
- Service definition with IAM authentication
- Target Group and Listener

Use Cases:
    - Microservices communication across VPCs
    - Service mesh without managing proxies
    - Cross-account service connectivity
    - Centralized traffic management

Architecture:
    ┌─────────────────────────────────────────────────────────┐
    │                    Service Network                      │
    │                                                         │
    │  ┌──────────────┐     ┌──────────────┐                 │
    │  │  VPC 1       │     │  VPC 2       │                 │
    │  │  ┌────────┐  │     │  ┌────────┐  │                 │
    │  │  │Service │◄─┼─────┼─►│Service │  │                 │
    │  │  │   A    │  │     │  │   B    │  │                 │
    │  │  └────────┘  │     │  └────────┘  │                 │
    │  └──────────────┘     └──────────────┘                 │
    └─────────────────────────────────────────────────────────┘

Trade-offs:
    - More complex setup than direct VPC peering
    - Adds latency for service calls (~1-5ms)
    - IAM authentication requires policy management
    - Not suitable for non-HTTP protocols

Cost Estimate (us-east-1):
    - Service Network: Free
    - VPC Association: $0.025/hour (~$18/month)
    - Data Processing: $0.025/GB

Security:
    - AWS IAM authentication by default
    - Fine-grained access policies per service
    - Traffic stays within AWS network

Originally created by Rahul Ladumor / InfraTales
https://github.com/InfraTales
https://infratales.com
"""

import aws_cdk as cdk
from aws_cdk import aws_vpclattice as lattice, aws_ec2 as ec2
from constructs import Construct


class LatticeStack(cdk.NestedStack):
    """Creates VPC Lattice service network for microservices communication."""

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        vpc: ec2.Vpc,
        environment_suffix: str,
        **kwargs
    ):
        super().__init__(scope, construct_id, **kwargs)

        # Service Network - logical boundary for services
        # Think of it as a "namespace" for your microservices
        self.service_network = lattice.CfnServiceNetwork(
            self, f"prod-lattice-network-{environment_suffix}",
            name=f"prod-lattice-network-{environment_suffix}",
            auth_type="AWS_IAM"  # Require IAM authentication
        )

        # VPC Association - connects this VPC to the service network
        # Services in this VPC can now communicate via Lattice
        lattice.CfnServiceNetworkVpcAssociation(
            self, f"prod-lattice-vpc-association-{environment_suffix}",
            service_network_identifier=self.service_network.ref,
            vpc_identifier=vpc.vpc_id
        )

        # Service definition for web application
        # Each microservice gets its own Service resource
        web_service = lattice.CfnService(
            self, f"prod-lattice-web-service-{environment_suffix}",
            name=f"prod-lattice-web-service-{environment_suffix}",
            auth_type="AWS_IAM"
        )

        # Associate service with service network
        # This makes the service discoverable within the network
        lattice.CfnServiceNetworkServiceAssociation(
            self, f"prod-lattice-service-association-{environment_suffix}",
            service_network_identifier=self.service_network.ref,
            service_identifier=web_service.ref
        )

        # Target Group - defines where traffic should be routed
        # In production, this would point to your actual targets (EC2, IP, Lambda)
        target_group = lattice.CfnTargetGroup(
            self, f"prod-lattice-target-group-{environment_suffix}",
            name=f"prod-lattice-target-group-{environment_suffix}",
            type="INSTANCE",  # Can be INSTANCE, IP, LAMBDA, or ALB
            config=lattice.CfnTargetGroup.TargetGroupConfigProperty(
                port=80,
                protocol="HTTP",
                vpc_identifier=vpc.vpc_id,
                health_check=lattice.CfnTargetGroup.HealthCheckConfigProperty(
                    enabled=True,
                    path="/health",
                    protocol="HTTP",
                    healthy_threshold_count=2,
                    unhealthy_threshold_count=3
                )
            )
        )

        # Listener - defines how traffic enters the service
        lattice.CfnListener(
            self, f"prod-lattice-listener-{environment_suffix}",
            service_identifier=web_service.ref,
            protocol="HTTP",
            port=80,
            default_action=lattice.CfnListener.DefaultActionProperty(
                forward=lattice.CfnListener.ForwardProperty(
                    target_groups=[
                        lattice.CfnListener.WeightedTargetGroupProperty(
                            target_group_identifier=target_group.ref,
                            weight=100
                        )
                    ]
                )
            )
        )

        # Outputs
        cdk.CfnOutput(
            self, "ServiceNetworkArn",
            value=self.service_network.attr_arn,
            description="VPC Lattice Service Network ARN"
        )

        cdk.CfnOutput(
            self, "ServiceNetworkId",
            value=self.service_network.attr_id,
            description="VPC Lattice Service Network ID"
        )
