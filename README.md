# Calameo SVG to PDF Converter

A Python command-line application that downloads SVG pages from Calameo and converts them to a single PDF document.

## Features

- **Smart URL Parsing**: Automatically extracts document ID and token from Calameo URLs
- **Robust Downloads**: Session management with retry logic and exponential backoff
- **SVGZ Support**: Handles compressed SVG files with automatic decompression
- **High-Quality Conversion**: Multiple conversion backends with automatic selection
- **Font Support**: Enhanced font rendering with proper mathematical notation support
- **Multiple Converters**: Supports CairoSVG, rsvg-convert, Inkscape, svglib, and wkhtmltopdf
- **Progress Tracking**: Real-time progress bar with tqdm
- **Error Handling**: Graceful handling of missing pages and network issues
- **Flexible Output**: Customizable output filename with timestamp fallback
- **Debug Mode**: Optional verbose logging and temporary file retention

## Installation

### Quick Setup (Recommended)

The easiest way to set up the project is to use the provided setup scripts:

**Linux/macOS:**
```bash
chmod +x setup.sh
./setup.sh
```

**Windows:**
```cmd
setup.bat
```

### Enhanced Version Setup

For better font and mathematical notation support:

**Linux/macOS:**
```bash
# Install system dependencies first
brew install librsvg inkscape  # macOS
# OR
sudo apt-get install librsvg2-bin inkscape  # Ubuntu/Debian

# Then run setup
./setup.sh --enhanced
```

**Windows:**
```cmd
REM Download and install Inkscape from https://inkscape.org
REM Then run:
setup.bat enhanced
```

### Manual Setup

If you prefer to set up manually or the scripts don't work:

1. Clone or download this repository
2. Create a virtual environment:
   ```bash
   python3 -m venv venv
   ```

3. Activate the virtual environment:
   
   **Linux/macOS:**
   ```bash
   source venv/bin/activate
   ```
   
   **Windows:**
   ```cmd
   venv\Scripts\activate.bat
   ```

4. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

### Why Virtual Environment?

Modern Python installations (especially on Linux/macOS) are "externally managed" and prevent installing packages globally. A virtual environment creates an isolated Python environment where you can safely install the required dependencies without affecting your system Python.

## Usage

**Important**: Always activate the virtual environment before running the downloader:

```bash
# Linux/macOS
source venv/bin/activate

# Windows
venv\Scripts\activate.bat
```

### Basic Usage

```bash
# Standard version (uses CairoSVG)
python calameo_downloader.py --url "https://ps.calameoassets.com/231127200331-cef5827a2613ff4c7e21ba5ffa23bebf/p1.svgz?_token_=..." --pages 25

# Enhanced version (better font/math support)
python calameo_downloader_enhanced.py --url "URL" --pages 25
```

### Advanced Usage

```bash
# Custom output filename
python calameo_downloader.py --url "URL" --pages 25 --output "my_document.pdf"

# Verbose logging
python calameo_downloader.py --url "URL" --pages 25 --verbose

# Keep temporary files for debugging
python calameo_downloader.py --url "URL" --pages 25 --keep-temp

# Combine options
python calameo_downloader.py --url "URL" --pages 25 --output "doc.pdf" --verbose --keep-temp

# Enhanced version with specific converter
python calameo_downloader_enhanced.py --url "URL" --pages 25 --converter rsvg
python calameo_downloader_enhanced.py --url "URL" --pages 25 --converter inkscape
```

## Command Line Options

- `--url`, `-u`: Base URL of the first page (p1.svgz) - **Required**
- `--pages`, `-p`: Total number of pages to download - **Required**
- `--output`, `-o`: Output PDF filename (default: `calameo_document_TIMESTAMP.pdf`)
- `--verbose`, `-v`: Enable verbose logging
- `--keep-temp`: Keep temporary SVG and PDF files for debugging

### Enhanced Version Options

- `--converter`, `-c`: Choose SVG to PDF converter (auto, cairosvg, svglib, rsvg, inkscape, wkhtmltopdf)

## URL Format

The tool expects Calameo URLs in this format:
```
https://ps.calameoassets.com/{document_id}/p1.svgz?_token_={token}
```

The script automatically:
- Extracts the document ID and token
- Generates URLs for all pages (p1.svgz, p2.svgz, etc.)
- Preserves the token parameter for authentication

## Technical Details

### Dependencies

#### Core Dependencies
- **requests**: HTTP client with session management and retry logic
- **pypdf**: PDF merging and manipulation
- **tqdm**: Progress bar display

#### Conversion Backends

1. **CairoSVG** (Python package) - Fast but limited font support
   ```bash
   pip install cairosvg
   ```

2. **rsvg-convert** (System package) - Best for fonts and mathematical notation
   ```bash
   # macOS
   brew install librsvg
   
   # Ubuntu/Debian
   sudo apt-get install librsvg2-bin
   ```

3. **Inkscape** (System package) - Excellent font support
   ```bash
   # macOS
   brew install inkscape
   
   # Ubuntu/Debian
   sudo apt-get install inkscape
   ```

4. **svglib/reportlab** (Python packages) - Good alternative
   ```bash
   pip install svglib reportlab
   ```

### Error Handling

- Network timeouts and connection errors
- Invalid or missing pages (404 errors)
- Corrupted SVG content validation
- Token expiration detection
- Graceful degradation with partial downloads

### Performance Features

- HTTP session reuse for efficient connections
- Automatic retry with exponential backoff
- Rate limiting to avoid server blocks
- Memory-efficient streaming for large documents

## Troubleshooting

### Common Issues

1. **Token Expired**: If downloads fail consistently, the token in your URL may have expired. Get a fresh URL from Calameo.

2. **Missing Dependencies**: Make sure you've activated the virtual environment and installed dependencies:
   ```bash
   source venv/bin/activate  # or venv\Scripts\activate.bat on Windows
   pip install -r requirements.txt
   ```

3. **Externally Managed Environment**: If you get "externally managed" errors, you need to use a virtual environment (see Installation section)

4. **Permission Errors**: Ensure you have write permissions in the output directory

5. **Network Issues**: Use `--verbose` flag to see detailed error messages

6. **Font Rendering Issues**: If fonts or mathematical symbols appear incorrectly:
   - Use the enhanced version: `python calameo_downloader_enhanced.py`
   - Install rsvg-convert or Inkscape for better font support
   - The enhanced version will automatically use the best available converter

7. **Mathematical Notation**: For documents with math symbols:
   ```bash
   # Best results with rsvg-convert
   brew install librsvg  # macOS
   python calameo_downloader_enhanced.py --url "URL" --pages N --converter rsvg
   ```

### Debug Mode

Use `--keep-temp` to retain intermediate files in the `temp_calameo/` directory:
- `page_001.svg`, `page_002.svg`, etc. - Downloaded SVG files
- `page_001.pdf`, `page_002.pdf`, etc. - Individual PDF pages

## License

This tool is for educational and personal use only. Respect Calameo's terms of service and copyright restrictions when downloading content.