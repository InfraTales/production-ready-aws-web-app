# Security Policy

## Supported Versions

We release patches for security vulnerabilities for the following versions:

| Version | Supported          |
| ------- | ------------------ |
| 1.x.x   | :white_check_mark: |
| < 1.0   | :x:                |

## Reporting a Vulnerability

**Please do not report security vulnerabilities through public GitHub issues.**

Instead, please report them via email to: security@infratales.com

You should receive a response within 48 hours. If for some reason you do not, please follow up via email to ensure we received your original message.

Please include the following information (as much as you can provide):

* Type of issue (e.g. misconfigured security group, overly permissive IAM policy, etc.)
* Full paths of source file(s) related to the manifestation of the issue
* The location of the affected source code (tag/branch/commit or direct URL)
* Any special configuration required to reproduce the issue
* Step-by-step instructions to reproduce the issue
* Proof-of-concept or exploit code (if possible)
* Impact of the issue, including how an attacker might exploit it

This information will help us triage your report more quickly.

## Security Best Practices

When deploying this infrastructure:

### AWS Credentials

- **Never commit AWS credentials** to the repository
- Use IAM roles with least-privilege permissions
- Enable MFA for AWS console access
- Rotate access keys regularly
- Use AWS Secrets Manager for sensitive data

### Infrastructure Security

This project implements the following security measures:

#### Network Security
- **VPC**: Three-tier architecture with public, private, and isolated subnets
- **Security Groups**: Restrictive ingress rules - only necessary ports open
- **VPC Endpoints**: S3 gateway endpoint to avoid NAT traversal

#### Data Security
- **Encryption at rest**: S3, RDS with AWS-managed keys
- **Encryption in transit**: ALB supports HTTPS (certificate required)
- **Database isolation**: RDS in private isolated subnet with no internet access

#### Access Control
- **IAM Roles**: Least-privilege policies for EC2 and AppRunner
- **Security Groups**: Layered access control (ALB -> Web -> Database)
- **VPC Lattice**: AWS IAM authentication for service-to-service communication

#### Monitoring
- **CloudWatch Alarms**: 5xx errors, CPU utilization, response time
- **SNS Notifications**: Email alerts for security events
- **CloudWatch Dashboard**: Visibility into system health

### Code Security

- Run security scanners (e.g., `bandit`) regularly
- Keep dependencies up to date
- Review third-party packages before use
- Use Python type hints for safer code

### Deployment Security

- **Development**: Use separate AWS accounts from production
- **Testing**: Never use production data in test environments
- **Secrets**: Use environment variables or AWS Secrets Manager
- **Access**: Implement least-privilege IAM policies

### Security Checklist

Before deploying to production:

- [ ] Enable CloudTrail for audit logging
- [ ] Configure AWS Config for compliance monitoring
- [ ] Set up AWS GuardDuty for threat detection
- [ ] Enable VPC Flow Logs
- [ ] Configure Security Hub for security standards
- [ ] Review all IAM policies for least privilege
- [ ] Enable encryption for all data stores
- [ ] Configure backup and disaster recovery
- [ ] Set up monitoring and alerting
- [ ] Document security procedures
- [ ] Enable deletion protection on production resources
- [ ] Validate SSL certificates are properly configured

### Known Security Considerations

#### SSL/TLS Configuration
The default deployment uses HTTP for testing. For production:
- Obtain and configure ACM certificate
- Enable HTTPS listener on ALB
- Redirect HTTP to HTTPS
- Use TLS 1.2 or higher

#### Database Security
- Default uses generated credentials stored in Secrets Manager
- Enable Multi-AZ for production workloads
- Enable deletion protection
- Review backup retention policies

#### Auto Scaling Security
- Instances use SSM for management (no SSH required)
- CloudWatch agent for monitoring
- User data scripts should be reviewed before deployment

#### AppRunner Security
- Uses VPC Connector for private network access
- Instance role has CloudWatch Logs access only
- Review egress configuration for your requirements

#### VPC Lattice Security
- AWS IAM authentication enabled by default
- Review service-to-service access policies
- Monitor unauthorized access attempts

### Responsible Disclosure

We follow the principle of responsible disclosure:

1. Report received and acknowledged within 48 hours
2. Issue investigated and confirmed
3. Patch developed and tested
4. Security advisory drafted
5. Patch released with security advisory
6. Public disclosure after users have time to update

We appreciate your efforts to responsibly disclose your findings and will make every effort to acknowledge your contributions.

## Security Updates

Security updates will be released as soon as possible after a vulnerability is confirmed. Updates will be announced via:

- GitHub Security Advisories
- Repository releases page
- README security section

## Questions

If you have questions about this security policy, please open a GitHub Discussion or contact the maintainers.

## Attribution

This security policy is based on best practices from:
- [OWASP](https://owasp.org/)
- [AWS Security Best Practices](https://aws.amazon.com/security/best-practices/)
- [AWS Well-Architected Security Pillar](https://docs.aws.amazon.com/wellarchitected/latest/security-pillar/)

---

Originally created by Rahul Ladumor / InfraTales
https://github.com/InfraTales
https://infratales.com
