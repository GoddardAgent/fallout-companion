# Fallout: New Vegas — Agentic Companion

> "Data, but in the Mojave."

An AI companion for Fallout: New Vegas that actually knows everything and can think for itself.

## Vision

Not a scripted follower. Not a chatbot overlay. A genuine agentic presence in the Mojave that:

- **Knows everything** — every item, location, quest, faction, piece of lore
- **Sees the world** — real-time awareness of surroundings, threats, opportunities  
- **Thinks for itself** — makes decisions, suggests strategies, takes initiative
- **Acts independently** — can run errands, scout ahead, gather resources
- **Has personality** — remembers your adventures, has opinions, speaks to you

## Project Codename

**Goddard** — loyal, clever, full of surprises. (A robot dog for the Wasteland.)

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                     KNOWLEDGE GRAPH (Neo4j)                     │
│         Locations • Items • NPCs • Quests • Community Tips      │
└───────────────────────────────┬─────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                          OPENCLAW                               │
│                                                                 │
│   ┌─────────────┐    ┌──────────────┐    ┌─────────────────┐   │
│   │ Observation │───▶│   Reasoning  │───▶│ Action Planning │   │
│   │   Parser    │    │  + KG Query  │    │                 │   │
│   └─────────────┘    └──────────────┘    └────────┬────────┘   │
│                                                    │            │
└────────────────────────────────────────────────────┼────────────┘
                     ▲                               │
                     │ read                          │ write
                     │                               ▼
               observations.json               commands.json
                     ▲                               │
                     │                               ▼
┌────────────────────┴───────────────────────────────────────────┐
│                    FALLOUT: NEW VEGAS + MOD                     │
│                                                                 │
│   ┌───────────────┐         ┌─────────────────────────────┐    │
│   │   Companion   │◀───────▶│     OpenClaw Bridge Mod     │    │
│   │     NPC       │         │  • State exporter (10s)     │    │
│   │   "Goddard"   │         │  • Command importer (10s)   │    │
│   └───────────────┘         │  • Package queue manager    │    │
│                             └─────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                       ELEVENLABS TTS                            │
│              Generated voice lines → game audio                 │
└─────────────────────────────────────────────────────────────────┘
```

---

## Design Constraints

### Latency Tolerance: ~1 minute

The agent doesn't need twitch reflexes. It operates at a **strategic level**:

| Timescale | Agent Role | Examples |
|-----------|------------|----------|
| Milliseconds | ❌ Not involved | Dodge, aim, shoot |
| Seconds | ⚠️ Minimal | Combat target selection |
| Minutes | ✅ Primary | Decide to scout, suggest strategy, run errand |
| Hours | ✅ Background | Track quests, remember locations, build knowledge |

**Implication:** Observations should be **stateful/summarized**, not raw frames. Actions should be **goals/behaviors**, not button presses.

---

## Observation Space

What the agent sees about the game world. Designed for latency tolerance.

### Core Observations (every ~10s)

```json
{
  "timestamp": 1707267600,
  "game_time": {"day": 3, "hour": 14, "minute": 30},
  
  "player": {
    "location": {
      "cell": "GoodspringsSource",
      "worldspace": "WastelandNV",
      "position": [1234.5, 5678.9, 100.0],
      "nearby_marker": "Goodsprings Source"
    },
    "health": {"current": 85, "max": 100},
    "ap": {"current": 70, "max": 90},
    "rads": 15,
    "active_effects": ["Well Rested"],
    "equipped_weapon": "9mm Pistol",
    "caps": 245,
    "weight": {"current": 120, "max": 200}
  },
  
  "companion": {
    "location": {"position": [1230.0, 5680.0, 100.0], "distance_to_player": 5.2},
    "health": {"current": 100, "max": 120},
    "equipped_weapon": "Hunting Rifle",
    "current_behavior": "following",
    "current_goal": null,
    "goal_queue": []
  },
  
  "nearby_entities": [
    {
      "id": "001234AB",
      "name": "Powder Ganger",
      "type": "npc",
      "faction": "PowderGangers",
      "disposition": "hostile",
      "distance": 45.5,
      "direction": "north",
      "health_percent": 100,
      "is_aware_of_player": false
    },
    {
      "id": "001234AC",
      "name": "Gecko",
      "type": "creature",
      "disposition": "hostile", 
      "distance": 120.0,
      "direction": "east"
    },
    {
      "id": "001234AD",
      "name": "Sunset Sarsaparilla",
      "type": "item",
      "distance": 8.0,
      "direction": "southwest"
    }
  ],
  
  "recent_events": [
    {"time": -30, "event": "player_entered_cell", "data": {"cell": "GoodspringsSource"}},
    {"time": -15, "event": "player_drew_weapon", "data": {"weapon": "9mm Pistol"}},
    {"time": -5, "event": "hostile_detected", "data": {"name": "Powder Ganger", "distance": 60}}
  ],
  
  "context": {
    "in_combat": false,
    "in_dialogue": false,
    "in_menu": false,
    "current_quest": "Ghost Town Gunfight",
    "quest_stage": 20
  }
}
```

### Extended Observations (on request or periodically)

- Full inventory list
- Known locations (discovered markers)
- Faction reputations
- Active quests and stages
- Companion inventory
- Recent dialogue/journal entries

### Design Principles

1. **Summarize, don't stream** — Send meaningful state, not raw data
2. **Include deltas** — `recent_events` captures what changed
3. **Spatial awareness** — Distance + direction, not raw coordinates for entities
4. **Context flags** — `in_combat`, `in_dialogue` to know when to act vs wait
5. **Temporal markers** — Timestamps so agent knows how stale data is

---

## Action Space

What the agent can command. Designed for goal-oriented behavior.

### Behavior Modes

Low-level stance changes, take effect immediately:

```json
{"type": "set_behavior", "mode": "follow"}        // Stay close to player
{"type": "set_behavior", "mode": "wait"}          // Hold position
{"type": "set_behavior", "mode": "sandbox"}       // Wander nearby, interact with objects
{"type": "set_behavior", "mode": "guard"}         // Guard current position
```

### Combat Posture

```json
{"type": "set_combat", "posture": "passive"}      // Never initiate, flee if attacked
{"type": "set_combat", "posture": "defensive"}    // Fight back only if attacked
{"type": "set_combat", "posture": "aggressive"}   // Attack any hostile in range
{"type": "set_combat", "posture": "player_target"} // Attack what player attacks
```

### Goals (Multi-step autonomous actions)

```json
{
  "type": "goal",
  "action": "travel",
  "destination": "Primm",
  "combat_override": "defensive",
  "on_complete": "wait"
}

{
  "type": "goal",
  "action": "acquire",
  "item": "Stimpak",
  "quantity": 5,
  "method": "purchase",           // purchase, pickup, loot
  "source": "Doc Mitchell",       // optional: specific vendor
  "location": "Goodsprings",
  "max_cost_per_unit": 50,        // budget constraint
  "on_complete": "return_to_player"
}

{
  "type": "goal",
  "action": "scout",
  "location": "Quarry Junction",
  "report_hostiles": true,
  "engage": false,
  "on_complete": "return_to_player"
}

{
  "type": "goal",
  "action": "deliver",
  "item": "Weapon Repair Kit",
  "target": "player",             // or NPC name
  "on_complete": "follow"
}
```

### Communication

```json
{
  "type": "say",
  "text": "Powder Gangers ahead. I count two. Want me to flank?",
  "priority": "normal"            // normal, urgent, whisper
}

{
  "type": "notify",               // Appears as on-screen text
  "text": "I found some 9mm ammo behind the counter."
}
```

### Queries (Ask for more information)

```json
{
  "type": "query",
  "request": "inventory",         // Request full inventory dump
}

{
  "type": "query", 
  "request": "path_distance",
  "destination": "Novac"          // How far away is this?
}
```

### Goal Queue

Commands can queue up. Agent can have a multi-step plan:

```json
{
  "commands": [
    {"type": "say", "text": "I'll grab supplies and meet you at Nipton."},
    {"type": "goal", "action": "travel", "destination": "Goodsprings"},
    {"type": "goal", "action": "acquire", "item": "Stimpak", "quantity": 10},
    {"type": "goal", "action": "acquire", "item": "9mm Ammo", "quantity": 100},
    {"type": "goal", "action": "travel", "destination": "Nipton"},
    {"type": "set_behavior", "mode": "wait"}
  ]
}
```

### Abort / Interrupt

```json
{"type": "abort_goals"}           // Clear goal queue, return to follow
{"type": "abort_current"}         // Cancel current goal, continue queue
```

---

## Latency-Tolerant Patterns

### Pattern 1: Announce Before Acting

Agent says what it's going to do, then does it over time:

```
[Agent observes: player health 30%, no stimpaks]
[Agent knows: Doc Mitchell sells stimpaks in Goodsprings, 2 min away]

Agent: "You're hurt and out of stimpaks. I'll run to Goodsprings and grab some.
        Stay safe — back in a few minutes."

[Goal: Travel Goodsprings → Acquire Stimpaks → Return]
```

### Pattern 2: Periodic Check-ins

While executing long goals, agent reports status:

```
[Goal in progress: Travel to Primm, 40% complete]

Agent: "Halfway to Primm. Ran into some geckos but handled them. ETA 3 minutes."
```

### Pattern 3: Combat Delegation

In combat, agent follows standing orders, not real-time commands:

```
[Combat starts]
[Agent has posture: defensive, target_priority: player_target]

Agent: "Contact! Following your lead."
[Agent attacks what player attacks, uses own judgment on positioning]
```

### Pattern 4: Abort on Player Action

If player fast-travels or enters combat, goals abort:

```
[Agent traveling to Novac]
[Player enters combat]

[Goal aborted automatically]
Agent: "Incoming! Heading back to help."
[Agent returns to player, enters combat]
```

---

## Voice Integration (ElevenLabs)

### Flow

1. Agent generates text response
2. Text sent to ElevenLabs API
3. Audio file returned
4. Audio played in-game (or as overlay)

### Personality Voice

- Calm, competent, slightly dry
- Knows they're an AI, leans into it occasionally
- Not robotic, but not trying too hard to be human
- Like Cortana meets Nick Valentine

### Audio Triggers

| Event | Voice Line Type |
|-------|-----------------|
| Entering new area | Brief observation |
| Spotting threat | Alert |
| Combat end | Status report |
| Finding loot | Notification |
| Goal complete | Report back |
| Player question | Conversational response |

---

## Knowledge Graph Schema

### Node Types

```cypher
// Core game entities
(:Location {name, cell_id, worldspace, x, y, z, type, danger_level})
(:Item {name, form_id, type, weight, value, effects, damage})
(:NPC {name, form_id, race, faction, essential, vendor})
(:Creature {name, type, level, resistances, attacks})
(:Faction {name, form_id})
(:Quest {name, form_id, stages, rewards})
(:Perk {name, requirements, effects})

// Community knowledge
(:Tip {text, source, upvotes, context_embedding})
(:Guide {title, url, summary})
```

### Relationships

```cypher
(:Item)-[:FOUND_AT {container, respawns}]->(:Location)
(:NPC)-[:LOCATED_AT]->(:Location)
(:NPC)-[:SELLS]->(:Item)
(:NPC)-[:MEMBER_OF]->(:Faction)
(:Faction)-[:HOSTILE_TO]->(:Faction)
(:Faction)-[:ALLIED_WITH]->(:Faction)
(:Quest)-[:GIVEN_BY]->(:NPC)
(:Quest)-[:REWARDS]->(:Item)
(:Quest)-[:REQUIRES]->(:Item)
(:Creature)-[:SPAWNS_AT]->(:Location)
(:Creature)-[:DROPS]->(:Item)
(:Creature)-[:WEAK_TO {damage_type}]->(:DamageType)
(:Location)-[:CONNECTS_TO {distance}]->(:Location)
(:Tip)-[:ABOUT]->(:Item|:Location|:Quest|:NPC)
```

---

## Implementation Phases

### Phase 1: Proof of Concept
- [ ] Basic mod that dumps game state to JSON
- [ ] Basic mod that reads commands from JSON  
- [ ] Companion changes behavior based on commands
- [ ] OpenClaw reads state, writes simple commands
- [ ] End-to-end loop working

### Phase 2: Knowledge Graph
- [ ] Neo4j schema created
- [ ] Nukapedia scraper for locations + items
- [ ] Basic query integration in OpenClaw
- [ ] Agent can answer "where is X?" questions

### Phase 3: Rich Behaviors
- [ ] Goal-based command queue
- [ ] Travel + acquire actions working
- [ ] Combat posture system
- [ ] Status reporting

### Phase 4: Voice
- [ ] ElevenLabs integration
- [ ] Audio playback in game (or overlay)
- [ ] Personality tuning

### Phase 5: Polish
- [ ] Reddit/community tips ingested
- [ ] Robust error handling
- [ ] Player preference learning
- [ ] Demo video production

---

## Research Findings: What's Possible Out of the Box

### AI Packages (Built-in NPC Behaviors)

The Gamebryo engine has a robust package system. NPCs can be given stacks of behaviors:

| Package Type | Description |
|--------------|-------------|
| **Travel** | Path to a destination using navmesh |
| **Follow** | Follow a target actor, maintain distance |
| **Guard** | Stay near a point, watch for hostiles |
| **Sandbox** | Wander in area, interact with objects |
| **Find** | Search for and acquire an item |
| **Escort/Accompany** | Escort an actor to a destination |
| **Patrol** | Move between waypoints |
| **Eat/Sleep** | Use food items, sleep in beds |

### Package Flags (Fine-Grained Control)

Each package can have flags:
- **Must Complete** — Don't stop until done
- **Continue During Combat** — Keep executing while fighting
- **Defensive Combat** — Only fight if attacked first
- **Pretend In Combat** — Move cover-to-cover even without enemies
- **Always Run/Sneak** — Movement style
- **Weapon Drawn/Unequipped** — Weapon visibility

### Runtime Package Control

```
ActorRef.AddScriptPackage MyTravelPackage
; Package takes priority until complete or removed

ActorRef.EvaluatePackage
; Force re-evaluation of package stack

ActorRef.RemoveScriptPackage
; Remove the injected package
```

**Key insight:** We don't need to reimplement pathfinding or combat. We inject high-level packages and the engine handles the rest.

### File I/O via JIP LN NVSE

JIP adds INI file functions that work from game scripts:

```
; Read from Data\config\openclaw.ini
set sValue to GetINIString "Commands:behavior" "openclaw.ini"

; Write to Data\config\openclaw.ini  
SetINIString "State:playerHealth" "85" "openclaw.ini"

; Check if file exists
set bExists to FileExists "config\openclaw.ini"
```

**Communication protocol:** 
- Mod writes `gamestate.ini` with current state
- OpenClaw reads it, decides, writes `commands.ini`
- Mod reads `commands.ini` and injects appropriate packages

### NPC Speech

```
CompanionRef.Say SomeDialogueTopic
CompanionRef.SayTo PlayerRef SomeDialogueTopic
```

For dynamic speech (ElevenLabs), we'd either:
1. Play audio externally (overlay)
2. Generate voice files and hot-load them (complex)
3. Use subtitles only in-game, voice in overlay

---

## Mod Architecture (Revised)

### Required Mods/Tools
1. **NVSE** — New Vegas Script Extender
2. **JIP LN NVSE** — Extended functions including file I/O
3. **GECK** — For creating the ESP

### ESP Contents

**Companion NPC**
- Custom actor (or script attached to existing follower)
- Base packages for default behavior (follow player)

**Quest Script (runs continuously)**
```
; Pseudocode for the main loop
scn OpenClawBridgeScript

float fTimer
string_var sCommand

Begin GameMode
    set fTimer to fTimer + GetSecondsPassed
    
    if fTimer >= 10  ; Every 10 seconds
        ; Write current state
        call WriteGameState
        
        ; Read commands
        set sCommand to GetINIString "Commands:action" "openclaw.ini"
        
        if sCommand == "travel"
            call HandleTravelCommand
        elseif sCommand == "follow"
            CompanionRef.AddScriptPackage FollowPlayerPackage
        elseif sCommand == "guard"
            CompanionRef.AddScriptPackage GuardHerePackage
        ; etc.
        
        ; Clear command
        SetINIString "Commands:action" "" "openclaw.ini"
        
        set fTimer to 0
    endif
End
```

**Pre-built Packages**
- `FollowPlayerPackage` — Default follow behavior
- `TravelToMarkerPackage` — Go to an XMarker we move dynamically
- `GuardCurrentPositionPackage` — Stay and guard
- `CombatAggressivePackage` — Attack hostiles in range
- `CombatDefensivePackage` — Only fight if attacked
- `SandboxNearPlayerPackage` — Wander nearby

### State Output (gamestate.ini)

```ini
[Player]
health=85
maxHealth=100
x=1234.5
y=5678.9
cell=GoodspringsSource
weapon=9mm Pistol

[Companion]
health=100
x=1230.0
y=5680.0
behavior=following
goalActive=false

[Nearby]
count=3
entity0=PowderGanger|npc|hostile|45
entity1=Gecko|creature|hostile|120
entity2=SunsetSarsaparilla|item|neutral|8

[Context]
inCombat=false
inDialogue=false
questName=Ghost Town Gunfight
questStage=20
timestamp=1707267600
```

### Command Input (commands.ini)

```ini
[Commands]
action=travel
destination=Primm
combatMode=defensive

[Speech]
text=I'll head to Primm and grab supplies. Back in a few.
priority=normal
```

---

## Proof of Concept Plan

### Phase 0: Minimal Viable Loop

**Goal:** Prove we can control an NPC from outside the game.

1. Create simple ESP with:
   - One companion NPC
   - Quest script that reads `commands.ini` every 10 seconds
   - Basic package switching (follow/wait/travel)

2. Create Python script that:
   - Writes commands to `commands.ini`
   - Reads state from `gamestate.ini`
   - Logs what's happening

3. Test manually:
   - Start game with mod
   - Run Python script
   - Change commands, watch NPC react

**No OpenClaw integration yet** — just proving the bridge works.

### Phase 0.5: State Reporting

Add state dump to the mod:
- Player position, health, weapon
- Companion status
- Nearby entities (loop through refs in loaded cells)

### Phase 1: OpenClaw Integration

Wire up the Python bridge to OpenClaw:
- State → prompt context
- Agent reasoning → command output
- Test with simple scenarios

---

## Open Questions

1. **Companion identity** — Custom NPC or existing follower (ED-E, Rex)?
2. **Transaction handling** — Can companion actually buy things, or do we simulate it?
3. **Audio delivery** — In-game audio or external overlay?
4. **Multiplayer potential** — Tale of Two Wastelands / co-op mods?
5. **Performance** — How much state can we dump without lag?
6. **Dynamic destinations** — How to set travel target at runtime? (MoveTo XMarker?)

---

## Success Metrics

- [ ] Agent can navigate to a location independently
- [ ] Agent can answer lore questions correctly
- [ ] Agent suggests contextually relevant tactics
- [ ] Agent feels like a companion, not a tool
- [ ] Clip-worthy moments happen naturally
- [ ] People want to try it themselves
