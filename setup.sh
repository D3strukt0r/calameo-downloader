#!/bin/bash
# Setup script for Calameo Downloader

echo "Setting up Calameo Downloader..."

# Check for enhanced mode
ENHANCED=false
if [ "$1" == "--enhanced" ] || [ "$1" == "enhanced" ]; then
    ENHANCED=true
    echo "Enhanced mode: Will install additional dependencies for better font support"
fi

# Check if Python 3 is available
if ! command -v python3 &> /dev/null; then
    echo "Error: Python 3 is required but not installed."
    exit 1
fi

# Create virtual environment
echo "Creating virtual environment..."
python3 -m venv venv

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate

# Upgrade pip
echo "Upgrading pip..."
pip install --upgrade pip

# Install requirements
echo "Installing core dependencies..."
pip install -r requirements.txt

# Install enhanced dependencies if requested
if [ "$ENHANCED" = true ]; then
    echo ""
    echo "Installing enhanced dependencies..."
    pip install svglib reportlab
    
    echo ""
    echo "Checking for system converters..."
    
    # Check for rsvg-convert
    if command -v rsvg-convert &> /dev/null; then
        echo "✓ rsvg-convert found (best for fonts and math)"
    else
        echo "✗ rsvg-convert not found. Install with:"
        if [[ "$OSTYPE" == "darwin"* ]]; then
            echo "  brew install librsvg"
        else
            echo "  sudo apt-get install librsvg2-bin"
        fi
    fi
    
    # Check for inkscape
    if command -v inkscape &> /dev/null; then
        echo "✓ Inkscape found (excellent font support)"
    else
        echo "✗ Inkscape not found. Install with:"
        if [[ "$OSTYPE" == "darwin"* ]]; then
            echo "  brew install inkscape"
        else
            echo "  sudo apt-get install inkscape"
        fi
    fi
fi

echo ""
echo "Setup complete!"
echo ""
echo "To use the downloader:"
echo "1. Activate the virtual environment:"
echo "   source venv/bin/activate"
echo ""

if [ "$ENHANCED" = true ]; then
    echo "2. Run the enhanced downloader (better font support):"
    echo "   python calameo_downloader_enhanced.py --url 'YOUR_URL' --pages NUMBER"
    echo ""
    echo "   You can specify a converter:"
    echo "   python calameo_downloader_enhanced.py --url 'YOUR_URL' --pages NUMBER --converter rsvg"
else
    echo "2. Run the downloader:"
    echo "   python calameo_downloader.py --url 'YOUR_URL' --pages NUMBER"
    echo ""
    echo "   For better font support, run: ./setup.sh --enhanced"
fi

echo ""
echo "3. When done, deactivate with:"
echo "   deactivate"