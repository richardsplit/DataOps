# Contributing to DataOps Project

Thank you for your interest in contributing to this project!

## Development Setup

1. Clone the repository
2. Install dependencies: `make install`
3. Set up environment variables: `cp .env.example .env`
4. Run tests: `make test`

## Code Standards

- Follow PEP 8 for Python code
- Use meaningful variable and function names
- Write comprehensive docstrings
- Add unit tests for new features
- Keep functions focused and modular

## DBT Standards

- Use staging models for raw data cleanup
- Create dimension and fact tables in marts
- Add data quality tests
- Document all models in schema.yml

## SQL Standards

- Use descriptive table and column names
- Add comments for complex logic
- Optimize queries for performance
- Follow consistent formatting

## Pull Request Process

1. Create a feature branch
2. Make your changes
3. Add tests
4. Update documentation
5. Submit pull request
6. Address review feedback

## Testing

- Write unit tests for Python code
- Add DBT tests for data models
- Ensure all tests pass before submitting PR

## Questions?

Open an issue for questions or discussions.
