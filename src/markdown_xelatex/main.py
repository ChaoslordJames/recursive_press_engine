#!/usr/bin/env python3
"""
Command-line entry point for markdown-xelatex.
"""

import sys
from .cli import main

if __name__ == "__main__":
    sys.exit(main())