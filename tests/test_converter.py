"""
Tests for the Markdown to LaTeX converter.
"""

import pytest
from pathlib import Path
import sys

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from markdown_xelatex.core.parser import MarkdownParser
from markdown_xelatex.core.converter import MarkdownConverter
from markdown_xelatex.core.document import ContentBlock


class TestMarkdownConverter:
    """Test cases for MarkdownConverter"""
    
    def setup_method(self):
        """Setup test fixtures"""
        self.parser = MarkdownParser()
        self.converter = MarkdownConverter()
    
    def test_basic_conversion(self):
        """Test basic Markdown to LaTeX conversion"""
        content = """# Heading 1

This is a paragraph with **bold** and *italic* text.

- List item 1
- List item 2"""
        
        metadata, blocks = self.parser.parse(content)
        document = self.converter.convert(metadata, blocks)
        
        assert document.metadata.title is None
        assert len(document.blocks) > 0
    
    def test_metadata_conversion(self):
        """Test metadata conversion"""
        content = """---
title: Test Document
author: Jane Doe
date: 2023-01-01
---

# Content"""
        
        metadata, blocks = self.parser.parse(content)
        document = self.converter.convert(metadata, blocks)
        
        assert document.metadata.title == "Test Document"
        assert document.metadata.author == "Jane Doe"
        assert document.metadata.date == "2023-01-01"
    
    def test_heading_conversion(self):
        """Test heading level conversion"""
        content = """# Chapter
## Section
### Subsection"""
        
        metadata, blocks = self.parser.parse(content)
        document = self.converter.convert(metadata, blocks)
        
        # Should create LaTeX heading commands
        assert any("\\chapter" in block.content for block in document.blocks)
        assert any("\\section" in block.content for block in document.blocks)
        assert any("\\subsection" in block.content for block in document.blocks)
    
    def test_bold_italic_conversion(self):
        """Test bold and italic text conversion"""
        content = "**bold** and *italic*"
        
        metadata, blocks = self.parser.parse(content)
        document = self.converter.convert(metadata, blocks)
        
        latex_content = " ".join(block.content for block in document.blocks)
        assert "\\textbf{bold}" in latex_content
        assert "\\textit{italic}" in latex_content
    
    def test_latex_passthrough(self):
        """Test LaTeX passthrough in converter"""
        content = """Some text

\\begin{equation}
E = mc^2
\\end{equation}

More text"""
        
        metadata, blocks = self.parser.parse(content)
        document = self.converter.convert(metadata, blocks)
        
        # LaTeX environment should be passed through unchanged
        latex_blocks = [b for b in document.blocks if b.type == "latex"]
        assert len(latex_blocks) == 1
        assert "\\begin{equation}" in latex_blocks[0].content
        assert "E = mc^2" in latex_blocks[0].content
        assert "\\end{equation}" in latex_blocks[0].content
    
    def test_code_block_conversion(self):
        """Test code block conversion"""
        content = """```
print("Hello, World!")
```"""
        
        metadata, blocks = self.parser.parse(content)
        document = self.converter.convert(metadata, blocks)
        
        # Should add listings package
        assert "listings" in document.latex_packages
        
        # Should create LaTeX code block
        latex_content = " ".join(block.content for block in document.blocks)
        assert "\\begin{lstlisting}" in latex_content or "lstlisting" in latex_content
    
    def test_table_conversion(self):
        """Test table conversion"""
        content = """| Name | Age |
|------|-----|
| John | 25  |
| Jane | 30  |"""
        
        metadata, blocks = self.parser.parse(content)
        document = self.converter.convert(metadata, blocks)
        
        # Should add booktabs package
        assert "booktabs" in document.latex_packages
        
        # Should create LaTeX table
        latex_content = " ".join(block.content for block in document.blocks)
        assert "\\begin{table}" in latex_content
        assert "\\begin{tabular}" in latex_content
        assert "John" in latex_content
    
    def test_inline_math_conversion(self):
        """Test inline math conversion"""
        content = "The equation $E = mc^2$ is famous."
        
        metadata, blocks = self.parser.parse(content)
        document = self.converter.convert(metadata, blocks)
        
        # Inline math should be preserved
        latex_content = " ".join(block.content for block in document.blocks)
        assert "$E = mc^2$" in latex_content or "\\(E = mc^2\\)" in latex_content
    
    def test_display_math_conversion(self):
        """Test display math conversion"""
        content = """Some text

$$
\int_{-\infty}^{\infty} e^{-x^2} dx = \sqrt{\pi}
$$

More text"""
        
        metadata, blocks = self.parser.parse(content)
        document = self.converter.convert(metadata, blocks)
        
        # Display math should be passed through
        latex_content = " ".join(block.content for block in document.blocks)
        assert "$$" in latex_content or "\\[" in latex_content
        assert "\int_{-\infty}^{\infty}" in latex_content
    
    def test_link_conversion(self):
        """Test link conversion"""
        content = "[OpenAI](https://openai.com)"
        
        metadata, blocks = self.parser.parse(content)
        document = self.converter.convert(metadata, blocks)
        
        latex_content = " ".join(block.content for block in document.blocks)
        assert "\\href{https://openai.com}{OpenAI}" in latex_content
    
    def test_extract_latex_packages(self):
        """Test LaTeX package extraction"""
        content = """\\usepackage{amsmath}
\\usepackage[utf8]{inputenc}

Some text with \\newcommand{\\hello}{Hello}."""
        
        metadata, blocks = self.parser.parse(content)
        document = self.converter.convert(metadata, blocks)
        
        assert "amsmath" in document.latex_packages
        assert "inputenc" in document.latex_packages
        assert "\\hello" in document.custom_commands
    
    def test_label_reference_extraction(self):
        """Test label and reference extraction"""
        content = """\\label{sec:intro}
Some text.
See Section \\ref{sec:method}."""
        
        metadata, blocks = self.parser.parse(content)
        document = self.converter.convert(metadata, blocks)
        
        assert "sec:intro" in document.labels
        assert "sec:method" in document.references
    
    def test_citation_extraction(self):
        """Test citation extraction"""
        content = "According to \\cite{einstein1905}, energy equals mass."
        
        metadata, blocks = self.parser.parse(content)
        document = self.converter.convert(metadata, blocks)
        
        assert "einstein1905" in document.citations


if __name__ == "__main__":
    pytest.main([__file__, "-v"])