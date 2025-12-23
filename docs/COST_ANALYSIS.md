# Cost Analysis

Detailed cost breakdown and optimization strategies for the production-ready AWS web application infrastructure.

---

**Originally created by Rahul Ladumor / InfraTales**
https://github.com/InfraTales
https://infratales.com

---

## Monthly Cost Summary

### Default Configuration (us-east-1)

| Service | Resource | Unit Price | Qty | Monthly Cost |
|---------|----------|------------|-----|--------------|
| **EC2** | t3.micro instances | $0.0104/hr | 2x 730hrs | $15.18 |
| **RDS** | db.t3.micro (Single-AZ) | $0.017/hr | 730hrs | $12.41 |
| **RDS Storage** | 20GB GP2 | $0.115/GB | 20GB | $2.30 |
| **ALB** | Application Load Balancer | $0.0225/hr | 730hrs | $16.43 |
| **ALB** | LCU (minimal) | $0.008/LCU-hr | ~10 | $5.84 |
| **NAT Gateway** | Per AZ | $0.045/hr | 3x 730hrs | $98.55 |
| **NAT Gateway** | Data Processing | $0.045/GB | ~10GB | $0.45 |
| **S3** | Standard Storage | $0.023/GB | ~1GB | $0.02 |
| **CloudWatch** | Alarms | $0.10/alarm | 3 | $0.30 |
| **CloudWatch** | Dashboard | Free | 1 | $0.00 |
| **SNS** | Notifications | Free tier | - | $0.00 |
| **AppRunner** | Compute (0.25 vCPU) | $0.064/vCPU-hr | ~100hrs | $1.60 |
| **AppRunner** | Memory (0.5 GB) | $0.007/GB-hr | ~100hrs | $0.35 |
| **VPC Lattice** | VPC Association | $0.025/hr | 730hrs | $18.25 |
| **Secrets Manager** | Secret | $0.40/secret | 1 | $0.40 |
| | | | **Total** | **~$172/month** |

## Cost by Component

### Networking (~$99/month)

```
NAT Gateway (3 AZs):     $98.55
VPC Endpoint (S3):       $0.00 (Gateway endpoint free)
VPC:                     $0.00 (No charge for VPC itself)
─────────────────────────────────
Total:                   ~$99/month
```

**Optimization Options:**
- Single NAT Gateway: Save ~$65/month (reduce HA)
- NAT Instance: Save ~$80/month (more management)

### Compute (~$37/month)

```
EC2 (2x t3.micro):       $15.18
ALB:                     $16.43
ALB LCU:                 $5.84 (varies with traffic)
─────────────────────────────────
Total:                   ~$37/month
```

**Optimization Options:**
- Reserved Instances (1yr): Save ~30% (~$5/month)
- Spot Instances: Save ~70% (~$10/month, less reliable)

### Database (~$15/month)

```
RDS db.t3.micro:         $12.41
RDS Storage (20GB):      $2.30
─────────────────────────────────
Total:                   ~$15/month
```

**Optimization Options:**
- Reserved Instance (1yr): Save ~30% (~$4/month)
- Aurora Serverless: Pay-per-query for sporadic access

### Modern Services (~$20/month)

```
AppRunner:               $1.95 (minimal usage)
VPC Lattice:             $18.25
─────────────────────────────────
Total:                   ~$20/month
```

### Storage & Monitoring (~$1/month)

```
S3:                      $0.02
CloudWatch:              $0.30
Secrets Manager:         $0.40
─────────────────────────────────
Total:                   ~$1/month
```

## Cost Comparison: Environments

| Environment | Configuration | Monthly Cost |
|-------------|---------------|--------------|
| Development | Single NAT, t3.micro, Single-AZ RDS | ~$70/month |
| Staging | Default config | ~$172/month |
| Production | Multi-AZ RDS, t3.small, HTTPS | ~$250/month |
| Production HA | Multi-AZ everything, t3.medium | ~$400/month |

## Scaling Cost Impact

### EC2 Auto Scaling

| Instances | EC2 Cost | ALB Cost | Total |
|-----------|----------|----------|-------|
| 2 (min) | $15 | $22 | $37 |
| 4 (typical) | $30 | $28 | $58 |
| 6 (max) | $46 | $35 | $81 |

### RDS Storage Auto-Scaling

| Storage | Monthly Cost |
|---------|--------------|
| 20 GB | $2.30 |
| 50 GB | $5.75 |
| 100 GB | $11.50 |

## Data Transfer Costs

### Estimated Transfer Costs

| Transfer Type | Price | Volume | Cost |
|---------------|-------|--------|------|
| Internet → ALB | Free | - | $0 |
| ALB → EC2 (same AZ) | Free | - | $0 |
| ALB → EC2 (cross AZ) | $0.01/GB | 10GB | $0.10 |
| EC2 → Internet | $0.09/GB | 10GB | $0.90 |
| EC2 → S3 (VPC Endpoint) | Free | - | $0 |
| EC2 → S3 (NAT) | $0.045/GB | - | Varies |
| NAT Gateway Processing | $0.045/GB | 10GB | $0.45 |

## Cost Optimization Strategies

### Quick Wins (No Architecture Changes)

1. **Single NAT Gateway** - Save $65/month
   ```python
   # In networking_stack.py, set NAT gateway to single AZ
   nat_gateway_provider=ec2.NatProvider.gateway()
   ```

2. **Reserved Instances** - Save 30-40%
   - 1-year EC2 Reserved Instance
   - 1-year RDS Reserved Instance

3. **S3 Intelligent Tiering** - Automatic savings
   ```python
   s3.Bucket(
       ...
       intelligent_tiering_configurations=[
           s3.IntelligentTieringConfiguration(...)
       ]
   )
   ```

### Medium Effort

4. **Spot Instances for ASG** - Save 70% on EC2
   ```python
   autoscaling.AutoScalingGroup(
       ...
       mixed_instances_policy=autoscaling.MixedInstancesPolicy(
           instances_distribution=autoscaling.InstancesDistribution(
               spot_allocation_strategy=autoscaling.SpotAllocationStrategy.LOWEST_PRICE
           )
       )
   )
   ```

5. **Graviton Instances** - Save 20% with ARM
   ```python
   instance_type=ec2.InstanceType.of(
       ec2.InstanceClass.T4G,  # Graviton
       ec2.InstanceSize.MICRO
   )
   ```

### Architecture Changes

6. **Remove VPC Lattice** - Save $18/month
   - Use ALB for service routing instead

7. **Replace AppRunner with Fargate** - Variable savings
   - More control, potentially cheaper at scale

8. **Aurora Serverless v2** - Pay per query
   - Ideal for development/staging with sporadic access

## Cost Alerts Configuration

### Setting Up Budget Alerts

```python
# Using AWS Budgets (not in this CDK stack, add separately)
import aws_cdk.aws_budgets as budgets

budget = budgets.CfnBudget(
    self, "MonthlyBudget",
    budget=budgets.CfnBudget.BudgetDataProperty(
        budget_type="COST",
        time_unit="MONTHLY",
        budget_limit=budgets.CfnBudget.SpendProperty(
            amount=200,
            unit="USD"
        )
    ),
    notifications_with_subscribers=[
        budgets.CfnBudget.NotificationWithSubscribersProperty(
            notification=budgets.CfnBudget.NotificationProperty(
                comparison_operator="GREATER_THAN",
                threshold=80,
                threshold_type="PERCENTAGE",
                notification_type="FORECASTED"
            ),
            subscribers=[
                budgets.CfnBudget.SubscriberProperty(
                    subscription_type="EMAIL",
                    address="admin@example.com"
                )
            ]
        )
    ]
)
```

## Free Tier Considerations

### AWS Free Tier Coverage (12 months)

| Service | Free Tier | Covers |
|---------|-----------|--------|
| EC2 | 750 hrs t2/t3.micro | 1 instance fully |
| RDS | 750 hrs db.t2/t3.micro | 1 instance fully |
| S3 | 5 GB, 20K GET, 2K PUT | Most usage |
| CloudWatch | 10 custom metrics | All alarms |
| SNS | 1M notifications | All alerts |

**Estimated cost during Free Tier: ~$120/month**
(NAT Gateway and VPC Lattice not included in Free Tier)

## Production Cost Checklist

- [ ] Set up AWS Cost Explorer
- [ ] Configure budget alerts at 50%, 80%, 100%
- [ ] Enable Cost Allocation Tags
- [ ] Review Reserved Instance recommendations monthly
- [ ] Check for unused/idle resources weekly
- [ ] Review NAT Gateway usage patterns
- [ ] Consider Savings Plans for consistent usage

---

Originally created by Rahul Ladumor / InfraTales
https://github.com/InfraTales
https://infratales.com
