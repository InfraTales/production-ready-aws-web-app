# Contributing to Production-Ready AWS Web Application

Thank you for your interest in contributing! This is an educational project designed to help people learn about cloud infrastructure, AWS CDK, and production-ready deployment patterns.

## Table of Contents

- [Code of Conduct](#code-of-conduct)
- [How Can I Contribute?](#how-can-i-contribute)
- [Development Setup](#development-setup)
- [Coding Standards](#coding-standards)
- [Pull Request Process](#pull-request-process)
- [Community](#community)

## Code of Conduct

### Our Pledge

This is a welcoming learning environment. We pledge to:
- Be respectful and inclusive
- Welcome beginners and their questions
- Provide constructive feedback
- Focus on what's best for the community

### Unacceptable Behavior

- Harassment or discrimination
- Trolling or insulting comments
- Publishing others' private information
- Other unprofessional conduct

## How Can I Contribute?

### Reporting Bugs

Found a bug? Help us fix it:

1. **Check existing issues** - Someone may have already reported it
2. **Create a new issue** with:
   - Clear title and description
   - Steps to reproduce
   - Expected vs actual behavior
   - Environment details (Python version, CDK version, AWS region, etc.)
   - Screenshots or logs if applicable

**Template**:
```markdown
**Bug Description**
Brief description of the issue

**To Reproduce**
1. Step 1
2. Step 2
3. Step 3

**Expected Behavior**
What should happen

**Actual Behavior**
What actually happens

**Environment**
- Python version:
- CDK version:
- AWS Region:
- OS:
```

### Suggesting Enhancements

Have an idea? We'd love to hear it:

1. **Check existing discussions** - It might already be planned
2. **Open a discussion** (not an issue) to talk about it
3. **Explain**:
   - What problem does it solve?
   - Who benefits from it?
   - Is it a breaking change?

### Improving Documentation

Documentation improvements are always welcome:

- Fix typos or unclear explanations
- Add more examples
- Create tutorials
- Improve diagrams
- Translate to other languages

### Adding Examples

Help others learn by adding examples:

- Different use cases
- Alternative implementations
- Integration with other services
- Cost optimization techniques

## Development Setup

### Prerequisites

```bash
# Required
python >= 3.9
pip or pipenv
aws-cdk >= 2.100.0
aws-cli >= 2.0

# Optional (for diagrams)
graphviz
diagrams library
```

### Setup Steps

1. **Fork the repository** on GitHub

2. **Clone your fork**
   ```bash
   git clone https://github.com/YOUR_USERNAME/production-ready-aws-web-app.git
   cd production-ready-aws-web-app
   ```

3. **Add upstream remote**
   ```bash
   git remote add upstream https://github.com/InfraTales/production-ready-aws-web-app.git
   ```

4. **Set up Python virtual environment**
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   pip install -r requirements-dev.txt
   ```

5. **Create a branch**
   ```bash
   git checkout -b feature/your-feature-name
   # or
   git checkout -b fix/your-bug-fix
   ```

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=lib --cov-report=html

# Run specific test file
pytest tests/unit/test_networking_stack.py
```

### Building the Project

```bash
# Synthesize CloudFormation
cdk synth

# Validate the stack
cdk diff

# List all stacks
cdk list
```

## Coding Standards

### Python Style

We follow PEP 8 and use type hints:

```python
# Good: Use descriptive names and type hints
def create_security_group(
    self,
    vpc: ec2.Vpc,
    name: str,
    description: str
) -> ec2.SecurityGroup:
    """Create a security group with the given parameters."""
    return ec2.SecurityGroup(
        self, name,
        vpc=vpc,
        description=description,
        security_group_name=name
    )

# Bad: Cryptic names and no type hints
def create_sg(self, v, n, d):
    return ec2.SecurityGroup(self, n, vpc=v, description=d)
```

### Infrastructure Guidelines

1. **Resource Naming**: Use kebab-case with environment suffix
   ```python
   f"prod-resource-name-{environment_suffix}"
   ```

2. **Tagging**: Always tag resources (handled at app level)
   ```python
   Tags.of(app).add('Environment', environment_suffix)
   Tags.of(app).add('Project', 'production-web-app')
   ```

3. **Security**: Follow AWS best practices
   - Enable encryption at rest and in transit
   - Use least-privilege IAM policies
   - Enable audit logging
   - Block public access by default

4. **Cost Optimization**
   - Use appropriate instance sizes
   - Set lifecycle policies for S3
   - Use VPC endpoints to reduce NAT costs
   - Enable auto-scaling

### Documentation Standards

1. **Code Comments**: Explain "why", not "what"
   ```python
   # Good: Explains reasoning
   # Use PRIVATE_ISOLATED subnet for database to prevent direct internet access
   subnet_type=ec2.SubnetType.PRIVATE_ISOLATED

   # Bad: States the obvious
   # Set subnet type
   subnet_type=ec2.SubnetType.PRIVATE_ISOLATED
   ```

2. **Docstrings**: Use Google-style docstrings
   ```python
   def create_database(self, vpc: ec2.Vpc) -> rds.DatabaseInstance:
       """Create an RDS database instance.

       Args:
           vpc: The VPC to deploy the database in.

       Returns:
           The created database instance.

       Raises:
           ValueError: If vpc is None.
       """
   ```

## Pull Request Process

### Before Submitting

1. **Update your branch**
   ```bash
   git fetch upstream
   git rebase upstream/main
   ```

2. **Run tests**
   ```bash
   pytest
   cdk synth
   ```

3. **Update documentation**
   - README if needed
   - Component docs if changed
   - Add comments to complex code

4. **Commit your changes**
   ```bash
   git add .
   git commit -m "feat: add ElastiCache for session management"
   ```

### Commit Message Format

We use conventional commits:

```
<type>(<scope>): <subject>

<body>

<footer>
```

**Types**:
- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation only
- `style`: Code style (formatting, etc.)
- `refactor`: Code refactoring
- `perf`: Performance improvement
- `test`: Adding tests
- `chore`: Maintenance tasks

**Examples**:
```bash
feat(compute): add auto-scaling based on request count
fix(database): correct security group rule for MySQL port
docs(architecture): add VPC Lattice documentation
perf(storage): optimize S3 lifecycle transitions
```

### Submitting PR

1. **Push your branch**
   ```bash
   git push origin feature/your-feature-name
   ```

2. **Create Pull Request** on GitHub

3. **Fill out the template**:
   ```markdown
   ## Description
   Brief description of changes

   ## Type of Change
   - [ ] Bug fix
   - [ ] New feature
   - [ ] Documentation update
   - [ ] Performance improvement

   ## Testing
   - [ ] Tests pass locally
   - [ ] Added new tests
   - [ ] Manual testing done

   ## Checklist
   - [ ] Code follows style guidelines
   - [ ] Documentation updated
   - [ ] No breaking changes
   - [ ] Commit messages follow convention
   ```

4. **Respond to feedback** promptly and respectfully

### Review Process

- At least one maintainer review required
- CI/CD must pass
- All discussions must be resolved
- Maintainer will merge when approved

## Community

### Getting Help

- **GitHub Discussions**: Ask questions
- **GitHub Issues**: Report bugs

### Recognition

Contributors are recognized in:
- README contributors section
- Release notes
- Project documentation

---

## Thank You!

Your contributions make this project better for everyone learning cloud infrastructure. Whether it's code, documentation, bug reports, or spreading the word - it all helps!

---

**Questions?** Open a discussion on GitHub or reach out to maintainers.

**First time contributing?** Look for issues labeled `good first issue` or `help wanted`.

---

Originally created by Rahul Ladumor / InfraTales
https://github.com/InfraTales
https://infratales.com
