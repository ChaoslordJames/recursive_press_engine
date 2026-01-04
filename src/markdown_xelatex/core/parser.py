"""
Markdown parser with LaTeX passthrough support.
"""

import re
import yaml
from typing import List, Dict, Optional, Tuple
from enum import Enum

from .document import ContentBlock, PublishingDocument


class ParserState(Enum):
    """Parser state enumeration"""
    NORMAL = "normal"
    FRONTMATTER = "frontmatter"
    CODE_BLOCK = "code_block"
    LATEX_ENV = "latex_env"
    MATH_DISPLAY = "math_display"
    TABLE = "table"
    LIST = "list"
    BLOCKQUOTE = "blockquote"


class MarkdownParser:
    """
    Parser for Markdown with LaTeX passthrough.
    
    Key features:
    - Preserves LaTeX content verbatim
    - Context-aware parsing
    - Handles nested structures
    - Extracts document metadata
    """
    
    # Regular expressions for parsing
    PATTERNS = {
        "frontmatter_start": re.compile(r'^---\s*$'),
        "frontmatter_end": re.compile(r'^---\s*$|^\.\.\.\s*$'),
        "heading": re.compile(r'^(#{1,6})\s+(.+)$'),
        "horizontal_rule": re.compile(r'^[-*_]{3,}\s*$'),
        "list_item": re.compile(r'^(\s*)([-*+]|\d+\.)\s+(.+)$'),
        "blockquote": re.compile(r'^>\s?(.*)$'),
        "code_fence": re.compile(r'^```(\w*)$'),
        "table_row": re.compile(r'^\|(.+)\|\s*$'),
        "table_separator": re.compile(r'^\|([:\-| ]+)+\|\s*$'),
        "latex_begin": re.compile(r'^\\begin\{([^}]+)\}'),
        "latex_end": re.compile(r'^\\end\{([^}]+)\}'),
        "math_display": re.compile(r'^\$\$'),
    }
    
    # LaTeX environments that should be passed through
    LATEX_ENVIRONMENTS = {
        'equation', 'align', 'gather', 'multline', 'split',
        'theorem', 'proof', 'lemma', 'corollary', 'definition',
        'remark', 'example', 'table', 'figure', 'algorithm',
        'verbatim', 'lstlisting', 'minted', 'tabular', 'array',
    }
    
    def __init__(self, config: Optional[Dict] = None):
        self.config = config or {}
        self.state = ParserState.NORMAL
        self.state_stack = []
        self.current_env = None
        self.indent_level = 0
        
    def parse(self, content: str) -> Tuple[Dict, List[ContentBlock]]:
        """
        Parse Markdown content with LaTeX passthrough.
        
        Returns:
            Tuple of (metadata_dict, content_blocks)
        """
        lines = content.split('\n')
        metadata = {}
        blocks = []
        
        i = 0
        while i < len(lines):
            line = lines[i]
            
            # Handle frontmatter
            if i == 0 and self.PATTERNS["frontmatter_start"].match(line):
                metadata, i = self._parse_frontmatter(lines, i)
                continue
            
            # Parse based on current state
            block, i = self._parse_line(lines, i)
            if block:
                blocks.append(block)
        
        return metadata, blocks
    
    def _parse_frontmatter(self, lines: List[str], start: int) -> Tuple[Dict, int]:
        """Parse YAML frontmatter"""
        yaml_lines = []
        i = start + 1
        
        while i < len(lines):
            if self.PATTERNS["frontmatter_end"].match(lines[i]):
                i += 1
                break
            yaml_lines.append(lines[i])
            i += 1
        
        yaml_content = '\n'.join(yaml_lines)
        try:
            metadata = yaml.safe_load(yaml_content) or {}
        except yaml.YAMLError:
            metadata = {}
        
        return metadata, i
    
    def _parse_line(self, lines: List[str], idx: int) -> Tuple[Optional[ContentBlock], int]:
        """Parse a single line based on current state"""
        line = lines[idx]
        
        # Check for state changes
        new_state = self._get_state(line)
        if new_state != self.state:
            return self._handle_state_change(lines, idx, new_state)
        
        # Parse based on current state
        if self.state == ParserState.CODE_BLOCK:
            return self._parse_code_block(lines, idx)
        elif self.state == ParserState.LATEX_ENV:
            return self._parse_latex_environment(lines, idx)
        elif self.state == ParserState.MATH_DISPLAY:
            return self._parse_math_display(lines, idx)
        elif self.state == ParserState.TABLE:
            return self._parse_table(lines, idx)
        elif self.state == ParserState.LIST:
            return self._parse_list_item(lines, idx)
        elif self.state == ParserState.BLOCKQUOTE:
            return self._parse_blockquote(lines, idx)
        else:
            return self._parse_normal_line(line), idx + 1
    
    def _get_state(self, line: str) -> ParserState:
        """Determine parser state based on line content"""
        
        # Check for code blocks
        if self.PATTERNS["code_fence"].match(line):
            if self.state == ParserState.CODE_BLOCK:
                return ParserState.NORMAL
            else:
                return ParserState.CODE_BLOCK
        
        # Check for LaTeX environments
        begin_match = self.PATTERNS["latex_begin"].match(line)
        if begin_match:
            env_name = begin_match.group(1)
            if env_name in self.LATEX_ENVIRONMENTS:
                return ParserState.LATEX_ENV
        
        # Check for display math
        if self.PATTERNS["math_display"].match(line):
            if self.state == ParserState.MATH_DISPLAY:
                return ParserState.NORMAL
            else:
                return ParserState.MATH_DISPLAY
        
        # Check for tables
        if self.PATTERNS["table_row"].match(line):
            return ParserState.TABLE
        
        # Check for lists
        if self.PATTERNS["list_item"].match(line):
            return ParserState.LIST
        
        # Check for blockquotes
        if self.PATTERNS["blockquote"].match(line):
            return ParserState.BLOCKQUOTE
        
        # If currently in a special state, check if it should continue
        if self.state == ParserState.LATEX_ENV:
            # Check if this line ends the environment
            end_match = self.PATTERNS["latex_end"].match(line)
            if end_match and end_match.group(1) == self.current_env:
                return ParserState.NORMAL
            return ParserState.LATEX_ENV
        
        if self.state == ParserState.TABLE and not line.strip():
            return ParserState.NORMAL
        
        if self.state == ParserState.LIST and not self.PATTERNS["list_item"].match(line):
            if line.strip() and not line.startswith(' ' * self.indent_level):
                return ParserState.NORMAL
        
        if self.state == ParserState.BLOCKQUOTE and not self.PATTERNS["blockquote"].match(line):
            if line.strip():
                return ParserState.NORMAL
        
        return self.state
    
    def _handle_state_change(self, lines: List[str], idx: int, 
                           new_state: ParserState) -> Tuple[Optional[ContentBlock], int]:
        """Handle parser state changes"""
        
        # If exiting a state, return None to let next iteration handle new state
        if new_state != self.state:
            self.state = new_state
            if new_state == ParserState.LATEX_ENV:
                self.current_env = self.PATTERNS["latex_begin"].match(lines[idx]).group(1)
            elif new_state == ParserState.LIST:
                match = self.PATTERNS["list_item"].match(lines[idx])
                if match:
                    self.indent_level = len(match.group(1))
        
        return None, idx
    
    def _parse_normal_line(self, line: str) -> Optional[ContentBlock]:
        """Parse a line in normal state"""
        
        # Skip empty lines
        if not line.strip():
            return ContentBlock(type="empty", content="")
        
        # Check for headings
        heading_match = self.PATTERNS["heading"].match(line)
        if heading_match:
            level = len(heading_match.group(1))
            text = heading_match.group(2)
            return ContentBlock(
                type="heading",
                content=text,
                level=level,
                raw_content=line
            )
        
        # Check for horizontal rule
        if self.PATTERNS["horizontal_rule"].match(line):
            return ContentBlock(
                type="horizontal_rule",
                content="",
                raw_content=line
            )
        
        # Check for LaTeX command line
        if line.lstrip().startswith('\\') and not line.lstrip().startswith('\\#'):
            return ContentBlock(
                type="latex",
                content=line,
                raw_content=line
            )
        
        # Default to paragraph
        return ContentBlock(
            type="paragraph",
            content=line,
            raw_content=line
        )
    
    def _parse_code_block(self, lines: List[str], start: int) -> Tuple[ContentBlock, int]:
        """Parse a code block"""
        fence_match = self.PATTERNS["code_fence"].match(lines[start])
        language = fence_match.group(1) or ""
        
        content_lines = []
        i = start + 1
        
        while i < len(lines) and not self.PATTERNS["code_fence"].match(lines[i]):
            content_lines.append(lines[i])
            i += 1
        
        # Skip closing fence
        i += 1
        
        block = ContentBlock(
            type="code",
            content="\n".join(content_lines),
            attributes={"language": language},
            raw_content="\n".join(lines[start:i])
        )
        
        return block, i
    
    def _parse_latex_environment(self, lines: List[str], start: int) -> Tuple[ContentBlock, int]:
        """Parse a LaTeX environment"""
        env_name = self.current_env
        content_lines = []
        i = start
        
        # Find matching \end{env_name}
        end_pattern = re.compile(r'^\\end\{' + re.escape(env_name) + r'\}')
        
        while i < len(lines):
            content_lines.append(lines[i])
            if end_pattern.match(lines[i]):
                break
            i += 1
        
        i += 1  # Move past the end line
        
        block = ContentBlock(
            type="latex_env",
            content="\n".join(content_lines),
            attributes={"env_name": env_name},
            raw_content="\n".join(content_lines)
        )
        
        # Reset state
        self.state = ParserState.NORMAL
        self.current_env = None
        
        return block, i
    
    def _parse_math_display(self, lines: List[str], start: int) -> Tuple[ContentBlock, int]:
        """Parse display math block"""
        content_lines = []
        i = start
        
        # First line is opening $$
        content_lines.append(lines[i])
        i += 1
        
        # Collect until closing $$
        while i < len(lines) and not self.PATTERNS["math_display"].match(lines[i]):
            content_lines.append(lines[i])
            i += 1
        
        # Add closing $$
        if i < len(lines):
            content_lines.append(lines[i])
            i += 1
        
        block = ContentBlock(
            type="math_display",
            content="\n".join(content_lines),
            raw_content="\n".join(content_lines)
        )
        
        # Reset state
        self.state = ParserState.NORMAL
        
        return block, i
    
    def _parse_table(self, lines: List[str], start: int) -> Tuple[ContentBlock, int]:
        """Parse a markdown table"""
        table_lines = []
        i = start
        
        # Collect table rows until empty line or non-table line
        while i < len(lines) and (lines[i].strip() or i == start):
            if self.PATTERNS["table_row"].match(lines[i]) or \
               self.PATTERNS["table_separator"].match(lines[i]):
                table_lines.append(lines[i])
                i += 1
            else:
                break
        
        block = ContentBlock(
            type="table",
            content="\n".join(table_lines),
            raw_content="\n".join(table_lines)
        )
        
        return block, i
    
    def _parse_list_item(self, lines: List[str], start: int) -> Tuple[ContentBlock, int]:
        """Parse a list item"""
        items = []
        i = start
        
        while i < len(lines) and (self.PATTERNS["list_item"].match(lines[i]) or 
                                 (lines[i].strip() and lines[i].startswith(' ' * self.indent_level))):
            items.append(lines[i])
            i += 1
        
        block = ContentBlock(
            type="list",
            content="\n".join(items),
            raw_content="\n".join(items)
        )
        
        return block, i
    
    def _parse_blockquote(self, lines: List[str], start: int) -> Tuple[ContentBlock, int]:
        """Parse a blockquote"""
        quote_lines = []
        i = start
        
        while i < len(lines) and self.PATTERNS["blockquote"].match(lines[i]):
            match = self.PATTERNS["blockquote"].match(lines[i])
            quote_lines.append(match.group(1))
            i += 1
        
        block = ContentBlock(
            type="blockquote",
            content="\n".join(quote_lines),
            raw_content="\n".join(lines[start:i])
        )
        
        return block, i