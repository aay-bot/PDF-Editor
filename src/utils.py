"""
Utility functions for PDF processing operations.

This module provides helper functions for parsing page ranges,
validating inputs, and other common operations.
"""
import re
from typing import List, Tuple, Optional


def parse_page_range(page_range: str) -> List[str]:
    """
    Parse a page range string into individual page identifiers.
    
    Handles formats like "B6-B18", "B27", "B123-B135".
    Returns a list of page identifiers (e.g., ["B6", "B7", ..., "B18"]).
    
    :param page_range: Page range string (e.g., "B6-B18" or "B27").
    :type page_range: str
    :returns: List of page identifiers in the range.
    :rtype: List[str]
    :raises ValueError: If the page range format is invalid.
    
    :example:
    
    >>> parse_page_range("B6-B18")
    ['B6', 'B7', 'B8', 'B9', 'B10', 'B11', 'B12', 'B13', 'B14', 'B15', 'B16', 'B17', 'B18']
    >>> parse_page_range("B27")
    ['B27']
    """
    page_range = page_range.strip()
    
    # Match pattern like "B6-B18" or "B27"
    match = re.match(r'^([A-Z])(\d+)(?:-([A-Z])(\d+))?$', page_range, re.IGNORECASE)
    if not match:
        raise ValueError(f"Invalid page range format: {page_range}")
    
    prefix = match.group(1).upper()
    start_num = int(match.group(2))
    
    # Single page (e.g., "B27")
    if not match.group(3):
        return [f"{prefix}{start_num}"]
    
    # Range (e.g., "B6-B18")
    end_prefix = match.group(3).upper()
    end_num = int(match.group(4))
    
    if prefix != end_prefix:
        raise ValueError(f"Page range must use same prefix: {page_range}")
    
    if start_num > end_num:
        raise ValueError(f"Start page number must be <= end page number: {page_range}")
    
    return [f"{prefix}{i}" for i in range(start_num, end_num + 1)]


def parse_page_ranges(page_ranges: List[str]) -> List[str]:
    """
    Parse multiple page range strings into a flat list of page identifiers.
    
    :param page_ranges: List of page range strings.
    :type page_ranges: List[str]
    :returns: Sorted list of unique page identifiers.
    :rtype: List[str]
    
    :example:
    
    >>> parse_page_ranges(["B6-B8", "B27", "B10-B12"])
    ['B6', 'B7', 'B8', 'B10', 'B11', 'B12', 'B27']
    """
    all_pages = []
    for page_range in page_ranges:
        all_pages.extend(parse_page_range(page_range))
    
    # Remove duplicates and sort
    unique_pages = list(set(all_pages))
    # Sort by prefix first, then by number
    unique_pages.sort(key=lambda x: (x[0], int(re.search(r'\d+', x).group())))
    
    return unique_pages


def normalize_page_identifier(page_id: str) -> str:
    """
    Normalize page identifier by removing spaces.
    
    Converts "B 6" to "B6" for consistent matching.
    
    :param page_id: Page identifier (e.g., "B 6" or "B6").
    :type page_id: str
    :returns: Normalized page identifier without spaces.
    :rtype: str
    
    :example:
    
    >>> normalize_page_identifier("B 6")
    'B6'
    >>> normalize_page_identifier("B27")
    'B27'
    """
    return re.sub(r'\s+', '', page_id.upper())


def extract_page_number_from_text(text: str) -> Optional[str]:
    """
    Extract page number from text using regex pattern.
    
    Looks for patterns like "B 6", "B 27", etc. (letter + space + digits).
    
    :param text: Text to search for page number.
    :type text: str
    :returns: Normalized page identifier (e.g., "B6") if found, None otherwise.
    :rtype: Optional[str]
    
    :example:
    
    >>> extract_page_number_from_text("B 6")
    'B6'
    >>> extract_page_number_from_text("Some text B 27 more text")
    'B27'
    >>> extract_page_number_from_text("No page number here")
    None
    """
    # Pattern: B followed by space(s) and digits
    pattern = r'([A-Z])\s+(\d+)'
    match = re.search(pattern, text, re.IGNORECASE)
    
    if match:
        prefix = match.group(1).upper()
        number = match.group(2)
        return f"{prefix}{number}"
    
    return None

