"""
PDF Catalog Processing System

A modular system for processing large PDF catalogs with operations like
page extraction, color replacement, text editing, and page numbering.
"""
from .pdf_processor import PDFProcessor
from .page_extractor import PageExtractor, PageMapper, PageNumberDetector
from .utils import parse_page_range, parse_page_ranges, normalize_page_identifier

__all__ = [
    'PDFProcessor',
    'PageExtractor',
    'PageMapper',
    'PageNumberDetector',
    'parse_page_range',
    'parse_page_ranges',
    'normalize_page_identifier',
]

