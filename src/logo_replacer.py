"""
Logo replacement module for PDF pages.

Replaces Walter logos (vector graphics) with FERRO logo (PNG image)
in PDF pages. Handles logos on both left and right sides of pages.
"""
import fitz
import io
from typing import Optional, List
from PIL import Image
from tqdm import tqdm


class LogoReplacer:
    """
    Replaces Walter logos with FERRO logos in PDF pages.
    
    Loads FERRO logo from PNG file and replaces all Walter logo
    elements (vector graphics and text) found in top area on both
    left and right sides of pages.
    """
    
    def __init__(self, ferro_logo_path: str, reference_pdf: Optional[str] = None):
        """
        Initialize the logo replacer with FERRO logo PNG file.
        
        :param ferro_logo_path: Path to FERRO logo PNG image.
        :type ferro_logo_path: str
        :param reference_pdf: Optional path to reference PDF to get logo size.
        :type reference_pdf: Optional[str]
        :raises FileNotFoundError: If logo file doesn't exist.
        :raises ValueError: If logo cannot be loaded.
        """
        self.ferro_logo_path = ferro_logo_path
        self.ferro_logo_image = None
        self.ferro_logo_width = 84.8  # Default from reference
        self.ferro_logo_height = 25.2  # Default from reference
        
        # Extract size from reference if provided
        if reference_pdf:
            self._extract_logo_size(reference_pdf)
        
        self._load_ferro_logo()
    
    def _extract_logo_size(self, reference_pdf: str):
        """
        Extract FERRO logo size from reference PDF.
        
        :param reference_pdf: Path to reference PDF.
        :type reference_pdf: str
        """
        import os
        
        if not os.path.exists(reference_pdf):
            print(f"Warning: Reference PDF not found: {reference_pdf}")
            return
        
        try:
            doc = fitz.open(reference_pdf)
            if len(doc) == 0:
                doc.close()
                return
            
            page = doc[0]
            image_list = page.get_images(full=True)
            
            # Find FERRO logo in top-right area
            for img in image_list:
                xref = img[0]
                rects = page.get_image_rects(xref)
                for rect in rects:
                    if rect.x0 > 400 and rect.y0 < 100:
                        self.ferro_logo_width = rect.width
                        self.ferro_logo_height = rect.height
                        print(f"Extracted FERRO logo size from reference: {rect.width:.1f} x {rect.height:.1f}")
                        doc.close()
                        return
            
            doc.close()
            
        except Exception as e:
            print(f"Warning: Could not extract logo size from reference: {e}")
    
    def _load_ferro_logo(self):
        """
        Load FERRO logo from PNG file.
        
        :raises ValueError: If logo cannot be loaded.
        """
        import os
        
        if not os.path.exists(self.ferro_logo_path):
            raise FileNotFoundError(f"FERRO logo not found: {self.ferro_logo_path}")
        
        try:
            # Load PNG image
            img = Image.open(self.ferro_logo_path)
            
            # Convert to RGB if needed
            if img.mode != 'RGB':
                img = img.convert('RGB')
            
            # Save to bytes
            img_bytes = io.BytesIO()
            img.save(img_bytes, format='PNG')
            img_bytes.seek(0)
            
            self.ferro_logo_image = img_bytes.getvalue()
            
            print(f"Loaded FERRO logo from: {self.ferro_logo_path}")
            print(f"  Size: {img.width} x {img.height}")
            
        except Exception as e:
            raise ValueError(f"Failed to load FERRO logo: {e}")
    
    def _find_walter_logo_area(self, page: fitz.Page) -> Optional[fitz.Rect]:
        """
        Find the bounding box of Walter logo elements.
        
        Walter logo consists of colored vector rectangles in the top area.
        Can be on left side (x=45-200) or right side (x=450-550).
        Excludes green side bars (x=0-30 or x>565).
        
        :param page: Page to analyze.
        :type page: fitz.Page
        :returns: Bounding rectangle of Walter logo, or None if not found.
        :rtype: Optional[fitz.Rect]
        """
        drawings = page.get_drawings()
        logo_rects = []
        
        # Find colored filled rectangles in top area, excluding green bars
        for drawing in drawings:
            if drawing.get('type') == 'f':  # Filled shape
                rect = drawing.get('rect')
                fill = drawing.get('fill')
                
                if rect and fill:
                    # Check if it's in the logo area (top, y < 60)
                    if rect.y0 < 60:
                        # Exclude green side bars (x < 35 or x > 560)
                        if rect.x0 < 35 or rect.x0 > 560:
                            continue
                        
                        # Check if it's a green color (skip green bars)
                        if fill[0] > 0.4 and fill[0] < 0.5 and fill[1] > 0.6:
                            continue
                        
                        # Logo should be on left (45-200) or right (450-550)
                        is_left = 40 < rect.x0 < 200
                        is_right = 450 < rect.x0 < 550
                        
                        if (is_left or is_right) and rect.width < 100:
                            logo_rects.append(rect)
        
        if not logo_rects:
            return None
        
        # Calculate bounding box for all logo rectangles
        min_x0 = min(r.x0 for r in logo_rects)
        min_y0 = min(r.y0 for r in logo_rects)
        max_x1 = max(r.x1 for r in logo_rects)
        max_y1 = max(r.y1 for r in logo_rects)
        
        # Add small padding
        padding = 1
        return fitz.Rect(
            min_x0 - padding,
            min_y0 - padding,
            max_x1 + padding,
            max_y1 + padding
        )
    
    def _find_walter_text(self, page: fitz.Page) -> List[fitz.Rect]:
        """
        Find WALTER and TITEX text instances in top area.
        
        :param page: Page to search.
        :type page: fitz.Page
        :returns: List of text bounding rectangles.
        :rtype: List[fitz.Rect]
        """
        text_rects = []
        
        # Search for WALTER text
        for pattern in ["WALTER", "Walter", "TITEX", "Titex"]:
            instances = page.search_for(pattern)
            for rect in instances:
                # Only in top area
                if rect.y0 < 150:
                    text_rects.append(rect)
        
        return text_rects
    
    def _replace_logo_on_page(self, page: fitz.Page) -> dict:
        """
        Replace Walter logo on a single page with FERRO logo.
        
        Finds Walter logo elements (vector graphics and text) and replaces
        them with the FERRO logo image, matching Walter logo size.
        
        :param page: Page to process.
        :type page: fitz.Page
        :returns: Dictionary with replacement statistics.
        :rtype: dict
        """
        if not self.ferro_logo_image:
            return {'logo_area_removed': False, 'text_removed': 0, 'ferro_inserted': False}
        
        results = {
            'logo_area_removed': False,
            'text_removed': 0,
            'ferro_inserted': False
        }
        
        try:
            # Find and remove Walter logo vector graphics
            logo_area = self._find_walter_logo_area(page)
            if logo_area:
                # Cover with white rectangle
                shape = page.new_shape()
                shape.draw_rect(logo_area)
                shape.finish(fill=(1, 1, 1), color=(1, 1, 1))
                shape.commit()
                results['logo_area_removed'] = True
                
                # Use fixed FERRO logo size from reference
                ferro_width = self.ferro_logo_width
                ferro_height = self.ferro_logo_height
                
                # Position FERRO logo with proper offset
                # Left side: use offset like in reference (around 45px)
                # Right side: position from right edge
                page_width = page.rect.width
                
                if logo_area.x0 < 250:  # Left side
                    # Use reference offset from left edge
                    ferro_x0 = 45.5
                else:  # Right side
                    # Use reference offset from right edge
                    ferro_x0 = page_width - ferro_width - 45.5
                
                ferro_rect = fitz.Rect(
                    ferro_x0,
                    logo_area.y0,
                    ferro_x0 + ferro_width,
                    logo_area.y0 + ferro_height
                )
                
                # Insert FERRO logo
                try:
                    page.insert_image(ferro_rect, stream=self.ferro_logo_image)
                    results['ferro_inserted'] = True
                    
                except Exception as e:
                    print(f"Warning: Failed to insert FERRO logo: {e}")
            
            # Find and remove WALTER/TITEX text
            text_rects = self._find_walter_text(page)
            for rect in text_rects:
                # Cover with white rectangle
                shape = page.new_shape()
                shape.draw_rect(rect)
                shape.finish(fill=(1, 1, 1), color=(1, 1, 1))
                shape.commit()
                results['text_removed'] += 1
            
        except Exception as e:
            print(f"Warning: Error replacing logos on page: {e}")
        
        return results
    
    def replace_logos(
        self,
        input_pdf: str,
        output_pdf: str,
        page_range: Optional[List[int]] = None
    ) -> dict:
        """
        Replace Walter logos with FERRO logos in a PDF file.
        
        Processes all pages (or specified range) and replaces Walter logos
        found in the top area with the FERRO logo.
        
        :param input_pdf: Path to input PDF file.
        :type input_pdf: str
        :param output_pdf: Path to output PDF file.
        :type output_pdf: str
        :param page_range: Optional list of page indices (0-based) to process.
                          If None, processes all pages.
        :type page_range: Optional[List[int]]
        :returns: Dictionary with replacement statistics.
        :rtype: dict
        :raises FileNotFoundError: If input PDF doesn't exist.
        """
        import os
        
        if not os.path.exists(input_pdf):
            raise FileNotFoundError(f"Input PDF not found: {input_pdf}")
        
        doc = fitz.open(input_pdf)
        total_results = {
            'pages_processed': 0,
            'logo_areas_removed': 0,
            'text_removed': 0,
            'ferro_logos_inserted': 0
        }
        
        pages_to_process = page_range if page_range else range(len(doc))
        
        print(f"Processing {len(pages_to_process)} pages...")
        
        for page_num in tqdm(pages_to_process, desc="Replacing logos"):
            if page_num >= len(doc):
                continue
            
            page = doc[page_num]
            results = self._replace_logo_on_page(page)
            
            total_results['pages_processed'] += 1
            if results['logo_area_removed']:
                total_results['logo_areas_removed'] += 1
            total_results['text_removed'] += results['text_removed']
            if results['ferro_inserted']:
                total_results['ferro_logos_inserted'] += 1
        
        # Save output PDF
        if os.path.abspath(input_pdf) == os.path.abspath(output_pdf):
            # If overwriting, use temporary file first
            import tempfile
            import shutil
            with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as tmp_file:
                tmp_path = tmp_file.name
            doc.save(tmp_path)
            doc.close()
            shutil.move(tmp_path, output_pdf)
        else:
            doc.save(output_pdf)
            doc.close()
        
        print(f"\nReplacement complete:")
        print(f"  Pages processed: {total_results['pages_processed']}")
        print(f"  Walter logo areas removed: {total_results['logo_areas_removed']}")
        print(f"  Walter text removed: {total_results['text_removed']}")
        print(f"  FERRO logos inserted: {total_results['ferro_logos_inserted']}")
        
        return total_results
