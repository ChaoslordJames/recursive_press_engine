"""
Tests for the XeLaTeX builder.
"""

import pytest
import tempfile
from pathlib import Path
import sys

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from markdown_xelatex.core.builder import XeLaTeXBuilder, PublishingPipeline
from markdown_xelatex.utils.errors import BuildError


class TestXeLaTeXBuilder:
    """Test cases for XeLaTeXBuilder"""
    
    def setup_method(self):
        """Setup test fixtures"""
        self.builder = XeLaTeXBuilder({
            "max_passes": 2,
            "cleanup": False,
            "options": ["-interaction=nonstopmode", "-halt-on-error"]
        })
    
    def test_build_command_generation(self):
        """Test XeLaTeX command generation"""
        with tempfile.TemporaryDirectory() as tmpdir:
            tex_file = Path(tmpdir) / "test.tex"
            tex_file.write_text("\\documentclass{article}\\begin{document}Test\\end{document}")
            
            cmd = self.builder._build_command(tex_file, Path(tmpdir))
            
            assert cmd[0] == "xelatex"
            assert "-interaction=nonstopmode" in cmd
            assert "-halt-on-error" in cmd
            assert str(tex_file.absolute()) in cmd
    
    def test_needs_another_pass_detection(self):
        """Test detection of need for another compilation pass"""
        
        # Test cases that need another pass
        rerun_output = "LaTeX Warning: Label(s) may have changed. Rerun to get cross-references right."
        assert self.builder._needs_another_pass(rerun_output) == True
        
        citation_output = "LaTeX Warning: Citation `xxx' on page yy undefined"
        assert self.builder._needs_another_pass(citation_output) == True
        
        no_aux_output = "No file test.aux."
        assert self.builder._needs_another_pass(no_aux_output) == True
        
        # Test case that doesn't need another pass
        clean_output = "Output written on test.pdf (1 page)."
        assert self.builder._needs_another_pass(clean_output) == False


class TestPublishingPipeline:
    """Test cases for PublishingPipeline"""
    
    def setup_method(self):
        """Setup test fixtures"""
        self.pipeline = PublishingPipeline({
            "compile": False,  # Don't actually compile in tests
            "templates": {
                "directory": None
            }
        })
    
    def test_basic_publishing(self):
        """Test basic publishing workflow"""
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create test markdown file
            md_file = Path(tmpdir) / "test.md"
            md_content = """---
title: Test Document
author: Test Author
---

# Hello World

This is a test document."""
            
            md_file.write_text(md_content)
            
            # Publish
            result = self.pipeline.publish(md_file, Path(tmpdir))
            
            assert result["success"] == True
            assert result["tex_file"].exists()
            assert result["tex_file"].name == "test.tex"
            
            # Check LaTeX content
            tex_content = result["tex_file"].read_text()
            assert "\\documentclass" in tex_content
            assert "Test Document" in tex_content
            assert "\\section{Hello World}" in tex_content
    
    def test_publishing_with_latex(self):
        """Test publishing with LaTeX passthrough"""
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create test markdown file with LaTeX
            md_file = Path(tmpdir) / "test.md"
            md_content = """---
title: Math Document
---

# Mathematics

Einstein's equation:

\\begin{equation}
E = mc^2
\\end{equation}

Inline math: $a^2 + b^2 = c^2$."""
            
            md_file.write_text(md_content)
            
            # Publish
            result = self.pipeline.publish(md_file, Path(tmpdir))
            
            assert result["success"] == True
            
            # Check LaTeX content
            tex_content = result["tex_file"].read_text()
            assert "\\begin{equation}" in tex_content
            assert "E = mc^2" in tex_content
            assert "$a^2 + b^2 = c^2$" in tex_content or "\\(a^2 + b^2 = c^2\\)" in tex_content
    
    def test_publishing_with_bibliography(self):
        """Test publishing with bibliography"""
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create test markdown file with citation
            md_file = Path(tmpdir) / "test.md"
            md_content = """---
title: Research Paper
bibliography: refs.bib
---

# Introduction

According to \\cite{einstein1905}, energy equals mass."""
            
            md_file.write_text(md_content)
            
            # Create dummy bibliography file
            bib_file = Path(tmpdir) / "refs.bib"
            bib_file.write_text("@article{einstein1905, title={Test}}")
            
            # Publish
            result = self.pipeline.publish(md_file, Path(tmpdir))
            
            assert result["success"] == True
            
            # Check LaTeX content includes bibliography
            tex_content = result["tex_file"].read_text()
            assert "\\bibliography{refs.bib}" in tex_content
            assert "\\cite{einstein1905}" in tex_content
    
    def test_publishing_with_images(self):
        """Test publishing with images"""
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create test markdown file with image
            md_file = Path(tmpdir) / "test.md"
            md_content = """---
title: Image Test
---

# Figure

![Test Image](image.png)"""
            
            md_file.write_text(md_content)
            
            # Create dummy image file
            img_file = Path(tmpdir) / "image.png"
            img_file.write_bytes(b"fake image data")
            
            # Publish
            result = self.pipeline.publish(md_file, Path(tmpdir))
            
            assert result["success"] == True
            
            # Check LaTeX content includes figure
            tex_content = result["tex_file"].read_text()
            assert "\\includegraphics" in tex_content
            assert "{image.png}" in tex_content
    
    def test_error_handling(self):
        """Test error handling in publishing pipeline"""
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create invalid markdown file (empty)
            md_file = Path(tmpdir) / "test.md"
            md_file.write_text("")
            
            # This should succeed even with empty file
            result = self.pipeline.publish(md_file, Path(tmpdir))
            
            # Empty file should still produce valid LaTeX
            assert result["success"] == True
            assert result["tex_file"].exists()
    
    def test_warning_generation(self):
        """Test warning generation"""
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create markdown file with undefined reference
            md_file = Path(tmpdir) / "test.md"
            md_content = """---
title: Test
---

See Section \\ref{sec:nonexistent}."""
            
            md_file.write_text(md_content)
            
            # Publish
            result = self.pipeline.publish(md_file, Path(tmpdir))
            
            assert result["success"] == True
            # Should have warning about undefined reference
            assert len(result["warnings"]) > 0
            assert any("undefined reference" in w.lower() for w in result["warnings"])


if __name__ == "__main__":
    pytest.main([__file__, "-v"])