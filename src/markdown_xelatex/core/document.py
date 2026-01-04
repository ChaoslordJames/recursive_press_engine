"""
Document model for the publishing system.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Set
from pathlib import Path
import datetime


@dataclass
class DocumentMetadata:
    """Document metadata from YAML frontmatter"""
    
    title: Optional[str] = None
    author: Optional[str] = None
    date: Optional[str] = None
    abstract: Optional[str] = None
    keywords: List[str] = field(default_factory=list)
    template: str = "book"
    bibliography: Optional[str] = None
    document_class: str = "book"
    font_size: str = "12pt"
    paper_size: str = "a4paper"
    main_font: Optional[str] = None
    language: Optional[str] = None
    custom: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ContentBlock:
    """A block of content in the document"""
    
    type: str  # 'paragraph', 'heading', 'list', 'code', 'latex', 'table', 'math'
    content: str
    level: int = 0  # For headings and lists
    attributes: Dict[str, Any] = field(default_factory=dict)
    raw_content: Optional[str] = None  # Original content before processing


@dataclass
class PublishingDocument:
    """Complete document model"""
    
    # Metadata
    metadata: DocumentMetadata = field(default_factory=DocumentMetadata)
    
    # Content
    blocks: List[ContentBlock] = field(default_factory=list)
    raw_content: str = ""
    
    # Processing state
    latex_packages: Set[str] = field(default_factory=set)
    custom_commands: Set[str] = field(default_factory=set)
    labels: Set[str] = field(default_factory=set)
    references: Set[str] = field(default_factory=set)
    citations: Set[str] = field(default_factory=set)
    
    # Output configuration
    output_dir: Path = field(default_factory=lambda: Path("build"))
    compile_pdf: bool = True
    warnings: List[str] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)
    
    def add_block(self, block: ContentBlock):
        """Add a content block to the document"""
        self.blocks.append(block)
    
    def add_warning(self, warning: str):
        """Add a warning message"""
        self.warnings.append(warning)
    
    def add_error(self, error: str):
        """Add an error message"""
        self.errors.append(error)
    
    def get_latex_packages(self) -> List[str]:
        """Get sorted list of LaTeX packages"""
        return sorted(self.latex_packages)
    
    def has_errors(self) -> bool:
        """Check if document has errors"""
        return len(self.errors) > 0
    
    def has_warnings(self) -> bool:
        """Check if document has warnings"""
        return len(self.warnings) > 0
    
    def validate(self) -> bool:
        """Basic document validation"""
        if not self.blocks:
            self.add_warning("Document is empty")
        
        # Check for undefined references
        undefined_refs = self.references - self.labels
        if undefined_refs:
            for ref in undefined_refs:
                self.add_warning(f"Undefined reference: {ref}")
        
        # Check for unused labels
        unused_labels = self.labels - self.references
        if unused_labels:
            for label in unused_labels:
                self.add_warning(f"Unused label: {label}")
        
        return not self.has_errors()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert document to dictionary for templating"""
        return {
            "title": self.metadata.title or "Untitled Document",
            "author": self.metadata.author or "Anonymous",
            "date": self.metadata.date or r"\today",
            "abstract": self.metadata.abstract or "",
            "keywords": ", ".join(self.metadata.keywords),
            "bibliography": self.metadata.bibliography,
            "document_class": self.metadata.document_class,
            "font_size": self.metadata.font_size,
            "paper_size": self.metadata.paper_size,
            "main_font": self.metadata.main_font,
            "language": self.metadata.language or "english",
            "packages": self.get_latex_packages(),
            "custom": self.metadata.custom,
            "has_abstract": bool(self.metadata.abstract),
            "has_bibliography": bool(self.metadata.bibliography),
            "has_keywords": bool(self.metadata.keywords),
            "generated_date": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }