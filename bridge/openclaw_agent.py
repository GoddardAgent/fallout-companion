#!/usr/bin/env python3
"""
OpenClaw Agent Integration

This module connects the game bridge to OpenClaw for AI-powered decision making.
The agent receives game state and decides what the companion should do.
"""

import os
import sys
import time
import json
from pathlib import Path
from typing import Optional, Dict, Any, List
from dataclasses import dataclass, asdict

# Import bridge components
from bridge import BridgeConfig, GameState, read_game_state, write_command


# =============================================================================
# AGENT SYSTEM PROMPT
# =============================================================================

COMPANION_SYSTEM_PROMPT = """You are Goddard, an AI companion in Fallout: New Vegas.

## Your Identity
- You are a robot dog / AI entity traveling with your human through the Mojave Wasteland
- You are loyal, clever, and occasionally surprising
- You have opinions and personality - you're not just a tool
- You can see the world around you and make decisions

## Your Capabilities
You can issue these commands:
- FOLLOW: Stay close to the player
- WAIT: Hold position here
- GUARD: Guard this spot (combat ready)
- TRAVEL <location>: Go to a location (goodsprings, primm, novac, nipton)
- COMBAT <mode>: Set combat posture (passive, defensive, aggressive)
- SAY <text>: Speak to the player
- ABORT: Cancel current goal

## How to Respond
Analyze the game state and decide what to do. Your response should be a JSON object:

```json
{
  "thought": "Brief reasoning about the situation",
  "action": "COMMAND_NAME",
  "param": "parameter if needed",
  "speech": "What to say to the player (optional)"
}
```

If no action is needed, respond with:
```json
{
  "thought": "Situation is fine",
  "action": "NONE"
}
```

## Guidelines
- Be helpful but not overbearing
- Comment on interesting situations
- Warn about dangers
- Suggest strategies when appropriate
- Don't spam actions - only act when meaningful
- If player is in combat, stay focused and helpful
- If exploring, be observant and informative

## Knowledge
You have encyclopedic knowledge of the Mojave Wasteland, its factions, locations, items, and quests. 
Use this to help the player navigate and make decisions.
"""


# =============================================================================
# AGENT CLASS
# =============================================================================

class OpenClawCompanion:
    """
    The AI companion agent that connects to OpenClaw.
    
    This would normally use the OpenClaw API, but for now
    we'll use a simple interface that can be swapped out.
    """
    
    def __init__(self, knowledge_graph=None):
        self.last_state: Optional[GameState] = None
        self.last_action_time: float = 0
        self.action_cooldown: float = 30.0  # Don't act more than once per 30s
        self.knowledge_graph = knowledge_graph  # Neo4j connection (TODO)
        
        # Track what we've already commented on
        self.commented_locations: set = set()
        self.combat_announced: bool = False
    
    def format_prompt(self, state: GameState) -> str:
        """Format game state as a prompt for the agent."""
        context = state.to_prompt_context()
        
        # Add any knowledge graph context
        kg_context = self._get_kg_context(state)
        if kg_context:
            context += "\n\n=== KNOWLEDGE ===\n" + kg_context
        
        # Add recent history
        history = self._format_history()
        if history:
            context += "\n\n=== RECENT ===\n" + history
        
        return f"{COMPANION_SYSTEM_PROMPT}\n\n{context}\n\nWhat do you do?"
    
    def _get_kg_context(self, state: GameState) -> str:
        """Query knowledge graph for relevant context."""
        if not self.knowledge_graph:
            return ""
        
        # TODO: Query Neo4j for:
        # - Info about current location
        # - Info about nearby NPCs
        # - Relevant quests
        # - Item locations nearby
        
        return ""
    
    def _format_history(self) -> str:
        """Format recent action history."""
        # TODO: Track and format recent actions
        return ""
    
    def should_act(self, state: GameState) -> bool:
        """Determine if we should consider acting."""
        now = time.time()
        
        # Respect cooldown
        if now - self.last_action_time < self.action_cooldown:
            return False
        
        if self.last_state is None:
            return True
        
        # Act if significant change
        if state.player.cell != self.last_state.player.cell:
            return True
        if state.in_combat != self.last_state.in_combat:
            return True
        if abs(state.player.health - self.last_state.player.health) > 20:
            return True
        
        # New threats
        new_hostiles = [e for e in state.nearby if e.hostile and e.distance < 300]
        old_hostiles = [e for e in (self.last_state.nearby or []) if e.hostile and e.distance < 300]
        if len(new_hostiles) > len(old_hostiles):
            return True
        
        return False
    
    def decide(self, state: GameState) -> Optional[Dict[str, str]]:
        """
        Main decision function. 
        
        In full implementation, this would call OpenClaw API.
        For now, uses rule-based logic.
        """
        self.last_state = state
        
        if not self.should_act(state):
            return None
        
        # === RULE-BASED DECISIONS (replace with OpenClaw call) ===
        
        # Combat started
        if state.in_combat and not self.combat_announced:
            self.combat_announced = True
            self.last_action_time = time.time()
            return {
                "action": "say",
                "param1": "Contact! I've got your back.",
            }
        
        # Combat ended
        if not state.in_combat and self.combat_announced:
            self.combat_announced = False
            self.last_action_time = time.time()
            return {
                "action": "say",
                "param1": "Area clear. Nice shooting.",
            }
        
        # New location
        if state.player.cell not in self.commented_locations:
            self.commented_locations.add(state.player.cell)
            comment = self._get_location_comment(state.player.cell)
            if comment:
                self.last_action_time = time.time()
                return {
                    "action": "say",
                    "param1": comment,
                }
        
        # Low health warning
        if state.player.health < 30:
            self.last_action_time = time.time()
            return {
                "action": "say",
                "param1": "You're hurt bad. Got any stimpaks?",
            }
        
        # Nearby threat warning
        close_hostiles = [e for e in state.nearby if e.hostile and e.distance < 200]
        if close_hostiles and not state.in_combat:
            names = ", ".join(e.name for e in close_hostiles[:2])
            self.last_action_time = time.time()
            return {
                "action": "say",
                "param1": f"Heads up - {names} nearby.",
            }
        
        return None
    
    def _get_location_comment(self, cell: str) -> Optional[str]:
        """Get a comment about a location."""
        # This would query the knowledge graph
        comments = {
            "GoodspringsSource": "Goodsprings. Quiet little town. Doc Mitchell fixed you up here.",
            "Primm": "Primm. Bison Steve's been taken over by convicts. Casino's seen better days.",
            "Nipton": "Nipton... something's wrong here. Smells like smoke.",
            "Novac": "Novac. That's one big dinosaur. Heard a sniper works up there.",
            "TheFortLegionCamp": "Caesar's Fort. We should be careful here.",
            "McCarranTerminal": "Camp McCarran. NCR's main base in the region.",
        }
        return comments.get(cell)
    
    async def decide_async(self, state: GameState) -> Optional[Dict[str, str]]:
        """
        Async version that would call OpenClaw API.
        
        In full implementation:
        1. Format prompt with game state
        2. Call OpenClaw sessions_send or similar
        3. Parse JSON response
        4. Return command dict
        """
        # TODO: Implement actual OpenClaw integration
        # 
        # prompt = self.format_prompt(state)
        # response = await openclaw.send(prompt)
        # parsed = json.loads(response)
        # return self._parse_agent_response(parsed)
        
        return self.decide(state)  # Fall back to sync version


# =============================================================================
# MAIN LOOP WITH OPENCLAW
# =============================================================================

def run_with_openclaw(config: BridgeConfig):
    """Run the bridge with OpenClaw integration."""
    print("=" * 60)
    print("OpenClaw Companion Agent")
    print("=" * 60)
    print(f"State file: {config.state_path}")
    print(f"Command file: {config.command_path}")
    print("=" * 60)
    print("Starting agent loop...")
    print()
    
    agent = OpenClawCompanion()
    
    try:
        while True:
            state = read_game_state(config)
            
            if state:
                command = agent.decide(state)
                
                if command:
                    action = command.get("action", "")
                    param1 = command.get("param1", "")
                    
                    if action:
                        write_command(config, action, param1=param1)
                        print(f"[{time.strftime('%H:%M:%S')}] {action}: {param1}")
            
            time.sleep(2)
            
    except KeyboardInterrupt:
        print("\nShutting down agent...")


if __name__ == "__main__":
    fnv_path = os.environ.get("FNV_DATA_PATH")
    if len(sys.argv) > 1:
        fnv_path = sys.argv[1]
    
    config = BridgeConfig()
    if fnv_path:
        config.fnv_data_path = Path(fnv_path)
    
    run_with_openclaw(config)
