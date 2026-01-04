"""
XeLaTeX builder and publishing pipeline.
"""

import subprocess
import shutil
from pathlib import Path
from typing import Dict, Optional, List
import tempfile
import sys

from ..utils.errors import BuildError, PublishingError
from .document import PublishingDocument, DocumentMetadata
from .parser import MarkdownParser
from .converter import MarkdownConverter
from .template_engine import TemplateEngine


class XeLaTeXBuilder:
    """
    Build PDFs using XeLaTeX.
    
    Features:
    - Multi-pass compilation for references
    - Error handling and reporting
    - Intermediate file cleanup
    - Support for bibliography compilation
    """
    
    def __init__(self, config: Optional[Dict] = None):
        self.config = config or {}
        self.max_passes = self.config.get("max_passes", 3)
        self.cleanup = self.config.get("cleanup", True)
        self.xelatex_options = self.config.get("options", [])
        
    def compile(self, tex_file: Path, output_dir: Optional[Path] = None) -> Optional[Path]:
        """Compile LaTeX file to PDF"""
        
        if output_dir is None:
            output_dir = tex_file.parent
        
        # Ensure output directory exists
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # Build XeLaTeX command
        cmd = self._build_command(tex_file, output_dir)
        
        print(f"🛠 Compiling {tex_file.name}...")
        
        # Run compilation passes
        success = self._run_passes(cmd, output_dir)
        
        if not success:
            raise BuildError("Compilation failed")
        
        # Check for PDF output
        pdf_file = output_dir / tex_file.with_suffix(".pdf").name
        
        if pdf_file.exists():
            print(f"✅ PDF generated: {pdf_file}")
            
            # Cleanup intermediate files
            if self.cleanup:
                self._cleanup_intermediate(output_dir, tex_file.stem)
            
            return pdf_file
        else:
            raise BuildError("PDF file was not created")
    
    def _build_command(self, tex_file: Path, output_dir: Path) -> List[str]:
        """Build XeLaTeX command"""
        
        cmd = ["xelatex"]
        
        # Add options
        cmd.extend(self.xelatex_options)
        
        # Add standard options
        cmd.extend([
            "-interaction=nonstopmode",
            "-halt-on-error",
            "-file-line-error",
            "-synctex=1",
        ])
        
        # Output directory
        cmd.extend(["-output-directory", str(output_dir)])
        
        # Input file
        cmd.append(str(tex_file.absolute()))
        
        return cmd
    
    def _run_passes(self, cmd: List[str], work_dir: Path) -> bool:
        """Run multiple compilation passes"""
        
        for pass_num in range(1, self.max_passes + 1):
            print(f"  Pass {pass_num}/{self.max_passes}")
            
            try:
                result = subprocess.run(
                    cmd,
                    cwd=work_dir,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    timeout=300  # 5 minute timeout
                )
                
                # Check for errors
                if result.returncode != 0:
                    print(f"❌ Compilation error in pass {pass_num}:")
                    self._print_errors(result.stderr)
                    return False
                
                # Check if we need another pass
                if not self._needs_another_pass(result.stdout):
                    break
                    
            except subprocess.TimeoutExpired:
                print(f"❌ Compilation timed out after 5 minutes")
                return False
            except Exception as e:
                print(f"❌ Unexpected error: {e}")
                return False
        
        return True
    
    def _needs_another_pass(self, output: str) -> bool:
        """Check if another compilation pass is needed"""
        
        indicators = [
            "Rerun to get",
            "Label(s) may have changed",
            "Citation(s) may have changed",
            "No file .aux",
            "undefined citations",
            "undefined references",
        ]
        
        for indicator in indicators:
            if indicator in output:
                return True
        
        return False
    
    def _print_errors(self, stderr: str):
        """Print compilation errors in a readable format"""
        
        lines = stderr.split('\n')
        error_lines = []
        in_error = False
        
        for line in lines:
            if "!" in line:
                in_error = True
                error_lines.append("")
            
            if in_error:
                error_lines.append(line)
                
                if line.strip().endswith(".") or "l." in line:
                    in_error = False
        
        if error_lines:
            for line in error_lines:
                if line.strip():
                    print(f"    {line}")
        else:
            print("    (No detailed error information available)")
    
    def _cleanup_intermediate(self, directory: Path, stem: str):
        """Cleanup intermediate LaTeX files"""
        
        extensions = [
            ".aux", ".log", ".toc", ".lof", ".lot", ".out",
            ".synctex.gz", ".bbl", ".blg", ".bcf", ".run.xml",
            ".fdb_latexmk", ".fls", ".xdv",
        ]
        
        for ext in extensions:
            file = directory / f"{stem}{ext}"
            if file.exists():
                try:
                    file.unlink()
                except OSError:
                    pass  # Ignore deletion errors
        
        # Also clean up versioned files
        for file in directory.glob(f"{stem}*.aux"):
            try:
                file.unlink()
            except OSError:
                pass


class PublishingPipeline:
    """
    Complete publishing pipeline.
    
    Handles the entire process:
    1. Parse Markdown with LaTeX passthrough
    2. Convert to LaTeX
    3. Apply template
    4. Compile to PDF
    """
    
    def __init__(self, config: Optional[Dict] = None):
        self.config = config or {}
        
        # Initialize components
        self.parser = MarkdownParser(self.config.get("parser", {}))
        self.converter = MarkdownConverter(self.config.get("converter", {}))
        self.template_engine = TemplateEngine(
            self.config.get("templates", {}).get("directory")
        )
        self.builder = XeLaTeXBuilder(self.config.get("xelatex", {}))
    
    def publish(self, input_file: Path, output_dir: Path) -> Dict:
        """Publish a Markdown file to PDF"""
        
        try:
            # Read input file
            content = input_file.read_text(encoding="utf-8")
            
            # Parse Markdown
            metadata, blocks = self.parser.parse(content)
            
            # Convert to LaTeX
            document = self.converter.convert(metadata, blocks)
            
            # Determine template
            template_name = metadata.get("template") or self.config.get("template", "book")
            
            # Apply template
            latex_content = self.template_engine.render(document, template_name)
            
            # Create output directory
            output_dir.mkdir(parents=True, exist_ok=True)
            
            # Write LaTeX file
            tex_filename = input_file.stem + ".tex"
            tex_file = output_dir / tex_filename
            tex_file.write_text(latex_content, encoding="utf-8")
            
            # Compile to PDF if requested
            pdf_file = None
            if self.config.get("compile", True):
                pdf_file = self.builder.compile(tex_file, output_dir)
            
            return {
                "success": True,
                "tex_file": tex_file,
                "pdf_file": pdf_file,
                "latex_content": latex_content,
                "warnings": document.warnings,
                "errors": document.errors,
                "metadata": metadata,
            }
            
        except PublishingError as e:
            return {
                "success": False,
                "errors": [str(e)],
                "warnings": [],
            }
        except Exception as e:
            return {
                "success": False,
                "errors": [f"Unexpected error: {str(e)}"],
                "warnings": [],
            }