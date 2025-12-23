# Getting Started Guide

Step-by-step instructions to deploy the production-ready AWS web application infrastructure.

---

**Originally created by Rahul Ladumor / InfraTales**
https://github.com/InfraTales
https://infratales.com

---

## Prerequisites

### Required Tools

| Tool | Version | Installation |
|------|---------|--------------|
| Python | 3.9+ | [python.org](https://python.org) |
| AWS CLI | 2.0+ | `brew install awscli` or [AWS docs](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html) |
| AWS CDK | 2.100+ | `npm install -g aws-cdk` |
| Node.js | 18+ | Required for CDK CLI |
| Git | 2.0+ | `brew install git` |

### AWS Account Setup

1. **AWS Account**: You need an AWS account with admin access
2. **IAM User/Role**: Create an IAM user or role with `AdministratorAccess`
3. **Access Keys**: Generate access keys (or use IAM Identity Center)

### Configure AWS CLI

```bash
# Configure with access keys
aws configure

# Or use SSO
aws configure sso

# Verify configuration
aws sts get-caller-identity
```

Expected output:
```json
{
    "UserId": "AIDAXXXXXXXXXX",
    "Account": "123456789012",
    "Arn": "arn:aws:iam::123456789012:user/your-user"
}
```

## Installation

### Step 1: Clone the Repository

```bash
git clone https://github.com/InfraTales/production-ready-aws-web-app.git
cd production-ready-aws-web-app
```

### Step 2: Create Python Virtual Environment

```bash
# Create virtual environment
python -m venv .venv

# Activate (macOS/Linux)
source .venv/bin/activate

# Activate (Windows)
.venv\Scripts\activate
```

### Step 3: Install Dependencies

```bash
# Install production dependencies
pip install -r requirements.txt

# Install development dependencies (for testing)
pip install -r requirements-dev.txt
```

### Step 4: Bootstrap CDK (First Time Only)

CDK bootstrap creates an S3 bucket and IAM roles that CDK needs:

```bash
# Bootstrap default account/region
cdk bootstrap

# Bootstrap specific account/region
cdk bootstrap aws://123456789012/us-east-1
```

Expected output:
```
⏳  Bootstrapping environment aws://123456789012/us-east-1...
✅  Environment aws://123456789012/us-east-1 bootstrapped
```

## Deployment

### Step 1: Synthesize CloudFormation

Generate and review the CloudFormation template:

```bash
cdk synth
```

This creates templates in `cdk.out/`. Review them if needed.

### Step 2: Review Changes

See what will be created:

```bash
cdk diff
```

Expected output shows resources to be created (all green `+` for first deployment).

### Step 3: Deploy

```bash
# Deploy to default environment (dev)
cdk deploy

# Deploy to specific environment
cdk deploy -c environmentSuffix=staging

# Deploy with specific region
CDK_DEFAULT_REGION=us-east-1 cdk deploy

# Deploy with auto-approval (CI/CD)
cdk deploy --require-approval never
```

### Step 4: Wait for Deployment

The deployment takes approximately 15-20 minutes. You'll see progress updates:

```
ProductionWebAppdev: creating CloudFormation changeset...
[████████████████████████████████████████████████████████] (45/45)

✅  ProductionWebAppdev

Outputs:
ProductionWebAppdev.VPCId = vpc-0a1b2c3d4e5f6g7h8
ProductionWebAppdev.LoadBalancerDNS = prod-alb-dev-123456789.us-east-1.elb.amazonaws.com
ProductionWebAppdev.DatabaseEndpoint = prod-database-dev.xxxxx.us-east-1.rds.amazonaws.com
```

### Step 5: Verify Deployment

Test the load balancer:

```bash
# Get the ALB DNS from outputs
curl http://prod-alb-dev-123456789.us-east-1.elb.amazonaws.com
```

Expected response:
```html
<h1>Production Web Server</h1>
<p>Environment: dev</p>
```

## Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `CDK_DEFAULT_ACCOUNT` | AWS account ID | From AWS CLI |
| `CDK_DEFAULT_REGION` | AWS region | `us-east-1` |
| `REPOSITORY` | Repository tag | `production-ready-aws-web-app` |
| `COMMIT_AUTHOR` | Author tag | `infratales` |

### CDK Context

| Context Key | Description | Default |
|-------------|-------------|---------|
| `environmentSuffix` | Environment identifier | `dev` |

Example:
```bash
cdk deploy -c environmentSuffix=prod
```

### Customizing the Deployment

#### Change Instance Size

Edit `src/constructs/compute_stack.py`:

```python
instance_type=ec2.InstanceType.of(
    ec2.InstanceClass.BURSTABLE3,
    ec2.InstanceSize.SMALL  # Changed from MICRO
)
```

#### Enable SSL/HTTPS

1. Register a domain in Route 53 or have DNS access
2. Uncomment certificate code in `compute_stack.py`:

```python
from aws_cdk import aws_certificatemanager as acm

self.certificate = acm.Certificate(
    self, f"prod-ssl-cert-{environment_suffix}",
    domain_name=f"app.example.com",
    validation=acm.CertificateValidation.from_dns()
)
```

3. Uncomment HTTPS listener configuration

#### Enable Multi-AZ RDS

Edit `src/constructs/database_stack.py`:

```python
multi_az=True,  # Changed from False
```

## Running Tests

### Unit Tests

```bash
# Run all tests
pytest

# Run with verbose output
pytest -v

# Run specific test file
pytest tests/unit/test_main_stack.py

# Run with coverage
pytest --cov=src --cov-report=html
open htmlcov/index.html
```

### Validate Synthesized Template

```bash
# Synthesize and validate
cdk synth
cd cdk.out
terraform validate  # If using CDKTF

# Or use cfn-lint
pip install cfn-lint
cfn-lint cdk.out/*.template.json
```

## Cleanup

### Destroy All Resources

```bash
# Destroy stack
cdk destroy

# Confirm when prompted
Are you sure you want to delete: ProductionWebAppdev (y/n)? y
```

### Manual Cleanup (if needed)

Some resources may need manual deletion:

1. **S3 Buckets**: Empty and delete
   ```bash
   aws s3 rm s3://prod-app-bucket-dev-xxx --recursive
   aws s3 rb s3://prod-app-bucket-dev-xxx
   ```

2. **CloudWatch Log Groups**: Delete via console or CLI

3. **Secrets**: Delete from Secrets Manager
   ```bash
   aws secretsmanager delete-secret --secret-id prod-db-credentials-dev --force-delete-without-recovery
   ```

## Troubleshooting

### Common Issues

#### CDK Bootstrap Failed

```
Error: This stack uses assets, so the toolkit stack must be deployed
```

**Solution**: Run `cdk bootstrap` first.

#### IAM Permissions Error

```
Error: User: arn:aws:iam::xxx is not authorized to perform: cloudformation:CreateStack
```

**Solution**: Ensure IAM user/role has `AdministratorAccess` or equivalent.

#### NAT Gateway Limit

```
Error: You have reached the maximum number of NAT gateways
```

**Solution**: Request limit increase or use single NAT gateway.

#### VPC Quota Exceeded

```
Error: The maximum number of VPCs has been reached
```

**Solution**: Delete unused VPCs or request quota increase.

### Debug Mode

```bash
# Enable CDK debug output
CDK_DEBUG=true cdk deploy

# Verbose AWS CLI
aws --debug s3 ls
```

## Next Steps

After successful deployment:

1. **Configure DNS**: Point your domain to the ALB
2. **Enable HTTPS**: Set up SSL certificate
3. **Set Up Monitoring**: Configure SNS email subscription
4. **Review Security**: Run AWS Security Hub scan
5. **Optimize Costs**: Review Reserved Instance recommendations

---

Originally created by Rahul Ladumor / InfraTales
https://github.com/InfraTales
https://infratales.com
