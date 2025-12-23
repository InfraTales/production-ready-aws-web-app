# Architecture Documentation

This document provides a deep dive into the architectural decisions, component interactions, and failure modes of the production-ready AWS web application infrastructure.

---

**Originally created by Rahul Ladumor / InfraTales**
https://github.com/InfraTales
https://infratales.com

---

## Design Philosophy

### Principles

1. **Security by Default**: All resources follow AWS security best practices
2. **Cost Awareness**: Use right-sized resources with clear cost implications
3. **High Availability**: Multi-AZ deployment for critical components
4. **Observability**: Comprehensive monitoring and alerting
5. **Modern Services**: Incorporate recent AWS services where beneficial

### Trade-offs Made

| Aspect | Choice | Rationale |
|--------|--------|-----------|
| Complexity vs. Features | Full-featured | Educational value outweighs simplicity |
| Cost vs. Availability | Cost-conscious | Single-AZ RDS, t3.micro instances |
| Modern vs. Proven | Mix | AppRunner + VPC Lattice with traditional ALB+ASG |

## Architecture Layers

### 1. Networking Layer (`networking_stack.py`)

```
┌─────────────────────────────────────────────────────────────┐
│                    VPC (10.0.0.0/16)                        │
│                                                             │
│  ┌─────────────────────────────────────────────────────┐   │
│  │           Availability Zone 1 (AZ-a)                │   │
│  │  ┌───────────┐ ┌───────────┐ ┌───────────┐         │   │
│  │  │Public     │ │Private    │ │Isolated   │         │   │
│  │  │10.0.0.0/24│ │10.0.3.0/24│ │10.0.6.0/24│         │   │
│  │  └───────────┘ └───────────┘ └───────────┘         │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
│  ┌─────────────────────────────────────────────────────┐   │
│  │           Availability Zone 2 (AZ-b)                │   │
│  │  ┌───────────┐ ┌───────────┐ ┌───────────┐         │   │
│  │  │Public     │ │Private    │ │Isolated   │         │   │
│  │  │10.0.1.0/24│ │10.0.4.0/24│ │10.0.7.0/24│         │   │
│  │  └───────────┘ └───────────┘ └───────────┘         │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
│  ┌─────────────────────────────────────────────────────┐   │
│  │           Availability Zone 3 (AZ-c)                │   │
│  │  ┌───────────┐ ┌───────────┐ ┌───────────┐         │   │
│  │  │Public     │ │Private    │ │Isolated   │         │   │
│  │  │10.0.2.0/24│ │10.0.5.0/24│ │10.0.8.0/24│         │   │
│  │  └───────────┘ └───────────┘ └───────────┘         │   │
│  └─────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
```

**Design Decisions:**

- **Three subnet tiers**: Provides proper isolation for different workloads
- **3 AZs**: Maximum availability while keeping costs reasonable
- **VPC Endpoint for S3**: Reduces NAT Gateway costs for S3 traffic
- **Security group layering**: ALB → Web → Database chain

### 2. Compute Layer (`compute_stack.py`)

```
                    Internet
                        │
                        ▼
            ┌───────────────────────┐
            │   Application Load    │
            │      Balancer         │
            │   (Internet-facing)   │
            └───────────┬───────────┘
                        │
        ┌───────────────┼───────────────┐
        │               │               │
        ▼               ▼               ▼
┌───────────┐   ┌───────────┐   ┌───────────┐
│   EC2-1   │   │   EC2-2   │   │  EC2-N    │
│ (AZ-a)    │   │ (AZ-b)    │   │  (AZ-c)   │
└───────────┘   └───────────┘   └───────────┘
        │               │               │
        └───────────────┴───────────────┘
                        │
                 Auto Scaling Group
                 (Min: 2, Max: 6)
```

**Design Decisions:**

- **t3.micro instances**: Sufficient for testing, upgrade for production
- **Min 2 instances**: Ensures availability during single instance failure
- **Rolling update policy**: Maintains service during deployments
- **CPU-based scaling at 70%**: Balances responsiveness with cost

### 3. Database Layer (`database_stack.py`)

```
┌─────────────────────────────────────┐
│         Isolated Subnet             │
│                                     │
│  ┌─────────────────────────────┐   │
│  │    RDS MySQL 8.0            │   │
│  │                             │   │
│  │    ┌─────────────────────┐  │   │
│  │    │    Primary          │  │   │
│  │    │    (Single-AZ)      │  │   │
│  │    └─────────────────────┘  │   │
│  │                             │   │
│  │    Encryption: AES-256     │   │
│  │    Backups: 7 days         │   │
│  │    Storage: 20-100GB auto  │   │
│  └─────────────────────────────┘   │
│                                     │
└─────────────────────────────────────┘
```

**Design Decisions:**

- **Single-AZ**: 50% cost savings, acceptable for non-critical workloads
- **db.t3.micro**: Cost-effective, no Performance Insights
- **Generated credentials**: No hardcoded passwords, stored in Secrets Manager
- **7-day backup retention**: Meets most compliance requirements

### 4. Storage Layer (`storage_stack.py`)

```
┌───────────────────────────────────────────────────────────┐
│                    S3 Storage Tier                        │
│                                                           │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐       │
│  │ Access Logs │  │ Application │  │   Backup    │       │
│  │   Bucket    │◄─┤   Bucket    │  │   Bucket    │       │
│  │             │  │             │  │             │       │
│  │ 90d expire  │  │ Versioned   │  │ Versioned   │       │
│  │ No version  │  │ Lifecycle:  │  │ Lifecycle:  │       │
│  └─────────────┘  │ 30d→IA      │  │ 30d→Glacier │       │
│                   │ 90d→Glacier │  │ 365d→Deep   │       │
│                   └─────────────┘  └─────────────┘       │
└───────────────────────────────────────────────────────────┘
```

**Design Decisions:**

- **Three buckets**: Separation of concerns (logs, app data, backups)
- **Lifecycle policies**: Automatic cost optimization through storage tiering
- **Block public access**: Security by default

### 5. Monitoring Layer (`monitoring_stack.py`)

```
┌─────────────────────────────────────────────────────────────┐
│                   CloudWatch Monitoring                      │
│                                                              │
│  ┌──────────────────────────────────────────────────────┐   │
│  │                    Dashboard                          │   │
│  │  ┌────────────┐ ┌────────────┐ ┌────────────┐        │   │
│  │  │  Request   │ │  Response  │ │   Status   │        │   │
│  │  │   Count    │ │    Time    │ │   Codes    │        │   │
│  │  └────────────┘ └────────────┘ └────────────┘        │   │
│  │  ┌────────────────────────────────────────┐          │   │
│  │  │        CPU Utilization (ASG)           │          │   │
│  │  └────────────────────────────────────────┘          │   │
│  └──────────────────────────────────────────────────────┘   │
│                                                              │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐            │
│  │  5xx Alarm  │ │  CPU Alarm  │ │Response Time│            │
│  │  >5 errors  │ │   >80%      │ │   >2s       │            │
│  │  in 5 min   │ │  15 min     │ │  10 min     │            │
│  └──────┬──────┘ └──────┬──────┘ └──────┬──────┘            │
│         │               │               │                    │
│         └───────────────┼───────────────┘                    │
│                         ▼                                    │
│                  ┌─────────────┐                             │
│                  │  SNS Topic  │───► Email                   │
│                  └─────────────┘                             │
└─────────────────────────────────────────────────────────────┘
```

**Design Decisions:**

- **Three alarms**: Cover errors, performance, and capacity
- **Email notifications**: Simple, universally supported
- **5-minute periods**: Balance between responsiveness and noise

### 6. Modern Services Layer

#### AppRunner (`apprunner_stack.py`)

```
┌─────────────────────────────────────────┐
│           AWS AppRunner                  │
│                                          │
│  ┌────────────────────────────────────┐ │
│  │     Container Service               │ │
│  │                                     │ │
│  │  Image: hello-app-runner:latest    │ │
│  │  CPU: 0.25 vCPU                    │ │
│  │  Memory: 0.5 GB                    │ │
│  │  Scaling: 1-10 instances           │ │
│  │                                     │ │
│  │  ┌─────────────────────────────┐   │ │
│  │  │     VPC Connector           │   │ │
│  │  │  (Private Subnet Access)    │   │ │
│  │  └─────────────────────────────┘   │ │
│  └────────────────────────────────────┘ │
└─────────────────────────────────────────┘
```

**When to use AppRunner:**
- Quick container deployments
- Auto-scaling web APIs
- Teams without container orchestration expertise

#### VPC Lattice (`lattice_stack.py`)

```
┌───────────────────────────────────────────────────────────┐
│                  VPC Lattice Service Network              │
│                                                           │
│  ┌─────────────────────────────────────────────────────┐ │
│  │                  Service Discovery                   │ │
│  │                                                      │ │
│  │   Service A ←──(IAM Auth)──→ Service B             │ │
│  │                                                      │ │
│  │   - DNS-based routing                               │ │
│  │   - AWS IAM authentication                          │ │
│  │   - Weighted routing                                │ │
│  │   - Health checking                                 │ │
│  └─────────────────────────────────────────────────────┘ │
└───────────────────────────────────────────────────────────┘
```

**When to use VPC Lattice:**
- Service-to-service communication
- Multi-VPC/multi-account architectures
- Centralized traffic management

## Failure Modes and Recovery

### Failure Scenarios

| Component | Failure Mode | Impact | Recovery |
|-----------|--------------|--------|----------|
| Single EC2 | Instance failure | ~50% capacity | ASG replaces (2-3 min) |
| ALB | AZ failure | Minimal | Routes to healthy AZ |
| RDS | Instance failure | **DB unavailable** | Manual failover (30+ min) |
| NAT Gateway | AZ failure | One AZ loses outbound | Other AZs continue |
| AppRunner | Service failure | Container unavailable | Auto-restart (seconds) |

### Critical Path

```
User Request → ALB → EC2 (ASG) → RDS
                          └────→ S3

Single Points of Failure:
- RDS (Single-AZ): Mitigate with Multi-AZ for production
- DNS: Use Route 53 health checks
```

### Recovery Time Objectives

| Scenario | Expected RTO | Configuration Change |
|----------|--------------|----------------------|
| EC2 failure | 2-3 minutes | Increase min capacity |
| AZ failure | Seconds (ALB) | Already multi-AZ |
| RDS failure | 30+ minutes | Enable Multi-AZ |
| Region failure | Hours | Add cross-region replication |

## Security Architecture

### Network Security

```
Internet
    │
    ▼ (HTTPS:443, HTTP:80)
┌───────────────────────────────────┐
│   ALB Security Group              │
│   - Ingress: 0.0.0.0/0:443,80    │
│   - Egress: Web SG                │
└───────────────────────────────────┘
    │
    ▼ (HTTP:80)
┌───────────────────────────────────┐
│   Web Security Group              │
│   - Ingress: ALB SG:80,443       │
│   - Egress: DB SG:3306, Internet │
└───────────────────────────────────┘
    │
    ▼ (MySQL:3306)
┌───────────────────────────────────┐
│   Database Security Group         │
│   - Ingress: Web SG:3306         │
│   - Egress: None                 │
└───────────────────────────────────┘
```

### Data Protection

- **At Rest**: S3 (AES-256), RDS (AWS-managed keys)
- **In Transit**: TLS 1.2+ (when SSL enabled)
- **Secrets**: AWS Secrets Manager for database credentials

## Capacity Planning

### Current Limits

| Resource | Current | Max Scalable |
|----------|---------|--------------|
| EC2 instances | 2 | 6 (ASG max) |
| RDS storage | 20GB | 100GB (auto) |
| S3 storage | Unlimited | - |
| ALB connections | 25 per second | 25,000+ |

### Scaling Triggers

| Metric | Current Threshold | Action |
|--------|-------------------|--------|
| CPU | 70% average | Add instance |
| 5xx errors | 5 per 5 min | Alert only |
| Response time | 2 seconds | Alert only |

## Cost Optimization Opportunities

1. **Reserved Instances**: 30-50% savings on EC2/RDS
2. **Single NAT Gateway**: For dev environments
3. **Spot Instances**: For non-critical workloads
4. **S3 Intelligent-Tiering**: Automatic cost optimization

---

Originally created by Rahul Ladumor / InfraTales
https://github.com/InfraTales
https://infratales.com
