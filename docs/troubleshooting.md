# Troubleshooting Guide

Common issues and solutions for the production-ready AWS web application infrastructure.

---

**Originally created by Rahul Ladumor / InfraTales**
https://github.com/InfraTales
https://infratales.com

---

## Deployment Issues

### CDK Bootstrap Failures

**Error**: `This stack uses assets, so the toolkit stack must be deployed`

**Solution**:
```bash
cdk bootstrap aws://ACCOUNT_ID/REGION
```

---

**Error**: `SSM parameter /cdk-bootstrap/hnb659fds/version not found`

**Solution**: Re-bootstrap with explicit environment:
```bash
cdk bootstrap aws://123456789012/us-east-1 --force
```

---

### CDK Deploy Failures

**Error**: `CREATE_FAILED: Resource handler returned message: "The maximum number of VPCs has been reached"`

**Solution**: Either delete unused VPCs or request quota increase:
```bash
# Check current VPCs
aws ec2 describe-vpcs --query 'Vpcs[*].VpcId'

# Request quota increase via Service Quotas console
```

---

**Error**: `Resource handler returned message: "Rate exceeded"`

**Solution**: Wait and retry. AWS API throttling occurs during large deployments:
```bash
# Retry with exponential backoff
sleep 60 && cdk deploy
```

---

**Error**: `The security token included in the request is expired`

**Solution**: Refresh credentials:
```bash
# If using SSO
aws sso login

# If using access keys
aws configure
```

---

### Stack Stuck in UPDATE_ROLLBACK_FAILED

**Solution**:
```bash
# Continue rollback
aws cloudformation continue-update-rollback \
  --stack-name ProductionWebAppdev

# If still fails, skip problematic resources
aws cloudformation continue-update-rollback \
  --stack-name ProductionWebAppdev \
  --resources-to-skip LogicalResourceId1 LogicalResourceId2
```

---

## Runtime Issues

### Application Not Responding

**Symptoms**: ALB returns 502/503 errors

**Diagnostic Steps**:

1. **Check target health**:
   ```bash
   aws elbv2 describe-target-health \
     --target-group-arn arn:aws:elasticloadbalancingv2:...:targetgroup/prod-tg-dev/...
   ```

2. **Check instance logs**:
   ```bash
   aws ssm start-session --target i-xxxxx
   sudo systemctl status httpd
   sudo tail -f /var/log/httpd/error_log
   ```

3. **Check security groups**:
   ```bash
   # Verify ALB can reach instances
   aws ec2 describe-security-groups --group-ids sg-xxx
   ```

**Common Causes**:
- Security group misconfiguration
- Application not started
- Health check path returning non-200

---

### Database Connection Errors

**Error**: `Can't connect to MySQL server`

**Diagnostic Steps**:

1. **Check RDS status**:
   ```bash
   aws rds describe-db-instances \
     --db-instance-identifier prod-database-dev \
     --query 'DBInstances[0].DBInstanceStatus'
   ```

2. **Verify security group**:
   ```bash
   # EC2 instances should be in web_sg
   # web_sg should have egress to database_sg on 3306
   ```

3. **Check VPC connectivity**:
   - Instances must be in same VPC as RDS
   - Database subnet must be reachable from private subnet

4. **Test connectivity from instance**:
   ```bash
   aws ssm start-session --target i-xxxxx
   telnet prod-database-dev.xxx.us-east-1.rds.amazonaws.com 3306
   ```

---

**Error**: `Access denied for user 'admin'`

**Solution**: Retrieve credentials from Secrets Manager:
```bash
aws secretsmanager get-secret-value \
  --secret-id prod-db-credentials-dev \
  --query SecretString --output text | jq
```

---

### NAT Gateway Issues

**Symptoms**: Instances can't reach internet, can't pull packages

**Diagnostic Steps**:

1. **Check NAT Gateway status**:
   ```bash
   aws ec2 describe-nat-gateways \
     --filter "Name=state,Values=available"
   ```

2. **Check route tables**:
   ```bash
   aws ec2 describe-route-tables \
     --filters "Name=vpc-id,Values=vpc-xxx" \
     --query 'RouteTables[*].{Id:RouteTableId,Routes:Routes}'
   ```

3. **Verify private subnets route to NAT**:
   - Route `0.0.0.0/0` should point to NAT Gateway

---

### Auto Scaling Not Working

**Symptoms**: Instances not scaling up/down despite load

**Diagnostic Steps**:

1. **Check scaling activities**:
   ```bash
   aws autoscaling describe-scaling-activities \
     --auto-scaling-group-name prod-asg-dev \
     --max-items 10
   ```

2. **Check CloudWatch metrics**:
   ```bash
   aws cloudwatch get-metric-statistics \
     --namespace AWS/EC2 \
     --metric-name CPUUtilization \
     --dimensions Name=AutoScalingGroupName,Value=prod-asg-dev \
     --start-time $(date -u -v-1H +%Y-%m-%dT%H:%M:%SZ) \
     --end-time $(date -u +%Y-%m-%dT%H:%M:%SZ) \
     --period 60 \
     --statistics Average
   ```

3. **Verify scaling policy**:
   ```bash
   aws autoscaling describe-policies \
     --auto-scaling-group-name prod-asg-dev
   ```

**Common Causes**:
- Cooldown period active
- Already at max/min capacity
- IAM permissions issue

---

### AppRunner Issues

**Symptoms**: Service not starting or failing health checks

**Diagnostic Steps**:

1. **Check service status**:
   ```bash
   aws apprunner describe-service \
     --service-arn arn:aws:apprunner:...:service/prod-apprunner-service-dev/...
   ```

2. **Check operation logs**:
   ```bash
   aws apprunner list-operations \
     --service-arn arn:aws:apprunner:...:service/prod-apprunner-service-dev/...
   ```

3. **Verify image accessibility**:
   - Public ECR image should be accessible
   - Private ECR requires access role

---

### VPC Lattice Issues

**Symptoms**: Services can't communicate

**Diagnostic Steps**:

1. **Check service network association**:
   ```bash
   aws vpc-lattice list-service-network-vpc-associations
   ```

2. **Verify IAM authentication**:
   - Calling service needs proper IAM policy
   - Target service must allow the caller

3. **Check target group health**:
   ```bash
   aws vpc-lattice list-targets --target-group-identifier tg-xxx
   ```

---

## Monitoring Issues

### Alarms Not Triggering

**Diagnostic Steps**:

1. **Check alarm state**:
   ```bash
   aws cloudwatch describe-alarms \
     --alarm-names prod-5xx-errors-dev
   ```

2. **Verify metric data exists**:
   ```bash
   aws cloudwatch get-metric-statistics \
     --namespace AWS/ApplicationELB \
     --metric-name HTTPCode_ELB_5XX_Count \
     --dimensions Name=LoadBalancer,Value=app/prod-alb-dev/xxx \
     --start-time $(date -u -v-1H +%Y-%m-%dT%H:%M:%SZ) \
     --end-time $(date -u +%Y-%m-%dT%H:%M:%SZ) \
     --period 300 \
     --statistics Sum
   ```

3. **Check dimensions match**:
   - ALB dimension format must be exact
   - ASG dimension must match ASG name

---

### SNS Not Sending Emails

**Diagnostic Steps**:

1. **Check subscription status**:
   ```bash
   aws sns list-subscriptions-by-topic \
     --topic-arn arn:aws:sns:us-east-1:xxx:prod-alerts-dev
   ```

2. **Verify email confirmation**:
   - Email subscriptions require confirmation
   - Check spam folder for confirmation email

3. **Test notification**:
   ```bash
   aws sns publish \
     --topic-arn arn:aws:sns:us-east-1:xxx:prod-alerts-dev \
     --message "Test notification"
   ```

---

## Storage Issues

### S3 Access Denied

**Error**: `Access Denied` when accessing S3

**Diagnostic Steps**:

1. **Check bucket policy**:
   ```bash
   aws s3api get-bucket-policy --bucket prod-app-bucket-dev-xxx
   ```

2. **Verify IAM permissions**:
   ```bash
   # For EC2 instances, check instance profile
   aws iam get-instance-profile --instance-profile-name xxx
   ```

3. **Check block public access**:
   ```bash
   aws s3api get-public-access-block --bucket prod-app-bucket-dev-xxx
   ```

---

### RDS Storage Full

**Symptoms**: Database operations failing, storage alarm

**Solution**:
1. Storage auto-scaling should handle this (up to 100GB)
2. If at max, manually increase:
   ```bash
   aws rds modify-db-instance \
     --db-instance-identifier prod-database-dev \
     --allocated-storage 150 \
     --apply-immediately
   ```

---

## Quick Reference

### Useful AWS CLI Commands

```bash
# Stack status
aws cloudformation describe-stacks --stack-name ProductionWebAppdev

# All active alarms
aws cloudwatch describe-alarms --state-value ALARM

# Recent ASG activity
aws autoscaling describe-scaling-activities \
  --auto-scaling-group-name prod-asg-dev --max-items 5

# Target group health
aws elbv2 describe-target-health --target-group-arn ARN

# RDS events
aws rds describe-events --source-identifier prod-database-dev --duration 60
```

### Support Escalation

If issues persist:

1. Check AWS Service Health Dashboard
2. Review CloudTrail for API errors
3. Contact AWS Support (if you have a support plan)
4. Open GitHub issue with details

---

Originally created by Rahul Ladumor / InfraTales
https://github.com/InfraTales
https://infratales.com
