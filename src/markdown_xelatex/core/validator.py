"""
Document validation for the publishing system.
"""

import re
from typing import List, Dict, Set
from .document import PublishingDocument


class DocumentValidator:
    """
    Validate documents for publishing.
    
    Checks for:
    - Undefined references
    - Unused labels
    - Missing bibliography entries
    - Common LaTeX errors
    - Markdown syntax issues
    """
    
    def __init__(self):
        self.warnings: List[str] = []
        self.errors: List[str] = []
    
    def validate(self, document: PublishingDocument) -> Dict:
        """Validate a document"""
        
        self.warnings = []
        self.errors = []
        
        # Run all validation checks
        self._check_references(document)
        self._check_labels(document)
        self._check_citations(document)
        self._check_latex_syntax(document)
        self._check_markdown_syntax(document)
        
        return {
            "is_valid": len(self.errors) == 0,
            "warnings": self.warnings,
            "errors": self.errors,
        }
    
    def _check_references(self, document: PublishingDocument):
        """Check for undefined references"""
        
        undefined = document.references - document.labels
        
        for ref in undefined:
            self.warnings.append(f"Undefined reference: \\ref{{{ref}}}")
    
    def _check_labels(self, document: PublishingDocument):
        """Check for unused labels"""
        
        unused = document.labels - document.references
        
        for label in unused:
            self.warnings.append(f"Unused label: \\label{{{label}}}")
    
    def _check_citations(self, document: PublishingDocument):
        """Check citations"""
        
        if document.metadata.bibliography and document.citations:
            # Check if bibliography file exists
            bib_file = Path(document.metadata.bibliography)
            if not bib_file.exists():
                self.warnings.append(
                    f"Bibliography file not found: {document.metadata.bibliography}"
                )
    
    def _check_latex_syntax(self, document: PublishingDocument):
        """Check for common LaTeX syntax issues"""
        
        for block in document.blocks:
            if block.type in ["latex", "latex_env"]:
                self._validate_latex_block(block.content)
    
    def _validate_latex_block(self, content: str):
        """Validate LaTeX syntax in a block"""
        
        lines = content.split('\n')
        
        # Check for unmatched braces
        brace_stack = []
        for i, line in enumerate(lines, 1):
            for j, char in enumerate(line):
                if char == '{':
                    brace_stack.append((i, j))
                elif char == '}':
                    if brace_stack:
                        brace_stack.pop()
                    else:
                        self.warnings.append(
                            f"Unmatched closing brace at line {i}, column {j}"
                        )
        
        if brace_stack:
            for line, col in brace_stack:
                self.warnings.append(
                    f"Unmatched opening brace at line {line}, column {col}"
                )
        
        # Check for common LaTeX errors
        error_patterns = [
            (r'\\textbf\{[^}]*$', "Unclosed \\textbf{}"),
            (r'\\textit\{[^}]*$', "Unclosed \\textit{}"),
            (r'\\cite\{[^}]*$', "Unclosed \\cite{}"),
            (r'\\ref\{[^}]*$', "Unclosed \\ref{}"),
            (r'\\label\{[^}]*$', "Unclosed \\label{}"),
            (r'\\begin\{[^}]*$', "Unclosed \\begin{}"),
            (r'\\end\{[^}]*$', "Unclosed \\end{}"),
        ]
        
        for pattern, message in error_patterns:
            if re.search(pattern, content, re.MULTILINE):
                self.warnings.append(message)
    
    def _check_markdown_syntax(self, document: PublishingDocument):
        """Check for Markdown syntax issues"""
        
        # This would check for common Markdown errors
        # For now, it's a placeholder for future enhancements
        pass