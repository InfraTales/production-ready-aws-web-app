# Basic Setup Example

A minimal example demonstrating how to use the production-ready AWS web application infrastructure.

---

**Originally created by Rahul Ladumor / InfraTales**
https://github.com/InfraTales
https://infratales.com

---

## Quick Start

### Prerequisites

- AWS CLI configured
- CDK CLI installed (`npm install -g aws-cdk`)
- Python 3.9+

### Deploy

```bash
# From the repository root
cd ../..

# Bootstrap (first time only)
cdk bootstrap

# Deploy with default settings
cdk deploy

# Deploy to production
cdk deploy -c environmentSuffix=prod
```

### Verify Deployment

```bash
# Get outputs
aws cloudformation describe-stacks \
  --stack-name ProductionWebAppdev \
  --query 'Stacks[0].Outputs'

# Test ALB endpoint
curl http://$(aws cloudformation describe-stacks \
  --stack-name ProductionWebAppdev \
  --query 'Stacks[0].Outputs[?OutputKey==`LoadBalancerDNS`].OutputValue' \
  --output text)
```

### Clean Up

```bash
cdk destroy
```

## Customization Examples

### Change Instance Size

```python
# In src/constructs/compute_stack.py
instance_type=ec2.InstanceType.of(
    ec2.InstanceClass.BURSTABLE3,
    ec2.InstanceSize.SMALL  # Changed from MICRO
)
```

### Enable Multi-AZ RDS

```python
# In src/constructs/database_stack.py
multi_az=True,  # Changed from False
```

### Add Custom Tags

```python
# In app.py
Tags.of(app).add('CostCenter', 'engineering')
Tags.of(app).add('Team', 'platform')
```

## Output Values

After deployment, you'll have access to:

| Output | Description | Example |
|--------|-------------|---------|
| VPCId | VPC identifier | vpc-0a1b2c3d4e5f6g7h8 |
| LoadBalancerDNS | ALB endpoint | prod-alb-dev-xxx.us-east-1.elb.amazonaws.com |
| DatabaseEndpoint | RDS hostname | prod-database-dev.xxx.us-east-1.rds.amazonaws.com |

## Next Steps

1. Configure DNS to point to ALB
2. Enable HTTPS with ACM certificate
3. Set up CI/CD pipeline
4. Configure monitoring alerts email

---

Originally created by Rahul Ladumor / InfraTales
https://github.com/InfraTales
https://infratales.com
