"""
Math expression processor.
"""

import re
from typing import List, Tuple


class MathProcessor:
    """
    Process mathematical expressions.
    
    Handles:
    - Inline math ($...$)
    - Display math ($$...$$)
    - LaTeX math environments
    - Equation numbering
    - Math symbol substitution
    """
    
    def __init__(self):
        self.equation_counter = 0
        self.math_environments = {
            "equation", "align", "gather", "multline", "split",
            "eqnarray", "alignat", "flalign",
        }
    
    def process(self, text: str) -> str:
        """Process math expressions in text"""
        
        # Handle display math
        text = self._process_display_math(text)
        
        # Handle inline math
        text = self._process_inline_math(text)
        
        # Handle math environments
        text = self._process_math_environments(text)
        
        return text
    
    def _process_display_math(self, text: str) -> str:
        """Process display math ($$...$$)"""
        
        # Convert $$...$$ to \[...\]
        pattern = r'\$\$(.+?)\$\$'
        
        def replace_display(match):
            math_content = match.group(1).strip()
            self.equation_counter += 1
            
            # Check if equation should be numbered
            if math_content.endswith(r'\nonumber'):
                math_content = math_content[:-8].strip()
                return f'\\[\n{math_content}\n\\]'
            else:
                return f'\\begin{{equation}}\n{math_content}\n\\end{{equation}}'
        
        return re.sub(pattern, replace_display, text, flags=re.DOTALL)
    
    def _process_inline_math(self, text: str) -> str:
        """Process inline math ($...$)"""
        
        # Convert $...$ to \(...\)
        # But be careful not to match $$...$$
        pattern = r'(?<!\$)\$(?!\$)(.+?)(?<!\$)\$(?!\$)'
        
        def replace_inline(match):
            math_content = match.group(1).strip()
            return f'\\({math_content}\\)'
        
        return re.sub(pattern, replace_inline, text)
    
    def _process_math_environments(self, text: str) -> str:
        """Process LaTeX math environments"""
        
        # This is mostly for validation and enhancement
        # Actual environments are passed through by the parser
        
        # Check for unnumbered environments that should be numbered
        env_pattern = r'\\begin\{(\w+)\}(?:\[[^\]]*\])?(.*?)\\end\{\1\}'
        
        def enhance_environment(match):
            env_name = match.group(1)
            env_content = match.group(2)
            
            if env_name in self.math_environments:
                # Add equation counter for environments that support it
                if env_name == "equation" and r'\nonumber' not in env_content:
                    self.equation_counter += 1
                
                # Ensure proper line breaks
                lines = env_content.strip().split('\n')
                if len(lines) > 1:
                    enhanced_content = '\n'.join(line.rstrip() for line in lines)
                    return f'\\begin{{{env_name}}}\n{enhanced_content}\n\\end{{{env_name}}}'
            
            return match.group(0)
        
        return re.sub(env_pattern, enhance_environment, text, flags=re.DOTALL)
    
    def extract_equations(self, text: str) -> List[Tuple[str, int]]:
        """Extract all equations from text"""
        
        equations = []
        
        # Find display math
        display_pattern = r'\$\$(.+?)\$\$|\\\[(.+?)\\\]'
        for match in re.finditer(display_pattern, text, re.DOTALL):
            equation = match.group(1) or match.group(2)
            if equation:
                equations.append((equation.strip(), match.start()))
        
        # Find equation environments
        env_pattern = r'\\begin\{equation\}(?:\[[^\]]*\])?(.*?)\\end\{equation\}'
        for match in re.finditer(env_pattern, text, re.DOTALL):
            equation = match.group(1).strip()
            equations.append((equation, match.start()))
        
        return equations