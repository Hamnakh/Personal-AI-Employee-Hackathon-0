#!/usr/bin/env python3
"""
Audit Logging Entry Point
"""

from .cli import main

if __name__ == "__main__":
    import sys
    sys.exit(main())
