# Ascent

Ascent is a vertical platformer built with Pygame.
Climb through 3 tall levels, collect coins, stomp enemies, and defeat the summit boss.

## Features
- 3 vertical climbing levels with camera follow
- Static + moving platforms
- Double jump, dash, coyote time, jump buffer
- Enemy stomps and boss fight with projectiles
- Coins, shield gems, score/combo system
- Start, game over, and win screens

## Controls
- Move: Arrow keys or WASD
- Jump / Double jump: Space
- Dash: Left Shift or Right Shift
- Start game: Enter
- Restart after lose/win: R

## Run locally
1. Create and activate a virtual environment
2. Install dependencies:
   pip install -r requirements.txt
3. Run:
   python main.py

## Build browser version (itch.io)
1. Run:
   ./build_web.ps1
2. Output folder:
   web_src/build/web
3. Upload all files from `web_src/build/web` to your itch project as an HTML game.

## Test browser build locally
1. Run:
   ./serve_web.ps1
2. Open:
   http://127.0.0.1:8010
3. This serves the built export directly, which matches what you will upload to itch.io.
