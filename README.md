# Fallout: New Vegas — Agentic Companion

> An AI companion that actually thinks.

## Project Structure

```
fallout-companion/
├── mod/
│   ├── scripts/           # GECK script sources
│   │   └── OpenClawBridge.gek
│   └── packages/          # Package definitions (for GECK)
├── bridge/
│   ├── bridge.py          # Main bridge script
│   ├── watcher.py         # File watcher
│   └── test_commands.py   # Manual testing CLI
├── docs/
│   └── ...
├── DESIGN.md              # Full design document
└── README.md
```

## Requirements

### Game Side
- Fallout: New Vegas (Steam or GOG)
- [NVSE](https://github.com/xNVSE/NVSE) — New Vegas Script Extender
- [JIP LN NVSE](https://www.nexusmods.com/newvegas/mods/58277) — Extended functions

### Development
- [GECK](https://geck.bethsoft.com/) — Garden of Eden Creation Kit
- Python 3.10+

## Quick Start (Testing the Bridge)

1. Install NVSE and JIP LN NVSE
2. Copy `mod/OpenClawCompanion.esp` to `Fallout New Vegas/Data/`
3. Create folder: `Fallout New Vegas/Data/config/`
4. Run `python bridge/test_commands.py`
5. Start the game, load a save with a companion

## How It Works

```
Game ←──(INI files)──→ Python Bridge ←──→ OpenClaw
```

Every 10 seconds:
1. Mod writes game state to `Data/config/gamestate.ini`
2. Bridge reads state, sends to OpenClaw
3. OpenClaw decides action, bridge writes to `Data/config/commands.ini`
4. Mod reads commands, injects appropriate AI package

## Commands

| Command | Effect |
|---------|--------|
| `follow` | Follow the player |
| `wait` | Stay at current position |
| `guard` | Guard current position (combat ready) |
| `travel <location>` | Travel to a map marker |
| `combat passive` | Never attack |
| `combat defensive` | Only attack if attacked |
| `combat aggressive` | Attack all hostiles |

## Status

- [x] Design document
- [ ] Mod ESP created
- [ ] Bridge script working
- [ ] OpenClaw integration
- [ ] Knowledge graph
- [ ] Voice integration
