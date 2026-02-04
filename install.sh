#!/bin/bash
# ClipVoice Installation Script
# Supports: Ubuntu/Debian, Fedora/RHEL, Arch Linux, macOS

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Print colored output
print_info() { echo -e "${BLUE}ℹ${NC} $1"; }
print_success() { echo -e "${GREEN}✓${NC} $1"; }
print_warning() { echo -e "${YELLOW}⚠${NC} $1"; }
print_error() { echo -e "${RED}✗${NC} $1"; }

# Detect OS
detect_os() {
    if [[ "$OSTYPE" == "linux-gnu"* ]]; then
        if [ -f /etc/os-release ]; then
            . /etc/os-release
            OS=$ID
            VER=$VERSION_ID
        else
            print_error "Cannot detect Linux distribution"
            exit 1
        fi
    elif [[ "$OSTYPE" == "darwin"* ]]; then
        OS="macos"
    else
        print_error "Unsupported operating system: $OSTYPE"
        exit 1
    fi
}

# Install system dependencies
install_system_deps() {
    print_info "Installing system dependencies for $OS..."

    case $OS in
        ubuntu|debian|pop|linuxmint)
            print_info "Detected Debian-based system"
            sudo apt-get update
            sudo apt-get install -y \
                portaudio19-dev \
                python3-pyaudio \
                xclip \
                python3-pip \
                python3-venv
            print_success "System dependencies installed"
            ;;

        fedora|rhel|centos)
            print_info "Detected Red Hat-based system"
            sudo dnf install -y \
                portaudio-devel \
                xclip \
                python3-pip \
                python3-virtualenv
            print_success "System dependencies installed"
            ;;

        arch|manjaro)
            print_info "Detected Arch-based system"
            sudo pacman -S --noconfirm \
                portaudio \
                xclip \
                python-pip \
                python-virtualenv
            print_success "System dependencies installed"
            ;;

        macos)
            print_info "Detected macOS"
            if ! command -v brew &> /dev/null; then
                print_error "Homebrew not found. Please install from https://brew.sh"
                exit 1
            fi
            brew install portaudio
            print_success "System dependencies installed"
            ;;

        *)
            print_warning "Unknown distribution: $OS"
            print_warning "Please manually install: portaudio, xclip (Linux), python3"
            read -p "Continue anyway? (y/N) " -n 1 -r
            echo
            if [[ ! $REPLY =~ ^[Yy]$ ]]; then
                exit 1
            fi
            ;;
    esac
}

# Check for Python
check_python() {
    print_info "Checking Python installation..."

    if command -v python3 &> /dev/null; then
        PYTHON_VERSION=$(python3 --version | cut -d' ' -f2)
        PYTHON_MAJOR=$(echo $PYTHON_VERSION | cut -d'.' -f1)
        PYTHON_MINOR=$(echo $PYTHON_VERSION | cut -d'.' -f2)

        if [ "$PYTHON_MAJOR" -eq 3 ] && [ "$PYTHON_MINOR" -ge 10 ]; then
            print_success "Python $PYTHON_VERSION found"
            PYTHON_CMD="python3"
        else
            print_error "Python 3.10+ required, found $PYTHON_VERSION"
            exit 1
        fi
    else
        print_error "Python 3 not found"
        exit 1
    fi
}

# Install Poetry if not present
install_poetry() {
    if command -v poetry &> /dev/null; then
        print_success "Poetry already installed: $(poetry --version)"
    else
        print_info "Installing Poetry..."
        curl -sSL https://install.python-poetry.org | $PYTHON_CMD -

        # Add Poetry to PATH for current session
        export PATH="$HOME/.local/bin:$PATH"

        if command -v poetry &> /dev/null; then
            print_success "Poetry installed successfully"
        else
            print_error "Poetry installation failed"
            print_info "Please add ~/.local/bin to your PATH"
            exit 1
        fi
    fi
}

# Install ClipVoice
install_clipvoice() {
    print_info "Installing ClipVoice..."

    if [ -f "pyproject.toml" ]; then
        # Install from source
        print_info "Installing from source..."
        poetry install
        print_success "ClipVoice installed from source"

        print_info "Installing ML dependencies (this may take a while)..."
        poetry install --with ml || {
            print_warning "ML dependencies installation failed"
            print_warning "You can install them later with: poetry install --with ml"
        }

        # NeMo installation - required for NVIDIA models (Canary, Parakeet)
        print_info "NVIDIA models (Canary, Parakeet) require NeMo toolkit"
        print_warning "NeMo has complex dependencies and may have conflicts"
        echo
        read -p "Install NeMo to use NVIDIA models? (y/N) " -n 1 -r
        echo
        if [[ $REPLY =~ ^[Yy]$ ]]; then
            print_info "Installing NeMo toolkit..."

            # Fix known dependency conflicts
            print_info "Preparing compatible dependencies..."

            # Uninstall conflicting packages
            poetry run pip uninstall -y numpy pyarrow datasets 2>/dev/null || true

            # Install compatible versions (CRITICAL for NeMo to work!)
            print_info "Installing compatible dependencies..."
            poetry run pip install "numpy>=1.24.0,<2.0.0" "pyarrow<21.0.0" "datasets>=2.0.0,<3.0.0" "matplotlib>=3.0.0" || {
                print_warning "Failed to install dependencies, continuing anyway..."
            }

            # Install NeMo
            print_info "Installing nemo-toolkit (this may take several minutes)..."
            poetry install --with nemo || {
                print_error "NeMo installation failed"
                print_info ""
                print_info "You can try manual installation:"
                print_info "  poetry run pip install 'nemo_toolkit[asr]>=1.20.0'"
                print_info ""
                print_info "Or use Whisper models instead (no NeMo required):"
                print_info "  - openai/whisper-medium (most reliable)"
                print_info "  - distil-whisper/distil-large-v3 (6x faster)"
                print_info ""
                print_warning "Continuing installation without NeMo..."
            }

            # Verify NeMo installation
            if poetry run python -c "import nemo.collections.asr" 2>/dev/null; then
                print_success "NeMo toolkit installed successfully!"
                print_info "You can now use:"
                print_info "  - nvidia/canary-1b (best accuracy, multilingual)"
                print_info "  - nvidia/parakeet-tdt-1.1b (fast, accurate)"
            else
                print_warning "NeMo installation may have issues"
                print_info "Test with: poetry run python -c 'import nemo.collections.asr'"
            fi
        else
            print_info "Skipping NeMo installation"
            print_success "You can use Whisper models (no NeMo required):"
            print_info "  - openai/whisper-medium (most reliable)"
            print_info "  - distil-whisper/distil-large-v3 (6x faster)"
        fi
    else
        # Install from PyPI (when published)
        print_info "Installing from PyPI..."
        pip install --user clipvoice || {
            print_error "PyPI package not yet available"
            print_info "Clone the repository and run this script from the project directory"
            exit 1
        }
    fi
}

# Post-installation setup
post_install() {
    print_success "ClipVoice installation complete!"
    echo
    print_info "Recommended Models:"
    echo "  • Whisper (openai/whisper-medium) - Most reliable, works everywhere ⭐ RECOMMENDED"
    echo "  • Distil-Whisper (distil-whisper/distil-large-v3) - 6x faster, near-identical accuracy"
    echo
    print_info "Next steps:"
    echo "  1. Configure ClipVoice:"
    echo "     mkdir -p ~/.config/clipvoice"
    echo "     cp config.toml.example ~/.config/clipvoice/config.toml"
    echo "     nano ~/.config/clipvoice/config.toml"
    echo
    echo "  2. Set your preferred model in config.toml:"
    echo "     [model]"
    echo "     engine = \"whisper\"  # Recommended: reliable and works everywhere"
    echo "     model_name = \"openai/whisper-medium\""
    echo
    echo "  3. Run ClipVoice:"

    if [ -f "pyproject.toml" ]; then
        echo "     poetry run clipvoice"
    else
        echo "     clipvoice"
    fi

    echo
    print_info "Default hotkey: Ctrl+Shift+Space"
    print_info "Press and hold the hotkey, speak, then release"
    echo
    print_warning "Note: On first run, the STT model (~2GB) will be downloaded"
    echo
    print_info "For help: poetry run clipvoice --help"
}

# Main installation flow
main() {
    echo "╔════════════════════════════════════════╗"
    echo "║   ClipVoice Installation Script       ║"
    echo "║   Voice to Clipboard Tool              ║"
    echo "╚════════════════════════════════════════╝"
    echo

    detect_os
    print_info "Detected OS: $OS"
    echo

    # Check if running as root
    if [ "$EUID" -eq 0 ]; then
        print_error "Do not run this script as root"
        exit 1
    fi

    # Install steps
    install_system_deps
    echo

    check_python
    echo

    install_poetry
    echo

    install_clipvoice
    echo

    post_install
}

# Run main function
main
