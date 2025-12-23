# Operations Runbook

Operational procedures for managing the production-ready AWS web application infrastructure.

---

**Originally created by Rahul Ladumor / InfraTales**
https://github.com/InfraTales
https://infratales.com

---

## Daily Operations

### Health Check Procedure

1. **Check CloudWatch Dashboard**
   ```bash
   # Open dashboard URL
   aws cloudwatch get-dashboard --dashboard-name prod-dashboard-dev
   ```

2. **Verify ALB Health**
   ```bash
   aws elbv2 describe-target-health \
     --target-group-arn arn:aws:elasticloadbalancing:us-east-1:xxx:targetgroup/prod-tg-dev/xxx
   ```

3. **Check Active Alarms**
   ```bash
   aws cloudwatch describe-alarms --state-value ALARM
   ```

### Scaling Operations

#### Manual Scaling

```bash
# Scale up
aws autoscaling set-desired-capacity \
  --auto-scaling-group-name prod-asg-dev \
  --desired-capacity 4

# Scale down
aws autoscaling set-desired-capacity \
  --auto-scaling-group-name prod-asg-dev \
  --desired-capacity 2

# Check current capacity
aws autoscaling describe-auto-scaling-groups \
  --auto-scaling-group-names prod-asg-dev \
  --query 'AutoScalingGroups[0].{Min:MinSize,Max:MaxSize,Desired:DesiredCapacity,Current:Instances[*].InstanceId}'
```

#### Modify Scaling Policy

```bash
# Update CPU target
aws autoscaling put-scaling-policy \
  --auto-scaling-group-name prod-asg-dev \
  --policy-name prod-cpu-scaling-dev \
  --policy-type TargetTrackingScaling \
  --target-tracking-configuration '{
    "TargetValue": 60.0,
    "PredefinedMetricSpecification": {
      "PredefinedMetricType": "ASGAverageCPUUtilization"
    }
  }'
```

## Incident Response

### High 5xx Error Rate

**Severity**: High
**Detection**: CloudWatch alarm `prod-5xx-errors-dev`

**Response Steps**:

1. **Assess Impact**
   ```bash
   # Check current error rate
   aws cloudwatch get-metric-statistics \
     --namespace AWS/ApplicationELB \
     --metric-name HTTPCode_ELB_5XX_Count \
     --dimensions Name=LoadBalancer,Value=app/prod-alb-dev/xxx \
     --start-time $(date -u -v-1H +%Y-%m-%dT%H:%M:%SZ) \
     --end-time $(date -u +%Y-%m-%dT%H:%M:%SZ) \
     --period 300 \
     --statistics Sum
   ```

2. **Check Instance Health**
   ```bash
   aws elbv2 describe-target-health \
     --target-group-arn arn:aws:xxx
   ```

3. **Check Instance Logs**
   ```bash
   # Via SSM
   aws ssm start-session --target i-xxx
   sudo tail -f /var/log/httpd/error_log
   ```

4. **Scale if Needed**
   ```bash
   aws autoscaling set-desired-capacity \
     --auto-scaling-group-name prod-asg-dev \
     --desired-capacity 4
   ```

5. **Document in Post-Mortem**

### High CPU Utilization

**Severity**: Medium
**Detection**: CloudWatch alarm `prod-high-cpu-dev`

**Response Steps**:

1. **Verify Auto Scaling Response**
   ```bash
   aws autoscaling describe-scaling-activities \
     --auto-scaling-group-name prod-asg-dev \
     --max-items 5
   ```

2. **Check if Scale-out Occurred**
   ```bash
   aws autoscaling describe-auto-scaling-groups \
     --auto-scaling-group-names prod-asg-dev
   ```

3. **If at Max Capacity**, consider:
   - Increase max capacity temporarily
   - Upgrade instance type
   - Investigate CPU-intensive processes

### Database Connection Issues

**Severity**: Critical
**Symptoms**: Application errors, connection timeouts

**Response Steps**:

1. **Check RDS Status**
   ```bash
   aws rds describe-db-instances \
     --db-instance-identifier prod-database-dev \
     --query 'DBInstances[0].{Status:DBInstanceStatus,AZ:AvailabilityZone}'
   ```

2. **Check CPU/Memory**
   ```bash
   aws cloudwatch get-metric-statistics \
     --namespace AWS/RDS \
     --metric-name CPUUtilization \
     --dimensions Name=DBInstanceIdentifier,Value=prod-database-dev \
     --start-time $(date -u -v-1H +%Y-%m-%dT%H:%M:%SZ) \
     --end-time $(date -u +%Y-%m-%dT%H:%M:%SZ) \
     --period 300 \
     --statistics Average
   ```

3. **Check Connections**
   ```bash
   aws cloudwatch get-metric-statistics \
     --namespace AWS/RDS \
     --metric-name DatabaseConnections \
     --dimensions Name=DBInstanceIdentifier,Value=prod-database-dev \
     --start-time $(date -u -v-1H +%Y-%m-%dT%H:%M:%SZ) \
     --end-time $(date -u +%Y-%m-%dT%H:%M:%SZ) \
     --period 60 \
     --statistics Maximum
   ```

4. **If Failover Needed** (Multi-AZ only):
   ```bash
   aws rds reboot-db-instance \
     --db-instance-identifier prod-database-dev \
     --force-failover
   ```

## Maintenance Procedures

### Instance Replacement

Replace unhealthy or outdated instances:

```bash
# Terminate specific instance (ASG will replace)
aws autoscaling terminate-instance-in-auto-scaling-group \
  --instance-id i-xxx \
  --should-decrement-desired-capacity false
```

### Rolling Update (New AMI)

```bash
# Update launch template with new AMI
aws ec2 create-launch-template-version \
  --launch-template-name prod-launch-template-dev \
  --source-version 1 \
  --launch-template-data '{"ImageId":"ami-newid"}'

# Update ASG to use new version
aws autoscaling update-auto-scaling-group \
  --auto-scaling-group-name prod-asg-dev \
  --launch-template '{"LaunchTemplateName":"prod-launch-template-dev","Version":"$Latest"}'

# Trigger rolling update
aws autoscaling start-instance-refresh \
  --auto-scaling-group-name prod-asg-dev \
  --preferences '{"MinHealthyPercentage":50}'
```

### Database Maintenance

#### Take Snapshot

```bash
aws rds create-db-snapshot \
  --db-instance-identifier prod-database-dev \
  --db-snapshot-identifier prod-snapshot-$(date +%Y%m%d)
```

#### Apply Pending Maintenance

```bash
# Check pending maintenance
aws rds describe-pending-maintenance-actions

# Apply immediately
aws rds apply-pending-maintenance-action \
  --resource-identifier arn:aws:rds:us-east-1:xxx:db:prod-database-dev \
  --apply-action system-update \
  --opt-in-type immediate
```

### SSL Certificate Renewal

If using ACM, certificates auto-renew. For manual certs:

```bash
# Check certificate expiration
aws acm describe-certificate \
  --certificate-arn arn:aws:acm:us-east-1:xxx:certificate/xxx \
  --query 'Certificate.NotAfter'

# Import new certificate
aws acm import-certificate \
  --certificate fileb://certificate.pem \
  --private-key fileb://private-key.pem \
  --certificate-chain fileb://chain.pem
```

## Backup and Recovery

### Database Backup

**Automated Backups**: Enabled by default (7-day retention)

**Manual Snapshot**:
```bash
aws rds create-db-snapshot \
  --db-instance-identifier prod-database-dev \
  --db-snapshot-identifier manual-backup-$(date +%Y%m%d)
```

### Database Restore

**From Snapshot**:
```bash
aws rds restore-db-instance-from-db-snapshot \
  --db-instance-identifier prod-database-dev-restored \
  --db-snapshot-identifier prod-snapshot-20240101
```

**Point-in-Time Recovery**:
```bash
aws rds restore-db-instance-to-point-in-time \
  --source-db-instance-identifier prod-database-dev \
  --target-db-instance-identifier prod-database-dev-pitr \
  --restore-time 2024-01-01T12:00:00Z
```

### S3 Backup Verification

```bash
# List recent backups
aws s3 ls s3://prod-backup-bucket-dev-xxx/ --recursive | tail -20

# Verify object integrity
aws s3api head-object \
  --bucket prod-backup-bucket-dev-xxx \
  --key backup/latest.sql.gz
```

## Security Operations

### Rotate Database Credentials

```bash
# Rotate via Secrets Manager
aws secretsmanager rotate-secret \
  --secret-id prod-db-credentials-dev
```

### Review Security Groups

```bash
# List all security group rules
aws ec2 describe-security-groups \
  --filters "Name=group-name,Values=prod-*" \
  --query 'SecurityGroups[*].{Name:GroupName,Ingress:IpPermissions}'
```

### Check for Public Resources

```bash
# Check S3 buckets
aws s3api get-bucket-policy-status --bucket prod-app-bucket-dev-xxx

# Check RDS public accessibility
aws rds describe-db-instances \
  --db-instance-identifier prod-database-dev \
  --query 'DBInstances[0].PubliclyAccessible'
```

## Monitoring Commands

### Quick Health Check Script

```bash
#!/bin/bash
echo "=== ALB Health ==="
aws elbv2 describe-target-health --target-group-arn $TG_ARN

echo "=== ASG Status ==="
aws autoscaling describe-auto-scaling-groups \
  --auto-scaling-group-names prod-asg-dev \
  --query 'AutoScalingGroups[0].Instances[*].{Id:InstanceId,State:LifecycleState,Health:HealthStatus}'

echo "=== RDS Status ==="
aws rds describe-db-instances \
  --db-instance-identifier prod-database-dev \
  --query 'DBInstances[0].{Status:DBInstanceStatus,Storage:AllocatedStorage}'

echo "=== Active Alarms ==="
aws cloudwatch describe-alarms --state-value ALARM --query 'MetricAlarms[*].AlarmName'
```

---

Originally created by Rahul Ladumor / InfraTales
https://github.com/InfraTales
https://infratales.com
