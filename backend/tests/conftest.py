"""Shared pytest configuration ensuring safe, non-destructive testing."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
