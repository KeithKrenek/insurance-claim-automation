"""Computer vision utilities for UI element detection."""

import cv2
import numpy as np
import pyautogui
import logging
import time
from pathlib import Path
from typing import Tuple, Optional

logger = logging.getLogger(__name__)

class TemplateMatchingError(Exception):
    """Raised when template matching fails."""
    pass

class ComputerVision:
    """Handles computer vision operations for UI automation."""
    
    def __init__(self, templates_dir: Path, default_threshold: float = 0.7):
        """Initialize computer vision handler.
        
        Args:
            templates_dir: Directory containing template images
            default_threshold: Default matching threshold
        """
        self.templates_dir = Path(templates_dir)
        self.default_threshold = default_threshold
    
    def take_screenshot(self) -> np.ndarray:
        """Take a screenshot and convert to OpenCV format.
        
        Returns:
            Screenshot as grayscale numpy array
        """
        screenshot = pyautogui.screenshot()
        screenshot_np = cv2.cvtColor(np.array(screenshot), cv2.COLOR_RGB2GRAY)
        return screenshot_np
    
    def load_template(self, template_name: str) -> np.ndarray:
        """Load a template image.
        
        Args:
            template_name: Name of template file
            
        Returns:
            Template image as grayscale numpy array
            
        Raises:
            FileNotFoundError: If template file doesn't exist
        """
        template_path = self.templates_dir / template_name
        if not template_path.exists():
            raise FileNotFoundError(f"Template not found: {template_path}")
        
        template = cv2.imread(str(template_path), cv2.IMREAD_GRAYSCALE)
        if template is None:
            raise FileNotFoundError(f"Could not load template: {template_path}")
        
        return template
    
    def find_template_center(self, template_name: str, 
                           threshold: Optional[float] = None,
                           screenshot: Optional[np.ndarray] = None) -> Tuple[float, float, float]:
        """Find the center coordinates of a template match.
        
        Args:
            template_name: Name of template file
            threshold: Matching threshold (uses default if None)
            screenshot: Screenshot to search in (takes new one if None)
            
        Returns:
            Tuple of (center_x, center_y, match_score)
            
        Raises:
            TemplateMatchingError: If template matching fails
        """
        if threshold is None:
            threshold = self.default_threshold
        
        if screenshot is None:
            screenshot = self.take_screenshot()
        
        template = self.load_template(template_name)
        h, w = template.shape
        
        # Perform template matching
        result = cv2.matchTemplate(screenshot, template, cv2.TM_CCOEFF_NORMED)
        min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(result)
        
        if max_val < threshold:
            raise TemplateMatchingError(
                f"Template '{template_name}' not found. "
                f"Best match score: {max_val:.3f}, threshold: {threshold}"
            )
        
        # Calculate center coordinates
        center_x = max_loc[0] + w / 2
        center_y = max_loc[1] + h / 2
        
        logger.info(f"Found template '{template_name}' at ({center_x:.1f}, {center_y:.1f}) "
                   f"with score {max_val:.3f}")
        
        return center_x, center_y, max_val
    
    def wait_for_template(self, template_name: str,
                         threshold: Optional[float] = None,
                         timeout: int = 10) -> Tuple[float, float, float]:
        """Wait for a template to appear on screen.
        
        Args:
            template_name: Name of template file
            threshold: Matching threshold
            timeout: Maximum time to wait in seconds
            
        Returns:
            Tuple of (center_x, center_y, match_score)
            
        Raises:
            TemplateMatchingError: If template doesn't appear within timeout
        """
        if threshold is None:
            threshold = self.default_threshold
        
        start_time = time.time()
        last_exception = None
        
        while time.time() - start_time < timeout:
            try:
                return self.find_template_center(template_name, threshold)
            except TemplateMatchingError as e:
                last_exception = e
                time.sleep(0.5)
        
        raise TemplateMatchingError(
            f"Template '{template_name}' not found within {timeout} seconds. "
            f"Last error: {last_exception}"
        )
    
    def verify_template_exists(self, template_name: str,
                             threshold: Optional[float] = None,
                             timeout: int = 10) -> bool:
        """Check if a template exists on screen without raising exceptions.
        
        Args:
            template_name: Name of template file
            threshold: Matching threshold
            timeout: Maximum time to wait in seconds
            
        Returns:
            True if template is found, False otherwise
        """
        try:
            self.wait_for_template(template_name, threshold, timeout)
            return True
        except TemplateMatchingError:
            return False