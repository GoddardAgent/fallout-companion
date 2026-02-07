#!/usr/bin/env python3
"""
Test CLI for manually sending commands to the game.

Run this alongside the game to test the bridge without OpenClaw.

Commands:
  follow          - Follow the player
  wait            - Stop and wait
  guard           - Guard current position
  travel <place>  - Go to a location (goodsprings, primm, novac, nipton)
  combat <mode>   - Set combat mode (passive, defensive, aggressive)
  say <text>      - Display a message
  status          - Show current game state
  abort           - Cancel current goal
  quit            - Exit
"""

import os
import sys
import time
import threading
from pathlib import Path

# Add parent to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from bridge import BridgeConfig, read_game_state, write_command


def state_watcher(config: BridgeConfig, stop_event: threading.Event):
    """Background thread that watches for state changes."""
    last_state = None
    
    while not stop_event.is_set():
        state = read_game_state(config)
        
        if state and last_state:
            # Check for significant changes
            if state.player.cell != last_state.player.cell:
                print(f"\n📍 Entered: {state.player.cell}")
            if state.in_combat and not last_state.in_combat:
                print(f"\n⚔️  Combat started!")
            if not state.in_combat and last_state.in_combat:
                print(f"\n✅ Combat ended")
            if state.companion.current_behavior != last_state.companion.current_behavior:
                print(f"\n🐕 Companion: {state.companion.current_behavior}")
        
        last_state = state
        time.sleep(2)


def print_help():
    """Print help message."""
    print("""
╔════════════════════════════════════════════════════════════╗
║              OpenClaw Test Console                         ║
╠════════════════════════════════════════════════════════════╣
║  COMMANDS:                                                 ║
║    follow          - Follow the player                     ║
║    wait            - Stop and wait here                    ║
║    guard           - Guard this position (combat ready)    ║
║    travel <place>  - Go somewhere:                         ║
║                      goodsprings, primm, novac, nipton     ║
║    combat <mode>   - Set combat mode:                      ║
║                      passive, defensive, aggressive        ║
║    say <text>      - Display a message                     ║
║    status          - Show current game state               ║
║    abort           - Cancel current action                 ║
║    help            - Show this message                     ║
║    quit            - Exit                                  ║
╚════════════════════════════════════════════════════════════╝
""")


def main():
    # Setup config
    fnv_path = os.environ.get("FNV_DATA_PATH")
    if len(sys.argv) > 1 and not sys.argv[1].startswith("-"):
        fnv_path = sys.argv[1]
    
    config = BridgeConfig()
    if fnv_path:
        config.fnv_data_path = Path(fnv_path)
    
    # Ensure config directory exists
    (config.fnv_data_path / config.config_folder).mkdir(parents=True, exist_ok=True)
    
    print("=" * 60)
    print("OpenClaw Test Console")
    print("=" * 60)
    print(f"FNV Data Path: {config.fnv_data_path}")
    print(f"Config folder: {config.fnv_data_path / config.config_folder}")
    print()
    print("Type 'help' for commands, 'quit' to exit")
    print("=" * 60)
    
    # Start background state watcher
    stop_event = threading.Event()
    watcher_thread = threading.Thread(target=state_watcher, args=(config, stop_event), daemon=True)
    watcher_thread.start()
    
    try:
        while True:
            try:
                cmd = input("\n🐕 > ").strip().lower()
            except EOFError:
                break
            
            if not cmd:
                continue
            
            parts = cmd.split(maxsplit=1)
            action = parts[0]
            arg = parts[1] if len(parts) > 1 else ""
            
            if action == "quit" or action == "exit":
                break
            
            elif action == "help":
                print_help()
            
            elif action == "status":
                state = read_game_state(config)
                if state:
                    print(state.to_prompt_context())
                else:
                    print("No game state available. Is the game running?")
            
            elif action == "follow":
                if write_command(config, "follow"):
                    print("✓ Sent: follow")
            
            elif action == "wait":
                if write_command(config, "wait"):
                    print("✓ Sent: wait")
            
            elif action == "guard":
                if write_command(config, "guard"):
                    print("✓ Sent: guard")
            
            elif action == "abort":
                if write_command(config, "abort"):
                    print("✓ Sent: abort")
            
            elif action == "travel":
                if not arg:
                    print("Usage: travel <destination>")
                    print("  Destinations: goodsprings, primm, novac, nipton")
                else:
                    if write_command(config, "travel", param1=arg):
                        print(f"✓ Sent: travel to {arg}")
            
            elif action == "combat":
                if not arg:
                    print("Usage: combat <mode>")
                    print("  Modes: passive, defensive, aggressive")
                elif arg in ("passive", "defensive", "aggressive"):
                    if write_command(config, "combat", param1=arg):
                        print(f"✓ Sent: combat mode {arg}")
                else:
                    print(f"Unknown mode: {arg}")
            
            elif action == "say":
                if not arg:
                    print("Usage: say <message>")
                else:
                    if write_command(config, "say", param1=arg):
                        print(f"✓ Sent: say '{arg}'")
            
            else:
                print(f"Unknown command: {action}")
                print("Type 'help' for available commands")
    
    except KeyboardInterrupt:
        pass
    
    finally:
        stop_event.set()
        print("\nGoodbye! 👋")


if __name__ == "__main__":
    main()
