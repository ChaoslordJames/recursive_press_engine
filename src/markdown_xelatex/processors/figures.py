"""
Figure and image processor.
"""

import re
from pathlib import Path
from typing import List, Tuple, Optional


class FigureProcessor:
    """
    Process figures and images.
    
    Handles:
    - Markdown image syntax
    - LaTeX figure environments
    - Image file validation
    - Caption and label generation
    - Image sizing and placement
    """
    
    def __init__(self, image_dir: str = "."):
        self.image_dir = Path(image_dir)
        self.figure_counter = 0
        
    def process_markdown_image(self, text: str) -> str:
        """Process Markdown image syntax to LaTeX"""
        
        pattern = r'!\[([^\]]*)\]\(([^)]+)\)'
        
        def replace_image(match):
            alt_text = match.group(1)
            image_path = match.group(2)
            
            # Generate figure environment
            self.figure_counter += 1
            
            latex = f"""
\\begin{{figure}}[htbp]
\\centering
\\includegraphics[width=\\textwidth]{{{image_path}}}
\\caption{{{alt_text or ''}}}
\\label{{fig:{self.figure_counter}}}
\\end{{figure}}
"""
            return latex.strip()
        
        return re.sub(pattern, replace_image, text)
    
    def process_latex_figure(self, text: str) -> str:
        """Process and enhance LaTeX figure environments"""
        
        # Find figure environments
        figure_pattern = r'\\begin\{figure\}(?:\[[^\]]*\])?(.*?)\\end\{figure\}'
        
        def enhance_figure(match):
            figure_content = match.group(1).strip()
            
            # Ensure there's a caption
            if '\\caption' not in figure_content:
                self.figure_counter += 1
                
                # Split content into lines
                lines = figure_content.split('\n')
                enhanced_lines = []
                
                for line in lines:
                    if line.strip() and '\\includegraphics' in line:
                        enhanced_lines.append(line)
                        # Add caption after includegraphics
                        enhanced_lines.append(f'\\caption{{}}')
                        enhanced_lines.append(f'\\label{{fig:{self.figure_counter}}}')
                    else:
                        enhanced_lines.append(line)
                
                figure_content = '\n'.join(enhanced_lines)
            
            return f'\\begin{{figure}}[htbp]\n{figure_content}\n\\end{{figure}}'
        
        return re.sub(figure_pattern, enhance_figure, text, flags=re.DOTALL)
    
    def validate_images(self, text: str) -> List[Tuple[str, bool, str]]:
        """Validate that referenced image files exist"""
        
        results = []
        
        # Check Markdown images
        md_pattern = r'!\[[^\]]*\]\(([^)]+)\)'
        for match in re.finditer(md_pattern, text):
            image_path = match.group(1)
            full_path = self.image_dir / image_path
            
            if full_path.exists():
                results.append((image_path, True, ""))
            else:
                results.append((image_path, False, f"File not found: {full_path}"))
        
        # Check LaTeX includegraphics
        latex_pattern = r'\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}'
        for match in re.finditer(latex_pattern, text):
            image_path = match.group(1)
            full_path = self.image_dir / image_path
            
            if full_path.exists():
                results.append((image_path, True, ""))
            else:
                results.append((image_path, False, f"File not found: {full_path}"))
        
        return results
    
    def extract_figures(self, text: str) -> List[Tuple[str, int, int]]:
        """Extract all figures from text"""
        
        figures = []
        
        # Find figure environments
        figure_pattern = r'(\\begin\{figure\}(?:\[[^\]]*\])?.*?\\end\{figure\})'
        
        for match in re.finditer(figure_pattern, text, re.DOTALL):
            figure_content = match.group(1)
            start = match.start()
            end = match.end()
            figures.append((figure_content, start, end))
        
        # Find Markdown images (convert to simple figure info)
        md_pattern = r'(!\[[^\]]*\]\([^)]+\))'
        
        for match in re.finditer(md_pattern, text):
            image_markdown = match.group(1)
            start = match.start()
            end = match.end()
            figures.append((image_markdown, start, end))
        
        return sorted(figures, key=lambda x: x[1])