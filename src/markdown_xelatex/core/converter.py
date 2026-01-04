"""
Markdown to LaTeX converter with passthrough support.
"""

import re
from typing import List, Dict, Optional
from .document import ContentBlock, PublishingDocument


class MarkdownConverter:
    """
    Convert parsed Markdown blocks to LaTeX.
    
    Key features:
    - Preserves LaTeX content verbatim
    - Converts Markdown to LaTeX equivalents
    - Handles inline LaTeX within Markdown
    - Extracts LaTeX metadata (packages, commands, etc.)
    """
    
    # Inline patterns for Markdown
    INLINE_PATTERNS = [
        (re.compile(r'\*\*(.+?)\*\*'), r'\\textbf{\1}'),  # Bold
        (re.compile(r'\*(.+?)\*'), r'\\textit{\1}'),      # Italic
        (re.compile(r'`(.+?)`'), r'\\texttt{\1}'),        # Code
        (re.compile(r'~~(.+?)~~'), r'\\sout{\1}'),        # Strikethrough
        (re.compile(r'\[([^\]]+)\]\(([^)]+)\)'), r'\\href{\2}{\1}'),  # Link
    ]
    
    # LaTeX patterns to preserve
    LATEX_PATTERNS = [
        re.compile(r'\\[a-zA-Z@]+'),                     # LaTeX commands
        re.compile(r'\\[a-zA-Z@]+\{'),                   # LaTeX commands with args
        re.compile(r'\\[a-zA-Z@]+\[[^\]]*\]\{'),         # LaTeX commands with opts
        re.compile(r'\$[^$]+\$'),                        # Inline math
        re.compile(r'\\\([^)]+\\\)'),                    # Alternative inline math
        re.compile(r'\\\[[^\]]+\\\]'),                   # Display math
        re.compile(r'\\begin\{[^}]+\}'),                 # Environment begin
        re.compile(r'\\end\{[^}]+\}'),                   # Environment end
        re.compile(r'\\cite\{[^}]+\}'),                  # Citations
        re.compile(r'\\ref\{[^}]+\}'),                   # References
        re.compile(r'\\label\{[^}]+\}'),                 # Labels
        re.compile(r'\\footnote\{[^}]+\}'),              # Footnotes
    ]
    
    def __init__(self, config: Optional[Dict] = None):
        self.config = config or {}
        self.document = PublishingDocument()
        self.in_paragraph = False
        self.paragraph_buffer = []
        
    def convert(self, metadata: Dict, blocks: List[ContentBlock]) -> PublishingDocument:
        """Convert parsed blocks to a PublishingDocument"""
        
        # Set metadata
        self._set_metadata(metadata)
        
        # Process blocks
        for block in blocks:
            self._process_block(block)
        
        # Flush any remaining paragraph
        self._flush_paragraph()
        
        # Validate document
        self.document.validate()
        
        return self.document
    
    def _set_metadata(self, metadata: Dict):
        """Set document metadata"""
        doc_meta = self.document.metadata
        
        # Map metadata fields
        field_map = {
            'title': 'title',
            'author': 'author',
            'date': 'date',
            'abstract': 'abstract',
            'keywords': 'keywords',
            'template': 'template',
            'bibliography': 'bibliography',
            'document_class': 'document_class',
            'font_size': 'font_size',
            'paper_size': 'paper_size',
            'main_font': 'main_font',
            'language': 'language',
        }
        
        for md_key, meta_key in field_map.items():
            if md_key in metadata:
                setattr(doc_meta, meta_key, metadata[md_key])
        
        # Store custom metadata
        doc_meta.custom = {k: v for k, v in metadata.items() 
                          if k not in field_map}
    
    def _process_block(self, block: ContentBlock):
        """Process a single content block"""
        
        # Extract LaTeX metadata
        self._extract_latex_metadata(block)
        
        # Convert block based on type
        if block.type in ["latex", "latex_env", "math_display"]:
            # LaTeX content - pass through
            self._flush_paragraph()
            self._add_latex_block(block)
        
        elif block.type == "code":
            # Code block
            self._flush_paragraph()
            self._add_code_block(block)
        
        elif block.type == "table":
            # Table
            self._flush_paragraph()
            self._add_table(block)
        
        elif block.type == "list":
            # List
            self._flush_paragraph()
            self._add_list(block)
        
        elif block.type == "blockquote":
            # Blockquote
            self._flush_paragraph()
            self._add_blockquote(block)
        
        elif block.type == "heading":
            # Heading
            self._flush_paragraph()
            self._add_heading(block)
        
        elif block.type == "horizontal_rule":
            # Horizontal rule
            self._flush_paragraph()
            self._add_horizontal_rule()
        
        elif block.type == "empty":
            # Empty line - end paragraph
            self._flush_paragraph()
        
        else:
            # Paragraph content
            self._add_to_paragraph(block.content)
    
    def _extract_latex_metadata(self, block: ContentBlock):
        """Extract LaTeX metadata from block content"""
        content = block.content
        
        # Extract LaTeX packages
        pkg_matches = re.findall(r'\\usepackage(?:\[[^\]]*\])?\{([^}]+)\}', content)
        for pkg_match in pkg_matches:
            packages = [p.strip() for p in pkg_match.split(',')]
            self.document.latex_packages.update(packages)
        
        # Extract custom commands
        cmd_patterns = [
            r'\\newcommand\{\\([^}]+)\}',
            r'\\newcommand\*?\{\\([^}]+)\}',
            r'\\renewcommand\{\\([^}]+)\}',
            r'\\DeclareMathOperator\{\\([^}]+)\}',
            r'\\def\\([^{ ]+)',
        ]
        
        for pattern in cmd_patterns:
            commands = re.findall(pattern, content)
            self.document.custom_commands.update(commands)
        
        # Extract labels and references
        labels = re.findall(r'\\label\{([^}]+)\}', content)
        self.document.labels.update(labels)
        
        refs = re.findall(r'\\ref\{([^}]+)\}', content)
        self.document.references.update(refs)
        
        # Extract citations
        citations = re.findall(r'\\cite\{([^}]+)\}', content)
        for citation in citations:
            # Handle multiple citations separated by commas
            self.document.citations.update(c.strip() for c in citation.split(','))
    
    def _add_latex_block(self, block: ContentBlock):
        """Add LaTeX block to document"""
        self.document.add_block(ContentBlock(
            type="latex",
            content=block.content,
            raw_content=block.raw_content
        ))
    
    def _add_code_block(self, block: ContentBlock):
        """Add code block to document"""
        language = block.attributes.get("language", "")
        
        if language == "latex":
            # LaTeX code - pass through
            self.document.add_block(ContentBlock(
                type="latex",
                content=block.content,
                raw_content=block.raw_content
            ))
        else:
            # Regular code block
            escaped_content = block.content.replace('\\', '\\textbackslash ')
            escaped_content = escaped_content.replace('{', '\\{')
            escaped_content = escaped_content.replace('}', '\\}')
            
            latex_code = f"\\begin{{lstlisting}}[language={language}]\n"
            latex_code += escaped_content + "\n"
            latex_code += "\\end{lstlisting}"
            
            self.document.add_block(ContentBlock(
                type="latex",
                content=latex_code,
                raw_content=block.raw_content
            ))
            
            # Add listings package if needed
            self.document.latex_packages.add("listings")
    
    def _add_table(self, block: ContentBlock):
        """Convert markdown table to LaTeX"""
        lines = block.content.strip().split('\n')
        
        if len(lines) < 2:
            return
        
        # Parse header
        header_cells = [cell.strip() for cell in lines[0].strip('|').split('|')]
        col_count = len(header_cells)
        
        # Parse separator to determine alignment
        separator = lines[1]
        sep_cells = [cell.strip() for cell in separator.strip('|').split('|')]
        
        # Determine alignment
        alignment = []
        for cell in sep_cells:
            if cell.startswith(':') and cell.endswith(':'):
                alignment.append('c')  # Center
            elif cell.startswith(':'):
                alignment.append('l')  # Left
            elif cell.endswith(':'):
                alignment.append('r')  # Right
            else:
                alignment.append('l')  # Default left
        
        # Build LaTeX table
        latex_table = []
        latex_table.append("\\begin{table}[htbp]")
        latex_table.append("\\centering")
        latex_table.append("\\begin{tabular}{" + " ".join(alignment) + "}")
        latex_table.append("\\toprule")
        
        # Header row
        header_row = " & ".join([f"\\textbf{{{cell}}}" for cell in header_cells]) + " \\\\"
        latex_table.append(header_row)
        latex_table.append("\\midrule")
        
        # Data rows
        for line in lines[2:]:
            if line.strip():
                cells = [cell.strip() for cell in line.strip('|').split('|')]
                if len(cells) == col_count:
                    row = " & ".join(cells) + " \\\\"
                    latex_table.append(row)
        
        latex_table.append("\\bottomrule")
        latex_table.append("\\end{tabular}")
        latex_table.append("\\caption{}")
        latex_table.append("\\label{}")
        latex_table.append("\\end{table}")
        
        self.document.add_block(ContentBlock(
            type="latex",
            content="\n".join(latex_table),
            raw_content=block.raw_content
        ))
        
        # Add booktabs package if needed
        self.document.latex_packages.add("booktabs")
    
    def _add_list(self, block: ContentBlock):
        """Convert markdown list to LaTeX"""
        lines = block.content.strip().split('\n')
        
        latex_list = []
        in_list = False
        list_type = None  # 'itemize' or 'enumerate'
        
        for line in lines:
            # Parse list item
            match = re.match(r'^(\s*)([-*+]|\d+\.)\s+(.+)$', line)
            if match:
                indent, marker, content = match.groups()
                indent_level = len(indent) // 2  # Assuming 2 spaces per level
                
                # Determine list type
                if marker in ['-', '*', '+']:
                    current_type = 'itemize'
                else:
                    current_type = 'enumerate'
                
                # Start list if needed
                if not in_list or list_type != current_type:
                    if in_list:
                        latex_list.append("\\end{" + list_type + "}")
                    latex_list.append("\\begin{" + current_type + "}")
                    in_list = True
                    list_type = current_type
                
                # Add item
                latex_list.append(f"\\item {self._convert_inline(content)}")
            else:
                # Continuation line
                if line.strip() and in_list:
                    latex_list.append(line.strip())
        
        # Close list if open
        if in_list:
            latex_list.append("\\end{" + list_type + "}")
        
        self.document.add_block(ContentBlock(
            type="latex",
            content="\n".join(latex_list),
            raw_content=block.raw_content
        ))
    
    def _add_blockquote(self, block: ContentBlock):
        """Convert blockquote to LaTeX"""
        content = block.content
        latex_quote = "\\begin{quote}\n"
        latex_quote += self._convert_inline(content) + "\n"
        latex_quote += "\\end{quote}"
        
        self.document.add_block(ContentBlock(
            type="latex",
            content=latex_quote,
            raw_content=block.raw_content
        ))
    
    def _add_heading(self, block: ContentBlock):
        """Convert heading to LaTeX"""
        level = block.level
        text = self._convert_inline(block.content)
        
        # Map heading levels to LaTeX commands
        heading_map = {
            1: "\\chapter",
            2: "\\section",
            3: "\\subsection",
            4: "\\subsubsection",
            5: "\\paragraph",
            6: "\\subparagraph",
        }
        
        if level in heading_map:
            command = heading_map[level]
            latex_heading = f"{command}{{{text}}}"
            
            self.document.add_block(ContentBlock(
                type="latex",
                content=latex_heading,
                raw_content=block.raw_content
            ))
    
    def _add_horizontal_rule(self):
        """Add horizontal rule to LaTeX"""
        self.document.add_block(ContentBlock(
            type="latex",
            content="\\hrulefill",
            raw_content=""
        ))
    
    def _add_to_paragraph(self, text: str):
        """Add text to current paragraph buffer"""
        if text.strip():
            self.paragraph_buffer.append(self._convert_inline(text))
            self.in_paragraph = True
    
    def _flush_paragraph(self):
        """Flush current paragraph buffer to document"""
        if self.paragraph_buffer:
            paragraph_text = " ".join(self.paragraph_buffer)
            if paragraph_text.strip():
                self.document.add_block(ContentBlock(
                    type="latex",
                    content=paragraph_text + "\n",
                    raw_content=""
                ))
            self.paragraph_buffer = []
            self.in_paragraph = False
    
    def _convert_inline(self, text: str) -> str:
        """Convert inline Markdown to LaTeX, preserving LaTeX commands"""
        
        # First, protect LaTeX commands
        latex_commands = []
        
        def protect_latex(match):
            latex_commands.append(match.group(0))
            return f"__LATEX_{len(latex_commands)-1}__"
        
        protected_text = text
        for pattern in self.LATEX_PATTERNS:
            protected_text = pattern.sub(protect_latex, protected_text)
        
        # Convert Markdown
        converted_text = protected_text
        for pattern, replacement in self.INLINE_PATTERNS:
            converted_text = pattern.sub(replacement, converted_text)
        
        # Restore LaTeX commands
        for i, command in enumerate(latex_commands):
            placeholder = f"__LATEX_{i}__"
            converted_text = converted_text.replace(placeholder, command)
        
        return converted_text