"""
Color replacement operations for PDF pages.

This module handles replacing colors in PDF elements (vector graphics,
text, images) based on RGB/CMYK values.
"""
import fitz  # PyMuPDF
from typing import Tuple, Optional


def colors_match(color1: Tuple[float, ...], color2: Tuple[float, ...], tolerance: float = 0.01) -> bool:
    """
    Check if two colors match within a tolerance.
    
    :param color1: First color as RGB or CMYK tuple.
    :type color1: Tuple[float, ...]
    :param color2: Second color as RGB or CMYK tuple.
    :type color2: Tuple[float, ...]
    :param tolerance: Maximum difference per channel to consider colors matching.
    :type tolerance: float
    :returns: True if colors match within tolerance.
    :rtype: bool
    """
    if len(color1) != len(color2):
        return False
    
    for c1, c2 in zip(color1, color2):
        if abs(c1 - c2) > tolerance:
            return False
    
    return True


def format_color_float(value: float) -> str:
    """
    Format a float color value for PDF content stream.
    
    :param value: Color value (0.0-1.0).
    :type value: float
    :returns: Formatted string with appropriate precision.
    :rtype: str
    """
    # Use higher precision for better matching
    return f"{value:.10f}".rstrip('0').rstrip('.')


def replace_rectangle_color(
    input_pdf: str,
    output_pdf: str,
    old_color: Tuple[float, float, float],
    new_color: Tuple[float, float, float],
    tolerance: float = 0.02
) -> int:
    """
    Replace all rectangles with a specific fill color in a PDF.
    
    This function searches for RGB color commands in the PDF content stream
    and replaces matching colors while preserving all text and graphics layers.
    Uses direct content stream manipulation to avoid covering text.
    
    :param input_pdf: Path to input PDF file.
    :type input_pdf: str
    :param output_pdf: Path to output PDF file.
    :type output_pdf: str
    :param old_color: RGB color to replace (values 0.0-1.0).
    :type old_color: Tuple[float, float, float]
    :param new_color: RGB color to use as replacement (values 0.0-1.0).
    :type new_color: Tuple[float, float, float]
    :param tolerance: Color matching tolerance (default 0.02).
    :type tolerance: float
    :returns: Number of color replacements made.
    :rtype: int
    :raises FileNotFoundError: If input PDF doesn't exist.
    :raises ValueError: If colors are invalid.
    
    :example:
    
    >>> # Replace green rectangles with orange
    >>> count = replace_rectangle_color(
    ...     "input.pdf",
    ...     "output.pdf",
    ...     old_color=(0.424, 0.631, 0.376),  # green
    ...     new_color=(0.976, 0.710, 0.0)     # orange
    ... )
    >>> print(f"Replaced {count} color commands")
    """
    import re
    
    # Validate colors
    for color in [old_color, new_color]:
        if len(color) != 3:
            raise ValueError(f"Color must be RGB tuple with 3 values: {color}")
        if not all(0.0 <= c <= 1.0 for c in color):
            raise ValueError(f"Color values must be between 0.0 and 1.0: {color}")
    
    # Open input PDF
    doc = fitz.open(input_pdf)
    total_replaced = 0
    
    print(f"\nProcessing {doc.page_count} pages...")
    print(f"Replacing color RGB{old_color} with RGB{new_color}")
    
    # Process each page
    for page_num in range(doc.page_count):
        page = doc[page_num]
        
        # Get all content streams for this page
        content_refs = page.get_contents()
        
        page_replacements = 0
        
        for xref in content_refs:
            content_bytes = doc.xref_stream(xref)
            
            if not content_bytes:
                continue
                
            # Decode content
            try:
                content = content_bytes.decode('latin-1')
            except:
                continue
            
            # Patterns for RGB color commands:
            # 1. "r g b rg" or "r g b RG" - direct RGB commands
            # 2. "r g b scn" or "r g b SCN" - color in DeviceRGB color space
            rgb_pattern = r'([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+(rg|RG|scn|SCN)'
            
            replacements_made = 0
            
            def replace_color_match(match):
                nonlocal replacements_made
                r, g, b, cmd = match.groups()
                
                try:
                    r_val = float(r)
                    g_val = float(g)
                    b_val = float(b)
                    
                    # Check if this color matches the old color
                    if (abs(r_val - old_color[0]) <= tolerance and
                        abs(g_val - old_color[1]) <= tolerance and
                        abs(b_val - old_color[2]) <= tolerance):
                        
                        replacements_made += 1
                        # Replace with new color, preserving the command type
                        return f"{new_color[0]:.6f} {new_color[1]:.6f} {new_color[2]:.6f} {cmd}"
                except ValueError:
                    pass
                
                # Return original if no match
                return match.group(0)
            
            # Replace all matching colors in content stream
            new_content = re.sub(rgb_pattern, replace_color_match, content)
            
            if replacements_made > 0:
                # Update the content stream with modified content
                new_content_bytes = new_content.encode('latin-1')
                doc.update_stream(xref, new_content_bytes)
                page_replacements += replacements_made
        
        if page_replacements > 0:
            total_replaced += page_replacements
            if page_num < 5 or page_num % 10 == 0:  # Show progress
                print(f"  Page {page_num + 1}: Replaced {page_replacements} color command(s)")
    
    # Save the modified PDF
    doc.save(output_pdf, garbage=4, deflate=True, clean=True)
    doc.close()
    
    print(f"\n✓ Total color commands replaced: {total_replaced}")
    print(f"✓ Output saved to: {output_pdf}")
    
    return total_replaced

