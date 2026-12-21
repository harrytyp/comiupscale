# Input Session Log - July 6, 2026

> Extracted from `hd_state.log` (v0.0.54)
> Room 9 (Cannon Room), frames 92-215

---

## Timeline

| Frame | Event | Description |
|-------|-------|-------------|
| 92-102 | - | Normal gameplay, inventory closed, `visible~53K` |
| **103** | `KEY 0x1b` | **Escape** - skip cutscene |
| 104-119 | - | Normal gameplay, `visible~57K` |
| **120** | `MOUSE RCLICK pos=(405,337)` | **Right click - inventory opens!** ✅ |
| 121-149 | - | Inventory OPEN, `RENDER`, `visible~258K`, `invActive=1` |
| **150** | `MOUSE LCLICK pos=(168,201)` | **Left click** - probably item selected |
| 151-182 | - | Inventory OPEN, `RENDER` |
| **183** | - | **Inventory closes** (automatically?), `CULL`, `visible~57K` |
| 184-206 | - | Normal gameplay, `visible~61K` |
| **207** | `MOUSE RCLICK pos=(364,243)` | **Right click** - inventory does NOT open immediately |
| 208-210 | - | Transition, `visible~59K`, `invActive=0` |
| **211** | `MOUSE RCLICK pos=(364,243)` | **2nd right click** - inventory now open ✅ |
| 212-215 | - | Inventory OPEN, `RENDER` |

---

## Important Observations

### 1. Inventory Objects
- Frame 120: `step2.5 objects: loaded=7 skipped=0 culled=2` - **7 HD textures loaded**
- Frame 210: `step2.5 objects: loaded=2 skipped=0 culled=7` - **7 FLOBJs culled** (inventory closed)
- Frame 120&150: `step2.6b ui-overlay: pixels=0`
- Frame 210: `step2.6b ui-overlay: pixels=24112`

### 2. Cursor Detection Works ✅
- Inventory closed: `visible~53K-61K`, `invActive=0` -> CULL
- Inventory open: `visible~258K`, `invActive=1` -> RENDER
- Only delay: 1 frame delay on opening (frame 207->211)

### 3. Open Questions
- **Why `culled=2` with inventory open?** Which 2 FLOBJs were culled?
- **Which 7 were loaded?** Do they include the inventory icons?
- **`step2.6b ui-overlay: 24112`** at frame 210 - what is that?
