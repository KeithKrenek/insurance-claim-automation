"""Main entry point for the pet insurance automation system."""

import sys
import logging
import argparse
from pathlib import Path

# Add src directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from config.settings import get_settings, configure_logging
from automation.claim_submitter import ClaimSubmitter
from invoice_processing.invoice_manager import InvoiceManager
from invoice_processing.chewy_processor import run_chewy_streamlit_app

def setup_system():
    """Initialize the system and create necessary directories."""
    try:
        settings = get_settings()
        configure_logging()
        settings.ensure_directories()
        
        logger = logging.getLogger(__name__)
        logger.info("Pet Insurance Automation System initialized")
        
        return settings
        
    except Exception as e:
        print(f"Failed to initialize system: {e}")
        sys.exit(1)

def create_example_data():
    """Create example configuration and data files."""
    try:
        settings = get_settings()
        invoice_manager = InvoiceManager()
        
        # Create example claims file
        data_dir = settings.get_path('paths.data_file').parent
        example_file = data_dir / "example_claims.xlsx"
        
        invoice_manager.create_example_claims_file(str(example_file))
        
        print(f"Example data created at: {example_file}")
        print("Please customize the configuration and data files before running automation.")
        
    except Exception as e:
        print(f"Failed to create example data: {e}")
        sys.exit(1)

def run_claim_automation():
    """Run the main claim submission automation."""
    try:
        claim_submitter = ClaimSubmitter()
        claim_submitter.run_batch_submission()
        
    except KeyboardInterrupt:
        print("\nAutomation interrupted by user")
    except Exception as e:
        logger = logging.getLogger(__name__)
        logger.error(f"Automation failed: {e}")
        print(f"Automation failed: {e}")

def main():
    """Main entry point with command-line interface."""
    parser = argparse.ArgumentParser(
        description="Pet Insurance Claim Automation System",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py                    # Run claim submission automation
  python main.py --setup           # Create example configuration and data
  python main.py --chewy           # Run Chewy order processor
  python main.py --validate FILE   # Validate claims data file
        """
    )
    
    parser.add_argument(
        '--setup', action='store_true',
        help='Create example configuration and data files'
    )
    
    parser.add_argument(
        '--chewy', action='store_true',
        help='Run Chewy order processor (Streamlit app)'
    )
    
    parser.add_argument(
        '--validate', metavar='FILE',
        help='Validate a claims data file'
    )
    
    parser.add_argument(
        '--config', metavar='PATH',
        help='Path to configuration file (default: auto-detect)'
    )
    
    args = parser.parse_args()
    
    # Handle setup mode
    if args.setup:
        print("Setting up example configuration and data files...")
        setup_system()
        create_example_data()
        return
    
    # Handle Chewy processor
    if args.chewy:
        print("Starting Chewy order processor...")
        run_chewy_streamlit_app()
        return
    
    # Handle file validation
    if args.validate:
        setup_system()
        invoice_manager = InvoiceManager()
        
        try:
            df = invoice_manager.process_claims_file(args.validate)
            print(f"✅ Claims file validation passed: {len(df)} claims found")
            
        except Exception as e:
            print(f"❌ Claims file validation failed: {e}")
            sys.exit(1)
        
        return
    
    # Default: Run main automation
    print("Pet Insurance Claim Automation System")
    print("=" * 50)
    
    setup_system()
    run_claim_automation()

if __name__ == "__main__":
    main()