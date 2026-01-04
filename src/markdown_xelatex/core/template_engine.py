"""
Template engine for LaTeX document generation.
"""

from pathlib import Path
import re
from typing import Dict, List, Optional
from string import Template

from ..utils.errors import TemplateError
from .document import PublishingDocument


class TemplateEngine:
    """
    Engine for loading and rendering LaTeX templates.
    
    Features:
    - Multiple template types (book, article, report, thesis)
    - Template inheritance
    - Variable substitution
    - Dynamic package inclusion
    """
    
    # Base template structure
    BASE_TEMPLATES = {
        "book": r"""
\documentclass[$font_size$, $paper_size$]{$document_class$}
\usepackage{fontspec}
\usepackage{polyglossia}
\setmainlanguage{$language$}

% Required packages
\usepackage{amsmath}
\usepackage{amssymb}
\usepackage{graphicx}
\usepackage{hyperref}
\usepackage{xcolor}
\usepackage{microtype}

% Optional packages
$packages$

% Font configuration
\setmainfont{$main_font$}

% Title information
\title{$title$}
\author{$author$}
\date{$date$}

\begin{document}

\maketitle

$if(has_abstract)$
\begin{abstract}
$abstract$
\end{abstract}
$endif$

$if(has_keywords)$
\textbf{Keywords:} $keywords$
$endif$

\tableofcontents

$content$

$if(has_bibliography)$
\bibliographystyle{plain}
\bibliography{$bibliography$}
$endif$

\end{document}
""",
        "article": r"""
\documentclass[$font_size$, $paper_size$]{article}
\usepackage{fontspec}
\usepackage{polyglossia}
\setmainlanguage{$language$}

% Required packages
\usepackage{amsmath}
\usepackage{amssymb}
\usepackage{graphicx}
\usepackage{hyperref}
\usepackage{xcolor}
\usepackage{microtype}

% Optional packages
$packages$

% Font configuration
\setmainfont{$main_font$}

% Title information
\title{$title$}
\author{$author$}
\date{$date$}

\begin{document}

\maketitle

$if(has_abstract)$
\begin{abstract}
$abstract$
\end{abstract}
$endif$

$if(has_keywords)$
\textbf{Keywords:} $keywords$
$endif$

$content$

$if(has_bibliography)$
\bibliographystyle{plain}
\bibliography{$bibliography$}
$endif$

\end{document}
""",
        "report": r"""
\documentclass[$font_size$, $paper_size$]{report}
\usepackage{fontspec}
\usepackage{polyglossia}
\setmainlanguage{$language$}

% Required packages
\usepackage{amsmath}
\usepackage{amssymb}
\usepackage{graphicx}
\usepackage{hyperref}
\usepackage{xcolor}
\usepackage{microtype}

% Optional packages
$packages$

% Font configuration
\setmainfont{$main_font$}

% Title information
\title{$title$}
\author{$author$}
\date{$date$}

\begin{document}

\begin{titlepage}
\centering
{\Huge \textbf{$title$}\par}
\vspace{1cm}
{\Large $author$\par}
\vspace{1cm}
{\Large $date$\par}
\vfill
\end{titlepage}

\tableofcontents

$if(has_abstract)$
\begin{abstract}
$abstract$
\end{abstract}
$endif$

$content$

$if(has_bibliography)$
\bibliographystyle{plain}
\bibliography{$bibliography$}
$endif$

\end{document}
""",
        "thesis": r"""
\documentclass[$font_size$, $paper_size$]{book}
\usepackage{fontspec}
\usepackage{polyglossia}
\setmainlanguage{$language$}

% Required packages
\usepackage{amsmath}
\usepackage{amssymb}
\usepackage{graphicx}
\usepackage{hyperref}
\usepackage{xcolor}
\usepackage{microtype}
\usepackage{tocbasic}

% Optional packages
$packages$

% Font configuration
\setmainfont{$main_font$}

% Title information
\title{$title$}
\author{$author$}
\date{$date$}

\begin{document}

\frontmatter
\maketitle

$if(has_abstract)$
\begin{abstract}
$abstract$
\end{abstract}
$endif$

\tableofcontents
\listoffigures
\listoftables

\mainmatter
$content$

\backmatter
$if(has_bibliography)$
\bibliographystyle{plain}
\bibliography{$bibliography$}
$endif$

\end{document}
"""
    }
    
    def __init__(self, template_dir: Optional[str] = None):
        self.template_dir = Path(template_dir) if template_dir else None
        
    def render(self, document: PublishingDocument, template_name: str = None) -> str:
        """Render document using specified template"""
        
        # Get template
        if template_name:
            template_content = self._load_template(template_name)
        else:
            template_content = self.BASE_TEMPLATES.get(
                document.metadata.template,
                self.BASE_TEMPLATES["book"]
            )
        
        # Prepare template variables
        variables = document.to_dict()
        
        # Add content
        content_parts = []
        for block in document.blocks:
            if block.type == "latex":
                content_parts.append(block.content)
            elif block.type == "paragraph":
                content_parts.append(block.content)
        
        variables["content"] = "\n\n".join(content_parts)
        
        # Generate package imports
        variables["packages"] = self._generate_package_imports(
            document.latex_packages,
            document.metadata.custom.get("extra_packages", [])
        )
        
        # Render template
        return self._render_template(template_content, variables)
    
    def _load_template(self, name: str) -> str:
        """Load template from file or base templates"""
        
        # Try to load from file
        if self.template_dir:
            template_file = self.template_dir / f"{name}.tex"
            if template_file.exists():
                return template_file.read_text(encoding="utf-8")
        
        # Fall back to base templates
        if name in self.BASE_TEMPLATES:
            return self.BASE_TEMPLATES[name]
        
        raise TemplateError(f"Template not found: {name}")
    
    def _generate_package_imports(self, packages: List[str], 
                                 extra_packages: List[str] = None) -> str:
        """Generate LaTeX package import statements"""
        
        all_packages = set(packages)
        if extra_packages:
            all_packages.update(extra_packages)
        
        if not all_packages:
            return ""
        
        # Group packages by type for better organization
        package_groups = {
            "graphics": {"graphicx", "subcaption", "float", "wrapfig"},
            "math": {"amsmath", "amssymb", "amsfonts", "mathtools", "bm"},
            "tables": {"booktabs", "tabularx", "longtable", "array"},
            "misc": {"hyperref", "xcolor", "microtype", "listings", "algorithm"},
        }
        
        imports = []
        
        # Add required packages first
        required = {"fontspec", "polyglossia", "amsmath", "graphicx", "hyperref"}
        required_packages = all_packages.intersection(required)
        if required_packages:
            for pkg in sorted(required_packages):
                imports.append(f"\\usepackage{{{pkg}}}")
            all_packages -= required_packages
        
        # Add grouped packages
        for group_name, group_packages in package_groups.items():
            group_found = all_packages.intersection(group_packages)
            if group_found:
                imports.append(f"% {group_name.title()} packages")
                for pkg in sorted(group_found):
                    imports.append(f"\\usepackage{{{pkg}}}")
                all_packages -= group_found
        
        # Add remaining packages
        if all_packages:
            imports.append("% Additional packages")
            for pkg in sorted(all_packages):
                imports.append(f"\\usepackage{{{pkg}}}")
        
        return "\n".join(imports)
    
    def _render_template(self, template: str, variables: Dict) -> str:
        """Render template with variables"""
        
        # First pass: handle conditionals
        template = self._process_conditionals(template, variables)
        
        # Second pass: substitute variables
        result = template
        for key, value in variables.items():
            if value is None:
                value = ""
            elif isinstance(value, list):
                value = ", ".join(str(v) for v in value)
            elif not isinstance(value, str):
                value = str(value)
            
            placeholder = f"${key}$"
            result = result.replace(placeholder, value)
        
        # Clean up any remaining placeholders
        result = re.sub(r'\$[a-zA-Z_][a-zA-Z0-9_]*\$', '', result)
        
        return result
    
    def _process_conditionals(self, template: str, variables: Dict) -> str:
        """Process template conditionals"""
        
        # Handle $if(variable)$ ... $endif$
        pattern = r'\$if\(([^)]+)\)\$(.*?)\$endif\$'
        
        def replace_conditional(match):
            var_name = match.group(1)
            content = match.group(2)
            
            # Check if variable exists and is truthy
            if var_name in variables and variables[var_name]:
                return content
            else:
                return ""
        
        result = re.sub(pattern, replace_conditional, template, flags=re.DOTALL)
        
        return result
    
    def create_template(self, template_type: str, name: str) -> str:
        """Create a new template"""
        
        if template_type not in self.BASE_TEMPLATES:
            raise TemplateError(f"Invalid template type: {template_type}")
        
        base_template = self.BASE_TEMPLATES[template_type]
        
        # Customize template with name
        template = f"% Template: {name}\n"
        template += f"% Type: {template_type}\n"
        template += f"% Generated by Markdown to XeLaTeX Publisher\n\n"
        template += base_template
        
        return template
    
    def list_templates(self) -> List[str]:
        """List available templates"""
        
        templates = list(self.BASE_TEMPLATES.keys())
        
        # Add custom templates from directory
        if self.template_dir and self.template_dir.exists():
            for file in self.template_dir.glob("*.tex"):
                templates.append(file.stem)
        
        return sorted(set(templates))
        