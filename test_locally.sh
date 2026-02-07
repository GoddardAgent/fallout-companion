#!/bin/bash
# Test the bridge locally without Fallout: New Vegas

# Use local test directory
export FNV_DATA_PATH="$HOME/Desktop/fallout-companion/test_data"

# Create directories
mkdir -p "$FNV_DATA_PATH/config/openclaw"

echo "========================================"
echo "Local Bridge Test"
echo "========================================"
echo "Data path: $FNV_DATA_PATH"
echo ""
echo "Run in separate terminals:"
echo ""
echo "  Terminal 1 (Mock Game):"
echo "    python3 bridge/mock_game.py"
echo ""
echo "  Terminal 2 (Test Console):"
echo "    python3 bridge/test_commands.py"
echo ""
echo "  Terminal 3 (Agent - optional):"
echo "    python3 bridge/openclaw_agent.py"
echo ""
echo "========================================"
echo ""

# Start mock game in background, console in foreground
if [ "$1" == "mock" ]; then
    cd "$(dirname "$0")"
    python3 bridge/mock_game.py
elif [ "$1" == "console" ]; then
    cd "$(dirname "$0")"
    python3 bridge/test_commands.py
elif [ "$1" == "agent" ]; then
    cd "$(dirname "$0")"
    python3 bridge/openclaw_agent.py
else
    echo "Usage: $0 [mock|console|agent]"
    echo ""
    echo "  mock    - Run mock game (simulates FNV)"
    echo "  console - Run test console (send commands)"
    echo "  agent   - Run OpenClaw agent"
fi
