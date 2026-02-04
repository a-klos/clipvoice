.PHONY: install install-deps install-ml run test clean help

help: ## Show this help message
	@echo 'Usage: make [target]'
	@echo ''
	@echo 'Available targets:'
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-20s\033[0m %s\n", $$1, $$2}'

install: ## Install ClipVoice with all dependencies
	@echo "Installing ClipVoice..."
	@chmod +x install.sh
	@./install.sh

install-deps: ## Install only system dependencies
	@echo "Installing system dependencies..."
	@if [ -f /etc/debian_version ]; then \
		sudo apt-get update && sudo apt-get install -y portaudio19-dev xclip python3-pip python3-venv; \
	elif [ -f /etc/redhat-release ]; then \
		sudo dnf install -y portaudio-devel xclip python3-pip; \
	elif [ -f /etc/arch-release ]; then \
		sudo pacman -S --noconfirm portaudio xclip python-pip; \
	elif [ "$(uname)" = "Darwin" ]; then \
		brew install portaudio; \
	else \
		echo "Unknown distribution. Please install portaudio and xclip manually."; \
	fi

install-ml: ## Install ML dependencies (PyTorch, transformers)
	@echo "Installing ML dependencies..."
	@poetry install --with ml

install-nemo: ## Install NeMo toolkit and fix dependencies
	@echo "Installing NeMo toolkit..."
	@poetry install --with ml --with nemo
	@chmod +x fix_nemo_deps.sh
	@./fix_nemo_deps.sh

fix-nemo: ## Fix NeMo dependencies (run if NeMo import fails)
	@chmod +x fix_nemo_deps.sh
	@./fix_nemo_deps.sh

run: ## Run ClipVoice
	@poetry run clipvoice

run-verbose: ## Run ClipVoice with verbose logging
	@poetry run clipvoice --verbose

test: ## Run tests
	@poetry run pytest

format: ## Format code with black
	@poetry run black clipvoice/

lint: ## Lint code with ruff
	@poetry run ruff check clipvoice/

type-check: ## Type check with mypy
	@poetry run mypy clipvoice/

clean: ## Clean build artifacts
	@rm -rf build/ dist/ *.egg-info
	@find . -type d -name __pycache__ -exec rm -rf {} +
	@find . -type f -name '*.pyc' -delete
	@find . -type f -name '*.pyo' -delete
	@find . -type f -name '.coverage' -delete
	@rm -rf htmlcov/
	@rm -rf .pytest_cache/
	@rm -rf .mypy_cache/
	@rm -rf .ruff_cache/

uninstall: ## Uninstall ClipVoice (interactive)
	@chmod +x uninstall.sh
	@./uninstall.sh

uninstall-quick: ## Quick uninstall (no prompts, keeps config)
	@echo "Quick uninstall..."
	@pkill -f clipvoice 2>/dev/null || true
	@poetry env remove --all 2>/dev/null || true
	@rm -rf .venv/
	@rm -rf build/ dist/ *.egg-info
	@find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	@echo "✓ ClipVoice uninstalled (config files kept)"

build: ## Build distribution packages
	@poetry build

publish: build ## Publish to PyPI (requires credentials)
	@poetry publish

dev: ## Install in development mode
	@poetry install --with ml
	@echo "Development environment ready"

config: ## Create default config file
	@mkdir -p ~/.config/clipvoice
	@cp config.toml.example ~/.config/clipvoice/config.toml
	@echo "Config created at ~/.config/clipvoice/config.toml"
	@echo "Edit it with: nano ~/.config/clipvoice/config.toml"
