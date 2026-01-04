"""
Table processor for Markdown to LaTeX conversion.
"""

import re
from typing import List, Tuple, Dict


class TableProcessor:
    """
    Process tables from Markdown to LaTeX.
    
    Features:
    - Markdown table parsing
    - Alignment detection
    - Booktabs style tables
    - Caption and label support
    - Multi-line cells
    """
    
    def __init__(self, use_booktabs: bool = True):
        self.use_booktabs = use_booktabs
        self.table_counter = 0
    
    def markdown_to_latex(self, markdown_table: str, caption: str = "", 
                         label: str = "") -> str:
        """Convert Markdown table to LaTeX"""
        
        lines = [line.rstrip() for line in markdown_table.strip().split('\n') 
                if line.strip()]
        
        if len(lines) < 2:
            return markdown_table  # Not a valid table
        
        # Parse header
        header_cells = self._parse_row(lines[0])
        col_count = len(header_cells)
        
        # Parse separator to determine alignment
        separator = lines[1] if len(lines) > 1 else ""
        alignment = self._detect_alignment(separator, col_count)
        
        # Parse data rows
        data_rows = []
        for line in lines[2:]:
            if line.strip():
                cells = self._parse_row(line)
                if len(cells) == col_count:
                    data_rows.append(cells)
        
        # Generate LaTeX table
        return self._generate_latex_table(header_cells, data_rows, alignment, 
                                         caption, label)
    
    def _parse_row(self, line: str) -> List[str]:
        """Parse a table row"""
        
        # Remove leading/trailing pipes
        line = line.strip()
        if line.startswith('|'):
            line = line[1:]
        if line.endswith('|'):
            line = line[:-1]
        
        # Split by pipes
        cells = [cell.strip() for cell in line.split('|')]
        
        return cells
    
    def _detect_alignment(self, separator: str, col_count: int) -> List[str]:
        """Detect column alignment from separator row"""
        
        # Default to left alignment
        alignment = ['l'] * col_count
        
        if not separator:
            return alignment
        
        # Parse separator cells
        sep_cells = self._parse_row(separator)
        
        for i, cell in enumerate(sep_cells):
            if i >= col_count:
                break
            
            cell = cell.strip()
            if cell.startswith(':') and cell.endswith(':'):
                alignment[i] = 'c'  # Center
            elif cell.startswith(':'):
                alignment[i] = 'l'  # Left
            elif cell.endswith(':'):
                alignment[i] = 'r'  # Right
            # else: keep default 'l'
        
        return alignment
    
    def _generate_latex_table(self, header: List[str], data: List[List[str]], 
                             alignment: List[str], caption: str, label: str) -> str:
        """Generate LaTeX table code"""
        
        self.table_counter += 1
        
        latex_lines = []
        
        # Table environment
        latex_lines.append("\\begin{table}[htbp]")
        latex_lines.append("\\centering")
        
        # Tabular specification
        col_spec = "".join(alignment)
        latex_lines.append(f"\\begin{{{'tabular'}{'}{' + col_spec + '}' if self.use_booktabs else '{' + col_spec + '}'}}")
        
        if self.use_booktabs:
            latex_lines.append("\\toprule")
        
        # Header row
        header_cells = [f"\\textbf{{{cell}}}" for cell in header]
        latex_lines.append(" & ".join(header_cells) + " \\\\")
        
        if self.use_booktabs:
            latex_lines.append("\\midrule")
        else:
            latex_lines.append("\\hline")
        
        # Data rows
        for row in data:
            latex_lines.append(" & ".join(row) + " \\\\")
        
        if self.use_booktabs:
            latex_lines.append("\\bottomrule")
        else:
            latex_lines.append("\\hline")
        
        # End tabular
        latex_lines.append("\\end{tabular}")
        
        # Caption and label
        if caption:
            latex_lines.append(f"\\caption{{{caption}}}")
        else:
            latex_lines.append("\\caption{}")
        
        if label:
            latex_lines.append(f"\\label{{{label}}}")
        else:
            latex_lines.append(f"\\label{{tab:{self.table_counter}}}")
        
        # End table
        latex_lines.append("\\end{table}")
        
        return "\n".join(latex_lines)
    
    def extract_tables(self, text: str) -> List[Tuple[str, int, int]]:
        """Extract all tables from text"""
        
        tables = []
        lines = text.split('\n')
        i = 0
        
        while i < len(lines):
            line = lines[i].strip()
            
            # Look for table start (header row with pipes)
            if '|' in line and self._is_table_header(lines, i):
                start = i
                
                # Collect table lines
                table_lines = []
                while i < len(lines) and (lines[i].strip() or i == start):
                    table_lines.append(lines[i])
                    i += 1
                
                # Add table
                if len(table_lines) >= 2:
                    tables.append(("\n".join(table_lines), start, i - 1))
            else:
                i += 1
        
        return tables
    
    def _is_table_header(self, lines: List[str], idx: int) -> bool:
        """Check if line is a table header"""
        
        if idx >= len(lines) - 1:
            return False
        
        current_line = lines[idx].strip()
        next_line = lines[idx + 1].strip()
        
        # Current line should have pipes
        if '|' not in current_line:
            return False
        
        # Next line should be a separator with pipes and dashes/colons
        if '|' not in next_line:
            return False
        
        # Check if separator has dashes or colons
        separator_parts = [part.strip() for part in next_line.strip('|').split('|')]
        for part in separator_parts:
            if not re.match(r'^[:-\s]+$', part):
                return False
        
        return True