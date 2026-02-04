#!/bin/bash
# ClipVoice Uninstall Script
# Removes ClipVoice and optionally cleans up all data

set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

print_info() { echo -e "${BLUE}ℹ${NC} $1"; }
print_success() { echo -e "${GREEN}✓${NC} $1"; }
print_warning() { echo -e "${YELLOW}⚠${NC} $1"; }
print_error() { echo -e "${RED}✗${NC} $1"; }

echo "╔════════════════════════════════════════╗"
echo "║   ClipVoice Uninstall Script          ║"
echo "╚════════════════════════════════════════╝"
echo

# Confirm uninstall
read -p "Are you sure you want to uninstall ClipVoice? (y/N) " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    print_info "Uninstall cancelled"
    exit 0
fi

# Stop any running instances
print_info "Checking for running ClipVoice instances..."
if pgrep -f "clipvoice" > /dev/null; then
    print_warning "Stopping running ClipVoice processes..."
    pkill -f "clipvoice" || true
    print_success "Processes stopped"
else
    print_info "No running instances found"
fi

# Remove virtual environment
if [ -d ".venv" ]; then
    print_info "Removing virtual environment..."
    rm -rf .venv/
    print_success "Virtual environment removed"
fi

# Remove Poetry environment
if command -v poetry &> /dev/null; then
    print_info "Removing Poetry environment..."
    poetry env remove --all 2>/dev/null || true
    print_success "Poetry environment removed"
fi

# Ask about configuration files
echo
read -p "Remove configuration files? (~/.config/clipvoice) (y/N) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    if [ -d "$HOME/.config/clipvoice" ]; then
        print_info "Removing configuration directory..."
        rm -rf "$HOME/.config/clipvoice"
        print_success "Configuration removed"
    fi

    # macOS config location
    if [ -d "$HOME/Library/Application Support/clipvoice" ]; then
        print_info "Removing macOS configuration..."
        rm -rf "$HOME/Library/Application Support/clipvoice"
        print_success "macOS configuration removed"
    fi
else
    print_info "Configuration files kept"
fi

# Ask about cached models
echo
read -p "Remove downloaded models? (~/.cache/huggingface) (y/N) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    print_warning "This will remove ALL Hugging Face cached models (not just ClipVoice)"
    read -p "Continue? (y/N) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        if [ -d "$HOME/.cache/huggingface" ]; then
            print_info "Removing Hugging Face cache..."
            rm -rf "$HOME/.cache/huggingface"
            print_success "Model cache removed"
        fi
    else
        print_info "Model cache kept"
    fi
else
    print_info "Model cache kept"
fi

# Clean build artifacts
if [ -f "Makefile" ]; then
    print_info "Cleaning build artifacts..."
    make clean 2>/dev/null || {
        rm -rf build/ dist/ *.egg-info 2>/dev/null || true
        find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
    }
    print_success "Build artifacts cleaned"
fi

# Information about system dependencies
echo
print_info "System dependencies (portaudio, xclip) were NOT removed"
print_info "If you want to remove them:"
echo
echo "  Ubuntu/Debian:"
echo "    sudo apt-get remove portaudio19-dev xclip"
echo
echo "  Fedora/RHEL:"
echo "    sudo dnf remove portaudio-devel xclip"
echo
echo "  Arch Linux:"
echo "    sudo pacman -R portaudio xclip"
echo
echo "  macOS:"
echo "    brew uninstall portaudio"
echo

print_success "ClipVoice has been uninstalled!"
echo
print_info "To reinstall, run: ./install.sh"
