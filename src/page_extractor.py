"""
Page number detection and extraction logic.

This module handles finding printed page numbers in PDF pages
and extracting pages based on those numbers.
"""
import re
import json
import os
from typing import Dict, Optional, List
import fitz  # PyMuPDF
from tqdm import tqdm

from .utils import normalize_page_identifier, extract_page_number_from_text


class PageNumberDetector:
    """
    Detects printed page numbers in PDF pages.
    
    Searches for page numbers in the format "B 6" (letter + space + number)
    located at the bottom of pages (left or right corner).
    """
    
    def __init__(self, bottom_region_ratio: float = 0.1):
        """
        Initialize the page number detector.
        
        :param bottom_region_ratio: Ratio of page height to search at bottom (default 0.1 = 10%).
        :type bottom_region_ratio: float
        """
        self.bottom_region_ratio = bottom_region_ratio
        self.page_pattern = re.compile(r'([A-Z])\s+(\d+)', re.IGNORECASE)
    
    def detect_page_number(self, page: fitz.Page) -> Optional[str]:
        """
        Detect page number from a PDF page.
        
        Searches the bottom region of the page for page numbers in format "B 6".
        
        :param page: PyMuPDF page object.
        :type page: fitz.Page
        :returns: Normalized page identifier (e.g., "B6") if found, None otherwise.
        :rtype: Optional[str]
        """
        try:
            # Get page dimensions
            page_rect = page.rect
            page_height = page_rect.height
            
            # Define bottom region (bottom 10% of page)
            bottom_y = page_height * (1 - self.bottom_region_ratio)
            bottom_rect = fitz.Rect(
                page_rect.x0,
                bottom_y,
                page_rect.x1,
                page_rect.y1
            )
            
            # Extract text from bottom region using blocks mode for better positioning
            text_dict = page.get_text("dict", clip=bottom_rect)
            
            # Search through text blocks
            for block in text_dict.get("blocks", []):
                if "lines" not in block:
                    continue
                
                for line in block["lines"]:
                    if "spans" not in line:
                        continue
                    
                    # Combine all spans in the line
                    line_text = "".join(span.get("text", "") for span in line["spans"])
                    
                    # Check if line is in left or right corner (first or last 20% of width)
                    line_bbox = line.get("bbox", [0, 0, 0, 0])
                    line_x_center = (line_bbox[0] + line_bbox[2]) / 2
                    page_width = page_rect.width
                    
                    # Check if line is in left (0-20%) or right (80-100%) region
                    if line_x_center < page_width * 0.2 or line_x_center > page_width * 0.8:
                        # Try to extract page number from this line
                        page_num = extract_page_number_from_text(line_text)
                        if page_num:
                            return page_num
            
            # Fallback: search entire bottom region text
            bottom_text = page.get_text("text", clip=bottom_rect)
            page_num = extract_page_number_from_text(bottom_text)
            if page_num:
                return page_num
            
            return None
            
        except Exception as e:
            # Log error but don't fail completely
            print(f"Warning: Error detecting page number on page {page.number}: {e}")
            return None


class PageMapper:
    """
    Maps printed page numbers to physical PDF page indices.
    
    Builds and caches a mapping between page identifiers (e.g., "B6")
    and physical page indices (0-based) in the PDF.
    """
    
    def __init__(self, cache_file: str = ".page_mapping_cache.json"):
        """
        Initialize the page mapper with optional caching.
        
        :param cache_file: Path to cache file for storing page mappings.
        :type cache_file: str
        """
        self.cache_file = cache_file
        self.mapping: Dict[str, int] = {}
        self.detector = PageNumberDetector()
    
    def load_cache(self) -> bool:
        """
        Load page mapping from cache file if it exists.
        
        :returns: True if cache was loaded successfully, False otherwise.
        :rtype: bool
        """
        if not os.path.exists(self.cache_file):
            return False
        
        try:
            with open(self.cache_file, 'r', encoding='utf-8') as f:
                self.mapping = json.load(f)
            return True
        except Exception as e:
            print(f"Warning: Could not load cache: {e}")
            return False
    
    def save_cache(self):
        """
        Save page mapping to cache file.
        
        Creates the cache file if it doesn't exist.
        """
        try:
            with open(self.cache_file, 'w', encoding='utf-8') as f:
                json.dump(self.mapping, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"Warning: Could not save cache: {e}")
    
    def build_mapping(self, pdf_path: str, use_cache: bool = True) -> Dict[str, int]:
        """
        Build mapping from printed page numbers to physical page indices.
        
        Scans all pages in the PDF to detect page numbers and create the mapping.
        Uses cache if available and use_cache is True.
        
        :param pdf_path: Path to the PDF file.
        :type pdf_path: str
        :param use_cache: Whether to use cached mapping if available.
        :type use_cache: bool
        :returns: Dictionary mapping page identifiers to physical page indices.
        :rtype: Dict[str, int]
        """
        # Try to load from cache first
        if use_cache and self.load_cache():
            print(f"Loaded page mapping from cache ({len(self.mapping)} entries)")
            return self.mapping
        
        print(f"Building page mapping for {pdf_path}...")
        self.mapping = {}
        
        try:
            doc = fitz.open(pdf_path)
            total_pages = len(doc)
            
            # Scan all pages with progress bar
            for page_num in tqdm(range(total_pages), desc="Scanning pages"):
                page = doc[page_num]
                detected_id = self.detector.detect_page_number(page)
                
                if detected_id:
                    # Handle duplicates (keep first occurrence)
                    if detected_id not in self.mapping:
                        self.mapping[detected_id] = page_num
                    else:
                        print(f"Warning: Duplicate page number {detected_id} found at page {page_num}")
            
            doc.close()
            
            # Save to cache
            if use_cache:
                self.save_cache()
            
            print(f"Page mapping complete: {len(self.mapping)} pages mapped")
            return self.mapping
            
        except Exception as e:
            raise RuntimeError(f"Failed to build page mapping: {e}")
    
    def get_physical_pages(self, page_identifiers: List[str]) -> List[int]:
        """
        Get physical page indices for given page identifiers.
        
        :param page_identifiers: List of page identifiers (e.g., ["B6", "B7", "B27"]).
        :type page_identifiers: List[str]
        :returns: Sorted list of physical page indices (0-based).
        :rtype: List[int]
        :raises ValueError: If any page identifier is not found in the mapping.
        """
        physical_pages = []
        missing_pages = []
        
        for page_id in page_identifiers:
            normalized_id = normalize_page_identifier(page_id)
            if normalized_id in self.mapping:
                physical_pages.append(self.mapping[normalized_id])
            else:
                missing_pages.append(page_id)
        
        if missing_pages:
            raise ValueError(
                f"Page identifiers not found in PDF: {', '.join(missing_pages)}\n"
                f"Available pages: {', '.join(sorted(self.mapping.keys())[:20])}..."
            )
        
        # Remove duplicates and sort
        physical_pages = sorted(list(set(physical_pages)))
        return physical_pages


class PageExtractor:
    """
    Extracts specific pages from a PDF based on printed page numbers.
    
    Uses PageMapper to find physical pages and extracts them to a new PDF.
    """
    
    def __init__(self, cache_file: str = ".page_mapping_cache.json"):
        """
        Initialize the page extractor.
        
        :param cache_file: Path to cache file for page mappings.
        :type cache_file: str
        """
        self.mapper = PageMapper(cache_file)
    
    def extract_pages(
        self,
        input_pdf: str,
        output_pdf: str,
        page_identifiers: List[str],
        rebuild_cache: bool = False
    ) -> int:
        """
        Extract specified pages from input PDF to output PDF.
        
        :param input_pdf: Path to input PDF file.
        :type input_pdf: str
        :param output_pdf: Path to output PDF file.
        :type output_pdf: str
        :param page_identifiers: List of page identifiers to extract (e.g., ["B6", "B7"]).
        :type page_identifiers: List[str]
        :param rebuild_cache: Whether to rebuild cache even if it exists.
        :type rebuild_cache: bool
        :returns: Number of pages extracted.
        :rtype: int
        :raises FileNotFoundError: If input PDF doesn't exist.
        :raises ValueError: If page identifiers are not found.
        """
        if not os.path.exists(input_pdf):
            raise FileNotFoundError(f"Input PDF not found: {input_pdf}")
        
        # Build or load page mapping
        if rebuild_cache:
            self.mapper.mapping = {}
        
        self.mapper.build_mapping(input_pdf, use_cache=not rebuild_cache)
        
        # Get physical page indices
        physical_pages = self.mapper.get_physical_pages(page_identifiers)
        
        if not physical_pages:
            raise ValueError("No pages to extract")
        
        print(f"Extracting {len(physical_pages)} pages to {output_pdf}...")
        
        try:
            # Open input PDF
            input_doc = fitz.open(input_pdf)
            
            # Create new PDF
            output_doc = fitz.open()
            
            # Copy pages with progress bar
            for page_idx in tqdm(physical_pages, desc="Extracting pages"):
                if page_idx < len(input_doc):
                    output_doc.insert_pdf(input_doc, from_page=page_idx, to_page=page_idx)
            
            # Save output PDF
            output_doc.save(output_pdf)
            output_doc.close()
            input_doc.close()
            
            print(f"Successfully extracted {len(physical_pages)} pages to {output_pdf}")
            return len(physical_pages)
            
        except Exception as e:
            raise RuntimeError(f"Failed to extract pages: {e}")

