"""Chewy order processing and invoice extraction."""

import os
import logging
import requests
import pandas as pd
import streamlit as st
from pathlib import Path
from typing import List, Dict, Any, Optional
from bs4 import BeautifulSoup
from pdf2image import convert_from_path
import pytesseract
from PIL import Image

from ..config.settings import get_settings

logger = logging.getLogger(__name__)

class ChewyProcessorError(Exception):
    """Raised when Chewy processing fails."""
    pass

class ChewyOrderProcessor:
    """Processes Chewy orders and extracts invoice data."""
    
    def __init__(self):
        """Initialize Chewy order processor."""
        self.settings = get_settings()
        self.chewy_config = self.settings.get('chewy', {})
        self.selectors = self.chewy_config.get('selectors', {})
        self.ocr_regions = self.chewy_config.get('ocr_regions', {})
        self.invoice_dir = self.settings.get_path('paths.invoice_dir')
        self.invoice_dir.mkdir(parents=True, exist_ok=True)
    
    def scrape_orders_from_html(self, html_content: str) -> List[Dict[str, str]]:
        """Extract order information from HTML content.
        
        Args:
            html_content: Raw HTML content from order history page
            
        Returns:
            List of dictionaries containing order information
        """
        soup = BeautifulSoup(html_content, 'html.parser')
        orders = []
        
        order_rows = soup.select(self.selectors.get('order_row', '.order-row'))
        logger.info(f"Found {len(order_rows)} order rows")
        
        for row in order_rows:
            try:
                # Extract order information using CSS selectors
                date_el = row.select_one(self.selectors.get('order_date', '.order-date'))
                number_el = row.select_one(self.selectors.get('order_number', '.order-number'))
                invoice_el = row.select_one(self.selectors.get('invoice_link', 'a.invoice-link'))
                product_el = row.select_one(self.selectors.get('product_title', '.product-title a'))
                price_el = row.select_one(self.selectors.get('total_price', '.order-total .price'))
                
                # Skip if any required elements are missing
                if not all([date_el, number_el, invoice_el, product_el, price_el]):
                    logger.warning("Skipping order row with missing elements")
                    continue
                
                # Extract data
                order_data = {
                    'order_date': date_el.get_text(strip=True),
                    'order_number': number_el.get_text(strip=True),
                    'invoice_number': invoice_el.get_text(strip=True),
                    'invoice_url': invoice_el.get('href', ''),
                    'product_title': product_el.get_text(strip=True),
                    'product_url': product_el.get('href', ''),
                    'total_price': price_el.get_text(strip=True),
                }
                
                orders.append(order_data)
                
            except Exception as e:
                logger.warning(f"Error processing order row: {e}")
                continue
        
        logger.info(f"Successfully extracted {len(orders)} orders")
        return orders
    
    def download_invoice_pdf(self, url: str, filename: str) -> str:
        """Download PDF invoice from URL.
        
        Args:
            url: URL of the PDF invoice
            filename: Desired filename for the PDF
            
        Returns:
            Path to downloaded PDF file
            
        Raises:
            ChewyProcessorError: If download fails
        """
        try:
            # Ensure filename has .pdf extension
            if not filename.endswith('.pdf'):
                filename += '.pdf'
            
            file_path = self.invoice_dir / filename
            
            logger.info(f"Downloading invoice from {url}")
            response = requests.get(url, timeout=30)
            response.raise_for_status()
            
            with open(file_path, 'wb') as f:
                f.write(response.content)
            
            logger.info(f"Downloaded invoice to {file_path}")
            return str(file_path)
            
        except Exception as e:
            raise ChewyProcessorError(f"Failed to download PDF from {url}: {e}")
    
    def extract_text_from_pdf_region(self, pdf_path: str, region: tuple) -> str:
        """Extract text from a specific region of a PDF using OCR.
        
        Args:
            pdf_path: Path to PDF file
            region: Tuple of (left, upper, right, lower) coordinates
            
        Returns:
            Extracted text
        """
        try:
            # Convert first page of PDF to image
            pages = convert_from_path(pdf_path, first_page=1, last_page=1, dpi=300)
            if not pages:
                raise ChewyProcessorError("Could not convert PDF to image")
            
            image = pages[0]
            
            # Crop to specified region
            cropped_image = image.crop(region)
            
            # Extract text using OCR
            text = pytesseract.image_to_string(cropped_image).strip()
            
            return text
            
        except Exception as e:
            logger.warning(f"OCR extraction failed for region {region}: {e}")
            return ""
    
    def process_invoice_ocr(self, pdf_path: str) -> Dict[str, str]:
        """Process invoice PDF with OCR to extract structured data.
        
        Args:
            pdf_path: Path to PDF invoice file
            
        Returns:
            Dictionary containing extracted invoice data
        """
        extracted_data = {'filename': os.path.basename(pdf_path)}
        
        for field_name, region in self.ocr_regions.items():
            try:
                text = self.extract_text_from_pdf_region(pdf_path, region)
                extracted_data[field_name] = text
                logger.debug(f"Extracted {field_name}: {text}")
                
            except Exception as e:
                logger.warning(f"Failed to extract {field_name}: {e}")
                extracted_data[field_name] = ""
        
        return extracted_data
    
    def process_orders_from_urls(self, urls: List[str]) -> List[Dict[str, str]]:
        """Process orders from a list of order history URLs.
        
        Args:
            urls: List of order history page URLs
            
        Returns:
            List of order dictionaries
        """
        all_orders = []
        
        for url in urls:
            try:
                logger.info(f"Processing URL: {url}")
                response = requests.get(url, timeout=30)
                response.raise_for_status()
                
                orders = self.scrape_orders_from_html(response.text)
                all_orders.extend(orders)
                
            except Exception as e:
                logger.error(f"Failed to process URL {url}: {e}")
                continue
        
        return all_orders
    
    def process_orders_from_files(self, html_files: List[str]) -> List[Dict[str, str]]:
        """Process orders from uploaded HTML files.
        
        Args:
            html_files: List of HTML file paths
            
        Returns:
            List of order dictionaries
        """
        all_orders = []
        
        for file_path in html_files:
            try:
                logger.info(f"Processing file: {file_path}")
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    html_content = f.read()
                
                orders = self.scrape_orders_from_html(html_content)
                all_orders.extend(orders)
                
            except Exception as e:
                logger.error(f"Failed to process file {file_path}: {e}")
                continue
        
        return all_orders
    
    def create_claims_from_orders(self, orders: List[Dict[str, str]], 
                                 download_invoices: bool = True) -> pd.DataFrame:
        """Convert processed orders into claims format.
        
        Args:
            orders: List of order dictionaries
            download_invoices: Whether to download invoice PDFs
            
        Returns:
            DataFrame in claims format
        """
        claims_data = []
        
        for order in orders:
            try:
                # Download invoice if requested
                pdf_path = ""
                if download_invoices and order.get('invoice_url'):
                    filename = f"chewy_invoice_{order.get('invoice_number', 'unknown')}"
                    pdf_path = self.download_invoice_pdf(order['invoice_url'], filename)
                
                # Create claim record
                claim = {
                    'Provider': 'Chewy.com',
                    'Date': order.get('order_date', ''),
                    'Amount': self._parse_price(order.get('total_price', '')),
                    'Pet': 'Unknown',  # Will need to be filled manually
                    'Reason': 'Wellness',  # Default, may need adjustment
                    'PDF': pdf_path,
                    'Order_Number': order.get('order_number', ''),
                    'Product_Title': order.get('product_title', ''),
                }
                
                claims_data.append(claim)
                
            except Exception as e:
                logger.error(f"Failed to create claim from order: {e}")
                continue
        
        return pd.DataFrame(claims_data)
    
    def _parse_price(self, price_str: str) -> float:
        """Parse price string to float.
        
        Args:
            price_str: Price string (e.g., "$123.45")
            
        Returns:
            Price as float
        """
        try:
            # Remove currency symbols and formatting
            cleaned = price_str.replace('$', '').replace(',', '').strip()
            return float(cleaned)
        except (ValueError, AttributeError):
            logger.warning(f"Could not parse price: {price_str}")
            return 0.0

def run_chewy_streamlit_app():
    """Run Streamlit app for Chewy order processing."""
    st.set_page_config(page_title="Chewy Order Processor", layout="wide")
    st.title("🐾 Chewy Order → Claims Processor")
    
    processor = ChewyOrderProcessor()
    
    st.markdown("""
    This tool helps you process Chewy orders and convert them into insurance claims format.
    You can either provide URLs to your order history pages or upload saved HTML files.
    """)
    
    # Input methods
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Order History URLs")
        url_input = st.text_area(
            "Paste Chewy order history URLs (one per line):",
            help="Navigate to your Chewy order history and copy the URLs"
        )
        urls = [url.strip() for url in url_input.splitlines() if url.strip()]
    
    with col2:
        st.subheader("Upload HTML Files")
        uploaded_files = st.file_uploader(
            "Upload saved order history HTML files:",
            type=['html', 'htm'],
            accept_multiple_files=True,
            help="Save your order history pages as HTML files and upload them here"
        )
    
    if not urls and not uploaded_files:
        st.info("Please provide either URLs or upload HTML files to proceed.")
        return
    
    if st.button("Process Orders", type="primary"):
        with st.spinner("Processing orders..."):
            all_orders = []
            
            # Process URLs
            if urls:
                st.info(f"Processing {len(urls)} URLs...")
                all_orders.extend(processor.process_orders_from_urls(urls))
            
            # Process uploaded files
            if uploaded_files:
                st.info(f"Processing {len(uploaded_files)} uploaded files...")
                # Save uploaded files temporarily
                temp_files = []
                for uploaded_file in uploaded_files:
                    temp_path = f"/tmp/{uploaded_file.name}"
                    with open(temp_path, 'wb') as f:
                        f.write(uploaded_file.read())
                    temp_files.append(temp_path)
                
                all_orders.extend(processor.process_orders_from_files(temp_files))
                
                # Clean up temp files
                for temp_path in temp_files:
                    try:
                        os.unlink(temp_path)
                    except Exception:
                        pass
        
        if not all_orders:
            st.error("No orders found. Please check your URLs or HTML files.")
            return
        
        st.success(f"Found {len(all_orders)} orders!")
        
        # Display orders for selection
        orders_df = pd.DataFrame(all_orders)
        st.subheader("Select Orders to Convert to Claims")
        
        # Allow user to select orders
        selected_indices = st.multiselect(
            "Select orders:",
            options=range(len(orders_df)),
            default=list(range(len(orders_df))),
            format_func=lambda x: f"{orders_df.iloc[x]['order_date']} - {orders_df.iloc[x]['product_title'][:50]}..."
        )
        
        if selected_indices and st.button("Convert to Claims Format"):
            selected_orders = [all_orders[i] for i in selected_indices]
            
            with st.spinner("Converting orders to claims format..."):
                claims_df = processor.create_claims_from_orders(
                    selected_orders, 
                    download_invoices=st.checkbox("Download invoice PDFs", value=True)
                )
            
            if not claims_df.empty:
                st.success("Orders converted to claims format!")
                st.dataframe(claims_df)
                
                # Download options
                csv_data = claims_df.to_csv(index=False)
                st.download_button(
                    "💾 Download as CSV",
                    data=csv_data,
                    file_name="chewy_claims.csv",
                    mime="text/csv"
                )
                
                excel_path = "/tmp/chewy_claims.xlsx"
                claims_df.to_excel(excel_path, index=False)
                with open(excel_path, 'rb') as f:
                    st.download_button(
                        "📊 Download as Excel",
                        data=f.read(),
                        file_name="chewy_claims.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                    )
            else:
                st.error("Failed to convert orders to claims format.")

if __name__ == "__main__":
    run_chewy_streamlit_app()