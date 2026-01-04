"""
Processors for specialized content types.
"""

from .math import MathProcessor
from .citations import CitationProcessor
from .tables import TableProcessor
from .figures import FigureProcessor
from .crossref import CrossReferenceProcessor

__all__ = [
    "MathProcessor",
    "CitationProcessor",
    "TableProcessor",
    "FigureProcessor",
    "CrossReferenceProcessor",
]