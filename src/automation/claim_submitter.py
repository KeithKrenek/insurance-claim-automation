"""Main claim submission automation logic."""

import webbrowser
import logging
import pandas as pd
from datetime import datetime
from pathlib import Path
from typing import Dict, Tuple, Optional

from ..config.settings import get_settings
from ..utils.computer_vision import ComputerVision, TemplateMatchingError
from ..utils.calibration import CalibrationManager
from .ui_automation import UIAutomator, UIAutomationError

logger = logging.getLogger(__name__)

class ClaimSubmissionError(Exception):
    """Raised when claim submission fails."""
    pass

class ClaimSubmitter:
    """Handles automated submission of pet insurance claims."""
    
    def __init__(self):
        """Initialize claim submitter with required components."""
        self.settings = get_settings()
        self.ui_automator = UIAutomator()
        
        # Initialize computer vision
        templates_dir = self.settings.get_path('paths.templates_dir')
        cv_settings = self.settings.cv_settings
        self.cv = ComputerVision(
            templates_dir, 
            cv_settings.get('default_threshold', 0.3)
        )
        
        # Initialize calibration manager
        calibration_file = self.settings.get_path('paths.calibration_file')
        self.calibration = CalibrationManager(calibration_file)
        
        # Required UI elements for automation
        self.required_elements = {
            'start_claim': 'Start a Claim button on main page',
            'select_provider': 'Provider selection dropdown',
            'browse_files': 'Browse files button for invoice upload',
            'select_pets': 'Next button after file upload',
            'pet_diagnosis': 'Next button after pet selection',
            'visit_reason': 'Reason for visit dropdown'
        }
        
        # Template mappings
        self.template_files = {
            'start_claim': 'start-a-claim-button.png',
            'select_provider': 'select-provider.png',
            'browse_files': 'browse-files-button.png',
            'select_pets': 'next-select-pets.png',
            'pet_diagnosis': 'next-pet-diagnosis.png',
            'visit_reason': 'reason-for-visit.png'
        }
    
    def ensure_calibration(self) -> bool:
        """Ensure all required UI elements are calibrated.
        
        Returns:
            True if calibration is complete
        """
        required_elements = list(self.required_elements.keys())
        
        if self.calibration.is_calibrated(required_elements):
            logger.info("All UI elements are calibrated")
            return True
        
        logger.warning("UI calibration required")
        print("\nUI Calibration Required")
        print("=" * 40)
        print("The automation needs to know where UI elements are located on your screen.")
        print("This is a one-time setup process.")
        
        response = input("\nWould you like to run calibration now? (y/n): ")
        if response.lower() != 'y':
            print("Calibration cancelled. Cannot proceed without calibration.")
            return False
        
        return self.calibration.run_full_calibration(self.required_elements)
    
    def click_element(self, element_name: str, description: str = "",
                     use_template_matching: bool = True,
                     fallback_threshold: Optional[float] = None) -> bool:
        """Click on a UI element using calibration or template matching.
        
        Args:
            element_name: Name of the UI element
            description: Description for logging
            use_template_matching: Whether to try template matching as fallback
            fallback_threshold: Threshold for fallback template matching
            
        Returns:
            True if click was successful
        """
        # Try calibrated coordinates first
        coords = self.calibration.get_coordinates(element_name)
        if coords:
            try:
                self.ui_automator.click_at_coordinates(
                    coords[0], coords[1], description
                )
                return True
            except UIAutomationError as e:
                logger.warning(f"Failed to click using calibrated coordinates: {e}")
        
        # Fallback to template matching if enabled
        if use_template_matching and element_name in self.template_files:
            try:
                template_file = self.template_files[element_name]
                
                # Try with default threshold first
                try:
                    x, y, score = self.cv.find_template_center(template_file)
                except TemplateMatchingError:
                    # Try with fallback threshold
                    if fallback_threshold is None:
                        fallback_threshold = self.settings.cv_settings.get('fallback_threshold', 0.15)
                    
                    x, y, score = self.cv.find_template_center(template_file, fallback_threshold)
                
                self.ui_automator.click_at_coordinates(x, y, description)
                return True
                
            except TemplateMatchingError as e:
                logger.error(f"Template matching failed for '{element_name}': {e}")
        
        logger.error(f"Failed to click element '{element_name}'")
        return False
    
    def format_date(self, date: pd.Timestamp) -> str:
        """Format date for form input.
        
        Args:
            date: Pandas timestamp
            
        Returns:
            Formatted date string (MM/DD/YY)
        """
        return date.strftime('%m/%d/%y')
    
    def submit_single_claim(self, claim_data: pd.Series) -> bool:
        """Submit a single insurance claim.
        
        Args:
            claim_data: Series containing claim information
            
        Returns:
            True if submission was successful
        """
        try:
            logger.info(f"Processing claim for Provider={claim_data['Provider']}, "
                       f"Date={claim_data['Date']}, Amount=${claim_data['Amount']}")
            
            # Step 1: Open the claim submission page
            base_url = self.settings.get('embrace.base_url')
            logger.info(f"Opening {base_url}")
            webbrowser.open(base_url)
            self.ui_automator.wait_for_page_load()
            
            # Step 2: Start a new claim
            if not self.click_element('start_claim', "Starting a new claim"):
                raise ClaimSubmissionError("Failed to click 'Start Claim' button")
            
            # Step 3: Select provider
            if not self.click_element('select_provider', "Opening provider selection"):
                raise ClaimSubmissionError("Failed to open provider selection")
            
            self.ui_automator.type_text(str(claim_data['Provider']), interval=0.5)
            self.ui_automator.press_key('enter')
            self.ui_automator.wait_for_page_load()
            
            # Step 4: Enter invoice date
            self.ui_automator.press_key('tab', 2)
            formatted_date = self.format_date(pd.to_datetime(claim_data['Date']))
            self.ui_automator.type_text(formatted_date)
            
            # Step 5: Enter amount
            self.ui_automator.press_key('tab')
            self.ui_automator.type_text(str(claim_data['Amount']))
            
            # Step 6: Advance to file upload
            self.ui_automator.press_key('tab')
            self.ui_automator.press_key('enter')
            self.ui_automator.wait_for_page_load()
            
            # Step 7: Upload PDF
            if not self.click_element('browse_files', "Selecting PDF file"):
                raise ClaimSubmissionError("Failed to open file browser")
            
            self.ui_automator.type_text(str(claim_data['PDF']))
            self.ui_automator.press_key('enter')
            self.ui_automator.wait_for_page_load()
            
            # Navigate to next section
            self.ui_automator.press_key('tab', 3)
            self.ui_automator.press_key('enter')
            self.ui_automator.wait_for_page_load(duration=8)  # Extra time for file processing
            
            # Step 8: Advance to pet selection
            if not self.click_element('select_pets', "Advancing to pet selection"):
                raise ClaimSubmissionError("Failed to advance to pet selection")
            
            # Step 9: Select pet
            self.ui_automator.press_key('tab', 2)
            
            # Navigate to correct pet if needed
            if str(claim_data['Pet']) == 'Sample Pet 2':  # Adjust based on your pet names
                self.ui_automator.press_key('tab', 2)
            
            self.ui_automator.press_key('space')  # Select pet checkbox
            
            # Step 10: Advance to diagnosis
            if not self.click_element('pet_diagnosis', "Advancing to diagnosis"):
                raise ClaimSubmissionError("Failed to advance to diagnosis")
            
            # Step 11: Select diagnosis
            pet_diagnoses = self.settings.pet_diagnoses.get(str(claim_data['Pet']), [])
            if not pet_diagnoses:
                raise ClaimSubmissionError(f"No diagnoses configured for pet '{claim_data['Pet']}'")
            
            if not self.click_element('visit_reason', "Opening reason for visit dropdown"):
                raise ClaimSubmissionError("Failed to open diagnosis dropdown")
            
            success = self.ui_automator.select_dropdown_item(
                pet_diagnoses, 
                str(claim_data['Reason'])
            )
            
            if not success:
                raise ClaimSubmissionError(f"Failed to select diagnosis '{claim_data['Reason']}'")
            
            # Navigate to final submission
            self.ui_automator.press_hotkey('shift', 'tab')  # Leave dropdown
            self.ui_automator.press_key('tab', 3)
            self.ui_automator.press_key('enter')
            self.ui_automator.wait_for_page_load()
            
            # Step 12: Manual confirmation
            print(f"\nClaim ready for submission:")
            print(f"Provider: {claim_data['Provider']}")
            print(f"Date: {claim_data['Date']}")
            print(f"Amount: ${claim_data['Amount']}")
            print(f"Pet: {claim_data['Pet']}")
            print(f"Reason: {claim_data['Reason']}")
            print(f"PDF: {claim_data['PDF']}")
            
            input('\nPlease review the claim in your browser and click Submit. '
                  'Press Enter here when complete...')
            
            logger.info(f"Successfully processed claim for {claim_data['Provider']}")
            return True
            
        except Exception as e:
            logger.error(f"Error submitting claim: {e}")
            return False
    
    def load_claims_data(self) -> pd.DataFrame:
        """Load claims data from Excel file.
        
        Returns:
            DataFrame containing claims data
        """
        data_file = self.settings.get_path('paths.data_file')
        sheet_name = self.settings.get('paths.sheet_name', 'Claims')
        
        if not data_file.exists():
            raise FileNotFoundError(f"Claims data file not found: {data_file}")
        
        try:
            df = pd.read_excel(data_file, sheet_name=sheet_name)
            logger.info(f"Loaded {len(df)} claims from {data_file}")
            return df
        except Exception as e:
            raise ClaimSubmissionError(f"Failed to load claims data: {e}")
    
    def run_batch_submission(self) -> None:
        """Run batch submission of all claims."""
        # Ensure calibration is complete
        if not self.ensure_calibration():
            return
        
        # Load claims data
        try:
            claims_df = self.load_claims_data()
        except (FileNotFoundError, ClaimSubmissionError) as e:
            logger.error(f"Cannot load claims data: {e}")
            return
        
        if claims_df.empty:
            logger.warning("No claims data found")
            return
        
        # Display claims to be processed
        print(f"\nFound {len(claims_df)} claims to process:")
        print(claims_df[['Provider', 'Date', 'Amount', 'Pet', 'Reason']].to_string())
        
        response = input(f"\nProceed with submitting {len(claims_df)} claims? (y/n): ")
        if response.lower() != 'y':
            print("Batch submission cancelled")
            return
        
        # Process each claim
        successful_claims = 0
        failed_claims = []
        
        for idx, claim in claims_df.iterrows():
            print(f"\n--- Processing claim {idx + 1}/{len(claims_df)} ---")
            
            success = self.submit_single_claim(claim)
            
            if success:
                successful_claims += 1
            else:
                failed_claims.append(idx + 1)
                
                retry = input(f"Claim {idx + 1} failed. Retry? (y/n): ")
                if retry.lower() == 'y':
                    if self.submit_single_claim(claim):
                        successful_claims += 1
                        failed_claims.remove(idx + 1)
        
        # Summary
        print(f"\n{'='*50}")
        print(f"Batch submission completed:")
        print(f"Successful: {successful_claims}/{len(claims_df)}")
        
        if failed_claims:
            print(f"Failed claims: {failed_claims}")
        else:
            print("All claims submitted successfully!")