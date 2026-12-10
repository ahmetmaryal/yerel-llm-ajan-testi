#!/usr/bin/env bash
set -euo pipefail

CASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WS="$CASE_DIR/workspace"

rm -rf "$WS"
mkdir -p "$WS"

cat << 'EOF_MD' > "$WS/SPEC.md"
# Voxel Pagoda 3D Scene Specification

Create a self-contained, single-file interactive 3D voxel pagoda scene saved as `pagoda.html`.

## Structural & Visual Requirements
1. **Single-File Delivery:** Everything (HTML, CSS, JavaScript, Three.js import via CDN or inline module) must be contained inside `pagoda.html` so it opens directly in any modern browser.
2. **Step-by-Step Modular Construction:** Organize the JavaScript code into distinct builder functions before assembling the scene:
   - `buildTerrainAndPond()` — terraced voxel island base, stone pathway, and reflective water pond.
   - `buildPagodaTier(level, width, height, yOffset)` — multi-tiered traditional pagoda floors (at least 5 tiers) with upturned voxel eaves, wooden columns, and warm lantern lighting.
   - `buildSpireAndFinial(topY)` — roof spire and ornamental finial on the top tier.
   - `buildEnvironmentDetails()` — voxel cherry blossom / pine trees, stone lanterns, and wooden bridge.
3. **Lighting, Atmosphere & Controls:**
   - Include directional sunlight with soft shadows, ambient/hemisphere fill light, and warm point lights inside the pagoda tiers.
   - Include OrbitControls (or smooth mouse drag + zoom camera controls) and subtle animated particles (falling petals or fireflies).
EOF_MD
