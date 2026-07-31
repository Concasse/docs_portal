# Contributing to Document Playground

## Coding Standards

- **Formatter**: ruff format (line length 120, double quotes)
- **Linter**: ruff check with rules E, F, I, UP enabled
- **Type checking**: mypy strict mode for `src/`, `api/`, `utils/`
- **Docstrings**: Google-style on all public classes and functions
- **Imports**: sorted by isort (via ruff I rule)

Run before committing:

```bash
ruff format .
ruff check . --fix
mypy src api utils
pytest
```

## Branch Naming Conventions

Use the following prefixes:

- `feature/` — New features (e.g., `feature/add-pdf-ocr`)
- `bugfix/` — Bug fixes (e.g., `bugfix/fix-session-cleanup`)
- `hotfix/` — Urgent production fixes (e.g., `hotfix/patch-auth-bypass`)
- `chore/` — Maintenance tasks (e.g., `chore/update-dependencies`)

## PR Process

1. **Create branch** from `main` using the naming convention above
2. **Implement changes** with tests covering new functionality
3. **Run quality checks** locally (format, lint, type check, tests)
4. **Push branch** and create a Pull Request
5. **Request review** from at least one team member
6. **Address feedback** and ensure CI passes
7. **Merge** via squash merge after approval

## Test Guidelines

- Unit tests go in `tests/unit/`
- API integration tests go in `tests/api/`
- Mock all external dependencies (LLM, embeddings, file I/O)
- Each public method should have at least one test
- Use fixtures from `tests/conftest.py` for common mocks
