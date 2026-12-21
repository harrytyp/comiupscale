# Inventory HD Fix - Root Cause & Solution

> **Date:** July 6, 2026
> **Version:** v0.0.53+
> **Status:** ✅ Inventory background (obj 114) rendered in HD
> **Open:** Inventory item icons still SD

---

## 1. The Problem

The HD inventory background (`0003_inventory-bg-object_0000.png`, obj_nr=114) was never shown in HD. 17+ build attempts (v0.0.26-v0.0.52) did not manage to display the inventory correctly in HD.

### Symptoms
- Inventory always SD (v0.0.26 baseline)
- Inventory NEVER visible (v0.0.27)
- Inventory PERMANENTLY visible, not interactable (v0.0.28-32)
- HD texture fragments top left (v0.0.40-48)
- "Off by one pixel" culling (v0.0.50-52)

---

## 2. The Render Paths

### Path A: Verb System -> drawVerbBitmap -> Step 2.8 (NEVER worked)

V8 scripts -> `o8_verbOps` -> `SO_VERB_IMAGE` -> `setVerbObject()` -> `drawVerbBitmap()` -> `_hdVerbSurface` -> step 2.8 compositing.

**Why dead:** `setVerbObject()` has a guard:
```cpp
if (whereIsObject(object) == WIO_FLOBJECT)
    error("Can't grab verb image from flobject");
```
The inventory background (obj 114) is a FLOBJ (`fl_object_index=3`) -> `SO_VERB_IMAGE` would crash. The V8 scripts never call it. `hd_obj_nr` stays 0 on all verb slots. `drawVerbBitmap` is never called for the inventory.

**Additionally:** `_hdVerbDrawCount` (incremented by drawVerbBitmap) was always 0 -> wrong "inventory closed" signal.

### Path B: Step 2.5 FLOBJ Compositing (the right path)

`renderHDComposite()` -> step 2.5 -> iterates `_objs[]` backwards -> loads HD texture for obj 114 from room 3 -> positions at `od.x_pos/y_pos` -> culling -> alpha blending.

**Why culled?** The culling check compares 8-bit pixels in the object area with the clean background. With inventory open: 258,743 visible pixels of 302,080 (85.7%). Threshold was 151,040 (50%). Actually passed easily - but `inventoryActive` was **always false**, which activated an additional force-cull threshold:
```cpp
if (!inventoryActive)
    threshold = MAX(threshold, visiblePixels + 1); // force cull
```
-> `threshold = MAX(151040, 258744) = 258744 > 258743` -> CULLED **by 1 pixel**.

---

## 3. The Solution (v0.0.53)

### Problem: `inventoryActive` was never set

The variable `inventoryActive` was initialized to `false` and was NEVER set to `true`. The original approach (verb system signal) never worked because `setVerbObject` is never called.

### Solution: cursor (obj=105) as binary signal

The `system-cursor-icon` FLOBJ (obj_nr=105, fl=4) is visible in the 8-bit composite:
- **Inventory CLOSED:** 0 visible pixels (cursor is drawn as hardware/software overlay, not in the 8-bit composite)
- **Inventory OPEN:** ~3,000 visible pixels (script draws the cursor as FLOBJ in the composite)

-> Perfect binary signal.

### Implementation (gfx.cpp, after the pixel scan):

```cpp
// Real-time inventory detection using cursor (obj=105) visibility.
if (od.obj_nr == 105 && od.fl_object_index != 0 && visiblePixels > 100)
    inventoryActive = true;
```

This sets `inventoryActive=true` as soon as the cursor is visible in the 8-bit composite. For obj=114 (large FLOBJ) the force-cull threshold then drops out, and the normal 50% threshold (151,040) applies -> 258,743 > 151,040 -> **RENDER**.

### Why does this work?

| Object | State | visiblePixels | Threshold at invActive=false | Threshold at invActive=true | Result |
|--------|-------|--------------|-------------------------------|-------------------------------|----------|
| obj=105 (cursor) | closed | 0 | 1 (force) | - | CULL |
| obj=105 (cursor) | open | 3,045 | 1 (force) | - | RENDER |
| obj=114 (bg) | closed | 57,755 | 151,040 | - | CULL |
| obj=114 (bg) | open | 258,743 | 258,744 (off by 1!) | 151,040 | **RENDER** ✓ |

---

## 4. Logging Development

The debug logs went through several iterations:

| Version | Method | Problem |
|---------|---------|---------|
| v0.0.30 | `warning("HDDBG ...")` | Console output, no file |
| v0.0.47 | `hd_state.log` with DumpFile | Only last frame (truncate) |
| v0.0.50 | `hdPrintf()` -> buffer | Buffer overflowed with STATE dumps |
| v0.0.51 | Persistent buffer + append | Read-modify-write up to 64KB->truncate |
| v0.0.54 | **Buffer-only: 24KB->file** | ✅ Clean: ~100 frames history |

### Current log entries:
- `--- frame=N room=N ---` - frame header
- `POS obj=114 ...` - position of the inventory background
- `CULL/RENDER obj=114 ...` - culling decision
- `KEY 'i' (0x69)` - keyboard input
- `MOUSE LCLICK/RCLICK pos=(x,y)` - mouse clicks
- `setVerbObject: ...` - if the verb system ever fires
- `drawVerbBitmap ...` - if the verb bitmap is ever loaded
- `step2.8 verb-overlay ...` - step 2.8 compositing

---

## 5. Outlook

**Inventory icons:** the HD textures for inventory items (obj 117-274, room 3) exist in `/hd/objects/`. They are currently not rendered in HD yet. Possible causes:
- Culling in step 2.5 kills them (main virt screen diff shows no change because inventory lies on verb virt screen)
- Positions are (0,0) -> wrong HD position
- No `setVerbObject` -> no drawVerbBitmap -> no HD load attempt

**Next steps:**
1. Build input recorder (record keys/mouse)
2. Automated replay of the inputs
3. Debugging of the inventory icons with input recorder
