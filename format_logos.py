#!/usr/bin/env python3
"""
Script to replace Walter logos with FERRO logos in PDF pages.

Extracts FERRO logo from reference PDF and replaces all Walter logos
found in the top area of target PDF pages.
"""
import sys
import os
from pathlib import Path

from src.logo_replacer import LogoReplacer


def main():
    """
    Main function to replace logos in PDF.
    """
    # Input and output files
    input_pdf = "output/backup/Общий каталог FERRO сверла.pdf"
    output_pdf = "output/Общий каталог FERRO сверла_new.pdf"
    ferro_logo_png = "docs/Ferro.png"
    reference_pdf = "docs/Каталог Ferro пример 2х страниц.pdf"
    
    # Check if files exist
    if not os.path.exists(input_pdf):
        print(f"Error: Input PDF not found: {input_pdf}")
        sys.exit(1)
    
    if not os.path.exists(ferro_logo_png):
        print(f"Error: FERRO logo PNG not found: {ferro_logo_png}")
        sys.exit(1)
    
    # Create output directory if needed
    output_dir = os.path.dirname(output_pdf)
    if output_dir and not os.path.exists(output_dir):
        os.makedirs(output_dir, exist_ok=True)
    
    print(f"Replacing logos in PDF: {input_pdf}")
    print(f"Using FERRO logo from: {ferro_logo_png}")
    print(f"Reference size from: {reference_pdf}")
    print(f"Output: {output_pdf}")
    print()
    
    # Create logo replacer with FERRO PNG logo and reference
    try:
        replacer = LogoReplacer(ferro_logo_path=ferro_logo_png, reference_pdf=reference_pdf)
    except Exception as e:
        print(f"Error: Failed to initialize logo replacer: {e}", file=sys.stderr)
        sys.exit(1)
    
    # Replace logos in the PDF
    try:
        results = replacer.replace_logos(
            input_pdf=input_pdf,
            output_pdf=output_pdf
        )
        
        print(f"\n✓ Successfully replaced logos in PDF: {output_pdf}")
        
    except Exception as e:
        print(f"\n✗ Error: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()

