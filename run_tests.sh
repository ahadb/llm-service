#!/bin/bash
# Test runner script

echo "🧪 Running LLM Chat Service Tests"
echo "=================================="

# Activate virtual environment
source venv/bin/activate

# Run tests with coverage
echo ""
echo "📊 Running tests with coverage..."
python -m pytest tests/ -v --cov=app --cov-report=term-missing --cov-report=html

# Show summary
echo ""
echo "✅ Tests complete!"
echo "📈 Coverage report generated in htmlcov/index.html"

