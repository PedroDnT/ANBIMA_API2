# Contributing to ANBIMA API

Thank you for your interest in contributing to ANBIMA API! This document provides guidelines for contributing to the project.

## Development Setup

1. **Fork and Clone**
   ```bash
   git clone https://github.com/YOUR_USERNAME/anbima-api.git
   cd anbima-api
   ```

2. **Create Virtual Environment**
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   ```

3. **Install Dependencies**
   ```bash
   pip install -e ".[dev]"
   ```

4. **Run Tests**
   ```bash
   python -m pytest tests/
   ```

## Code Style

We use [Ruff](https://github.com/astral-sh/ruff) for code formatting and linting:

```bash
# Check code style
ruff check .

# Auto-format code
ruff format .
```

## Making Changes

1. **Create a Branch**
   ```bash
   git checkout -b feature/your-feature-name
   ```

2. **Make Your Changes**
   - Write clean, readable code
   - Follow existing code style
   - Add tests for new features
   - Update documentation as needed

3. **Test Your Changes**
   ```bash
   # Run tests
   python -m pytest tests/
   
   # Test specific functionality
   python tests/test_validation.py
   ```

4. **Commit Your Changes**
   ```bash
   git add .
   git commit -m "Add: description of your changes"
   ```

   Commit message format:
   - `Add:` for new features
   - `Fix:` for bug fixes
   - `Update:` for improvements
   - `Docs:` for documentation
   - `Refactor:` for code restructuring

5. **Push and Create Pull Request**
   ```bash
   git push origin feature/your-feature-name
   ```
   
   Then open a Pull Request on GitHub.

## Pull Request Guidelines

- **Clear Description**: Explain what changes you made and why
- **Tests**: Include tests for new functionality
- **Documentation**: Update docs if you change APIs or add features
- **Single Purpose**: One feature or fix per PR
- **Clean History**: Squash commits if needed

## Areas for Contribution

### Current Priorities

1. **Testing**
   - Add integration tests
   - Improve test coverage
   - Add performance benchmarks

2. **Documentation**
   - Add more usage examples
   - Improve API documentation
   - Create tutorials

3. **Features**
   - Export endpoints (CSV, Excel)
   - Advanced filtering
   - Rate limiting
   - Caching improvements

4. **Developer Experience**
   - Better error messages
   - Type stubs
   - Development tools

### Good First Issues

Look for issues labeled `good first issue` on GitHub. These are beginner-friendly tasks.

## Reporting Bugs

When reporting bugs, please include:

1. **Clear Title**: Summarize the issue
2. **Description**: Detailed explanation
3. **Steps to Reproduce**:
   ```
   1. Step one
   2. Step two
   3. What went wrong
   ```
4. **Expected Behavior**: What should happen
5. **Actual Behavior**: What actually happened
6. **Environment**:
   - OS (macOS, Linux, Windows)
   - Python version
   - Package version

## Feature Requests

For feature requests:

1. **Use Case**: Explain why this feature would be useful
2. **Proposed Solution**: How you think it should work
3. **Alternatives**: Other approaches you considered

## Questions?

- Open an issue on GitHub
- Email: pedrotodescan@gmail.com

Thank you for contributing! 🎉
