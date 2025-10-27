"""
Test runner for ZimDeliver application
"""
import pytest
import sys
import os

if __name__ == '__main__':
    # Add the parent directory to Python path
    sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
    
    # Run pytest with arguments
    pytest_args = [
        '-v',           # Verbose output
        '--tb=short',   # Short traceback format
        '--color=yes',  # Colored output
        'tests/'        # Test directory
    ]
    
    # Add coverage if available
    try:
        import coverage
        pytest_args.insert(0, '--cov=app')
        pytest_args.insert(1, '--cov-report=term-missing')
        pytest_args.insert(2, '--cov-report=html')
    except ImportError:
        print("Coverage not installed. Running tests without coverage.")
    
    exit_code = pytest.main(pytest_args)
    sys.exit(exit_code)