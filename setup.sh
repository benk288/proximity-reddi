#!/bin/bash
# One-command setup for the Reddit housing scraper
# Usage: bash setup.sh

set -e

echo ""
echo "=================================="
echo "  Proximity Reddit Scraper Setup"
echo "=================================="
echo ""

# Check Python
if ! command -v python3 &> /dev/null; then
    echo "Python 3 not found. Install it from https://python.org"
    exit 1
fi
echo "✓ Python 3 found: $(python3 --version)"

# Create virtual environment
if [ ! -d "venv" ]; then
    echo "  Creating virtual environment..."
    python3 -m venv venv
fi
echo "✓ Virtual environment ready"

# Activate and install deps
source venv/bin/activate
pip install -q -r requirements.txt
echo "✓ Dependencies installed"

# Create .env if it doesn't exist
if [ ! -f ".env" ]; then
    cp .env.example .env
    echo ""
    echo "⚠  Created .env file — you need to add your Reddit API credentials."
    echo ""
    echo "   Quick setup (2 minutes):"
    echo "   1. Go to: https://reddit.com/prefs/apps"
    echo "   2. Click 'create another app' at the bottom"
    echo "   3. Select 'script', name it anything, redirect URI = http://localhost"
    echo "   4. Click create"
    echo "   5. Edit .env and paste your client_id and client_secret"
    echo ""
    echo "   Optional: Add ANTHROPIC_API_KEY for AI-powered trap post generation"
    echo ""
else
    echo "✓ .env file exists"
fi

echo ""
echo "=================================="
echo "  Setup complete!"
echo "=================================="
echo ""
echo "  To run:"
echo "    source venv/bin/activate"
echo "    python3 scraper.py                    # scrape r/washu"
echo "    python3 generate_traps.py washu_housing.csv   # generate trap posts"
echo ""
echo "  Options:"
echo "    python3 scraper.py --subreddit uiuc    # different subreddit"
echo "    python3 scraper.py --limit 500         # more posts per search"
echo "    python3 generate_traps.py data.csv --no-ai  # skip Claude API"
echo ""
