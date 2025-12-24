"""
Main PDF processor with modular operations.

This module provides the core PDFProcessor class that coordinates
different PDF operations (extraction, color replacement, text editing, etc.).
"""
import os
from typing import List, Optional
from .page_extractor import PageExtractor
from .utils import parse_page_ranges


class PDFProcessor:
    """
    Main processor for PDF operations.
    
    Coordinates different PDF processing tasks like page extraction,
    color replacement, text editing, and page numbering.
    """
    
    def __init__(self, cache_file: str = ".page_mapping_cache.json"):
        """
        Initialize the PDF processor.
        
        :param cache_file: Path to cache file for page mappings.
        :type cache_file: str
        """
        self.cache_file = cache_file
        self.extractor = PageExtractor(cache_file)
    
    def extract_pages(
        self,
        input_pdf: str,
        output_pdf: str,
        page_ranges: List[str],
        rebuild_cache: bool = False
    ) -> int:
        """
        Extract specified page ranges from input PDF to output PDF.
        
        :param input_pdf: Path to input PDF file.
        :type input_pdf: str
        :param output_pdf: Path to output PDF file.
        :type output_pdf: str
        :param page_ranges: List of page range strings (e.g., ["B6-B18", "B27"]).
        :type page_ranges: List[str]
        :param rebuild_cache: Whether to rebuild page mapping cache.
        :type rebuild_cache: bool
        :returns: Number of pages extracted.
        :rtype: int
        :raises ValueError: If page ranges are invalid or pages not found.
        """
        # Parse page ranges into individual page identifiers
        page_identifiers = parse_page_ranges(page_ranges)
        
        if not page_identifiers:
            raise ValueError("No valid page ranges provided")
        
        print(f"Extracting {len(page_identifiers)} pages from ranges: {', '.join(page_ranges)}")
        
        # Ensure output directory exists
        output_dir = os.path.dirname(output_pdf)
        if output_dir and not os.path.exists(output_dir):
            os.makedirs(output_dir, exist_ok=True)
        
        # Extract pages
        return self.extractor.extract_pages(
            input_pdf=input_pdf,
            output_pdf=output_pdf,
            page_identifiers=page_identifiers,
            rebuild_cache=rebuild_cache
        )
    
    # Future methods for other operations will be added here:
    # - replace_colors()
    # - search_and_delete_text()
    # - add_page_numbers()

