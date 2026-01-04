"""
Markdown to XeLaTeX Publisher

A professional publishing system that converts Markdown documents
with LaTeX passthrough to high-quality PDFs using XeLaTeX.
"""

__version__ = "1.0.0"
__author__ = "Your Name"
__email__ = "you@example.com"

from .core.document import PublishingDocument
from .core.parser import MarkdownParser
from .core.converter import MarkdownConverter
from .core.builder import XeLaTeXBuilder
from .core.template_engine import TemplateEngine

__all__ = [
    "PublishingDocument",
    "MarkdownParser",
    "MarkdownConverter",
    "XeLaTeXBuilder",
    "TemplateEngine",
]