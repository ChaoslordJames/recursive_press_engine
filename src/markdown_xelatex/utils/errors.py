"""
Custom exception classes for the publishing system.
"""


class PublishingError(Exception):
    """Base exception for publishing errors."""
    pass


class BuildError(PublishingError):
    """Exception raised during PDF build process."""
    pass


class TemplateError(PublishingError):
    """Exception raised during template processing."""
    pass


class ParseError(PublishingError):
    """Exception raised during Markdown parsing."""
    pass


class ConversionError(PublishingError):
    """Exception raised during Markdown to LaTeX conversion."""
    pass


class ValidationError(PublishingError):
    """Exception raised during document validation."""
    pass


class ConfigurationError(PublishingError):
    """Exception raised for configuration errors."""
    pass


class FileNotFoundError(PublishingError):
    """Exception raised when required files are not found."""
    pass


class LaTeXError(PublishingError):
    """Exception raised for LaTeX-specific errors."""
    
    def __init__(self, message: str, latex_output: str = "", 
                 latex_error: str = ""):
        super().__init__(message)
        self.latex_output = latex_output
        self.latex_error = latex_error
    
    def __str__(self) -> str:
        base_message = super().__str__()
        
        if self.latex_error:
            return f"{base_message}\nLaTeX error: {self.latex_error}"
        elif self.latex_output:
            # Extract error lines from output
            error_lines = []
            lines = self.latex_output.split('\n')
            
            for i, line in enumerate(lines):
                if '!' in line:
                    error_lines.append(line)
                    # Add context lines
                    for j in range(max(0, i-2), min(len(lines), i+3)):
                        if j != i:
                            error_lines.append(f"  {lines[j]}")
            
            if error_lines:
                return f"{base_message}\nLaTeX output:\n" + "\n".join(error_lines)
        
        return base_message


class CitationError(PublishingError):
    """Exception raised for bibliography/citation errors."""
    pass


class MathError(PublishingError):
    """Exception raised for math expression errors."""
    pass


def handle_error(error: Exception, verbose: bool = False) -> str:
    """
    Format an error message for display.
    
    Args:
        error: The exception to format
        verbose: Whether to include full traceback
        
    Returns:
        Formatted error message
    """
    
    if verbose:
        import traceback
        return traceback.format_exc()
    
    # Custom formatting for known error types
    if isinstance(error, LaTeXError):
        return str(error)
    elif isinstance(error, FileNotFoundError):
        return f"File not found: {str(error)}"
    elif isinstance(error, ConfigurationError):
        return f"Configuration error: {str(error)}"
    else:
        return f"Error: {str(error)}"


def format_warning(message: str, context: str = "") -> str:
    """
    Format a warning message.
    
    Args:
        message: Warning message
        context: Additional context
        
    Returns:
        Formatted warning
    """
    
    if context:
        return f"Warning: {message} (context: {context})"
    else:
        return f"Warning: {message}"