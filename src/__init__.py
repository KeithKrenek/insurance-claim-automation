"""Pet Insurance Claim Automation System.

A comprehensive automation system for submitting pet insurance claims 
to Embrace Pet Insurance with integrated invoice processing.
"""

__version__ = "1.0.0"
__author__ = "Portfolio Developer"
__description__ = "Automated pet insurance claim submission system"

# Import main components for easy access
from .automation.claim_submitter import ClaimSubmitter
from .config.settings import get_settings
from .invoice_processing.invoice_manager import InvoiceManager
from .invoice_processing.chewy_processor import ChewyOrderProcessor

__all__ = [
    "ClaimSubmitter",
    "get_settings", 
    "InvoiceManager",
    "ChewyOrderProcessor"
]

# ====================================
