#!/usr/bin/env python3
"""
Script to renumber PDF pages from B 6 to B 1, B 2, B 3, etc.

Updates page numbers in the footer of each page while preserving position.
"""
import fitz  # PyMuPDF
import re
import sys


def renumber_pdf_pages(input_pdf: str, output_pdf: str, start_number: int = 1):
    """
    Renumber pages in a PDF file, changing B 6 to B 1, B 7 to B 2, etc.
    
    :param input_pdf: Path to input PDF file.
    :type input_pdf: str
    :param output_pdf: Path to output PDF file.
    :type output_pdf: str
    :param start_number: Starting page number (default: 1).
    :type start_number: int
    :returns: Number of pages processed.
    :rtype: int
    """
    print(f"Opening PDF: {input_pdf}")
    doc = fitz.open(input_pdf)
    
    total_pages = len(doc)
    print(f"Total pages: {total_pages}")
    
    pages_modified = 0
    
    for page_num in range(total_pages):
        page = doc[page_num]
        
        # Get all text instances on the page
        text_instances = page.get_text("dict")
        
        # Calculate the new page number
        new_number = start_number + page_num
        
        # Pattern to match B followed by space and number (e.g., "B 6", "B 7")
        pattern = re.compile(r'B\s+\d+')
        
        # Track if we found and replaced the page number
        found = False
        
        # Search through all text blocks
        for block in text_instances["blocks"]:
            if block["type"] == 0:  # Text block
                for line in block["lines"]:
                    for span in line["spans"]:
                        text = span["text"]
                        
                        # Check if this text matches the pattern
                        if pattern.match(text.strip()):
                            # Found page number
                            bbox = span["bbox"]  # (x0, y0, x1, y1)
                            font = span["font"]
                            size = span["size"]
                            color = span["color"]
                            
                            # Check if this is in the footer area (bottom 15% of page)
                            page_height = page.rect.height
                            if bbox[1] > page_height * 0.85:  # y0 position
                                print(f"Page {page_num + 1}: Found '{text}' at position {bbox}")
                                
                                # Create a white rectangle to cover the old text
                                rect = fitz.Rect(bbox)
                                rect.x0 -= 2  # Add small margin
                                rect.x1 += 2
                                rect.y0 -= 2
                                rect.y1 += 2
                                
                                # Draw white rectangle
                                page.draw_rect(rect, color=(1, 1, 1), fill=(1, 1, 1))
                                
                                # Insert new text at the same position
                                new_text = f"B {new_number}"
                                
                                # Convert color from integer to RGB tuple
                                if isinstance(color, int):
                                    # Convert integer color to RGB (0-1 range)
                                    r = ((color >> 16) & 0xFF) / 255.0
                                    g = ((color >> 8) & 0xFF) / 255.0
                                    b = (color & 0xFF) / 255.0
                                    color_tuple = (r, g, b)
                                else:
                                    color_tuple = (0, 0, 0)  # Default to black
                                
                                # Insert the new text using a standard font
                                # Use built-in font to avoid font file issues
                                page.insert_text(
                                    (bbox[0], bbox[3]),  # Position at baseline
                                    new_text,
                                    fontname="helv",  # Helvetica (built-in)
                                    fontsize=size,
                                    color=color_tuple
                                )
                                
                                print(f"  Replaced with '{new_text}'")
                                pages_modified += 1
                                found = True
                                break
                    
                    if found:
                        break
            
            if found:
                break
        
        if not found:
            print(f"Page {page_num + 1}: No page number found in footer")
    
    # Save the modified PDF
    print(f"\nSaving to: {output_pdf}")
    doc.save(output_pdf, garbage=4, deflate=True)
    doc.close()
    
    print(f"\n✓ Successfully renumbered {pages_modified} pages")
    return pages_modified


if __name__ == "__main__":
    input_file = "output/Общий каталог FERRO сверла с новым цветом.pdf"
    output_file = "output/Общий каталог FERRO сверла с перенумерацией.pdf"
    
    try:
        renumber_pdf_pages(input_file, output_file, start_number=1)
    except Exception as e:
        print(f"\n✗ Error: {e}", file=sys.stderr)
        sys.exit(1)

