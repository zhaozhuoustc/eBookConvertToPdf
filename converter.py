import os
import shutil
import tempfile
import logging
import time
from glob import glob
from xhtml2pdf import pisa
import ebooklib
from ebooklib import epub
from bs4 import BeautifulSoup
import mobi

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class Converter:
    def __init__(self):
        pass

    def _robust_copy(self, source, destination, retries=10, delay=5):
        """
        Copy file with retries to handle cloud storage hydration timeouts (Errno 60).
        """
        for attempt in range(retries):
            try:
                shutil.copyfile(source, destination)
                return True
            except OSError as e:
                if e.errno == 60: # Operation timed out
                    logging.warning(f"Copy timeout for {source}, retrying in {delay}s... ({attempt + 1}/{retries})")
                    time.sleep(delay)
                else:
                    raise e
        # Final attempt
        shutil.copyfile(source, destination)

    def convert_epub_to_pdf(self, input_path, output_path):
        """
        Convert EPUB file to PDF using xhtml2pdf.
        """
        logging.info(f"Starting conversion: {input_path} -> {output_path}")
        
        temp_input_path = None
        try:
            # COPY FILE TO TEMP FIRST to avoid OneDrive/File Lock/Cloud Sync issues
            with tempfile.NamedTemporaryFile(delete=False, suffix=".epub") as tmp:
                temp_input_path = tmp.name
            
            # Use robust copy
            self._robust_copy(input_path, temp_input_path)

            book = epub.read_epub(temp_input_path)
            
            # Create a temporary directory for extraction
            with tempfile.TemporaryDirectory() as temp_dir:
                # Extract images and other static resources
                self._extract_items(book, temp_dir)
                
                # Combine HTML content and fix image paths
                combined_html = self._combine_html(book, temp_dir)
                
                # Render to PDF using xhtml2pdf
                with open(output_path, "wb") as output_pdf:
                    pisa_status = pisa.CreatePDF(
                        src=combined_html,
                        dest=output_pdf,
                        path=temp_dir 
                    )

                if pisa_status.err:
                    raise Exception("xhtml2pdf reported errors during conversion")
                
            logging.info(f"Conversion successful: {output_path}")
            return True, ""
        except Exception as e:
            logging.error(f"Conversion failed for {input_path}: {e}")
            return False, str(e)
        finally:
            # Clean up temp input file
            if temp_input_path and os.path.exists(temp_input_path):
                os.remove(temp_input_path)

    def convert_mobi_to_pdf(self, input_path, output_path):
        """
        Convert MOBI file to PDF by first extracting it to HTML.
        """
        logging.info(f"Starting MOBI conversion: {input_path} -> {output_path}")
        
        temp_input_path = None
        try:
            # COPY FILE TO TEMP FIRST to avoid OneDrive/File Lock/Cloud Sync issues
            with tempfile.NamedTemporaryFile(delete=False, suffix=".mobi") as tmp:
                temp_input_path = tmp.name
            
            # Use robust copy
            self._robust_copy(input_path, temp_input_path)

            with tempfile.TemporaryDirectory() as temp_dir:
                # mobi.extract extracts the mobi content to the directory
                temp_output_dir, filepath = mobi.extract(temp_input_path)
                
                # Find the main HTML file
                html_files = glob(os.path.join(temp_output_dir, "**/*.html"), recursive=True)
                html_files += glob(os.path.join(temp_output_dir, "**/*.htm"), recursive=True)
                
                if not html_files:
                    raise Exception("No HTML content found in MOBI file")
                
                # Use the largest HTML file as the likely main content
                main_html = max(html_files, key=os.path.getsize)
                
                # Read content
                with open(main_html, 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read()

                # Base dir for xhtml2pdf
                base_dir = os.path.dirname(main_html)
                
                with open(output_path, "wb") as output_pdf:
                    pisa_status = pisa.CreatePDF(
                        src=content,
                        dest=output_pdf,
                        path=base_dir
                    )
                
                if pisa_status.err:
                    raise Exception("xhtml2pdf reported errors during conversion")
                
            logging.info(f"MOBI conversion successful: {output_path}")
            return True, ""
        except Exception as e:
            logging.error(f"MOBI conversion failed for {input_path}: {e}")
            return False, str(e)
        finally:
            # Clean up temp input file
            if temp_input_path and os.path.exists(temp_input_path):
                os.remove(temp_input_path)

    def _extract_items(self, book, temp_dir):
        """Extract static items (images, css, fonts) to temp_dir."""
        for item in book.get_items():
            if item.get_type() in [ebooklib.ITEM_IMAGE, ebooklib.ITEM_STYLE]:
                file_name = item.get_name()
                # Create subdirectories if needed
                file_path = os.path.join(temp_dir, file_name)
                os.makedirs(os.path.dirname(file_path), exist_ok=True)
                with open(file_path, 'wb') as f:
                    f.write(item.get_content())

    def _combine_html(self, book, temp_dir):
        """Combine all document items into a single HTML string and fix image paths."""
        # Start with a basic HTML structure
        # CSS: ensure images don't overflow
        combined_soup = BeautifulSoup("<html><head><style>@page { size: A4; margin: 1cm; } body { font-family: Helvetica; } img { max-width: 100%; height: auto; }</style></head><body></body></html>", 'html.parser')
        body = combined_soup.body
        
        # Iterate over items in spine order
        for item_id in book.spine:
            item = book.get_item_with_id(item_id[0])
            if item and item.get_type() == ebooklib.ITEM_DOCUMENT:
                content = item.get_content()
                soup = BeautifulSoup(content, 'html.parser')
                
                # FIX IMAGE PATHS
                # item.get_name() is e.g. "OEBPS/text/ch01.html"
                chapter_path = item.get_name()
                chapter_dir = os.path.dirname(chapter_path) # e.g. "OEBPS/text"

                for img in soup.find_all('img'):
                    src = img.get('src')
                    if src:
                        # Resolve relative path found in html content against the chapter's location
                        # e.g. src="../images/cover.jpg", chapter_dir="OEBPS/text"
                        # resolved -> "OEBPS/images/cover.jpg"
                        
                        # We need to act as if we are in chapter_dir and looking at src
                        # Construct full relative path from root of Ebook
                        full_relative_path = os.path.normpath(os.path.join(chapter_dir, src))
                        
                        # Now map this to where we extracted it in temp_dir
                        # absolute_local_path = /tmp/dir/OEBPS/images/cover.jpg
                        absolute_local_path = os.path.join(temp_dir, full_relative_path)
                        
                        # Update src to absolute path so xhtml2pdf can find it
                        img['src'] = absolute_local_path

                if soup.body:
                    for element in soup.body.contents:
                         body.append(element)
        
        return str(combined_soup)

if __name__ == "__main__":
    import sys
    converter = Converter()
    if len(sys.argv) > 2:
        in_file = sys.argv[1]
        out_file = sys.argv[2]
        if in_file.lower().endswith('.epub'):
            converter.convert_epub_to_pdf(in_file, out_file)
        elif in_file.lower().endswith('.mobi'):
            converter.convert_mobi_to_pdf(in_file, out_file)
    else:
        print("Usage: python converter.py input.epub output.pdf")
