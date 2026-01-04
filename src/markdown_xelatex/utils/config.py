"""
Configuration management utilities.
"""

import yaml
import json
from pathlib import Path
from typing import Dict, Any, Optional
import os


def load_config(config_file: Optional[str] = None) -> Dict[str, Any]:
    """
    Load configuration from file or defaults.
    
    Args:
        config_file: Path to configuration file
        
    Returns:
        Configuration dictionary
    """
    
    # Default configuration
    default_config = {
        "general": {
            "compile": True,
            "cleanup": True,
            "max_warnings": 50,
            "encoding": "utf-8",
        },
        "xelatex": {
            "engine": "xelatex",
            "max_passes": 3,
            "options": [
                "-shell-escape",
                "-8bit",
                "-interaction=nonstopmode",
                "-halt-on-error",
                "-file-line-error",
            ],
        },
        "templates": {
            "default": "book",
            "directory": "templates",
        },
        "document": {
            "class": "book",
            "font_size": "12pt",
            "paper_size": "a4paper",
            "main_font": "Libertinus Serif",
            "language": "english",
        },
        "parser": {
            "preserve_whitespace": False,
            "smart_quotes": True,
            "math_engine": "latex",
            "table_engine": "booktabs",
        },
        "output": {
            "directory": "./build",
            "keep_intermediate": False,
            "create_log": True,
            "verbose": False,
        },
    }
    
    # Try to load from file
    if config_file:
        config_path = Path(config_file)
        
        if config_path.exists():
            try:
                with open(config_path, 'r', encoding='utf-8') as f:
                    file_config = yaml.safe_load(f) or {}
                
                # Merge with defaults
                return merge_configs(default_config, file_config)
                
            except yaml.YAMLError as e:
                print(f"Warning: Error parsing config file: {e}")
                print("Using default configuration.")
    
    return default_config


def save_config(config: Dict[str, Any], config_file: str) -> bool:
    """
    Save configuration to file.
    
    Args:
        config: Configuration dictionary
        config_file: Path to save configuration
        
    Returns:
        True if successful, False otherwise
    """
    
    try:
        config_path = Path(config_file)
        config_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(config_path, 'w', encoding='utf-8') as f:
            yaml.dump(config, f, default_flow_style=False, indent=2)
        
        return True
        
    except Exception as e:
        print(f"Error saving config: {e}")
        return False


def merge_configs(default: Dict[str, Any], 
                 override: Dict[str, Any]) -> Dict[str, Any]:
    """
    Recursively merge two configuration dictionaries.
    
    Args:
        default: Default configuration
        override: Override configuration
        
    Returns:
        Merged configuration
    """
    
    result = default.copy()
    
    for key, value in override.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = merge_configs(result[key], value)
        else:
            result[key] = value
    
    return result


def get_user_config_dir() -> Path:
    """
    Get user configuration directory.
    
    Returns:
        Path to user configuration directory
    """
    
    # Platform-specific configuration directories
    if os.name == 'nt':  # Windows
        base_dir = Path(os.environ.get('APPDATA', Path.home() / 'AppData' / 'Roaming'))
    elif os.name == 'posix':  # Linux/macOS
        base_dir = Path.home() / '.config'
    else:
        base_dir = Path.home()
    
    config_dir = base_dir / 'markdown-xelatex'
    config_dir.mkdir(parents=True, exist_ok=True)
    
    return config_dir


def load_user_config() -> Dict[str, Any]:
    """
    Load user configuration from default location.
    
    Returns:
        User configuration dictionary
    """
    
    config_dir = get_user_config_dir()
    config_file = config_dir / 'config.yaml'
    
    if config_file.exists():
        return load_config(str(config_file))
    
    return {}


def save_user_config(config: Dict[str, Any]) -> bool:
    """
    Save user configuration to default location.
    
    Args:
        config: Configuration dictionary
        
    Returns:
        True if successful, False otherwise
    """
    
    config_dir = get_user_config_dir()
    config_file = config_dir / 'config.yaml'
    
    return save_config(config, str(config_file))


def generate_config_schema() -> Dict[str, Any]:
    """
    Generate JSON schema for configuration validation.
    
    Returns:
        JSON schema dictionary
    """
    
    schema = {
        "$schema": "http://json-schema.org/draft-07/schema#",
        "title": "Markdown to XeLaTeX Publisher Configuration",
        "type": "object",
        "properties": {
            "general": {
                "type": "object",
                "properties": {
                    "compile": {"type": "boolean"},
                    "cleanup": {"type": "boolean"},
                    "max_warnings": {"type": "integer", "minimum": 0},
                    "encoding": {"type": "string"},
                },
            },
            "xelatex": {
                "type": "object",
                "properties": {
                    "engine": {"type": "string"},
                    "max_passes": {"type": "integer", "minimum": 1},
                    "options": {
                        "type": "array",
                        "items": {"type": "string"},
                    },
                },
            },
            "templates": {
                "type": "object",
                "properties": {
                    "default": {"type": "string"},
                    "directory": {"type": "string"},
                },
            },
        },
        "additionalProperties": True,
    }
    
    return schema