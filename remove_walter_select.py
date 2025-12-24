#!/usr/bin/env python3
"""
Script to remove WALTER SELECT emblem from PDF pages.

This script identifies and removes the green WALTER SELECT emblem/badge
that appears on pages in the PDF catalog.
"""
import fitz  # PyMuPDF
import sys
from pathlib import Path


def remove_walter_select_emblem(input_pdf: str, output_pdf: str):
    """
    Remove WALTER SELECT emblem from all pages in the PDF.
    
    The emblem is identified by looking for images and vector graphics
    with specific characteristics (green color, specific size/position).
    
    :param input_pdf: Path to input PDF file.
    :type input_pdf: str
    :param output_pdf: Path to output PDF file.
    :type output_pdf: str
    :returns: Number of pages processed and objects removed.
    :rtype: tuple[int, int]
    """
    doc = fitz.open(input_pdf)
    total_removed = 0
    
    print(f"Processing {len(doc)} pages...")
    
    for page_num in range(len(doc)):
        page = doc[page_num]
        removed_on_page = 0
        
        # Get all images on the page
        image_list = page.get_images(full=True)
        
        # Remove images that match the WALTER SELECT emblem characteristics
        for img_index, img in enumerate(image_list):
            xref = img[0]  # xref is the first element
            
            # Try to get image properties
            try:
                # Get image bbox to check size and position
                # Typically the emblem appears in upper left or right area
                # We'll identify by checking the image
                pix = fitz.Pixmap(doc, xref)
                
                # Check if image dimensions match typical emblem size
                # The emblem is typically around 200-300 pixels wide, 100-150 high
                width = pix.width
                height = pix.height
                
                # Check for green color dominance (RGB: low R, high G, low B)
                # Sample some pixels to detect if this is likely the green emblem
                if pix.n >= 3:  # RGB or RGBA
                    samples = pix.samples
                    n = pix.n
                    
                    # Sample first few pixels to check for green
                    green_count = 0
                    total_samples = min(100, len(samples) // n)
                    
                    for i in range(total_samples):
                        idx = i * n
                        if idx + 2 < len(samples):
                            r, g, b = samples[idx], samples[idx+1], samples[idx+2]
                            # Green dominant: G > R and G > B
                            if g > r + 30 and g > b + 30 and g > 100:
                                green_count += 1
                    
                    # If more than 20% of samples are green, likely the emblem
                    if green_count > total_samples * 0.2:
                        # Check size is reasonable for the emblem
                        if 50 < width < 500 and 30 < height < 300:
                            print(f"  Page {page_num + 1}: Found emblem (image xref={xref}, {width}x{height}px, {green_count}/{total_samples} green samples)")
                            # Remove this image by deleting its reference
                            page.delete_image(xref)
                            removed_on_page += 1
                
                pix = None  # Free memory
                
            except Exception as e:
                # Skip if we can't process this image
                pass
        
        # Also check for vector graphics (paths) with green stroke/fill
        # Get the page content as a dictionary
        try:
            # Use redact to remove specific areas if needed
            # First, let's try to identify green rectangles or paths
            drawings = page.get_drawings()
            
            for drawing in drawings:
                # Check if drawing has green color
                if 'color' in drawing and drawing['color']:
                    r, g, b = drawing['color']
                    # Check for green color
                    if g > r + 0.2 and g > b + 0.2 and g > 0.4:
                        rect = drawing.get('rect')
                        if rect:
                            # Check if size matches emblem
                            width = rect.width
                            height = rect.height
                            if 50 < width < 500 and 30 < height < 300:
                                print(f"  Page {page_num + 1}: Found green vector object ({width:.1f}x{height:.1f})")
                                # Redact this area (fill with white)
                                page.add_redact_annot(rect, fill=(1, 1, 1))
                                removed_on_page += 1
            
            # Apply redactions if any
            if removed_on_page > 0:
                page.apply_redactions()
                
        except Exception as e:
            print(f"  Warning on page {page_num + 1}: {e}")
        
        if removed_on_page > 0:
            total_removed += removed_on_page
            print(f"  Page {page_num + 1}: Removed {removed_on_page} object(s)")
    
    # Save the modified PDF
    page_count = len(doc)
    doc.save(output_pdf, garbage=4, deflate=True, clean=True)
    doc.close()
    
    return page_count, total_removed


def main():
    """
    Main entry point for the script.
    
    Processes command line arguments and removes WALTER SELECT emblem.
    """
    if len(sys.argv) < 2:
        print("Usage: python remove_walter_select.py <input_pdf> [output_pdf]")
        print("\nExample:")
        print('  python remove_walter_select.py "output/Общий каталог FERRO сверла с перенумерацией.pdf"')
        sys.exit(1)
    
    input_pdf = sys.argv[1]
    
    if not Path(input_pdf).exists():
        print(f"Error: Input file not found: {input_pdf}")
        sys.exit(1)
    
    # Generate output filename if not provided
    if len(sys.argv) >= 3:
        output_pdf = sys.argv[2]
    else:
        input_path = Path(input_pdf)
        output_pdf = str(input_path.parent / f"{input_path.stem}_без_эмблемы.pdf")
    
    print(f"Input:  {input_pdf}")
    print(f"Output: {output_pdf}")
    print()
    
    try:
        pages, removed = remove_walter_select_emblem(input_pdf, output_pdf)
        print(f"\n✓ Successfully processed {pages} pages")
        print(f"✓ Removed {removed} emblem object(s)")
        print(f"✓ Saved to: {output_pdf}")
        
    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()

