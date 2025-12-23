"""
Unit tests for ComputeStack.

Originally created by Rahul Ladumor / InfraTales
https://github.com/InfraTales
https://infratales.com
"""

import unittest
import aws_cdk as cdk
from aws_cdk import aws_ec2 as ec2
from aws_cdk.assertions import Template, Match
from pytest import mark

from src.constructs.compute_stack import ComputeStack


@mark.describe("ComputeStack")
class TestComputeStack(unittest.TestCase):
    """Test cases for the ComputeStack"""

    def setUp(self):
        """Set up a fresh CDK app for each test"""
        self.app = cdk.App()
        self.stack = cdk.Stack(self.app, "TestStack")

        # Create VPC and security groups for testing
        self.vpc = ec2.Vpc(self.stack, "TestVPC")
        self.alb_sg = ec2.SecurityGroup(self.stack, "TestALBSG",
                                        vpc=self.vpc,
                                        description="Test ALB SG")
        self.web_sg = ec2.SecurityGroup(self.stack, "TestWebSG",
                                        vpc=self.vpc,
                                        description="Test Web SG")

    @mark.it("creates Application Load Balancer")
    def test_creates_alb(self):
        # ARRANGE
        env_suffix = "test"
        compute = ComputeStack(self.stack, "TestCompute",
                              vpc=self.vpc,
                              alb_security_group=self.alb_sg,
                              web_security_group=self.web_sg,
                              environment_suffix=env_suffix)
        template = Template.from_stack(compute)

        # ASSERT
        template.resource_count_is("AWS::ElasticLoadBalancingV2::LoadBalancer", 1)
        template.has_resource_properties("AWS::ElasticLoadBalancingV2::LoadBalancer", {
            "Type": "application",
            "Scheme": "internet-facing",
            "Name": f"prod-alb-{env_suffix}"
        })

    @mark.it("creates Auto Scaling Group with correct configuration")
    def test_creates_auto_scaling_group(self):
        # ARRANGE
        env_suffix = "test"
        compute = ComputeStack(self.stack, "TestCompute",
                              vpc=self.vpc,
                              alb_security_group=self.alb_sg,
                              web_security_group=self.web_sg,
                              environment_suffix=env_suffix)
        template = Template.from_stack(compute)

        # ASSERT
        template.resource_count_is("AWS::AutoScaling::AutoScalingGroup", 1)
        template.has_resource_properties("AWS::AutoScaling::AutoScalingGroup", {
            "MinSize": "2",
            "MaxSize": "6",
            "DesiredCapacity": "2",
            "HealthCheckGracePeriod": 300,
            "HealthCheckType": "ELB"
        })

    @mark.it("creates launch template for EC2 instances")
    def test_creates_launch_template(self):
        # ARRANGE
        env_suffix = "test"
        compute = ComputeStack(self.stack, "TestCompute",
                              vpc=self.vpc,
                              alb_security_group=self.alb_sg,
                              web_security_group=self.web_sg,
                              environment_suffix=env_suffix)
        template = Template.from_stack(compute)

        # ASSERT
        template.resource_count_is("AWS::EC2::LaunchTemplate", 1)
        template.has_resource_properties("AWS::EC2::LaunchTemplate", {
            "LaunchTemplateName": f"prod-launch-template-{env_suffix}",
            "LaunchTemplateData": Match.object_like({
                "InstanceType": "t3.micro",
                "Monitoring": Match.object_like({
                    "Enabled": True
                })
            })
        })

    @mark.it("creates CPU-based scaling policy")
    def test_creates_scaling_policy(self):
        # ARRANGE
        env_suffix = "test"
        compute = ComputeStack(self.stack, "TestCompute",
                              vpc=self.vpc,
                              alb_security_group=self.alb_sg,
                              web_security_group=self.web_sg,
                              environment_suffix=env_suffix)
        template = Template.from_stack(compute)

        # ASSERT
        template.resource_count_is("AWS::AutoScaling::ScalingPolicy", 1)
        template.has_resource_properties("AWS::AutoScaling::ScalingPolicy", {
            "PolicyType": "TargetTrackingScaling",
            "TargetTrackingConfiguration": Match.object_like({
                "TargetValue": 70,
                "PredefinedMetricSpecification": Match.object_like({
                    "PredefinedMetricType": "ASGAverageCPUUtilization"
                })
            })
        })

    @mark.it("exposes load balancer and auto scaling group")
    def test_exposes_resources(self):
        # ARRANGE
        env_suffix = "test"
        compute = ComputeStack(self.stack, "TestCompute",
                              vpc=self.vpc,
                              alb_security_group=self.alb_sg,
                              web_security_group=self.web_sg,
                              environment_suffix=env_suffix)

        # ASSERT
        assert compute.load_balancer is not None
        assert compute.auto_scaling_group is not None
        assert compute.ec2_role is not None
