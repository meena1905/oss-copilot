# Contributing to oss-copilot

Contributions welcome! This guide will help you get started.

## Development Setup

```bash
# Clone the repo
git clone https://github.com/vominh1919/oss-copilot.git
cd oss-copilot

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate   # Windows

# Install in dev mode
pip install -e ".[dev]"

# Run tests
pytest

# Run linter
ruff check --fix .
```

## Project Structure

```
oss_copilot/
├── cli.py              # Click CLI entry point
├── core/               # Business logic
│   ├── github.py       # GitHub API wrapper
│   ├── scanner.py      # Issue discovery & scoring
│   ├── fixer.py        # AI-powered fix generation
│   ├── workflow.py     # Fork/clone/branch/PR automation
│   └── tracker.py      # Contribution statistics
├── commands/           # CLI commands
│   ├── init.py         # Config setup
│   ├── scan.py         # Issue scanning
│   ├── fix.py          # Fix generation
│   ├── contribute.py   # Full workflow
│   ├── stats.py        # Statistics
│   └── dashboard.py    # Terminal UI
└── utils/              # Shared utilities
    ├── config.py       # Configuration management
    ├── display.py      # Rich terminal output
    └── ai.py           # LLM integration
```

## How to Contribute

### Good First Issues

Check our [Issues](https://github.com/vominh1919/oss-copilot/issues) labeled `good-first-issue`:

- Improve fix generation for specific languages
- Add GitLab support
- Build web dashboard features
- Add contribution templates
- Improve error handling
- Write tests

### Adding a New Command

1. Create `oss_copilot/commands/your_command.py`
2. Define a Click command
3. Register it in `oss_copilot/cli.py`:
   ```python
   from oss_copilot.commands.your_command import your_command
   cli.add_command(your_command)
   ```
4. Add tests in `tests/test_your_command.py`

### Adding AI Provider Support

1. Add provider function in `oss_copilot/utils/ai.py`
2. Update `generate_fix_with_ai()` to route to new provider
3. Add config option in `oss_copilot/utils/config.py`

### Code Style

- Use `ruff` for linting
- Follow existing patterns
- Type hints for all public functions
- Docstrings for modules and classes
- Keep functions focused (< 50 lines)

### Commit Messages

Use conventional commits:
- `feat: add new feature`
- `fix: resolve bug`
- `docs: update documentation`
- `refactor: code cleanup`
- `test: add tests`

### Pull Requests

1. Fork the repo
2. Create a feature branch: `git checkout -b feat/your-feature`
3. Make your changes
4. Run tests: `pytest`
5. Run linter: `ruff check .`
6. Push and create PR
7. Reference any related issues

## Testing

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=oss_copilot

# Run specific test
pytest tests/test_scanner.py -v
```

## License

By contributing, you agree your contributions will be licensed under MIT License.
