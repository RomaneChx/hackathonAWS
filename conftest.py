"""Root conftest for CarbonLens tests.

Adds the lambda directory to sys.path so tests can import from it
despite 'lambda' being a Python reserved keyword.
"""

import sys
from pathlib import Path

# Add the lambda directory to sys.path so modules can be imported directly
sys.path.insert(0, str(Path(__file__).parent / "lambda"))
