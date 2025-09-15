"""Configuration management for the pet insurance automation system."""

import os
import yaml
import logging
from pathlib import Path
from typing import Dict, Any, Optional

class ConfigurationError(Exception):
    """Raised when there's an issue with configuration."""
    pass

class Settings:
    """Manages application configuration from YAML files."""
    
    def __init__(self, config_path: Optional[str] = None):
        """Initialize settings from configuration file.
        
        Args:
            config_path: Path to configuration file. If None, uses default location.
        """
        if config_path is None:
            config_path = self._find_config_file()
        
        self.config_path = Path(config_path)
        self._config = self._load_config()
        self._validate_config()
    
    def _find_config_file(self) -> str:
        """Find the configuration file in standard locations."""
        possible_paths = [
            "config/config.yaml",
            "config.yaml",
            os.path.expanduser("~/.pet_insurance_automation/config.yaml")
        ]
        
        for path in possible_paths:
            if os.path.exists(path):
                return path
        
        raise ConfigurationError(
            f"Configuration file not found. Tried: {possible_paths}. "
            "Please copy config.yaml.example to config.yaml and customize."
        )
    
    def _load_config(self) -> Dict[str, Any]:
        """Load configuration from YAML file."""
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f)
        except Exception as e:
            raise ConfigurationError(f"Failed to load config file {self.config_path}: {e}")
    
    def _validate_config(self) -> None:
        """Validate that required configuration sections exist."""
        required_sections = ['paths', 'automation', 'cv_settings', 'pet_diagnoses']
        missing = [section for section in required_sections if section not in self._config]
        
        if missing:
            raise ConfigurationError(f"Missing required configuration sections: {missing}")
    
    def get(self, key: str, default: Any = None) -> Any:
        """Get configuration value using dot notation.
        
        Args:
            key: Configuration key (e.g., 'paths.data_file')
            default: Default value if key not found
            
        Returns:
            Configuration value
        """
        keys = key.split('.')
        value = self._config
        
        try:
            for k in keys:
                value = value[k]
            return value
        except (KeyError, TypeError):
            return default
    
    def get_path(self, key: str) -> Path:
        """Get a path configuration value as a Path object.
        
        Args:
            key: Configuration key for a path
            
        Returns:
            Path object
        """
        path_str = self.get(key)
        if path_str is None:
            raise ConfigurationError(f"Path configuration '{key}' not found")
        
        path = Path(path_str)
        if not path.is_absolute():
            # Make relative paths relative to config file directory
            path = self.config_path.parent / path
        
        return path
    
    def ensure_directories(self) -> None:
        """Create necessary directories if they don't exist."""
        directories = [
            self.get_path('paths.invoice_dir'),
            self.get_path('paths.log_dir'),
            self.get_path('paths.templates_dir'),
        ]
        
        for directory in directories:
            directory.mkdir(parents=True, exist_ok=True)
    
    @property
    def pet_diagnoses(self) -> Dict[str, list]:
        """Get pet diagnosis mappings."""
        return self.get('pet_diagnoses', {})
    
    @property
    def automation_settings(self) -> Dict[str, Any]:
        """Get automation settings."""
        return self.get('automation', {})
    
    @property
    def cv_settings(self) -> Dict[str, Any]:
        """Get computer vision settings."""
        return self.get('cv_settings', {})

# Global settings instance
_settings = None

def get_settings() -> Settings:
    """Get the global settings instance."""
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings

def configure_logging() -> None:
    """Configure logging based on settings."""
    settings = get_settings()
    
    log_level = getattr(logging, settings.get('logging.level', 'INFO').upper())
    log_format = settings.get('logging.format', 
                             '%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    
    handlers = [logging.StreamHandler()]
    
    if settings.get('logging.file_logging', True):
        log_dir = settings.get_path('paths.log_dir')
        log_dir.mkdir(exist_ok=True)
        log_file = log_dir / 'automation.log'
        handlers.append(logging.FileHandler(log_file))
    
    logging.basicConfig(
        level=log_level,
        format=log_format,
        handlers=handlers,
        force=True
    )