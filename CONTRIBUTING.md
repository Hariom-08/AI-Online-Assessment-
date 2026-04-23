# CONTRIBUTING.md
# Contributing to Interview AI Agent

Thank you for your interest in contributing! Please follow these guidelines.

## Code Style

- Use **Black** for Python formatting
- Use **isort** for import organization
- Follow **PEP 8** standards
- Add type hints where possible

## Before You Start

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/your-feature`
3. Install dev dependencies: `pip install -e ".[dev]"`

## Making Changes

1. Write your code following the style guide
2. Add tests for new functionality
3. Ensure all tests pass: `pytest`
4. Format your code: `black . && isort .`
5. Run linting: `pylint src/`

## Commit Messages

Use clear, descriptive commit messages:
```
git commit -m "Add feature: brief description of what was added"
```

## Pull Requests

1. Describe what changes you made
2. Explain why the changes were necessary
3. Ensure all tests pass
4. Link any related issues

## Testing

Run tests with:
```bash
pytest -v
```

Run specific test:
```bash
pytest tests/test_graph.py -v
```

With coverage:
```bash
pytest --cov=src tests/
```

## Documentation

Update README.md if you:
- Add new features
- Change configuration options
- Add new dependencies

## Questions?

Open an issue or discussion on GitHub!

---

Thank you for contributing! 🙌
