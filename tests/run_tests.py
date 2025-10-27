#!/usr/bin/env python3
"""
Test runner script for ZimDeliver application
"""
import pytest
import sys
import os

def run_tests():
    """Run all tests for the ZimDeliver application"""
    
    # Add the app directory to Python path
    app_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '.'))
    sys.path.insert(0, app_dir)
    
    print("🚀 Running ZimDeliver Test Suite")
    print("=" * 50)
    
    # Test arguments
    pytest_args = [
        'tests/',
        '-v',           # Verbose output
        '--tb=short',   # Short traceback format
        '--color=yes',  # Colored output
        '--durations=10', # Show slowest 10 tests
    ]
    
    # Check if coverage should be run
    if '--coverage' in sys.argv or '-c' in sys.argv:
        try:
            import coverage
            pytest_args.extend([
                '--cov=app',
                '--cov-report=term-missing',
                '--cov-report=html',
                '--cov-report=xml'
            ])
            print("📊 Running tests with coverage...")
        except ImportError:
            print("❌ Coverage not installed. Install with: pip install coverage")
    
    # Check for specific test modules
    if '--unit' in sys.argv:
        pytest_args.append('tests/test_models.py')
        print("🔬 Running unit tests only...")
    elif '--integration' in sys.argv:
        pytest_args.append('tests/test_routes.py')
        print("🔗 Running integration tests only...")
    elif '--utils' in sys.argv:
        pytest_args.append('tests/test_utils.py')
        print("🛠️ Running utility tests only...")
    
    # Run the tests
    print(f"📁 Test Directory: {os.path.abspath('tests')}")
    print(f"⚙️  Arguments: {' '.join(pytest_args)}")
    print("-" * 50)
    
    exit_code = pytest.main(pytest_args)
    
    print("=" * 50)
    if exit_code == 0:
        print("✅ All tests passed!")
    else:
        print(f"❌ Tests failed with exit code: {exit_code}")
    
    return exit_code

if __name__ == '__main__':
    # Display help if requested
    if '--help' in sys.argv or '-h' in sys.argv:
        print("""
ZimDeliver Test Runner

Usage:
  python run_tests.py [options]

Options:
  --coverage, -c     Run tests with coverage report
  --unit             Run only unit tests (models)
  --integration      Run only integration tests (routes)
  --utils            Run only utility tests
  --help, -h         Show this help message

Examples:
  python run_tests.py                    # Run all tests
  python run_tests.py --coverage         # Run with coverage
  python run_tests.py --unit             # Run only unit tests
  python run_tests.py --integration      # Run only integration tests
        """)
        sys.exit(0)
    
    sys.exit(run_tests())