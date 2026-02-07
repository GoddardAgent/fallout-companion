#!/usr/bin/env python3
"""
Mock Game State Generator

Simulates the game writing state to INI files for testing
the bridge without actually running Fallout: New Vegas.

Run this in one terminal, run test_commands.py in another.
"""

import os
import sys
import time
import random
import configparser
from pathlib import Path
from dataclasses import dataclass


@dataclass
class MockState:
    """Simulated game state."""
    # Player
    player_health: float = 85
    player_max_health: float = 100
    player_x: float = 1234.5
    player_y: float = 5678.9
    player_z: float = 100.0
    player_cell: str = "GoodspringsSource"
    player_weapon: str = "9mm Pistol"
    player_caps: int = 245
    
    # Companion
    comp_health: float = 100
    comp_x: float = 1230.0
    comp_y: float = 5680.0
    comp_z: float = 100.0
    comp_behavior: str = "following"
    comp_destination: str = ""
    
    # Context
    in_combat: bool = False
    timestamp: float = 0
    
    # Nearby
    nearby: list = None
    
    def __post_init__(self):
        if self.nearby is None:
            self.nearby = [
                ("Gecko", "creature", 150.0, True),
                ("Sunny Smiles", "npc", 45.0, False),
                ("Doc Mitchell", "npc", 200.0, False),
            ]


def write_state(config_path: Path, state: MockState):
    """Write mock state to INI file."""
    ini = configparser.ConfigParser()
    
    ini["Player"] = {
        "health": str(state.player_health),
        "maxHealth": str(state.player_max_health),
        "x": str(state.player_x),
        "y": str(state.player_y),
        "z": str(state.player_z),
        "cell": state.player_cell,
        "weapon": state.player_weapon,
        "caps": str(state.player_caps),
    }
    
    ini["Companion"] = {
        "health": str(state.comp_health),
        "x": str(state.comp_x),
        "y": str(state.comp_y),
        "z": str(state.comp_z),
    }
    
    ini["Status"] = {
        "current": state.comp_behavior,
        "destination": state.comp_destination,
    }
    
    ini["Context"] = {
        "inCombat": str(state.in_combat).lower(),
        "timestamp": str(state.timestamp),
    }
    
    ini["Nearby"] = {"count": str(len(state.nearby))}
    for i, (name, etype, dist, hostile) in enumerate(state.nearby):
        ini["Nearby"][f"entity{i}_name"] = name
        ini["Nearby"][f"entity{i}_type"] = etype
        ini["Nearby"][f"entity{i}_dist"] = str(dist)
        ini["Nearby"][f"entity{i}_hostile"] = str(hostile).lower()
    
    state_file = config_path / "gamestate.ini"
    with open(state_file, 'w') as f:
        ini.write(f)


def read_command(config_path: Path) -> dict:
    """Read command from INI file."""
    cmd_file = config_path / "commands.ini"
    if not cmd_file.exists():
        return {}
    
    ini = configparser.ConfigParser()
    ini.read(cmd_file)
    
    if "Commands" not in ini:
        return {}
    
    cmd = {
        "action": ini.get("Commands", "action", fallback=""),
        "param1": ini.get("Commands", "param1", fallback=""),
        "param2": ini.get("Commands", "param2", fallback=""),
        "combatMode": ini.get("Commands", "combatMode", fallback=""),
    }
    
    # Clear command after reading
    if cmd["action"]:
        ini["Commands"]["action"] = ""
        with open(cmd_file, 'w') as f:
            ini.write(f)
    
    return cmd


def simulate_travel(state: MockState, destination: str):
    """Simulate traveling to a destination."""
    destinations = {
        "goodsprings": ("Goodsprings", 1234.5, 5678.9),
        "primm": ("Primm", 4500.0, 2200.0),
        "novac": ("Novac", 8800.0, -5500.0),
        "nipton": ("Nipton", 6200.0, -3300.0),
    }
    
    if destination in destinations:
        cell, x, y = destinations[destination]
        state.comp_behavior = "traveling"
        state.comp_destination = destination
        print(f"🚶 Companion heading to {destination}...")
        
        # Simulate travel over time
        for i in range(5):
            progress = (i + 1) / 5
            state.comp_x = state.player_x + (x - state.player_x) * progress
            state.comp_y = state.player_y + (y - state.player_y) * progress
            time.sleep(2)
        
        state.comp_behavior = "waiting"
        state.comp_destination = ""
        print(f"✓ Companion arrived at {destination}")


def main():
    # Setup path
    fnv_path = os.environ.get("FNV_DATA_PATH")
    if len(sys.argv) > 1:
        fnv_path = sys.argv[1]
    
    if fnv_path:
        config_path = Path(fnv_path) / "config" / "openclaw"
    else:
        # Default to a test directory
        config_path = Path.home() / "Desktop" / "fallout-companion" / "test_data" / "config" / "openclaw"
    
    config_path.mkdir(parents=True, exist_ok=True)
    
    print("=" * 60)
    print("Mock Fallout: New Vegas")
    print("=" * 60)
    print(f"Config path: {config_path}")
    print()
    print("Simulating game state...")
    print("Press Ctrl+C to stop")
    print("=" * 60)
    
    state = MockState()
    
    try:
        while True:
            state.timestamp = time.time()
            
            # Random variations
            state.player_health = max(10, min(100, state.player_health + random.uniform(-2, 2)))
            
            # Occasional combat
            if random.random() < 0.05:
                state.in_combat = not state.in_combat
                if state.in_combat:
                    print("⚔️  Combat started!")
                else:
                    print("✅ Combat ended")
            
            # Write state
            write_state(config_path, state)
            
            # Read commands
            cmd = read_command(config_path)
            if cmd.get("action"):
                print(f"📥 Received command: {cmd}")
                
                action = cmd["action"]
                param1 = cmd.get("param1", "")
                
                if action == "follow":
                    state.comp_behavior = "following"
                    state.comp_destination = ""
                    print("🐕 Following player")
                
                elif action == "wait":
                    state.comp_behavior = "waiting"
                    print("🐕 Waiting")
                
                elif action == "guard":
                    state.comp_behavior = "guarding"
                    print("🐕 Guarding position")
                
                elif action == "travel" and param1:
                    # This would be async in real scenario
                    simulate_travel(state, param1)
                
                elif action == "combat":
                    print(f"🐕 Combat mode: {param1}")
                
                elif action == "say":
                    print(f"💬 Companion: \"{param1}\"")
                
                elif action == "abort":
                    state.comp_behavior = "following"
                    state.comp_destination = ""
                    print("🐕 Goal aborted, returning to follow")
            
            time.sleep(1)
    
    except KeyboardInterrupt:
        print("\n👋 Mock game stopped")


if __name__ == "__main__":
    main()
