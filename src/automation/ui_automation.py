"""UI automation utilities for web interface interaction."""

import pyautogui
import time
import logging
from typing import Tuple, Optional
from ..config.settings import get_settings

logger = logging.getLogger(__name__)

# Configure pyautogui safety features
pyautogui.FAILSAFE = True

class UIAutomationError(Exception):
    """Raised when UI automation fails."""
    pass

class UIAutomator:
    """Handles UI automation operations."""
    
    def __init__(self):
        """Initialize UI automator with settings."""
        self.settings = get_settings()
        self.automation_settings = self.settings.automation_settings
        
        # Set pyautogui pause
        pyautogui.PAUSE = self.automation_settings.get('click_pause', 1.0)
    
    def click_at_coordinates(self, x: float, y: float, 
                           description: str = "",
                           pause: Optional[float] = None) -> None:
        """Click at specific screen coordinates.
        
        Args:
            x: X coordinate
            y: Y coordinate
            description: Description for logging
            pause: Custom pause duration (uses default if None)
        """
        if pause is None:
            pause = self.automation_settings.get('load_pause', 5.0)
        
        logger.info(f"Clicking at ({x:.1f}, {y:.1f}){' - ' + description if description else ''}")
        
        # Scroll to top to ensure consistent positioning
        pyautogui.hotkey('ctrl', 'home')
        
        try:
            pyautogui.moveTo(x, y)
            pyautogui.click()
            time.sleep(pause)
        except Exception as e:
            raise UIAutomationError(f"Failed to click at ({x}, {y}): {e}")
    
    def type_text(self, text: str, 
                  interval: Optional[float] = None,
                  tab_before: int = 0) -> None:
        """Type text with specified interval.
        
        Args:
            text: Text to type
            interval: Delay between keystrokes (uses default if None)
            tab_before: Number of tab presses before typing
        """
        if interval is None:
            interval = self.automation_settings.get('input_interval', 0.05)
        
        try:
            # Press tab keys if requested
            for _ in range(tab_before):
                pyautogui.press('tab')
                time.sleep(0.1)
            
            # Type the text
            pyautogui.write(str(text), interval=interval)
            logger.debug(f"Typed text: {text}")
            
        except Exception as e:
            raise UIAutomationError(f"Failed to type text '{text}': {e}")
    
    def press_key(self, key: str, count: int = 1) -> None:
        """Press a key multiple times.
        
        Args:
            key: Key name (e.g., 'tab', 'enter', 'down')
            count: Number of times to press the key
        """
        try:
            for _ in range(count):
                pyautogui.press(key)
                time.sleep(0.1)
            logger.debug(f"Pressed '{key}' {count} time(s)")
            
        except Exception as e:
            raise UIAutomationError(f"Failed to press key '{key}': {e}")
    
    def press_hotkey(self, *keys: str) -> None:
        """Press a hotkey combination.
        
        Args:
            keys: Keys to press simultaneously
        """
        try:
            pyautogui.hotkey(*keys)
            logger.debug(f"Pressed hotkey: {'+'.join(keys)}")
            
        except Exception as e:
            raise UIAutomationError(f"Failed to press hotkey {keys}: {e}")
    
    def select_dropdown_item(self, options_list: list, 
                           target_item: str) -> bool:
        """Select an item from a dropdown using keyboard navigation.
        
        Args:
            options_list: List of available options in order
            target_item: Item to select
            
        Returns:
            True if item was selected successfully
        """
        if target_item not in options_list:
            logger.warning(f"Item '{target_item}' not found in options: {options_list}")
            return False
        
        try:
            # Reset to first position
            self.press_key('down')
            self.press_key('up')
            
            # Navigate to target item
            position = options_list.index(target_item)
            self.press_key('down', position)
            
            # Select the item
            self.press_key('enter')
            time.sleep(0.5)
            
            logger.info(f"Selected dropdown item: '{target_item}'")
            return True
            
        except Exception as e:
            logger.error(f"Failed to select dropdown item '{target_item}': {e}")
            return False
    
    def wait_for_page_load(self, duration: Optional[float] = None) -> None:
        """Wait for a page to load.
        
        Args:
            duration: Wait duration (uses default if None)
        """
        if duration is None:
            duration = self.automation_settings.get('load_pause', 5.0)
        
        logger.debug(f"Waiting {duration} seconds for page load")
        time.sleep(duration)