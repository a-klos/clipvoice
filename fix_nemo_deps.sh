#!/bin/bash
# Fix NeMo Dependencies Script
# Run this after: poetry install --with nemo

set -e

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${YELLOW}Fixing NeMo dependencies...${NC}"

# Uninstall conflicting versions
echo "Removing conflicting versions..."
poetry run pip uninstall -y pyarrow datasets numpy 2>/dev/null || true

# Install correct versions (CRITICAL for NeMo!)
echo "Installing compatible versions..."
poetry run pip install "numpy>=1.24.0,<2.0.0" "pyarrow<21.0.0" "datasets>=2.0.0,<3.0.0" "matplotlib>=3.0.0"

# Verify
echo ""
echo -e "${GREEN}Verifying installation...${NC}"
poetry run python -c "import numpy; print(f'✓ numpy {numpy.__version__}')"
poetry run python -c "import pyarrow; print(f'✓ pyarrow {pyarrow.__version__}')"
poetry run python -c "import datasets; print(f'✓ datasets {datasets.__version__}')"
poetry run python -c "import matplotlib; print(f'✓ matplotlib {matplotlib.__version__}')"
poetry run python -c "from nemo.collections.asr.models import EncDecMultiTaskModel; print('✓ NeMo ASR import successful')"

echo ""
echo -e "${GREEN}✓ NeMo dependencies fixed!${NC}"
echo "You can now run: poetry run clipvoice"
