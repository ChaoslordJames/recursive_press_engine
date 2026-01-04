"""
Tests for the Markdown parser.
"""

import pytest
from pathlib import Path
import sys

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from markdown_xelatex.core.parser import MarkdownParser, ParserState


class TestMarkdownParser:
    """Test cases for MarkdownParser"""
    
    def setup_method(self):
        """Setup test fixtures"""
        self.parser = MarkdownParser()
    
    def test_empty_document(self):
        """Test parsing empty document"""
        metadata, blocks = self.parser.parse("")
        assert metadata == {}
        assert blocks == []
    
    def test_frontmatter_parsing(self):
        """Test YAML frontmatter parsing"""
        content = """---
title: Test Document
author: John Doe
date: \\today
---

# Hello World"""
        
        metadata, blocks = self.parser.parse(content)
        
        assert metadata["title"] == "Test Document"
        assert metadata["author"] == "John Doe"
        assert metadata["date"] == "\\today"
        assert len(blocks) == 1
    
    def test_heading_parsing(self):
        """Test heading parsing"""
        content = """# Heading 1
## Heading 2
### Heading 3"""
        
        metadata, blocks = self.parser.parse(content)
        
        assert len(blocks) == 3
        assert blocks[0].type == "heading"
        assert blocks[0].level == 1
        assert blocks[0].content == "Heading 1"
    
    def test_latex_passthrough(self):
        """Test LaTeX passthrough"""
        content = """Some text

\\begin{equation}
E = mc^2
\\end{equation}

More text"""
        
        metadata, blocks = self.parser.parse(content)
        
        # Should have 3 blocks: paragraph, latex_env, paragraph
        assert len(blocks) == 3
        assert blocks[1].type == "latex_env"
        assert "\\begin{equation}" in blocks[1].content
        assert "E = mc^2" in blocks[1].content
        assert "\\end{equation}" in blocks[1].content
    
    def test_inline_latex_in_paragraph(self):
        """Test inline LaTeX in paragraphs"""
        content = "Some text with $E = mc^2$ equation."
        
        metadata, blocks = self.parser.parse(content)
        
        assert len(blocks) == 1
        assert blocks[0].type == "paragraph"
        assert "$E = mc^2$" in blocks[0].content
    
    def test_code_block_parsing(self):
        """Test code block parsing"""
        content = """```
def hello():
    print("Hello")
```"""
        
        metadata, blocks = self.parser.parse(content)
        
        assert len(blocks) == 1
        assert blocks[0].type == "code"
        assert blocks[0].attributes["language"] == ""
        assert 'print("Hello")' in blocks[0].content
    
    def test_language_specific_code_block(self):
        """Test code block with language specification"""
        content = """```python
def hello():
    print("Hello")
```"""
        
        metadata, blocks = self.parser.parse(content)
        
        assert blocks[0].attributes["language"] == "python"
    
    def test_table_parsing(self):
        """Test table parsing"""
        content = """| Header 1 | Header 2 |
|----------|----------|
| Cell 1   | Cell 2   |
| Cell 3   | Cell 4   |"""
        
        metadata, blocks = self.parser.parse(content)
        
        assert len(blocks) == 1
        assert blocks[0].type == "table"
        assert "Header 1" in blocks[0].content
        assert "Cell 3" in blocks[0].content
    
    def test_list_parsing(self):
        """Test list parsing"""
        content = """- Item 1
- Item 2
  - Subitem 1
  - Subitem 2
- Item 3"""
        
        metadata, blocks = self.parser.parse(content)
        
        assert len(blocks) == 1
        assert blocks[0].type == "list"
        assert "Item 1" in blocks[0].content
        assert "Subitem 2" in blocks[0].content
    
    def test_blockquote_parsing(self):
        """Test blockquote parsing"""
        content = """> This is a quote.
> It spans multiple lines.
>
> And has a blank line in between."""
        
        metadata, blocks = self.parser.parse(content)
        
        assert len(blocks) == 1
        assert blocks[0].type == "blockquote"
        assert "This is a quote" in blocks[0].content
    
    def test_mixed_content(self):
        """Test mixed Markdown and LaTeX content"""
        content = """# Introduction

This is a **bold** paragraph with $E = mc^2$.

\\begin{align}
x &= y + z \\\\
a &= b \\times c
\\end{align}

Another paragraph with \LaTeX\ command."""
        
        metadata, blocks = self.parser.parse(content)
        
        # Should have: heading, paragraph, latex_env, paragraph
        assert len(blocks) == 4
        assert blocks[0].type == "heading"
        assert blocks[1].type == "paragraph"
        assert blocks[2].type == "latex_env"
        assert blocks[3].type == "paragraph"
    
    def test_math_display(self):
        """Test display math parsing"""
        content = """Some text

$$
\int_{-\infty}^{\infty} e^{-x^2} dx = \sqrt{\pi}
$$

More text"""
        
        metadata, blocks = self.parser.parse(content)
        
        assert len(blocks) == 3
        assert blocks[1].type == "math_display"
        assert "\int_{-\infty}^{\infty}" in blocks[1].content
    
    def test_horizontal_rule(self):
        """Test horizontal rule parsing"""
        content = """Section 1

---

Section 2"""
        
        metadata, blocks = self.parser.parse(content)
        
        assert len(blocks) == 3
        assert blocks[1].type == "horizontal_rule"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])