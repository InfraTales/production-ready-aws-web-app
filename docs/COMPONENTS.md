# Component Documentation

Detailed documentation for each infrastructure construct in this project.

---

**Originally created by Rahul Ladumor / InfraTales**
https://github.com/InfraTales
https://infratales.com

---

## Table of Contents

- [NetworkingStack](#networkingstack)
- [StorageStack](#storagestack)
- [DatabaseStack](#databasestack)
- [ComputeStack](#computestack)
- [MonitoringStack](#monitoringstack)
- [AppRunnerStack](#apprunnerstack)
- [LatticeStack](#latticestack)

---

## NetworkingStack

**Location**: `src/constructs/networking_stack.py`

### Purpose

Creates the foundational network infrastructure including VPC, subnets, and security groups.

### Resources Created

| Resource | Name Pattern | Description |
|----------|--------------|-------------|
| VPC | `prod-vpc-{env}` | Main VPC with 10.0.0.0/16 CIDR |
| Public Subnets | `prod-public-subnet-{env}` | For ALB, NAT Gateway |
| Private Subnets | `prod-private-subnet-{env}` | For EC2, AppRunner |
| Isolated Subnets | `prod-database-subnet-{env}` | For RDS (no internet) |
| ALB Security Group | `prod-alb-sg-{env}` | Allows HTTP/HTTPS from internet |
| Web Security Group | `prod-web-sg-{env}` | Allows traffic from ALB |
| Database Security Group | `prod-database-sg-{env}` | Allows MySQL from web servers |
| S3 VPC Endpoint | `prod-s3-endpoint-{env}` | Gateway endpoint for S3 |

### Configuration Options

```python
# Exposed attributes
networking.vpc                 # The VPC
networking.alb_sg             # ALB security group
networking.web_sg             # Web server security group
networking.database_sg        # Database security group
```

### Trade-offs

| Choice | Pro | Con |
|--------|-----|-----|
| 3 AZs | High availability | Higher NAT Gateway costs |
| VPC Endpoint | Reduced NAT costs | Additional complexity |
| CIDR /16 | Room for growth | Large IP range unused |

---

## StorageStack

**Location**: `src/constructs/storage_stack.py`

### Purpose

Creates S3 buckets for application data, access logs, and backups with proper security and lifecycle policies.

### Resources Created

| Resource | Name Pattern | Description |
|----------|--------------|-------------|
| Access Logs Bucket | `prod-access-logs-{env}-{account}-{region}-primary-4` | Stores S3 access logs |
| Application Bucket | `prod-app-bucket-{env}-{account}-{region}-primary-4` | Main application storage |
| Backup Bucket | `prod-backup-bucket-{env}-{account}-{region}-primary-4` | Database backups |

### Lifecycle Policies

**Application Bucket:**
```
Day 0-30:   Standard Storage
Day 30-90:  Infrequent Access (IA)
Day 90+:    Glacier
```

**Backup Bucket:**
```
Day 0-30:   Standard Storage
Day 30-365: Glacier
Day 365+:   Deep Archive
```

**Access Logs Bucket:**
```
Day 90:     Expired (deleted)
```

### Configuration Options

```python
# Exposed attributes
storage.access_logs_bucket    # Access logs bucket
storage.app_bucket           # Main application bucket
storage.backup_bucket        # Backup bucket
```

### Security

- All buckets block public access
- S3-managed encryption (AES-256)
- Access logging enabled for app bucket
- Versioning enabled for app and backup buckets

---

## DatabaseStack

**Location**: `src/constructs/database_stack.py`

### Purpose

Creates an RDS MySQL database with encryption, automated backups, and Secrets Manager integration.

### Resources Created

| Resource | Name Pattern | Description |
|----------|--------------|-------------|
| RDS Instance | `prod-database-{env}` | MySQL 8.0 database |
| Subnet Group | `prod-db-subnet-group-{env}` | Database subnet group |
| Secret | `prod-db-credentials-{env}` | Auto-generated credentials |

### Database Configuration

| Setting | Value | Notes |
|---------|-------|-------|
| Engine | MySQL 8.0.42 | Latest stable |
| Instance Class | db.t3.micro | Upgrade for production |
| Storage | 20-100 GB | Auto-scaling |
| Multi-AZ | No | Enable for production |
| Encryption | Yes | AWS-managed keys |
| Backup Retention | 7 days | Automated backups |
| Deletion Protection | No | Enable for production |

### Accessing Credentials

```python
# Retrieve from Secrets Manager
import boto3
import json

secrets = boto3.client('secretsmanager')
secret = secrets.get_secret_value(SecretId='prod-db-credentials-dev')
credentials = json.loads(secret['SecretString'])

host = credentials['host']
username = credentials['username']
password = credentials['password']
```

### Configuration Options

```python
# Exposed attributes
database.database             # RDS DatabaseInstance
database.database.secret     # The Secrets Manager secret
```

---

## ComputeStack

**Location**: `src/constructs/compute_stack.py`

### Purpose

Creates compute infrastructure including ALB, Auto Scaling Group, and EC2 instances.

### Resources Created

| Resource | Name Pattern | Description |
|----------|--------------|-------------|
| IAM Role | `prod-ec2-role-{env}` | EC2 instance role |
| Launch Template | `prod-launch-template-{env}` | EC2 configuration |
| Auto Scaling Group | `prod-asg-{env}` | Manages EC2 fleet |
| ALB | `prod-alb-{env}` | Application Load Balancer |
| Target Group | `prod-tg-{env}` | ALB target group |
| Scaling Policy | `prod-cpu-scaling-{env}` | CPU-based scaling |

### Auto Scaling Configuration

| Setting | Value | Description |
|---------|-------|-------------|
| Min Capacity | 2 | Always at least 2 instances |
| Max Capacity | 6 | Cost control |
| Desired | 2 | Starting capacity |
| Scaling Target | 70% CPU | Triggers scale-out |
| Cooldown | 5 minutes | Between scaling actions |

### EC2 Instance Configuration

| Setting | Value |
|---------|-------|
| Instance Type | t3.micro |
| AMI | Amazon Linux 2023 |
| Detailed Monitoring | Enabled |
| User Data | Apache HTTP server |

### Health Checks

| Check | Configuration |
|-------|---------------|
| ALB Health Check | Path: `/`, Interval: 30s |
| ASG Health Check | Type: ELB, Grace: 300s |

### Configuration Options

```python
# Exposed attributes
compute.load_balancer         # Application Load Balancer
compute.auto_scaling_group    # Auto Scaling Group
compute.ec2_role             # IAM role for EC2
compute.certificate          # SSL certificate (None by default)
```

---

## MonitoringStack

**Location**: `src/constructs/monitoring_stack.py`

### Purpose

Creates CloudWatch monitoring including alarms, dashboard, and SNS notifications.

### Resources Created

| Resource | Name Pattern | Description |
|----------|--------------|-------------|
| SNS Topic | `prod-alerts-{env}` | Alert notifications |
| 5xx Alarm | `prod-5xx-errors-{env}` | Server error alarm |
| CPU Alarm | `prod-high-cpu-{env}` | CPU utilization alarm |
| Response Time Alarm | `prod-response-time-{env}` | Latency alarm |
| Dashboard | `prod-dashboard-{env}` | CloudWatch dashboard |

### Alarm Configurations

**5xx Error Alarm:**
```
Metric: ELB_5XX_COUNT (Sum)
Threshold: >= 5 errors
Period: 5 minutes
Evaluation: 2 periods
Missing Data: Not breaching
```

**CPU Alarm:**
```
Metric: CPUUtilization (Average)
Threshold: > 80%
Period: 5 minutes
Evaluation: 3 periods (15 min sustained)
Missing Data: Missing (alerts)
```

**Response Time Alarm:**
```
Metric: TargetResponseTime (Average)
Threshold: > 2 seconds
Period: 5 minutes
Evaluation: 2 periods
Missing Data: Not breaching
```

### Dashboard Widgets

1. ALB Request Count
2. ALB Response Time
3. HTTP Status Codes (3xx, 4xx, 5xx)
4. Auto Scaling Group CPU Utilization

### Configuration Options

```python
# Exposed attributes
monitoring.alert_topic        # SNS topic
monitoring.error_5xx_alarm    # 5xx error alarm
monitoring.cpu_alarm          # CPU alarm
monitoring.response_time_alarm # Response time alarm
monitoring.dashboard          # CloudWatch dashboard
```

---

## AppRunnerStack

**Location**: `src/constructs/apprunner_stack.py`

### Purpose

Creates an AWS AppRunner service for containerized application deployment with VPC connectivity.

### Resources Created

| Resource | Name Pattern | Description |
|----------|--------------|-------------|
| IAM Role | `prod-apprunner-instance-role-{env}` | Container execution role |
| VPC Connector | `prod-apprunner-vpc-connector-{env}` | VPC access |
| Auto Scaling Config | `prod-apprunner-scaling-{env}` | Scaling configuration |
| Service | `prod-apprunner-service-{env}` | AppRunner service |

### Service Configuration

| Setting | Value |
|---------|-------|
| CPU | 0.25 vCPU |
| Memory | 0.5 GB |
| Max Concurrency | 100 requests/instance |
| Min Instances | 1 |
| Max Instances | 10 |
| Auto Deployments | Disabled |

### Health Check

```
Protocol: HTTP
Path: /
Interval: 10 seconds
Timeout: 5 seconds
Healthy Threshold: 1
Unhealthy Threshold: 5
```

### Configuration Options

```python
# Exposed attributes
apprunner.apprunner_service   # CfnService
```

---

## LatticeStack

**Location**: `src/constructs/lattice_stack.py`

### Purpose

Creates VPC Lattice resources for service-to-service networking with IAM authentication.

### Resources Created

| Resource | Name Pattern | Description |
|----------|--------------|-------------|
| Service Network | `prod-lattice-network-{env}` | Logical service grouping |
| VPC Association | `prod-lattice-vpc-association-{env}` | Connects VPC to network |
| Service | `prod-lattice-web-service-{env}` | Web application service |
| Service Association | `prod-lattice-service-association-{env}` | Links service to network |
| Target Group | `prod-lattice-target-group-{env}` | Traffic routing target |
| Listener | `prod-lattice-listener-{env}` | HTTP listener on port 80 |

### Authentication

All services use AWS IAM authentication (`auth_type: "AWS_IAM"`).

### Target Group Configuration

| Setting | Value |
|---------|-------|
| Type | INSTANCE |
| Port | 80 |
| Protocol | HTTP |
| Health Check Path | /health |
| Healthy Threshold | 2 |
| Unhealthy Threshold | 3 |

### Configuration Options

```python
# Exposed attributes
lattice.service_network       # CfnServiceNetwork
```

---

## Common Patterns

### Accessing Stack Outputs

```python
from src.main_stack import MainStack

# After deployment, outputs are available via CloudFormation
# VPCId, LoadBalancerDNS, DatabaseEndpoint, etc.
```

### Customizing Environment Suffix

```bash
# Via CDK context
cdk deploy -c environmentSuffix=prod

# Via props
MainStackProps(environment_suffix="staging")
```

### Resource Tagging

All resources are tagged via the app-level tags in `app.py`:

```python
Tags.of(app).add('Environment', environment_suffix)
Tags.of(app).add('Repository', repository_name)
Tags.of(app).add('Author', commit_author)
Tags.of(app).add('Project', 'production-web-app')
Tags.of(app).add('ManagedBy', 'aws-cdk')
```

---

Originally created by Rahul Ladumor / InfraTales
https://github.com/InfraTales
https://infratales.com
