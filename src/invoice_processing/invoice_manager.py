"""Invoice processing and management utilities."""

import os
import logging
import pandas as pd
from pathlib import Path
from typing import List, Dict, Any, Optional
from ..config.settings import get_settings

logger = logging.getLogger(__name__)

class InvoiceProcessingError(Exception):
    """Raised when invoice processing fails."""
    pass

class InvoiceManager:
    """Manages invoice files and data processing."""
    
    def __init__(self):
        """Initialize invoice manager."""
        self.settings = get_settings()
        self.invoice_dir = self.settings.get_path('paths.invoice_dir')
        self.invoice_dir.mkdir(parents=True, exist_ok=True)
    
    def validate_invoice_file(self, file_path: str) -> bool:
        """Validate that an invoice file exists and is accessible.
        
        Args:
            file_path: Path to invoice file
            
        Returns:
            True if file is valid
        """
        path = Path(file_path)
        
        if not path.exists():
            logger.error(f"Invoice file not found: {file_path}")
            return False
        
        if not path.is_file():
            logger.error(f"Invoice path is not a file: {file_path}")
            return False
        
        # Check file extension
        valid_extensions = {'.pdf', '.png', '.jpg', '.jpeg', '.tiff', '.tif'}
        if path.suffix.lower() not in valid_extensions:
            logger.warning(f"Unusual invoice file extension: {path.suffix}")
        
        return True
    
    def validate_claims_data(self, df: pd.DataFrame) -> List[str]:
        """Validate claims data for required columns and data integrity.
        
        Args:
            df: DataFrame containing claims data
            
        Returns:
            List of validation error messages
        """
        errors = []
        
        # Check required columns
        required_columns = ['Provider', 'Date', 'Amount', 'Pet', 'Reason', 'PDF']
        missing_columns = [col for col in required_columns if col not in df.columns]
        if missing_columns:
            errors.append(f"Missing required columns: {missing_columns}")
            return errors  # Can't continue without required columns
        
        # Validate each row
        for idx, row in df.iterrows():
            row_errors = []
            
            # Check for empty values
            for col in required_columns:
                if pd.isna(row[col]) or str(row[col]).strip() == '':
                    row_errors.append(f"Empty {col}")
            
            # Validate date
            try:
                pd.to_datetime(row['Date'])
            except Exception:
                row_errors.append("Invalid date format")
            
            # Validate amount
            try:
                float(str(row['Amount']).replace('$', '').replace(',', ''))
            except Exception:
                row_errors.append("Invalid amount format")
            
            # Validate pet diagnosis mapping
            pet_diagnoses = self.settings.pet_diagnoses.get(str(row['Pet']), [])
            if not pet_diagnoses:
                row_errors.append(f"No diagnoses configured for pet '{row['Pet']}'")
            elif str(row['Reason']) not in pet_diagnoses:
                row_errors.append(f"Diagnosis '{row['Reason']}' not valid for pet '{row['Pet']}'")
            
            # Validate PDF file
            if not self.validate_invoice_file(str(row['PDF'])):
                row_errors.append("Invalid PDF file path")
            
            if row_errors:
                errors.append(f"Row {idx + 1}: {', '.join(row_errors)}")
        
        return errors
    
    def process_claims_file(self, file_path: str, sheet_name: str = 'Claims') -> pd.DataFrame:
        """Process a claims Excel file and validate the data.
        
        Args:
            file_path: Path to Excel file
            sheet_name: Name of sheet to read
            
        Returns:
            Validated DataFrame
            
        Raises:
            InvoiceProcessingError: If processing fails
        """
        file_path = Path(file_path)
        
        if not file_path.exists():
            raise InvoiceProcessingError(f"Claims file not found: {file_path}")
        
        try:
            # Load Excel file
            df = pd.read_excel(file_path, sheet_name=sheet_name)
            logger.info(f"Loaded {len(df)} claims from {file_path}")
            
            if df.empty:
                raise InvoiceProcessingError("Claims file is empty")
            
            # Validate data
            validation_errors = self.validate_claims_data(df)
            if validation_errors:
                error_message = "Data validation failed:\n" + "\n".join(validation_errors)
                raise InvoiceProcessingError(error_message)
            
            logger.info("Claims data validation passed")
            return df
            
        except Exception as e:
            if isinstance(e, InvoiceProcessingError):
                raise
            raise InvoiceProcessingError(f"Failed to process claims file: {e}")
    
    def create_example_claims_file(self, output_path: str) -> None:
        """Create an example claims Excel file with sample data.
        
        Args:
            output_path: Path where to save the example file
        """
        # Sample data with sanitized information
        sample_data = {
            'Provider': [
                'Sample Veterinary Clinic',
                'Example Pet Hospital',
                'Demo Animal Care Center',
                'Test Pharmacy'
            ],
            'Date': [
                '2024-01-15',
                '2024-02-20',
                '2024-03-10',
                '2024-03-25'
            ],
            'Amount': [
                150.00,
                89.50,
                275.25,
                45.00
            ],
            'Pet': [
                'Sample Pet 1',
                'Sample Pet 1',
                'Sample Pet 2',
                'Sample Pet 2'
            ],
            'Reason': [
                'Wellness',
                'Joint pain',
                'Diabetes',
                'Vomiting'
            ],
            'PDF': [
                'invoices/sample_invoice_1.pdf',
                'invoices/sample_invoice_2.pdf',
                'invoices/sample_invoice_3.pdf',
                'invoices/sample_invoice_4.pdf'
            ]
        }
        
        df = pd.DataFrame(sample_data)
        
        try:
            output_path = Path(output_path)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            
            df.to_excel(output_path, sheet_name='Claims', index=False)
            logger.info(f"Created example claims file: {output_path}")
            
        except Exception as e:
            raise InvoiceProcessingError(f"Failed to create example file: {e}")
    
    def list_invoice_files(self) -> List[Path]:
        """List all invoice files in the invoice directory.
        
        Returns:
            List of invoice file paths
        """
        valid_extensions = {'.pdf', '.png', '.jpg', '.jpeg', '.tiff', '.tif'}
        
        invoice_files = []
        for file_path in self.invoice_dir.rglob('*'):
            if file_path.is_file() and file_path.suffix.lower() in valid_extensions:
                invoice_files.append(file_path)
        
        return sorted(invoice_files)
    
    def organize_invoices_by_date(self, df: pd.DataFrame) -> Dict[str, List[str]]:
        """Organize invoice files by date for easier management.
        
        Args:
            df: DataFrame containing claims data
            
        Returns:
            Dictionary mapping dates to invoice file lists
        """
        date_to_invoices = {}
        
        for _, row in df.iterrows():
            date_str = pd.to_datetime(row['Date']).strftime('%Y-%m-%d')
            pdf_path = str(row['PDF'])
            
            if date_str not in date_to_invoices:
                date_to_invoices[date_str] = []
            
            date_to_invoices[date_str].append(pdf_path)
        
        return date_to_invoices