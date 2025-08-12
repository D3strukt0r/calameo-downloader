#!/usr/bin/env python3
"""
Enhanced Calameo SVG to PDF Converter with better font support

Downloads SVG pages from Calameo and converts them to a single PDF document.
Supports multiple conversion backends for better font and math rendering.
"""

import argparse
import gzip
import io
import logging
import os
import re
import sys
import time
import subprocess
import tempfile
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Tuple
from urllib.parse import urljoin, urlparse

import requests
from requests.adapters import HTTPAdapter
from requests.packages.urllib3.util.retry import Retry
from pypdf import PdfWriter, PdfReader
from tqdm import tqdm


class CalameoDownloader:
    """Main class for downloading and converting Calameo documents."""
    
    def __init__(self, verbose: bool = False, keep_temp: bool = False, converter: str = "auto"):
        self.verbose = verbose
        self.keep_temp = keep_temp
        self.converter = converter
        self.session = self._create_session()
        self.temp_dir = Path("temp_calameo")
        self.logger = self._setup_logger()
        
    def _setup_logger(self) -> logging.Logger:
        """Set up logging configuration."""
        logger = logging.getLogger("calameo_downloader")
        level = logging.DEBUG if self.verbose else logging.INFO
        logger.setLevel(level)
        
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
            
        return logger
        
    def _create_session(self) -> requests.Session:
        """Create a requests session with retry strategy."""
        session = requests.Session()
        
        retry_strategy = Retry(
            total=3,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["HEAD", "GET", "OPTIONS"]
        )
        
        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("http://", adapter)
        session.mount("https://", adapter)
        
        session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'image/svg+xml,application/xml,text/xml,*/*',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
        })
        
        return session
        
    def parse_url(self, base_url: str) -> Tuple[str, str, str]:
        """
        Parse the base URL to extract document ID, token, and base path.
        
        Args:
            base_url: The first page URL (p1.svgz)
            
        Returns:
            Tuple of (base_path, document_id, token)
        """
        parsed = urlparse(base_url)
        
        # Extract token from query parameters
        token_match = re.search(r'_token_=([^&]+)', parsed.query)
        token = token_match.group(1) if token_match else ""
        
        # Extract document ID from path
        path_parts = parsed.path.split('/')
        if len(path_parts) >= 2:
            document_id = path_parts[1]
        else:
            raise ValueError("Invalid URL format: cannot extract document ID")
            
        # Construct base path without page filename
        base_path = f"{parsed.scheme}://{parsed.netloc}/{document_id}/"
        
        self.logger.debug(f"Parsed URL - Base: {base_path}, Doc ID: {document_id}, Token: {token[:10]}...")
        
        return base_path, document_id, token
        
    def generate_page_urls(self, base_path: str, token: str, page_count: int) -> List[str]:
        """Generate URLs for all pages."""
        urls = []
        for page_num in range(1, page_count + 1):
            url = f"{base_path}p{page_num}.svgz"
            if token:
                url += f"?_token_={token}"
            urls.append(url)
        return urls
        
    def download_page(self, url: str, page_num: int) -> Optional[bytes]:
        """
        Download a single page with error handling.
        
        Args:
            url: Page URL
            page_num: Page number for logging
            
        Returns:
            SVG content as bytes or None if failed
        """
        try:
            self.logger.debug(f"Downloading page {page_num}: {url}")
            response = self.session.get(url, timeout=30)
            response.raise_for_status()
            
            content = response.content
            
            # Check if content is gzipped (SVGZ)
            if content.startswith(b'\x1f\x8b'):
                self.logger.debug(f"Decompressing SVGZ for page {page_num}")
                content = gzip.decompress(content)
                
            # Validate SVG content
            if not content.startswith(b'<?xml') and not content.startswith(b'<svg'):
                raise ValueError("Invalid SVG content")
                
            return content
            
        except requests.exceptions.RequestException as e:
            self.logger.error(f"Failed to download page {page_num}: {e}")
            return None
        except Exception as e:
            self.logger.error(f"Error processing page {page_num}: {e}")
            return None
            
    def check_available_converters(self) -> dict:
        """Check which SVG to PDF converters are available."""
        converters = {}
        
        # Check for cairosvg
        try:
            import cairosvg
            converters['cairosvg'] = True
        except ImportError:
            converters['cairosvg'] = False
            
        # Check for svglib/reportlab
        try:
            import svglib
            import reportlab
            converters['svglib'] = True
        except ImportError:
            converters['svglib'] = False
            
        # Check for rsvg-convert (command line tool)
        try:
            subprocess.run(['rsvg-convert', '--version'], capture_output=True, check=True)
            converters['rsvg'] = True
        except (subprocess.CalledProcessError, FileNotFoundError):
            converters['rsvg'] = False
            
        # Check for inkscape
        try:
            subprocess.run(['inkscape', '--version'], capture_output=True, check=True)
            converters['inkscape'] = True
        except (subprocess.CalledProcessError, FileNotFoundError):
            converters['inkscape'] = False
            
        # Check for wkhtmltopdf
        try:
            subprocess.run(['wkhtmltopdf', '--version'], capture_output=True, check=True)
            converters['wkhtmltopdf'] = True
        except (subprocess.CalledProcessError, FileNotFoundError):
            converters['wkhtmltopdf'] = False
            
        return converters
            
    def svg_to_pdf_cairosvg(self, svg_content: bytes, page_num: int) -> Optional[bytes]:
        """Convert SVG to PDF using CairoSVG."""
        try:
            import cairosvg
            self.logger.debug(f"Converting page {page_num} with CairoSVG")
            pdf_content = cairosvg.svg2pdf(bytestring=svg_content)
            return pdf_content
        except Exception as e:
            self.logger.error(f"CairoSVG failed for page {page_num}: {e}")
            return None
            
    def svg_to_pdf_svglib(self, svg_content: bytes, page_num: int) -> Optional[bytes]:
        """Convert SVG to PDF using svglib/reportlab."""
        try:
            from svglib.svglib import svg2rlg
            from reportlab.graphics import renderPDF
            
            self.logger.debug(f"Converting page {page_num} with svglib/reportlab")
            
            # Create temporary file for SVG
            with tempfile.NamedTemporaryFile(suffix='.svg', delete=False) as tmp_svg:
                tmp_svg.write(svg_content)
                tmp_svg_path = tmp_svg.name
                
            # Convert SVG to RLG drawing
            drawing = svg2rlg(tmp_svg_path)
            
            # Render to PDF
            pdf_buffer = io.BytesIO()
            renderPDF.drawToFile(drawing, pdf_buffer)
            pdf_content = pdf_buffer.getvalue()
            
            # Cleanup
            os.unlink(tmp_svg_path)
            
            return pdf_content
            
        except Exception as e:
            self.logger.error(f"svglib failed for page {page_num}: {e}")
            return None
            
    def svg_to_pdf_rsvg(self, svg_content: bytes, page_num: int) -> Optional[bytes]:
        """Convert SVG to PDF using rsvg-convert (best for fonts and math)."""
        try:
            self.logger.debug(f"Converting page {page_num} with rsvg-convert")
            
            # Run rsvg-convert with proper font handling
            process = subprocess.Popen(
                ['rsvg-convert', '-f', 'pdf', '--keep-aspect-ratio', '--unlimited'],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE
            )
            
            pdf_content, error = process.communicate(input=svg_content)
            
            if process.returncode != 0:
                raise RuntimeError(f"rsvg-convert failed: {error.decode()}")
                
            return pdf_content
            
        except Exception as e:
            self.logger.error(f"rsvg-convert failed for page {page_num}: {e}")
            return None
            
    def svg_to_pdf_inkscape(self, svg_content: bytes, page_num: int) -> Optional[bytes]:
        """Convert SVG to PDF using Inkscape (excellent font support)."""
        try:
            self.logger.debug(f"Converting page {page_num} with Inkscape")
            
            # Create temporary files
            with tempfile.NamedTemporaryFile(suffix='.svg', delete=False) as tmp_svg:
                tmp_svg.write(svg_content)
                tmp_svg_path = tmp_svg.name
                
            tmp_pdf_path = tmp_svg_path.replace('.svg', '.pdf')
            
            # Run Inkscape conversion
            subprocess.run([
                'inkscape',
                tmp_svg_path,
                '--export-type=pdf',
                f'--export-filename={tmp_pdf_path}',
                '--export-text-to-path'  # Ensures text renders correctly
            ], capture_output=True, check=True)
            
            # Read PDF content
            with open(tmp_pdf_path, 'rb') as f:
                pdf_content = f.read()
                
            # Cleanup
            os.unlink(tmp_svg_path)
            os.unlink(tmp_pdf_path)
            
            return pdf_content
            
        except Exception as e:
            self.logger.error(f"Inkscape failed for page {page_num}: {e}")
            return None
            
    def svg_to_pdf_wkhtmltopdf(self, svg_content: bytes, page_num: int) -> Optional[bytes]:
        """Convert SVG to PDF using wkhtmltopdf."""
        try:
            self.logger.debug(f"Converting page {page_num} with wkhtmltopdf")
            
            # Wrap SVG in HTML for wkhtmltopdf
            html_content = f"""
            <!DOCTYPE html>
            <html>
            <head>
                <meta charset="UTF-8">
                <style>
                    body {{ margin: 0; padding: 0; }}
                    svg {{ width: 100%; height: 100%; }}
                </style>
            </head>
            <body>
                {svg_content.decode('utf-8')}
            </body>
            </html>
            """.encode('utf-8')
            
            # Create temporary HTML file
            with tempfile.NamedTemporaryFile(suffix='.html', delete=False) as tmp_html:
                tmp_html.write(html_content)
                tmp_html_path = tmp_html.name
                
            tmp_pdf_path = tmp_html_path.replace('.html', '.pdf')
            
            # Run wkhtmltopdf
            subprocess.run([
                'wkhtmltopdf',
                '--enable-local-file-access',
                '--no-stop-slow-scripts',
                '--javascript-delay', '1000',
                tmp_html_path,
                tmp_pdf_path
            ], capture_output=True, check=True)
            
            # Read PDF content
            with open(tmp_pdf_path, 'rb') as f:
                pdf_content = f.read()
                
            # Cleanup
            os.unlink(tmp_html_path)
            os.unlink(tmp_pdf_path)
            
            return pdf_content
            
        except Exception as e:
            self.logger.error(f"wkhtmltopdf failed for page {page_num}: {e}")
            return None
            
    def svg_to_pdf(self, svg_content: bytes, page_num: int) -> Optional[bytes]:
        """
        Convert SVG content to PDF using the best available converter.
        
        Priority order (best font/math support first):
        1. rsvg-convert (librsvg) - Best for fonts and math
        2. Inkscape - Excellent font support
        3. svglib - Good alternative
        4. CairoSVG - Fast but limited font support
        5. wkhtmltopdf - Last resort
        """
        converters_map = {
            'rsvg': self.svg_to_pdf_rsvg,
            'inkscape': self.svg_to_pdf_inkscape,
            'svglib': self.svg_to_pdf_svglib,
            'cairosvg': self.svg_to_pdf_cairosvg,
            'wkhtmltopdf': self.svg_to_pdf_wkhtmltopdf,
        }
        
        # If specific converter requested
        if self.converter != 'auto' and self.converter in converters_map:
            return converters_map[self.converter](svg_content, page_num)
            
        # Auto mode - try converters in priority order
        available = self.check_available_converters()
        priority_order = ['rsvg', 'inkscape', 'svglib', 'cairosvg', 'wkhtmltopdf']
        
        for converter_name in priority_order:
            if available.get(converter_name, False):
                self.logger.info(f"Using {converter_name} for conversion (best available)")
                result = converters_map[converter_name](svg_content, page_num)
                if result:
                    return result
                    
        self.logger.error("No working SVG to PDF converter found")
        return None
            
    def merge_pdfs(self, pdf_contents: List[bytes], output_path: str) -> bool:
        """
        Merge multiple PDF contents into a single file.
        
        Args:
            pdf_contents: List of PDF content bytes
            output_path: Output file path
            
        Returns:
            True if successful, False otherwise
        """
        try:
            writer = PdfWriter()
            
            for i, pdf_content in enumerate(pdf_contents):
                if pdf_content:
                    reader = PdfReader(io.BytesIO(pdf_content))
                    for page in reader.pages:
                        writer.add_page(page)
                else:
                    self.logger.warning(f"Skipping empty PDF content for page {i + 1}")
                    
            with open(output_path, 'wb') as output_file:
                writer.write(output_file)
                
            self.logger.info(f"Successfully merged {len(pdf_contents)} pages into {output_path}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to merge PDFs: {e}")
            return False
            
    def download_and_convert(self, base_url: str, page_count: int, output_path: str) -> bool:
        """
        Main method to download and convert Calameo document.
        
        Args:
            base_url: Base URL (first page)
            page_count: Total number of pages
            output_path: Output PDF file path
            
        Returns:
            True if successful, False otherwise
        """
        try:
            # Check available converters
            self.logger.info("Checking available converters...")
            available = self.check_available_converters()
            self.logger.info(f"Available converters: {[k for k, v in available.items() if v]}")
            
            # Parse URL
            base_path, document_id, token = self.parse_url(base_url)
            
            # Generate page URLs
            page_urls = self.generate_page_urls(base_path, token, page_count)
            
            # Create temp directory if keeping temp files
            if self.keep_temp:
                self.temp_dir.mkdir(exist_ok=True)
                self.logger.info(f"Temporary files will be saved to: {self.temp_dir.absolute()}")
                
            # Download and convert pages
            pdf_contents = []
            
            self.logger.info(f"Starting download of {page_count} pages...")
            
            with tqdm(total=page_count, desc="Processing pages") as pbar:
                for i, url in enumerate(page_urls, 1):
                    # Download SVG
                    svg_content = self.download_page(url, i)
                    if svg_content is None:
                        self.logger.warning(f"Failed to download page {i}, adding empty page")
                        pdf_contents.append(None)
                        pbar.update(1)
                        continue
                        
                    # Save temp SVG if requested
                    if self.keep_temp:
                        svg_path = self.temp_dir / f"page_{i:03d}.svg"
                        with open(svg_path, 'wb') as f:
                            f.write(svg_content)
                            
                    # Convert to PDF
                    pdf_content = self.svg_to_pdf(svg_content, i)
                    if pdf_content is None:
                        self.logger.warning(f"Failed to convert page {i} to PDF")
                        pdf_contents.append(None)
                    else:
                        pdf_contents.append(pdf_content)
                        
                        # Save temp PDF if requested
                        if self.keep_temp:
                            pdf_path = self.temp_dir / f"page_{i:03d}.pdf"
                            with open(pdf_path, 'wb') as f:
                                f.write(pdf_content)
                                
                    pbar.update(1)
                    
                    # Small delay to avoid overwhelming the server
                    time.sleep(0.1)
                    
            # Filter out None values for merging
            valid_pdfs = [pdf for pdf in pdf_contents if pdf is not None]
            
            if not valid_pdfs:
                self.logger.error("No valid PDF pages to merge")
                return False
                
            # Merge PDFs
            success = self.merge_pdfs(valid_pdfs, output_path)
            
            # Cleanup temp directory if not keeping files
            if not self.keep_temp and self.temp_dir.exists():
                import shutil
                shutil.rmtree(self.temp_dir)
                
            return success
            
        except Exception as e:
            self.logger.error(f"Error in download_and_convert: {e}")
            return False


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Download SVG pages from Calameo and convert to PDF",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Example usage:
  %(prog)s --url "https://ps.calameoassets.com/.../p1.svgz?_token_=..." --pages 25
  %(prog)s --url "https://ps.calameoassets.com/.../p1.svgz?_token_=..." --pages 25 --output "document.pdf"
  %(prog)s --url "URL" --pages 25 --converter rsvg  # Use specific converter

Available converters (auto-detected):
  - rsvg: Best for fonts and mathematical notation (requires librsvg)
  - inkscape: Excellent font support (requires Inkscape)
  - svglib: Good Python-based alternative
  - cairosvg: Fast but limited font support
  - wkhtmltopdf: Last resort option
        """
    )
    
    parser.add_argument(
        '--url', '-u',
        required=True,
        help='Base URL of the first page (p1.svgz)'
    )
    
    parser.add_argument(
        '--pages', '-p',
        type=int,
        required=True,
        help='Total number of pages to download'
    )
    
    parser.add_argument(
        '--output', '-o',
        help='Output PDF filename (default: calameo_document_TIMESTAMP.pdf)'
    )
    
    parser.add_argument(
        '--converter', '-c',
        choices=['auto', 'cairosvg', 'svglib', 'rsvg', 'inkscape', 'wkhtmltopdf'],
        default='auto',
        help='SVG to PDF converter to use (default: auto - uses best available)'
    )
    
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='Enable verbose logging'
    )
    
    parser.add_argument(
        '--keep-temp',
        action='store_true',
        help='Keep temporary SVG and PDF files for debugging'
    )
    
    args = parser.parse_args()
    
    # Generate default output filename if not provided
    if not args.output:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        args.output = f"calameo_document_{timestamp}.pdf"
        
    # Validate inputs
    if args.pages <= 0:
        print("Error: Page count must be positive", file=sys.stderr)
        sys.exit(1)
        
    # Create downloader and process
    downloader = CalameoDownloader(
        verbose=args.verbose, 
        keep_temp=args.keep_temp,
        converter=args.converter
    )
    
    print(f"Starting download of {args.pages} pages...")
    print(f"Output file: {args.output}")
    if args.converter != 'auto':
        print(f"Using converter: {args.converter}")
    
    success = downloader.download_and_convert(args.url, args.pages, args.output)
    
    if success:
        file_size = os.path.getsize(args.output)
        print(f"\nSuccess! Created {args.output} ({file_size:,} bytes)")
        sys.exit(0)
    else:
        print("\nFailed to create PDF", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()