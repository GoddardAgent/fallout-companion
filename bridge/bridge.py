#!/usr/bin/env python3
"""
OpenClaw Bridge for Fallout: New Vegas

Bridges between the game (via INI files) and OpenClaw agent.
Polls game state, sends to agent, writes commands back.
"""

import os
import sys
import time
import json
import configparser
from pathlib import Path
from dataclasses import dataclass, asdict
from typing import Optional, List, Dict, Any
from datetime import datetime


# =============================================================================
# CONFIGURATION
# =============================================================================

@dataclass
class BridgeConfig:
    """Bridge configuration."""
    # Path to Fallout New Vegas Data folder
    fnv_data_path: Path = Path(r"C:\Program Files (x86)\Steam\steamapps\common\Fallout New Vegas\Data")
    
    # Polling interval (seconds) - should match mod
    poll_interval: float = 2.0  # Poll faster than mod writes for responsiveness
    
    # Config subfolder
    config_folder: str = "config/openclaw"
    
    # File names
    state_file: str = "gamestate.ini"
    command_file: str = "commands.ini"
    
    @property
    def state_path(self) -> Path:
        return self.fnv_data_path / self.config_folder / self.state_file
    
    @property
    def command_path(self) -> Path:
        return self.fnv_data_path / self.config_folder / self.command_file


# =============================================================================
# GAME STATE
# =============================================================================

@dataclass
class PlayerState:
    """Current player state from game."""
    health: float = 0
    max_health: float = 100
    x: float = 0
    y: float = 0
    z: float = 0
    cell: str = ""
    weapon: str = ""
    caps: int = 0


@dataclass
class CompanionState:
    """Current companion state from game."""
    health: float = 0
    x: float = 0
    y: float = 0
    z: float = 0
    current_behavior: str = "unknown"
    current_goal: Optional[str] = None


@dataclass
class NearbyEntity:
    """An entity near the player."""
    name: str
    entity_type: str  # npc, creature, item
    distance: float
    hostile: bool


@dataclass
class GameState:
    """Complete game state snapshot."""
    timestamp: float
    player: PlayerState
    companion: CompanionState
    nearby: List[NearbyEntity]
    in_combat: bool = False
    in_dialogue: bool = False
    
    def to_prompt_context(self) -> str:
        """Format as context for the agent."""
        lines = [
            f"=== GAME STATE (as of {datetime.fromtimestamp(self.timestamp).strftime('%H:%M:%S')}) ===",
            "",
            f"PLAYER:",
            f"  Location: {self.player.cell} ({self.player.x:.0f}, {self.player.y:.0f})",
            f"  Health: {self.player.health:.0f}/{self.player.max_health:.0f}",
            f"  Weapon: {self.player.weapon}",
            f"  Caps: {self.player.caps}",
            "",
            f"COMPANION (You):",
            f"  Health: {self.companion.health:.0f}",
            f"  Status: {self.companion.current_behavior}",
        ]
        
        if self.companion.current_goal:
            lines.append(f"  Current Goal: {self.companion.current_goal}")
        
        lines.append("")
        lines.append(f"SITUATION:")
        lines.append(f"  In Combat: {'Yes' if self.in_combat else 'No'}")
        
        if self.nearby:
            lines.append("")
            lines.append("NEARBY ENTITIES:")
            for entity in self.nearby[:5]:  # Limit to 5
                hostile_marker = "⚠️" if entity.hostile else ""
                lines.append(f"  {hostile_marker} {entity.name} ({entity.entity_type}) - {entity.distance:.0f} units")
        
        return "\n".join(lines)


# =============================================================================
# INI PARSING
# =============================================================================

def read_game_state(config: BridgeConfig) -> Optional[GameState]:
    """Read current game state from INI file."""
    if not config.state_path.exists():
        return None
    
    try:
        ini = configparser.ConfigParser()
        ini.read(config.state_path)
        
        # Parse player
        player = PlayerState(
            health=ini.getfloat("Player", "health", fallback=0),
            max_health=ini.getfloat("Player", "maxHealth", fallback=100),
            x=ini.getfloat("Player", "x", fallback=0),
            y=ini.getfloat("Player", "y", fallback=0),
            z=ini.getfloat("Player", "z", fallback=0),
            cell=ini.get("Player", "cell", fallback="Unknown"),
            weapon=ini.get("Player", "weapon", fallback="None"),
            caps=ini.getint("Player", "caps", fallback=0),
        )
        
        # Parse companion
        companion = CompanionState(
            health=ini.getfloat("Companion", "health", fallback=0),
            x=ini.getfloat("Companion", "x", fallback=0),
            y=ini.getfloat("Companion", "y", fallback=0),
            z=ini.getfloat("Companion", "z", fallback=0),
            current_behavior=ini.get("Status", "current", fallback="unknown"),
            current_goal=ini.get("Status", "destination", fallback=None),
        )
        
        # Parse nearby entities
        nearby = []
        entity_count = ini.getint("Nearby", "count", fallback=0)
        for i in range(entity_count):
            try:
                nearby.append(NearbyEntity(
                    name=ini.get("Nearby", f"entity{i}_name", fallback=f"Unknown_{i}"),
                    entity_type=ini.get("Nearby", f"entity{i}_type", fallback="unknown"),
                    distance=ini.getfloat("Nearby", f"entity{i}_dist", fallback=0),
                    hostile=ini.getboolean("Nearby", f"entity{i}_hostile", fallback=False),
                ))
            except Exception:
                continue
        
        # Parse context
        in_combat = ini.getboolean("Context", "inCombat", fallback=False)
        
        return GameState(
            timestamp=time.time(),
            player=player,
            companion=companion,
            nearby=nearby,
            in_combat=in_combat,
        )
        
    except Exception as e:
        print(f"Error reading game state: {e}")
        return None


def write_command(config: BridgeConfig, action: str, param1: str = "", param2: str = "", combat_mode: str = "") -> bool:
    """Write a command for the game to execute."""
    try:
        # Ensure directory exists
        config.command_path.parent.mkdir(parents=True, exist_ok=True)
        
        ini = configparser.ConfigParser()
        ini["Commands"] = {
            "action": action,
            "param1": param1,
            "param2": param2,
            "combatMode": combat_mode,
        }
        
        with open(config.command_path, 'w') as f:
            ini.write(f)
        
        return True
        
    except Exception as e:
        print(f"Error writing command: {e}")
        return False


# =============================================================================
# AGENT INTERFACE
# =============================================================================

class CompanionAgent:
    """
    The AI agent that decides what the companion should do.
    
    In the full version, this would interface with OpenClaw.
    For now, it's a simple rule-based system for testing.
    """
    
    def __init__(self):
        self.last_state: Optional[GameState] = None
        self.pending_goal: Optional[str] = None
    
    def decide(self, state: GameState) -> Optional[Dict[str, str]]:
        """
        Given current game state, decide what action to take.
        
        Returns a command dict or None if no action needed.
        """
        # For testing: just log state changes
        if self.last_state is None:
            print("\n" + state.to_prompt_context())
        elif self._state_changed(state):
            print("\n" + state.to_prompt_context())
        
        self.last_state = state
        
        # Example logic (replace with actual agent):
        
        # If in combat and passive, switch to defensive
        if state.in_combat and state.companion.current_behavior == "passive":
            return {"action": "combat", "param1": "defensive"}
        
        # If hostile detected and we're just following, alert
        hostiles = [e for e in state.nearby if e.hostile and e.distance < 500]
        if hostiles and not state.in_combat:
            # Could trigger a "say" command here
            pass
        
        return None
    
    def _state_changed(self, new_state: GameState) -> bool:
        """Check if state changed significantly."""
        if self.last_state is None:
            return True
        
        old = self.last_state
        
        # Check for significant changes
        if old.player.cell != new_state.player.cell:
            return True
        if old.in_combat != new_state.in_combat:
            return True
        if abs(old.player.health - new_state.player.health) > 10:
            return True
        
        return False


# =============================================================================
# MAIN LOOP
# =============================================================================

def run_bridge(config: BridgeConfig):
    """Main bridge loop."""
    print("=" * 60)
    print("OpenClaw Bridge for Fallout: New Vegas")
    print("=" * 60)
    print(f"State file: {config.state_path}")
    print(f"Command file: {config.command_path}")
    print(f"Poll interval: {config.poll_interval}s")
    print("=" * 60)
    print("Waiting for game state...")
    print("(Start the game with the OpenClaw mod enabled)")
    print()
    
    agent = CompanionAgent()
    
    try:
        while True:
            # Read current state
            state = read_game_state(config)
            
            if state:
                # Let agent decide
                command = agent.decide(state)
                
                # Write command if any
                if command:
                    write_command(
                        config,
                        action=command.get("action", ""),
                        param1=command.get("param1", ""),
                        param2=command.get("param2", ""),
                        combat_mode=command.get("combatMode", ""),
                    )
                    print(f">> Sent command: {command}")
            
            time.sleep(config.poll_interval)
            
    except KeyboardInterrupt:
        print("\nShutting down bridge...")


# =============================================================================
# ENTRY POINT
# =============================================================================

if __name__ == "__main__":
    # Allow overriding FNV path from environment or args
    fnv_path = os.environ.get("FNV_DATA_PATH")
    if len(sys.argv) > 1:
        fnv_path = sys.argv[1]
    
    config = BridgeConfig()
    if fnv_path:
        config.fnv_data_path = Path(fnv_path)
    
    run_bridge(config)
