# Production-Ready AWS Web Application Infrastructure

A comprehensive AWS CDK (Python) infrastructure project that deploys a production-ready web application environment with modern AWS services including AppRunner and VPC Lattice.

---

**Originally created by Rahul Ladumor / InfraTales**
https://github.com/InfraTales
https://infratales.com

---

## What This Is

This project provides infrastructure-as-code for deploying a scalable web application on AWS. It includes:

- **Multi-tier VPC** with public, private, and isolated subnets across 3 availability zones
- **Application Load Balancer** with Auto Scaling Group for web servers
- **RDS MySQL** database with encryption at rest and automated backups
- **S3 buckets** with access logging, encryption, and lifecycle policies
- **CloudWatch monitoring** with alarms for 5xx errors, CPU, and response time
- **AWS AppRunner** for containerized application deployment
- **VPC Lattice** for service-to-service networking

## Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              AWS Region (us-east-1)                          │
│                                                                              │
│  ┌────────────────────────────────────────────────────────────────────────┐ │
│  │                        VPC (10.0.0.0/16)                               │ │
│  │                                                                        │ │
│  │  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐        │ │
│  │  │ Public Subnet   │  │ Private Subnet  │  │ Isolated Subnet │        │ │
│  │  │                 │  │                 │  │                 │        │ │
│  │  │  ┌───────────┐  │  │  ┌───────────┐  │  │  ┌───────────┐  │        │ │
│  │  │  │    ALB    │  │  │  │   EC2     │  │  │  │    RDS    │  │        │ │
│  │  │  └─────┬─────┘  │  │  │   (ASG)   │  │  │  │  (MySQL)  │  │        │ │
│  │  │        │        │  │  └─────┬─────┘  │  │  └─────┬─────┘  │        │ │
│  │  │        │        │  │        │        │  │        │        │        │ │
│  │  │  ┌─────┴─────┐  │  │  ┌─────┴─────┐  │  │        │        │        │ │
│  │  │  │ NAT GW    │  │  │  │ AppRunner │  │  │        │        │        │ │
│  │  │  └───────────┘  │  │  │ (VPC Con) │  │  │        │        │        │ │
│  │  └─────────────────┘  │  └───────────┘  │  └─────────────────┘        │ │
│  │                       └─────────────────┘                             │ │
│  │                                                                        │ │
│  │  ┌─────────────────────────────────────────────────────────────────┐  │ │
│  │  │                    VPC Lattice Service Network                   │  │ │
│  │  │   Service Discovery & Authentication (AWS IAM)                   │  │ │
│  │  └─────────────────────────────────────────────────────────────────┘  │ │
│  └────────────────────────────────────────────────────────────────────────┘ │
│                                                                              │
│  ┌──────────────────┐  ┌──────────────────┐  ┌──────────────────┐          │
│  │    CloudWatch    │  │       SNS        │  │        S3        │          │
│  │   Dashboard &    │  │   Alert Topic    │  │     Buckets      │          │
│  │     Alarms       │  │   (Email)        │  │  (App, Backup)   │          │
│  └──────────────────┘  └──────────────────┘  └──────────────────┘          │
└─────────────────────────────────────────────────────────────────────────────┘
```

## Quick Start

### Prerequisites

- Python 3.9+
- AWS CLI configured with appropriate credentials
- AWS CDK CLI (`npm install -g aws-cdk`)

### Installation

```bash
# Clone the repository
git clone https://github.com/InfraTales/production-ready-aws-web-app.git
cd production-ready-aws-web-app

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Bootstrap CDK (first time only)
cdk bootstrap
```

### Deployment

```bash
# Deploy to default environment (dev)
cdk deploy

# Deploy to specific environment
cdk deploy -c environmentSuffix=prod

# Deploy with specific region
CDK_DEFAULT_REGION=us-east-1 cdk deploy
```

### Running Tests

```bash
# Install dev dependencies
pip install -r requirements-dev.txt

# Run tests
pytest

# Run with coverage
pytest --cov=src --cov-report=html
```

## Cost Estimate

Monthly costs for the default configuration (us-east-1):

| Service | Configuration | Estimated Cost |
|---------|---------------|----------------|
| EC2 (ASG) | 2x t3.micro | ~$15/month |
| RDS | db.t3.micro, Single-AZ | ~$15/month |
| ALB | Minimal traffic | ~$16/month |
| NAT Gateway | 3 AZs | ~$96/month |
| S3 | Minimal storage | ~$1/month |
| CloudWatch | 3 alarms, 1 dashboard | ~$1/month |
| AppRunner | Minimal (0.25 vCPU) | ~$5/month |
| VPC Lattice | 1 VPC association | ~$18/month |
| **Total** | | **~$167/month** |

> **Cost optimization tip**: Reduce NAT Gateways to 1 AZ for dev environments (~$64/month savings).

## Trade-offs

### What We Chose vs. Alternatives

| Decision | What We Did | Why | Alternative |
|----------|-------------|-----|-------------|
| Instance size | t3.micro | Cost-effective for dev/test | t3.medium+ for production load |
| RDS availability | Single-AZ | 50% cost reduction | Multi-AZ for production HA |
| SSL/TLS | Disabled | Requires domain validation | Enable for production |
| Scaling policy | CPU-based | Simple, predictable | Request-based for web apps |
| Database | MySQL 8.0 | Widely supported | PostgreSQL, Aurora |

### Known Limitations

1. **SSL Certificate**: Disabled by default - requires domain ownership for validation
2. **Instance Performance**: t3.micro may hit CPU credit limits under sustained load
3. **RDS Single-AZ**: ~30 minute failover if AZ fails (vs. ~60 seconds for Multi-AZ)
4. **Email Alerts Only**: Consider PagerDuty/Slack integration for production

## Security Considerations

- All compute resources in private subnets
- Database in isolated subnet (no internet access)
- Security groups follow least-privilege principle
- Encryption at rest for RDS and S3
- Credentials stored in Secrets Manager
- VPC Lattice uses IAM authentication

See [SECURITY.md](./SECURITY.md) for detailed security practices.

## Project Structure

```
.
├── app.py                      # CDK app entry point
├── src/
│   ├── __init__.py
│   ├── main_stack.py           # Main stack orchestration
│   └── constructs/
│       ├── networking_stack.py # VPC, subnets, security groups
│       ├── storage_stack.py    # S3 buckets
│       ├── database_stack.py   # RDS MySQL
│       ├── compute_stack.py    # ALB, ASG, EC2
│       ├── monitoring_stack.py # CloudWatch, SNS
│       ├── apprunner_stack.py  # AWS AppRunner
│       └── lattice_stack.py    # VPC Lattice
├── tests/
│   ├── unit/                   # Unit tests for each stack
│   └── integration/            # Integration tests
├── docs/
│   ├── ARCHITECTURE.md         # Detailed architecture
│   ├── COMPONENTS.md           # Component documentation
│   ├── COST_ANALYSIS.md        # Cost breakdown
│   ├── GETTING_STARTED.md      # Step-by-step guide
│   ├── runbook.md              # Operational procedures
│   └── troubleshooting.md      # Common issues
└── scripts/                    # Deployment scripts
```

## Documentation

- [Architecture](./docs/ARCHITECTURE.md) - Detailed design decisions
- [Components](./docs/COMPONENTS.md) - Individual construct documentation
- [Cost Analysis](./docs/COST_ANALYSIS.md) - Detailed cost breakdown
- [Getting Started](./docs/GETTING_STARTED.md) - Step-by-step deployment guide
- [Runbook](./docs/runbook.md) - Operational procedures
- [Troubleshooting](./docs/troubleshooting.md) - Common issues and solutions

## Contributing

See [CONTRIBUTING.md](./CONTRIBUTING.md) for contribution guidelines.

## License

See [LICENSE](./LICENSE) for license information.

---

Originally created by Rahul Ladumor / InfraTales
https://github.com/InfraTales
https://infratales.com
