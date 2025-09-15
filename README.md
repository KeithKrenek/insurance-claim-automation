# Pet Insurance Claim Automation System

A comprehensive automation system for submitting pet insurance claims to Embrace Pet Insurance, with integrated invoice processing from Chewy and other providers.

## Features

- **Automated Claim Submission**: Streamlined submission of insurance claims through web automation
- **Computer Vision**: Template matching for reliable UI element detection
- **Invoice Processing**: Extract and process invoices from Chewy orders and other sources
- **OCR Capabilities**: Optical character recognition for invoice data extraction
- **Configurable**: Easy-to-customize configuration system
- **Data Validation**: Comprehensive validation of claim data before submission
- **Interactive Calibration**: One-time UI calibration for accurate automation
- **Batch Processing**: Handle multiple claims efficiently
- **Comprehensive Logging**: Detailed logging for debugging and monitoring

## Technology Stack

- **Python 3.8+**: Core programming language
- **PyAutoGUI**: GUI automation and screen interaction
- **OpenCV**: Computer vision and template matching
- **Pandas**: Data manipulation and Excel file processing
- **Streamlit**: Web interface for Chewy order processing
- **BeautifulSoup**: HTML parsing for web scraping
- **Tesseract OCR**: Text extraction from images and PDFs
- **PyYAML**: Configuration management
- **Requests**: HTTP requests for invoice downloads

## Installation

1. **Clone the repository**:
   ```bash
   git clone <repository-url>
   cd pet_insurance_automation
   ```

2. **Install Python dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Install Tesseract OCR** (for invoice text extraction):
   - **Windows**: Download from [GitHub releases](https://github.com/UB-Mannheim/tesseract/wiki)
   - **macOS**: `brew install tesseract`
   - **Linux**: `sudo apt-get install tesseract-ocr`

4. **Set up configuration**:
   ```bash
   python src/main.py --setup
   ```

## Quick Start

1. **Initialize the system** (first-time setup):
   ```bash
   python src/main.py --setup
   ```

2. **Configure your setup**:
   - Copy `config/config.yaml.example` to `config/config.yaml`
   - Update paths and pet information in the configuration
   - Add your template images to `config/templates/`

3. **Prepare your claims data**:
   - Use the generated `data/example_claims.xlsx` as a template
   - Fill in your actual claim information

4. **Run the automation**:
   ```bash
   python src/main.py
   ```

## Configuration

The system uses a YAML configuration file for easy customization:

```yaml
# Core paths
paths:
  data_file: "data/claims.xlsx"
  templates_dir: "config/templates"
  invoice_dir: "data/invoices"

# Automation timing
automation:
  load_pause: 5.0
  input_interval: 0.05

# Pet diagnosis mappings
pet_diagnoses:
  "Your Pet Name":
    - "Wellness"
    - "Joint pain"
    - "Diabetes"
    # ... more diagnoses
```

## Usage Examples

### Basic Claim Submission
```bash
# Run automated claim submission
python src/main.py

# Validate claims data before submission
python src/main.py --validate data/claims.xlsx
```

### Chewy Order Processing
```bash
# Launch Chewy order processor web interface
python src/main.py --chewy
```

### Custom Configuration
```bash
# Use custom configuration file
python src/main.py --config /path/to/custom/config.yaml
```

## Data Format

Claims data should be in Excel format with the following columns:

| Column | Description | Example |
|--------|-------------|---------|
| Provider | Veterinary provider name | "Sample Vet Clinic" |
| Date | Invoice date | "2024-01-15" |
| Amount | Invoice amount | 150.00 |
| Pet | Pet name (must match config) | "Your Pet Name" |
| Reason | Diagnosis/reason | "Wellness" |
| PDF | Path to invoice PDF | "invoices/invoice.pdf" |

## System Architecture

```
src/
├── main.py                    # Main entry point
├── config/
│   └── settings.py           # Configuration management
├── automation/
│   ├── claim_submitter.py    # Core automation logic
│   └── ui_automation.py      # UI interaction utilities
├── invoice_processing/
│   ├── invoice_manager.py    # Invoice file management
│   └── chewy_processor.py    # Chewy-specific processing
└── utils/
    ├── computer_vision.py    # CV and template matching
    └── calibration.py        # UI calibration utilities
```

## Key Components

### ClaimSubmitter
Orchestrates the entire claim submission process:
- Loads and validates claims data
- Manages UI calibration
- Handles browser automation
- Provides error recovery and retry logic

### ComputerVision
Robust template matching system:
- Automatic UI element detection
- Fallback threshold handling
- Screenshot analysis and comparison

### InvoiceManager
Comprehensive invoice processing:
- File validation and organization
- Data integrity checking
- Support for multiple file formats

### ChewyOrderProcessor
Specialized Chewy integration:
- Order history scraping
- Invoice PDF download
- OCR text extraction
- Claims data conversion

## Error Handling

The system includes comprehensive error handling:

- **Configuration Validation**: Ensures all required settings are present
- **Data Validation**: Validates claim data before processing
- **UI Calibration**: Verifies UI elements can be located
- **File Validation**: Confirms invoice files exist and are accessible
- **Network Handling**: Manages download failures and retries
- **User Intervention**: Allows manual review before final submission

## Security and Privacy

- **Local Processing**: All data processing happens locally
- **No Credentials Storage**: No login credentials are stored
- **Manual Review**: Final claim review required before submission
- **Sanitized Examples**: All example data is anonymized

## Troubleshooting

### Common Issues

1. **Template Matching Fails**:
   - Run calibration: `python src/main.py --setup`
   - Update template images in `config/templates/`
   - Adjust threshold values in configuration

2. **Configuration Errors**:
   - Verify `config/config.yaml` exists and is valid
   - Check file paths are correct for your system
   - Ensure all required sections are present

3. **Invoice Processing Fails**:
   - Verify Tesseract OCR is installed
   - Check PDF file permissions and formats
   - Review OCR region coordinates in configuration

### Debug Mode

Enable detailed logging by setting log level to DEBUG in configuration:

```yaml
logging:
  level: "DEBUG"
```

## Contributing

This project demonstrates professional software engineering practices:

- **Modular Architecture**: Clean separation of concerns
- **Configuration Management**: Externalized configuration
- **Error Handling**: Comprehensive exception handling
- **Logging**: Detailed logging throughout
- **Documentation**: Comprehensive documentation
- **Type Hints**: Full type annotation
- **Validation**: Input and data validation

## License

This project is for portfolio demonstration purposes. Please ensure compliance with Embrace Pet Insurance's terms of service before use.

## Technical Highlights

- **Computer Vision Pipeline**: Robust template matching with fallback mechanisms
- **UI Automation Framework**: Reliable web automation with retry logic
- **Data Processing Pipeline**: ETL pipeline for invoice and claims data
- **Configuration System**: Flexible YAML-based configuration
- **Streamlit Integration**: Modern web interface for order processing
- **OCR Integration**: Advanced text extraction from PDF invoices
- **Error Recovery**: Comprehensive error handling and recovery mechanisms