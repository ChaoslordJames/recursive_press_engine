# Markdown to XeLaTeX Publisher

A professional publishing system that converts Markdown documents with LaTeX passthrough to high-quality PDFs using XeLaTeX.

## Features

- **Markdown-first authoring**: Write 95% in simple Markdown
- **LaTeX passthrough**: Escape to LaTeX for complex formatting (the remaining 5%)
- **Smart parsing**: Context-aware parsing of mixed Markdown/LaTeX content
- **Multiple templates**: Book, article, report, thesis templates included
- **XeLaTeX compilation**: Professional typesetting with font support
- **Validation**: Checks for undefined references and LaTeX errors
- **Bibliography support**: Automatic BibTeX integration

## Installation

```bash
pip install markdown-xelatex
```

Or install from source:
```bash
git clone https://github.com/yourusername/markdown-xelatex-publisher
cd markdown-xelatex-publisher
pip install -e .
```

## Quick Start

```bash
# Convert a markdown file to PDF
md2tex publish manuscript.md

# Convert with specific template
md2tex publish manuscript.md --template book

# Generate LaTeX only (no PDF compilation)
md2tex publish manuscript.md --no-compile

# Watch mode for live preview
md2tex watch manuscript.md
```

## Example Markdown

```markdown
---
title: "My Research Paper"
author: "Jane Doe"
date: "\\today"
bibliography: references.bib
template: article
---

# Introduction

This is **bold text** in Markdown and \textbf{bold text} in LaTeX.

## Mathematics

Inline: $E = mc^2$

Display:
$$
\int_{-\infty}^{\infty} e^{-x^2} dx = \sqrt{\pi}
$$

## LaTeX Environment

\begin{theorem}[Pythagoras]
For a right triangle: $a^2 + b^2 = c^2$
\end{theorem}



