#!/usr/bin/env python3
"""
CLI interface for PDF catalog processing.

Provides command-line interface for extracting pages, replacing colors,
editing text, and other PDF operations.
"""
import argparse
import json
import os
import sys
from pathlib import Path

from src.pdf_processor import PDFProcessor


def load_config(config_path: str = "config.json") -> dict:
    """
    Load configuration from JSON file.
    
    :param config_path: Path to configuration file.
    :type config_path: str
    :returns: Configuration dictionary.
    :rtype: dict
    :raises FileNotFoundError: If config file doesn't exist.
    """
    if not os.path.exists(config_path):
        raise FileNotFoundError(f"Configuration file not found: {config_path}")
    
    with open(config_path, 'r', encoding='utf-8') as f:
        return json.load(f)


def extract_command(args):
    """
    Handle page extraction command.
    
    :param args: Parsed command-line arguments.
    :type args: argparse.Namespace
    """
    # Load config if provided
    config = {}
    if args.config:
        config = load_config(args.config)
    
    # Get input file
    input_pdf = args.input or config.get("input_file")
    if not input_pdf:
        print("Error: Input PDF file is required (use --input or set in config.json)")
        sys.exit(1)
    
    if not os.path.exists(input_pdf):
        print(f"Error: Input PDF not found: {input_pdf}")
        sys.exit(1)
    
    # Get page ranges
    if args.pages:
        # Parse comma-separated page ranges from command line
        page_ranges = [r.strip() for r in args.pages.split(',')]
    else:
        # Use page ranges from config
        page_ranges = config.get("page_ranges", [])
    
    if not page_ranges:
        print("Error: No page ranges specified (use --pages or set in config.json)")
        sys.exit(1)
    
    # Get output file
    output_pdf = args.output
    if not output_pdf:
        # Generate output filename from input
        input_path = Path(input_pdf)
        output_dir = config.get("output_dir", "output")
        os.makedirs(output_dir, exist_ok=True)
        output_pdf = os.path.join(output_dir, f"{input_path.stem}_filtered.pdf")
    
    # Get cache file
    cache_file = args.cache or config.get("cache_file", ".page_mapping_cache.json")
    
    # Create processor and extract pages
    try:
        processor = PDFProcessor(cache_file=cache_file)
        num_pages = processor.extract_pages(
            input_pdf=input_pdf,
            output_pdf=output_pdf,
            page_ranges=page_ranges,
            rebuild_cache=args.rebuild_cache
        )
        print(f"\n✓ Successfully extracted {num_pages} pages to {output_pdf}")
        
    except Exception as e:
        print(f"\n✗ Error: {e}", file=sys.stderr)
        sys.exit(1)


def main():
    """
    Main CLI entry point.
    
    Parses command-line arguments and executes the appropriate command.
    """
    parser = argparse.ArgumentParser(
        description="PDF Catalog Processing System",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Extract pages using command-line arguments
  python main.py extract --input "docs/catalog.pdf" --pages "B6-B18,B27" --output "output/filtered.pdf"
  
  # Extract pages using config.json
  python main.py extract --config config.json
  
  # Rebuild page mapping cache
  python main.py extract --input "docs/catalog.pdf" --pages "B6-B18" --rebuild-cache
        """
    )
    
    subparsers = parser.add_subparsers(dest='command', help='Command to execute')
    
    # Extract command
    extract_parser = subparsers.add_parser('extract', help='Extract pages from PDF')
    extract_parser.add_argument(
        '--input', '-i',
        type=str,
        help='Input PDF file path'
    )
    extract_parser.add_argument(
        '--output', '-o',
        type=str,
        help='Output PDF file path (default: output/{input_name}_filtered.pdf)'
    )
    extract_parser.add_argument(
        '--pages', '-p',
        type=str,
        help='Comma-separated page ranges (e.g., "B6-B18,B27,B34-B42")'
    )
    extract_parser.add_argument(
        '--config', '-c',
        type=str,
        default='config.json',
        help='Path to configuration file (default: config.json)'
    )
    extract_parser.add_argument(
        '--cache',
        type=str,
        help='Path to page mapping cache file'
    )
    extract_parser.add_argument(
        '--rebuild-cache',
        action='store_true',
        help='Rebuild page mapping cache even if it exists'
    )
    extract_parser.set_defaults(func=extract_command)
    
    # Parse arguments
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        sys.exit(1)
    
    # Execute command
    args.func(args)


if __name__ == '__main__':
    main()

