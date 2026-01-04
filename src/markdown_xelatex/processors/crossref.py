"""
Cross-reference processor.
"""

import re
from typing import Dict, List, Set


class CrossReferenceProcessor:
    """
    Process cross-references in documents.
    
    Handles:
    - Reference tracking (\label{}, \ref{})
    - Auto-numbering
    - Reference validation
    - Smart reference formatting
    """
    
    def __init__(self):
        self.labels: Dict[str, str] = {}  # label -> type
        self.references: Set[str] = set()
        self.counter = {
            "figure": 0,
            "table": 0,
            "equation": 0,
            "section": 0,
        }
    
    def extract_labels(self, text: str) -> Dict[str, str]:
        """Extract all labels from text"""
        
        label_pattern = r'\\label\{([^}]+)\}'
        
        for match in re.finditer(label_pattern, text):
            label = match.group(1)
            
            # Determine label type based on context
            label_type = self._determine_label_type(text, match.start())
            
            self.labels[label] = label_type
        
        return self.labels.copy()
    
    def extract_references(self, text: str) -> Set[str]:
        """Extract all references from text"""
        
        ref_patterns = [
            r'\\ref\{([^}]+)\}',
            r'\\eqref\{([^}]+)\}',
            r'\\pageref\{([^}]+)\}',
            r'\\autoref\{([^}]+)\}',
        ]
        
        for pattern in ref_patterns:
            for match in re.finditer(pattern, text):
                ref = match.group(1)
                self.references.add(ref)
        
        return self.references.copy()
    
    def _determine_label_type(self, text: str, position: int) -> str:
        """Determine the type of a label based on context"""
        
        # Look backward for context
        context_start = max(0, position - 200)
        context = text[context_start:position]
        
        # Check for common LaTeX environments/commands
        if re.search(r'\\caption\{', context):
            if re.search(r'\\begin\{table\}', context):
                return "table"
            elif re.search(r'\\begin\{figure\}', context):
                return "figure"
            else:
                return "caption"
        
        elif re.search(r'\\begin\{equation\}', context):
            return "equation"
        
        elif re.search(r'\\section\{', context):
            return "section"
        elif re.search(r'\\subsection\{', context):
            return "subsection"
        elif re.search(r'\\subsubsection\{', context):
            return "subsubsection"
        
        # Default type
        return "unknown"
    
    def validate(self) -> Dict:
        """Validate cross-references"""
        
        result = {
            "valid": True,
            "undefined_references": [],
            "unused_labels": [],
            "warnings": [],
        }
        
        # Check for undefined references
        for ref in self.references:
            if ref not in self.labels:
                result["undefined_references"].append(ref)
                result["valid"] = False
        
        # Check for unused labels
        for label in self.labels:
            if label not in self.references:
                result["unused_labels"].append(label)
                result["warnings"].append(f"Unused label: {label}")
        
        # Check for label naming conventions
        for label, label_type in self.labels.items():
            if label_type != "unknown":
                expected_prefix = {
                    "figure": "fig:",
                    "table": "tab:",
                    "equation": "eq:",
                    "section": "sec:",
                }.get(label_type, "")
                
                if expected_prefix and not label.startswith(expected_prefix):
                    result["warnings"].append(
                        f"Label '{label}' should start with '{expected_prefix}' "
                        f"for type '{label_type}'"
                    )
        
        return result
    
    def generate_label(self, label_type: str, description: str = "") -> str:
        """Generate a label with proper naming convention"""
        
        prefix_map = {
            "figure": "fig:",
            "table": "tab:",
            "equation": "eq:",
            "section": "sec:",
            "chapter": "chap:",
            "algorithm": "alg:",
            "listing": "lst:",
        }
        
        prefix = prefix_map.get(label_type, "")
        
        # Generate description part
        if description:
            # Convert to lowercase, replace spaces with hyphens
            desc_part = description.lower().replace(' ', '-')
            # Remove special characters
            desc_part = re.sub(r'[^a-z0-9-]', '', desc_part)
        else:
            desc_part = ""
        
        # Add counter
        if label_type in self.counter:
            self.counter[label_type] += 1
            counter = self.counter[label_type]
        else:
            counter = 1
        
        # Construct label
        if desc_part:
            label = f"{prefix}{desc_part}-{counter}"
        else:
            label = f"{prefix}{counter}"
        
        return label
    
    def replace_ref_with_text(self, text: str, label_map: Dict[str, str]) -> str:
        """Replace \ref{} with descriptive text for preview"""
        
        def replace_ref(match):
            ref = match.group(1)
            if ref in label_map:
                return label_map[ref]
            return match.group(0)
        
        # Replace \ref{} calls
        pattern = r'\\ref\{([^}]+)\}'
        return re.sub(pattern, replace_ref, text)