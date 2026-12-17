#!/usr/bin/env python3
"""Compatibility entry point for the Trader's Workbook background team engine."""

from __future__ import annotations

import sys

from worker.engine import main

if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\nStopped.")
        sys.exit(0)
