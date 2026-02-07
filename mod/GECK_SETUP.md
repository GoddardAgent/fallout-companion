# GECK Setup Guide

How to create the OpenClaw Companion mod in the Garden of Eden Creation Kit.

## Prerequisites

1. **GECK installed** — Download from [geck.bethsoft.com](https://geck.bethsoft.com)
2. **NVSE installed** — Required for extended scripting
3. **JIP LN NVSE installed** — Required for file I/O functions
4. **FalloutNV.esm loaded** — Base game master file

## Step 1: Create a New Plugin

1. Open GECK
2. File → Data → Check `FalloutNV.esm` → Set Active File to create new
3. Click OK
4. Save as `OpenClawCompanion.esp`

## Step 2: Create AI Packages

We need several packages for different behaviors.

### Package: OCWaitHerePackage

1. Navigate to Actors → Packages
2. Right-click → New
3. **ID:** `OCWaitHerePackage`
4. **Type:** Sandbox
5. **Location Tab:**
   - Location: Near Current Location
   - Radius: 50
6. **Flags Tab:**
   - ☑ Must Complete
   - ☑ Defensive Combat
7. Click OK

### Package: OCGuardHerePackage

1. Create new package
2. **ID:** `OCGuardHerePackage`  
3. **Type:** Guard
4. **Location Tab:**
   - Location: Near Current Location
   - Radius: 100
5. **Flags Tab:**
   - ☑ Must Complete
   - ☑ Weapons Drawn (optional)
6. Click OK

### Package: OCTravelToMarkerPackage

1. Create new package
2. **ID:** `OCTravelToMarkerPackage`
3. **Type:** Travel
4. **Travel Tab:**
   - Destination: Near Reference → Select `OCTravelTargetMarker` (create this first, see below)
   - Radius: 100
5. **Flags Tab:**
   - ☑ Must Complete
   - ☑ Must Reach Location
   - ☑ Continue During Combat (optional)
   - ☑ Defensive Combat
6. Click OK

### Package: OCFollowPlayerPackage

1. Create new package
2. **ID:** `OCFollowPlayerPackage`
3. **Type:** Follow
4. **Follow Tab:**
   - Target: Player
   - Distance: 150
5. **Flags Tab:**
   - ☑ Defensive Combat
6. Click OK

## Step 3: Create Travel Target Marker

We need an XMarker that we can move around to set travel destinations.

1. Navigate to World Objects → Static
2. Find `XMarkerHeading` in the list
3. Open the render window
4. Place an XMarker somewhere in the world (Goodsprings works)
5. Double-click it to open properties
6. Set Reference ID: `OCTravelTargetMarker`
7. ☑ Initially Disabled (we don't want it visible)
8. Click OK

## Step 4: Create Combat Styles

Navigate to Actors → Combat Style

### OCPassiveCombat
- **General Tab:**
  - Chance none attack mult: 1.0 (won't attack)
- **Melee Tab:**
  - Offensive mult: 0
  - Defensive mult: 1.0

### OCDefensiveCombat  
- Copy from DefaultCombatStyle
- Lower offensive multipliers
- Higher defensive multipliers

### OCAggressiveCombat
- Copy from DefaultCombatStyle
- Higher offensive multipliers
- Attack dist mult: 1.5

## Step 5: Create the Quest

1. Navigate to Character → Quest
2. Right-click → New
3. **ID:** `OCBridgeQuest`
4. **Name:** OpenClaw Bridge
5. **Priority:** 50
6. ☑ Start Game Enabled
7. ☑ Run Once (uncheck - we want it always running)
8. Click OK

### Add the Script

1. Open the quest
2. Go to the Quest Stages tab (not needed, but good practice)
3. Click the "..." button next to Script
4. Create new script
5. Copy the contents of `scripts/OpenClawBridge.gek`
6. Compile
7. Attach to quest

## Step 6: Create Companion (Optional)

If creating a custom companion instead of using existing ones:

1. Navigate to Actors → Actor
2. Create new actor
3. Set up appearance, stats, etc.
4. Add the follow package as default
5. Set as teammate-able

For testing, you can attach the bridge script to an existing companion like ED-E or Rex.

## Step 7: Create Message Form

For the "say" command:

1. Navigate to Miscellaneous → Message
2. Create new: `OCDynamicMessage`
3. Message Text: `%s`
4. ☑ Message Box (or leave unchecked for corner message)

## Step 8: Create Config Directory

The mod expects files at:
```
Data/config/openclaw/gamestate.ini
Data/config/openclaw/commands.ini
```

Create this folder structure manually, or the mod can create it on first run (if using JIP's folder creation).

## Step 9: Save and Test

1. Save the plugin
2. Enable in mod manager or Data Files
3. Start game
4. Open console (~)
5. Type: `startquest OCBridgeQuest` (if not auto-starting)
6. Recruit a companion
7. Run the Python bridge

## File Locations Reference

```
Fallout New Vegas/
├── Data/
│   ├── OpenClawCompanion.esp        # Your mod
│   ├── config/
│   │   └── openclaw/
│   │       ├── gamestate.ini        # Written by mod
│   │       └── commands.ini         # Read by mod
│   └── NVSE/
│       └── plugins/
│           └── jip_nvse.dll         # JIP plugin
└── nvse_loader.exe                   # NVSE launcher
```

## Debugging

### Console Commands

```
; Check if quest is running
GetQuestRunning OCBridgeQuest

; Show companion reference
player.GetPlayerTeammateRef

; Force package evaluation
<companion_ref>.EvaluatePackage

; Add travel package manually
<companion_ref>.AddScriptPackage OCTravelToMarkerPackage
```

### Common Issues

1. **Companion not responding:** Check if quest script is running
2. **INI not being read:** Ensure JIP LN NVSE is installed
3. **Travel not working:** Check if travel marker exists and is placed
4. **No state output:** Console print should show "OpenClaw Bridge initialized"

## Next Steps

Once basic commands work:
1. Add more destinations to the travel lookup
2. Add entity scanning for nearby detection
3. Add inventory access
4. Add dialogue/audio integration
