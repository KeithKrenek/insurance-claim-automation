"""Calibration utilities for UI coordinate mapping."""

import json
import logging
import time
from pathlib import Path
from typing import Dict, Tuple, Optional
from pynput import keyboard, mouse

logger = logging.getLogger(__name__)

class CalibrationManager:
    """Manages UI coordinate calibration."""
    
    def __init__(self, calibration_file: Path):
        """Initialize calibration manager.
        
        Args:
            calibration_file: Path to calibration JSON file
        """
        self.calibration_file = Path(calibration_file)
        self._coordinates = self._load_calibration()
    
    def _load_calibration(self) -> Dict[str, Tuple[float, float]]:
        """Load calibration data from file.
        
        Returns:
            Dictionary mapping element names to coordinates
        """
        if not self.calibration_file.exists():
            logger.warning(f"Calibration file not found: {self.calibration_file}")
            return {}
        
        try:
            with open(self.calibration_file, 'r') as f:
                data = json.load(f)
            
            # Convert lists back to tuples
            coordinates = {name: tuple(coords) for name, coords in data.items()}
            logger.info(f"Loaded {len(coordinates)} calibration points")
            return coordinates
            
        except Exception as e:
            logger.error(f"Failed to load calibration: {e}")
            return {}
    
    def save_calibration(self) -> None:
        """Save calibration data to file."""
        try:
            # Ensure directory exists
            self.calibration_file.parent.mkdir(parents=True, exist_ok=True)
            
            # Convert tuples to lists for JSON serialization
            data = {name: list(coords) for name, coords in self._coordinates.items()}
            
            with open(self.calibration_file, 'w') as f:
                json.dump(data, f, indent=2)
            
            logger.info(f"Saved calibration to {self.calibration_file}")
            
        except Exception as e:
            logger.error(f"Failed to save calibration: {e}")
            raise
    
    def get_coordinates(self, element_name: str) -> Optional[Tuple[float, float]]:
        """Get coordinates for a UI element.
        
        Args:
            element_name: Name of the UI element
            
        Returns:
            Tuple of (x, y) coordinates or None if not found
        """
        return self._coordinates.get(element_name)
    
    def set_coordinates(self, element_name: str, x: float, y: float) -> None:
        """Set coordinates for a UI element.
        
        Args:
            element_name: Name of the UI element
            x: X coordinate
            y: Y coordinate
        """
        self._coordinates[element_name] = (x, y)
        logger.info(f"Set coordinates for '{element_name}': ({x}, {y})")
    
    def calibrate_element(self, element_name: str) -> Optional[Tuple[float, float]]:
        """Interactively calibrate a single UI element.
        
        Args:
            element_name: Name of the UI element to calibrate
            
        Returns:
            Tuple of (x, y) coordinates or None if cancelled
        """
        print(f"\nCalibrating '{element_name}':")
        print("1. Navigate to the page containing this element")
        print("2. Click on the element")
        print("3. Press 'q' to confirm, or 'Esc' to skip")
        
        # Use a class to store state
        class CalibrationState:
            def __init__(self):
                self.last_click = None
                self.confirmed = False
                self.cancelled = False
        
        state = CalibrationState()
        
        def on_click(x, y, button, pressed):
            if pressed and button == mouse.Button.left:
                state.last_click = (x, y)
                print(f"Clicked at: ({x}, {y})")
        
        def on_key_press(key):
            if key == keyboard.Key.esc:
                state.cancelled = True
                return False
            elif hasattr(key, 'char') and key.char == 'q':
                state.confirmed = True
                return False
        
        # Start listeners
        mouse_listener = mouse.Listener(on_click=on_click)
        mouse_listener.start()
        
        try:
            with keyboard.Listener(on_press=on_key_press) as key_listener:
                key_listener.join()
        finally:
            mouse_listener.stop()
        
        if state.cancelled:
            print("Calibration cancelled")
            return None
        
        if state.confirmed and state.last_click:
            x, y = state.last_click
            self.set_coordinates(element_name, x, y)
            return (x, y)
        
        print("No valid click registered")
        return None
    
    def run_full_calibration(self, elements: Dict[str, str]) -> bool:
        """Run full calibration for all required UI elements.
        
        Args:
            elements: Dictionary mapping element names to descriptions
            
        Returns:
            True if all elements were calibrated successfully
        """
        print("Starting UI calibration process...")
        print("This will help the automation locate UI elements accurately.")
        print("=" * 60)
        
        all_calibrated = True
        
        for element_name, description in elements.items():
            print(f"\nElement: {element_name}")
            print(f"Description: {description}")
            
            coords = self.calibrate_element(element_name)
            if coords is None:
                all_calibrated = False
                continue
        
        if all_calibrated:
            self.save_calibration()
            print("\nCalibration completed successfully!")
            print(f"Calibration data saved to: {self.calibration_file}")
        else:
            print("\nCalibration incomplete. Some elements were skipped.")
            response = input("Save partial calibration? (y/n): ")
            if response.lower() == 'y':
                self.save_calibration()
        
        return all_calibrated
    
    def is_calibrated(self, required_elements: list) -> bool:
        """Check if all required elements are calibrated.
        
        Args:
            required_elements: List of required element names
            
        Returns:
            True if all elements are calibrated
        """
        missing = [elem for elem in required_elements if elem not in self._coordinates]
        if missing:
            logger.warning(f"Missing calibration for elements: {missing}")
            return False
        return True