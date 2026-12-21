# COMI V8 Rendering Pipeline - Technical Documentation

> **Stand:** July 2026  
> **Goal:** Understand all rendering mechanisms in Curse of Monkey Island (ScummVM V8),  
> especially for the HD compositing extension (comiupscale).

---

## 1. Overview: The Frame Loop

Every frame runs through the following steps in `ScummEngine::scummLoop()` (scumm.cpp ~3080):

```
scummLoop(delta)
├── processInput()               ← Maus/Tastatur
│   └── checkExecVerbs()         ← V8: Verb-Klicks abarbeiten
├── removeBlastObjects/Texts     ← V8-Reset
├── runAllScripts()              ← V8 script engine runs
├── restoreBlastObjectsRects()
├── walkActors()                 ← Actor-Bewegung
├── moveCamera()                 ← Kamerascrolling
├── updateObjectStates()         ← States von Room-Objekten aktualisieren
├── scummLoop_handleDrawing()
│   ├── redrawBGAreas()          ← Background + Room-Objekte zeichnen
│   └── processDrawQue()         ← Draw-Queue abarbeiten (inkl. FLOBJs)
├── scummLoop_handleActors()
│   ├── setActorRedrawFlags()
│   ├── resetActorBgs()
│   └── processActors()          ← Actors sortieren + zeichnen (AKOS)
├── handleMouseOver()            ← Verb-Highlight
├── updatePalette()
├── drawDirtyScreenParts()       ← Dirty-Rects → Screen Blit + HD Composite
│   ├── updateDirtyScreen(kVerbVirtScreen)  ← Verbs
│   ├── updateDirtyScreen(kTextVirtScreen)  ← Text
│   ├── updateDirtyScreen(kMainVirtScreen)  ← Haupt-Screen
│   └── renderHDComposite()      ← HD-Overlay (nur bei _hdScale > 1)
└── scummLoop_handleSound()
```

**Three separate virtual screens** (in COMI):
| VirtScreen | Content | Height |
|------------|---------|--------|
| `kMainVirtScreen` | Game world (room + objects + actors) | 480px (COMI) |
| `kVerbVirtScreen` | Verb bar (bottom) | 40px ? |
| `kTextVirtScreen` | Dialog text (top) | variable |

---

## 2. 8-Bit Compositing (without HD)

### 2.1 Background & Room Objects

```cpp
// gfx.cpp ~1103
redrawBGAreas()
├── redrawBGStrip()              ← Hintergrund-Bitmap (SMAP/BMAP) Strips
└── drawRoomObjects()            ← Room-Objekte (state != 0, non-FLOBJ)
```

`drawRoomObjects()` (object.cpp ~620) iterates over all local objects in **reverse ID order** (highest ID = back):

```cpp
for (i = (_numLocalObjects-1); i > 0; i--)
    if (_objs[i].obj_nr > 0 && (_objs[i].state & 0xF))
        drawRoomObject(i, arg);
```

> **Important:** Only objects with `state & 0xF != 0` are drawn.  
> FLOBJs with `state=0` are **skipped** here.

### 2.2 Object Image Format (OBIM)

Each room object has an **OBIM** (Object Image) - a bitmap in Scumm strip format:
- Vertical strips (8 pixels wide)
- Each strip is RLE-compressed
- Contains header with width/height in strips

```cpp
ptr = getObjectImage(getOBIMFromObjectData(od), getState(od.obj_nr));
_gdi->drawBitmap(ptr, &_virtscr[kMainVirtScreen], x, ypos, width, height,
                  x - xpos, numstrip, flags);
```

`gdi->drawBitmap()` is the central 8-bit renderer - it decompresses strips directly into the framebuffer.

### 2.3 Draw Queue (processDrawQue)

```cpp
// object.cpp ~1178
void ScummEngine::processDrawQue() {
    for (i = 0; i < _drawObjectQueNr; i++) {
        j = _drawObjectQue[i];
        if (j)
            drawObject(j, 0);   // ← WITHOUT state check!
    }
}
```

Objects enter the queue through:
- `addObjectToDrawQue()` (e.g. from `setObjectState()`, `drawObjectAt()`)
- V8 script opcodes `o6_drawObject` (0x61) -> `setObjectState()`
- V8 script opcodes `o6_drawObjectAt` (0x62) -> change state+position

`drawObject()` (object.cpp ~647) draws **always** - it only check:
- `obj_nr == 0` -> skip
- OBIM valid -> draw via `gdi->drawBitmap()`

**This is the path by which FLOBJs are drawn:** a V8 script calls `drawObject` or sets the state, which puts the object into the queue.

---

## 3. The FLOBJ System (Floating Objects)

### 3.1 What is a FLOBJ?

FLOBJs are objects that exist as stand-alone `rtFlObject` resources, independent of the current room. COMI uses them for:
- **Obj 114:** `inventory-bg-object` (inventory background, 640x472)
- **Obj 115:** `increment-inventory-arrow` (arrow to the right)
- **Obj 116:** `decrement-inventory-arrow` (arrow to the left)
- **Obj 105:** `system-cursor-icon`
- **Obj 120:** `two-balloons-icon-object` (dialog icon)

### 3.2 FLOBJ Resource Format

```cpp
// object.cpp ~1968-2036
loadFlObject(uint object, uint room) {
    // 1. Finde OBIM + OBCD im Room-Ressource
    findObjectInRoom(&foir, foImageHeader | foCodeHeader, object, room);

    // 2. Allociere lokalen Object-Slot
    objslot = findLocalObjectSlot();

    // 3. Kopiere OBCD + OBIM in eine neue rtFlObject-Ressource
    flob_size = obcd_size + obim_size + 8;
    slot = findFlObjectSlot();
    flob = _res->createResource(rtFlObject, slot, flob_size);

    WRITE_UINT32(flob, MKTAG('F','L','O','B'));
    WRITE_BE_UINT32(flob + 4, flob_size);
    memcpy(flob + 8, foir.obcd, obcd_size);      // Object Code
    memcpy(flob + 8 + obcd_size, foir.obim, obim_size);  // Object Image

    // 4. Link local ObjectData with FLOBJ slot
    od->fl_object_index = slot;
}
```

**Structure of a FLOBJ resource:**
```
Offset  Inhalt
0x00    'FLOB' (4 Bytes Tag)
0x04    size (big-endian uint32)
0x08    OBCD (Object Code - V8 bytecode for script)
...     OBIM (Object Image - strips bitmap)
```

### 3.3 Lock/Unlock Mechanism

V8 scripts control FLOBJs via kernel functions:

```cpp
// script_v8.cpp ~1086
case 11:    // lockObject
    _res->lock(rtFlObject, _objs[objidx].fl_object_index);
    break;
case 12:    // unlockObject
    _res->unlock(rtFlObject, _objs[objidx].fl_object_index);
    break;
```

**Important:** `lock()`/`unlock()` control **only the resource lifecycle** (garbage collection),  
**not visibility** on the screen.

- `lock()` prevents the resource from being freed
- `unlock()` allows GC to remove the resource on the next `nukeResource()`
- `isLocked()` remains **permanently true** for inventory objects - this is NOT a visibility signal

**Evidence from hd_state.log:**
```
FLOBJ[1] obj=116 fl=1 locked=1 state=0 decrement-inventory-arrow
FLOBJ[2] obj=115 fl=2 locked=1 state=0 increment-inventory-arrow
FLOBJ[3] obj=114 fl=3 locked=1 state=0 inventory-bg-object
FLOBJ[4] obj=105 fl=4 locked=1 state=0 system-cursor-icon
FLOBJ[5] obj=188 fl=5 locked=1 state=0 dialog-decrement-icon
FLOBJ[6] obj=189 fl=6 locked=1 state=0 dialog-increment-icon
FLOBJ[22] obj=120 fl=7 locked=0 state=0 two-balloons-icon-object
```

All inventory FLOBJs are `locked=1` - they are permanently locked and never freed.  
Only `two-balloons-icon-object` (120) is `locked=0`.

### 3.4 How FLOBJs Get on Screen

FLOBJs are **not** drawn via `drawRoomObjects()` (V8: state=0 -> skip, **and** `drawRoomObject()` skips them explicitly).  
They are drawn by:

1. **V8 script opcodes:** a script calls `drawObject(opcode 0x61)` or `drawObjectAt(opcode 0x62)` -> `addObjectToDrawQue()` -> `processDrawQue()` -> `drawObject()`.
2. **Verb system:** in COMI inventory objects are displayed as verbs - `setVerbObject()` copies the OBIM into an `rtVerb` resource, and `drawVerbBitmap()` renders it onto the verb screen.

**Important:** `setVerbObject()` explicitly forbidden for FLOBJs:
```cpp
// verbs.cpp ~1422
if (whereIsObject(object) == WIO_FLOBJECT)
    error("Can't grab verb image from flobject");
```

---

## 4. The Verb System

### 4.1 VerbSlot Structure

```cpp
// verbs.h
struct VerbSlot {
    Common::Rect curRect, oldRect;  // Bildschirmposition
    uint16 verbid;                  // Verb-ID
    uint8  color, hicolor, dimcolor, bkcolor, type;  // Text + Typ
    uint8  charset_nr, curmode;     // Font + Modus (0=inaktiv, 1=aktiv, 2=gehighlighted)
    uint16 saveid;                  // 0 = immer sichtbar
    uint8  key;                     // keyboard shortcut
    bool   center;
    uint8  prep;
    uint16 imgindex;
    int16  origLeft;
    // HD-spezifisch:
    int16  hd_obj_nr;               // Welches Objekt-Bild verwendet wird
    int16  hd_room;                 // In welchem Raum das Objekt ist
};
```

### 4.2 Verb Types

```cpp
enum { kTextVerbType = 0, kImageVerbType = 1 };
```

- **TextVerb:** text string from the `rtVerb` resource
- **ImageVerb:** OBIM bitmap from a room object (via `setVerbObject`)

### 4.3 setVerbObject - How Verbs Get Object Images

```cpp
// verbs.cpp ~1411
void ScummEngine::setVerbObject(uint room, uint object, uint verb) {
    // Finde OBIM + OBCD des Objekts im Raum
    findObjectInRoom(&foir, foImageHeader | foCodeHeader, object, room);

    // Kopiere OBIM in rtVerb-Ressource
    byte *ptr = _res->createResource(rtVerb, verb, size);
    memcpy(ptr, foir.obim, size);

    // HD: Merke welche Objekt-Nummer + Raum
    _verbs[verb].hd_obj_nr = object;
    _verbs[verb].hd_room = room;
}
```

In COMI the game script calls `setVerbObject()` for each inventory item -  
this copies the item's OBIM into a verb slot. When the player right-clicks,  
the inventory is drawn as a row of image verbs.

### 4.4 Verb Rendering Loop

```cpp
// verbs.cpp ~519
void ScummEngine::redrawVerbs() {
    for (i = 0; i < _numVerbs; i++) {
        drawVerb(i, mouseOver ? 1 : 0);
    }
}
```

`drawVerb()` calls `drawVerbBitmap()` for `kImageVerbType`:
```cpp
// verbs.cpp ~1231
void ScummEngine::drawVerbBitmap(int verb, int x, int y) {
    obim = getResourceAddress(rtVerb, verb);
    // Strips zeichnen
    for (i = 0; i < imgw; i++)
        _gdi->drawBitmap(imptr, vs, tmp, ydiff, imgw * 8, imgh * 8, i, 1, flags);
}
```

---

## 5. AKOS - Actor Costume System

### 5.1 Resource Structure

AKOS is **not a separate frame texture system**.  
An AKOS resource contains everything in one blob:

| TAG | Content |
|-----|--------|
| `AKHD` | Header: version, flags (#chores, #cels, compression codec, #layers) |
| `AKCH` | Chore offset table (for animations) |
| `AKCI` | Cel info array (width, height, relX, relY, moveX, moveY) |
| `AKOF` | Offset table (pointers into AKCD, AKCI) |
| `AKSQ` | Sequence commands (loop, goto, sound, conditional vis, DisplayAuxFrame) |
| `AKCD` | Compressed pixel data (RLE-encoded via codec) |
| `AKPL` | Palette lookup (256 colors) |

**Codec types** (`akos.h`):
```
AKOS_BYLE_RLE_CODEC    = 1   ← COMI Standard
AKOS_CDAT_RLE_CODEC    = 5
AKOS_RUN_MAJMIN_CODEC  = 16
AKOS_TRLE_CODEC        = 32
```

### 5.2 Drawing Pipeline

```cpp
// akos.cpp ~309
byte AkosRenderer::drawLimb(const Actor *a, int limb) {
    // 1. Lade AKOS-Ressource
    // 2. Bestimme aktuelle Animation (Chore) basierend auf facing + frame
    // 3. Lese Sequenz-Befehle aus AKSQ
    // 4. For each cel entry:
    //    - Lese Cel-Info (width, height, relX, relY) aus AKCI
    //    - Lese komprimierte Pixel aus AKCD via AKOF
    //    - Dekomprimiere via Codec (z.B. byleRLEDecode)
    //    - Schreibe in 8-Bit-Framebuffer
}
```

**Multiple limbs per actor** (e.g. body + head + arms) are drawn **independently**  
and positioned on top of each other via relative offsets (moveX, moveY).

### 5.3 AKOS Sequence Commands

```
AKC_DrawMany                    = 0x4020  // Mehrere Cels gleichzeitig
AKC_EmptyCel                    = 0x4001  // Leerer Frame
AKC_GoToState / AKC_IfVarGoTo  = 0x4030..0x4031
AKC_StartSound                  = 0x4015
AKC_StartAnim / StartVarAnim    = 0x4080..0x4081
AKC_Flip                        = 0x408A
AKC_DisplayAuxFrame             = 0x408E  // Important for HD!
AKC_HideActor                   = 0x4086
AKC_EndSeq                      = 0x40FF
```

**HD interception (akos.cpp ~370ff):**
```cpp
// store cel index for step 2.6
a->_hdCurrentCel = (code & AKC_CelMask);
a->_hdRelX = (int16)READ_LE_UINT16(&costumeInfo->relX);
a->_hdRelY = (int16)READ_LE_UINT16(&costumeInfo->relY);
```

---

## 6. HD Compositing (renderHDComposite)

### 6.1 HD Canvas

- **Resolution:** e.g. 2560x1888 (4x)
- **Format:** 32-bit RGBA
- **Background:** pre-rendered HD PNG (from `hd/backgrounds/`)
- **Without HD background:** scaling of the 8-bit content to HD resolution

### 6.2 Compositing Steps

```
renderHDComposite() [gfx.cpp ~1229]
│
├── Step 1: HD-Background
│   Kopieren des HD-Background-PNG in _hdComposite
│   (3-bpp RGB → 4-bpp RGBA)
│
├── Step 2: 8-bit Content overlay
│   Jedes 8-bit-Pixel, das != clean background, wird auf HD gemappt
│   (via current palette) and blended into _hdComposite.
│   Index 255 = AKOS transparent -> skip.
│   Clean-Background-Diff: nur Vordergrundpixel.
│
├── Step 2.5: HD Object Textures
│   For each local object (reverse ID order):
│   - FLOBJ with state=0 -> gate via isLocked() (V8 only)
│   - Non-FLOBJ state=0 → immer skippen
│   - HD-Textur laden (hd/objects/obj{NR}_room{R}_state{S}.png)
│   - culling: skip if no visible 8-bit pixels in the area
│   - Alpha-Blit mit Alpha-Mask-Tracking
│
├── Step 2.6: HD Costume Textures
│   For each visible actor (z-sorted like processActors):
│   - HD-Textur via _hdCurrentCel laden
│   - RelX/RelY for position
│   - Alpha-Blending (voll, halb, oder transparent)
│   - alpha=0: HD-Background wiederherstellen oder darunter liegendes erhalten
│   - Alpha-Mask-Update
│
├── Step 2.6b: 8-bit UI Overlay (nach HD Costumes)
│   Nur Pixel ausserhalb Actor-Bounding-Boxes:
│   - if HD costume pixel (alpha mask=1) -> never overwrite
│   - otherwise: overlay 8-bit foreground pixels
│   -> keeps UI elements (title cards, text) above HD costumes
│
├── Step 2.7: HD Font Characters
│   Literarische Font-Chars aus _hdFontChars auf HD-Canvas
│
├── Step 2.8: HD Verb Overlay
│   _hdVerbSurface (von drawVerbBitmap zwischengespeichert):
│   - only for "large" verbs (>90% HD canvas, e.g. inventory background)
│   - Alpha-Blit direkt in HD
│
└── Step 3: Copy to screen
    _system->copyRectToScreen(...)
```

### 6.3 The FLOBJ Visibility Problem

The 8-bit renderer has **no explicit visibility signal** for FLOBJs:

| Signal | Value for inventory FLOBJs | Meaning |
|--------|----------------------------|---------|
| `state & 0xF` | always 0 | Only controls room objects |
| `isLocked()` | always true (locked) | Lifecycle, not visibility |
| `getState()` | always 0 | No entry in object state table |
| `_objectStateTable` | no entry | FLOBJs never controlled via putState |
| `_numVerbs` / `_verbs[].curmode` | variable | Only shows whether verb is active |
| `WIO_FLOBJECT` | yes | Only for script routing |

**Current HD approach** (incomplete):
```cpp
// gfx.cpp ~1411
if (od.fl_object_index && (od.state & 0xF) == 0) {
    if (_game.version <= 6)
        continue;          // V6: FLOBJs mit state=0 nie zeichnen
    // V8: nur zeichnen wenn gelockt (hilft nicht)
    if (!_res->isLocked(rtFlObject, od.fl_object_index))
        continue;
}
```

> **⚠️ Important:** FLOBJs are in the original 8-bit renderer **never drawn through `drawRoomObject()`**  
> (`object.cpp ~612`: `if (version <= 6 || fl_object_index == 0) drawObject(i, arg)`).  
> Step 2.5 is therefore a **completely new rendering path** that does not exist in the original.  
> This makes the visibility problem fundamental: there is no model in the 8-bit code.

---

## 7. FLOBJ Rendering: Three Independent Paths

FLOBJs have **three potential ways** to get onto the screen:

| Path | Description | Active? |
|------|-------------|:-----:|
| **A: drawRoomObject()** | Classic object renderer (object.cpp ~612) | ❌ Explicitly disabled in V8 |
| **B: Verb system (kVerbVirtScreen)** | `drawVerbBitmap()` renders OBIM onto verb screen | ✅ Inventory as verb |
| **C: HD Step 2.5** | FLOBJ HD texture directly onto HD canvas | ✅ Only in HD mode |

**Path A is the reason why `state` and `getState()` never work:** V8 deliberately skips FLOBJs,  
because they are managed through a different mechanism (verbs + blast objects).

---

## 8. UsageBits System (usage_bits.h/.cpp)

The 8-bit screen is divided into **strips** (8 pixels wide). Each strip has 96 bits:

```
gfxUsageBits[410 Strips × 3 uint32s]
```

| Bit | Flag | Meaning |
|:---:|------|---------|
| 96 | USAGE_BIT_DIRTY | Strip background must be redrawn |
| 95 | USAGE_BIT_RESTORED | Strip was restored (blast objects) |
| 1-80 | Actor N | Actor N occupies this strip |

- `setGfxUsageBit(strip, USAGE_BIT_DIRTY)` - marks strip as dirty
- `testGfxUsageBit(strip, USAGE_BIT_DIRTY)` - checks whether strip is dirty
- `testGfxAnyUsageBits(strip)` - checks whether actor bits are set

---

## 9. Frame Composition Order (V8/COMI)

Complete sequence per frame (`scumm.cpp ~3080-3299`):

```
 1. processInput()
      └── checkExecVerbs()           ← Verb-Klicks abarbeiten

 2. removeBlastObjects()             ← Overlay-Queue reset
    removeBlastTexts()

 3. runAllScripts()                  ← V8-Script-Engine
      └── o8_drawObject()            ← Kann Objekte in Draw-Queue setzen

 4. restoreBlastObjectsRects()       ← Overlay-Rects wiederherstellen
    restoreBlastTextsRects()

 5. walkActors()                     ← Actor-Bewegung
    moveCamera()

 6. updateObjectStates()             ← _objs[i].state aus _objectStateTable syncen

 7. scummLoop_handleDrawing():
    a. redrawBGAreas():
       - redrawBGStrip()             ← Hintergrund Strips
       - drawRoomObjects()           ← NUR non-FLOBJ objects (state!=0)
    b. processDrawQue()              ← Queued objects (auch FLOBJs!)
    c. redrawVerbs()                 ← Verb-Leiste (COMI: Verb-Coin)

 8. scummLoop_handleActors():
    a. setActorRedrawFlags()         ← COMI: ALLE Actors redraw=true
    b. resetActorBgs()               ← Hintergrund hinter Actors restaurieren
    c. processActors()               ← Actors sortieren + zeichnen (AKOS)
       └── drawActorCostume()
            └── AkosRenderer::drawLimb()

 9. scummLoop_handleEffects()        ← Palette-Cycling, Fades

10. updatePalette()                  ← apply palette changes

11. drawDirtyScreenParts() (V6+):
    a. drawBlastObjects()            ← Screen-Overlays
    b. processUpperActors()          ← V8: actors mit layer<0 (Inventory-Chest)
    c. drawBlastTexts()              ← Untertitel
    d. updateDirtyScreen(verbs)      ← Verb-VirtScreen blitten
       updateDirtyScreen(text)       ← Text-VirtScreen blitten
       updateDirtyScreen(main)       ← Haupt-VirtScreen blitten (coalesced strips)
    e. renderHDComposite()           ← HD-Compositing (nur wenn _hdScale>1)

12. scummLoop_handleSound()
```

---

## 10. FLOBJ vs. Room Object - Comparison

| Criterion | Room object | FLOBJ |
|-----------|-------------|-------|
| Resource type | Part of `rtRoom` | Own `rtFlObject` slot |
| Persistence | Only in current room | Survives room transition (if locked) |
| Script code | In room OBCD | In `rtFlObject` resource (own slot) |
| Image | Direct offset in `rtRoom` | 'OBIM' tag via `findResource()` in FLOBJ blob |
| Drawing (V8) | `drawObject()` in `drawRoomObject()` | **Not** via classic renderer; only verb system |
| Show/Hide | `putState()` (bytecode 0x8a) | `lockObject`/`unlockObject` (kernel 11/12) |
| Room exit | Always deleted | Only unlocked; locked survive |
| COMI usage | Room decoration | Inventory items, UI elements |
| Max slots | `_numLocalObjects` (~200) | `_numFlObject` = 50 (V6) / 128 (V8) |

---

## 11. GDI.drawBitmap Details (gfx.cpp ~3367-3487)

The central 8-bit renderer:

```
drawBitmap(ptr, vs, x, y, width, height, stripnr, numstrip, flag)
├── SMAP (Strip-Map-Offset-Tabelle) lesen
│   V8: ptr itself is SMAP (no findResource needed)
├── Z-Plane-Liste laden (getZPlanes)
├── For each strip:
│   ├── Dirty-Rect aktualisieren (tdirty/bdirty)
│   ├── drawStrip(): RLE-Chunk dekomprimieren → FB
│   ├── COMI: immer transpStrip=true
│   └── decodeMask(): Z-Buffer-Masken updaten
└── Z-Buffer: RLE-decodierte Masken pro Z-Plane
    (important for actor clipping against objects)
```

---

## 12. Important Code Locations

### 12.1 `drawRoomObject()` - The Gate (object.cpp ~600-618)

```cpp
void ScummEngine::drawRoomObject(int i, int arg) {
    const int mask = (_game.version <= 2) ? kObjectStateIntrinsic : 0xF;
    ObjectData *od = &_objs[i];
    if ((od->state & mask) == 0)
        return;               // state=0 → unsichtbar
    do {
        a = od->parentstate;
        if (!od->parent) {
            if (_game.version <= 6 || od->fl_object_index == 0)
                drawObject(i, arg);   // ← FLOBJs are SKIPPED here!
            break;
        }
        od = &_objs[od->parent];
    } while ((od->state & mask) == a);
}
```

### 12.2 `clearRoomObjects()` - FLOBJ Persistence (object.cpp ~760-784)

```cpp
// Locked FLOBJs survive room transitions!
if (_objs[i].fl_object_index) {
    if (!_res->isLocked(rtFlObject, _objs[i].fl_object_index)) {
        _res->nukeResource(rtFlObject, _objs[i].fl_object_index);
        _objs[i].obj_nr = 0;
        _objs[i].fl_object_index = 0;
    }
    // Locked FLOBJs bleiben erhalten!
}
```

### 12.3 Script Dispatch for FLOBJs (script.cpp ~453-459)

```cpp
case WIO_FLOBJECT:   // V8-Script-Engine: Bytecode kommt aus FLOBJ-Ressource
    idx = _objs[idx].fl_object_index;
    _scriptOrgPointer = getResourceAddress(rtFlObject, idx);
    _lastCodePtr = &_res->_types[rtFlObject][idx]._address;
```

### 12.4 `getOBIMFromObjectData()` (object.cpp ~1370-1382)

```cpp
const byte *ScummEngine::getOBIMFromObjectData(const ObjectData &od) {
    if (od.fl_object_index) {
        ptr = getResourceAddress(rtFlObject, od.fl_object_index);
        ptr = findResource(MKTAG('O','B','I','M'), ptr); // Sucht 'OBIM' im FLOBJ-Blob
    } else {
        ptr = getResourceAddress(rtRoom, _roomResource) + od.OBIMoffset;
    }
    return ptr;
}
```

### 12.5 object.h - ObjectData (lines 64-79)

```cpp
struct ObjectData {
    uint32 OBIMoffset;         // Offset zum OBIM im Room
    uint32 OBCDoffset;         // Offset zum OBCD im Room
    int16  walk_x, walk_y;
    uint16 obj_nr;             // 0 = Slot frei
    int16  x_pos, y_pos;
    uint16 width, height;
    byte   actordir;
    byte   parent;
    byte   parentstate;
    byte   state;              // Synced from _objectStateTable via updateObjectStates()
    byte   fl_object_index;    // 0 = Room-Objekt, >0 = FLOBJ-Slot in rtFlObject
    byte   flags;
};
```

---

## 13. Verb Screen vs. Main Screen vs. FLOBJs

**Important insight:** the inventory overlay in COMI is NOT drawn as a FLOBJ onto the main screen.  
It is rendered onto the **verb virtual screen**:

- COMI has a separate `kVerbVirtScreen` (lower image area)
- The inventory panel is a fullscreen verb
- `setVerbObject()` creates a verb with `hd_obj_nr=114` (inventory-bg-object)
- `drawVerbBitmap()` renders it into the verb screen
- `updateDirtyScreen(kVerbVirtScreen)` brings it onto the screen

**BUT:** FLOBJs (114, 115, 116, 105) still have `state=0`, `locked=1` and are **still**  
captured in step 2.5 - because they exist in the `_objs[]` array. The HD overlay therefore renders them  
twice: once as verb overlay (step 2.8) and once as FLOBJ (step 2.5).

---

## 14. Key Files

| File | Content |
|------|---------|
| `scumm.cpp ~3080` | `scummLoop()` - main frame loop |
| `scumm.cpp ~4046` | `scummLoop_handleDrawing()` - drawing phase |
| `scumm.cpp ~4057` | `ScummEngine_v7::scummLoop_handleDrawing()` - V7+ incl. redrawVerbs() |
| `gfx.cpp ~538` | `drawDirtyScreenParts()` - dirty rect to screen |
| `gfx.cpp ~1229` | `renderHDComposite()` - HD compositing (steps 1-3) |
| `gfx.cpp ~1103` | `redrawBGAreas()` - background + room objects |
| `gfx.cpp ~3367` | `Gdi::drawBitmap()` - strip bitmap renderer (SMAP, Z-planes) |
| `gfx.cpp ~3489` | `drawStrip()` - decompress single strip |
| `gfx.cpp ~4012` | Decompressors (BMCOMP\\_\\* codecs) |
| `object.cpp ~600` | `drawRoomObject()` - **the gate: V8 skips FLOBJs** |
| `object.cpp ~620` | `drawRoomObjects()` - non-FLOBJ objects |
| `object.cpp ~647` | `drawObject()` - strips bitmap rendering |
| `object.cpp ~1178` | `processDrawQue()` - queued objects incl. FLOBJs |
| `object.cpp ~1370` | `getOBIMFromObjectData()` - OBIM for FLOBJs via findResource |
| `object.cpp ~1679` | `setObjectState()` - state+draw queue |
| `object.cpp ~1968` | `loadFlObject()` - FLOBJ creation (FLOB+OBCD+OBIM) |
| `script_v8.cpp ~1086` | kernelSetFunctions 11/12: lockObject/unlockObject |
| `script_v8.cpp ~1427` | `o8_drawObject()` - V8 bytecode 0x98 |
| `script.cpp ~453` | script dispatch for WIO\\_FLOBJECT |
| `verbs.cpp ~519` | `redrawVerbs()` - verb rendering |
| `verbs.cpp ~1130` | `drawVerb()` - draw text/image verb |
| `verbs.cpp ~1231` | `drawVerbBitmap()` - verb bitmap (OBIM from rtVerb) |
| `verbs.cpp ~1411` | `setVerbObject()` - bind object image to verb (hd\\_obj\\_nr!) |
| `akos.cpp ~309` | `drawLimb()` - draw AKOS cel |
| `akos.cpp ~649` | `paintCelByleRLE()` - BYLE RLE decoder |
| `akos.h` | AKOS header structures, codecs, command enums |
| `actor.cpp ~2314` | `processActors()` - actor sorting + rendering |
| `actor.cpp ~2508` | `processUpperActors()` - V8 actors with layer<0 |
| `actor.cpp ~2522` | `drawActorCostume()` - call AKOS costume renderer |
| `actor.cpp ~2988` | `setActorRedrawFlags()` - COMI: all actors redraw=true |
| `object.h` | `ObjectData` struct (fl\\_object\\_index, state, etc.) |
| `verbs.h` | `VerbSlot` struct (verbid, type, curmode, hd\\_obj\\_nr, etc.) |
| `scumm.h` | engine class with \\_numFlObject, \\_verbs, etc. |
| `usage_bits.h` | `USAGE_BIT_DIRTY`, `USAGE_BIT_RESTORED` |
| `usage_bits.cpp` | `setGfxUsageBit`, `testGfxUsageBit`, etc. |

---

## 15. Open Questions for the HD Project

1. **Visibility signal:** how does step 2.5 learn whether a FLOBJ should currently be visible?
   - `isLocked()` is constantly true
   - `state` is constantly 0
   - `getState()` returns 0
   - Is there a specific `ScriptSlot` signal?
   - **New insight:** the verb slot `curmode` switches between 0 (inactive) and 1 (active) - that would be a real visibility signal.

2. **Verb draw timing:** `drawVerbBitmap()` is called in `redrawVerbs()`,  
   which happens in `scummLoop_handleDrawing()` - **before** `renderHDComposite()`.  
   For "large" verbs the HD texture is cached in `_hdVerbSurface`  
   and blended directly in HD in step 2.8. Small verbs are rendered into the 8-bit  
   verb screen and then upscaled in step 2.

3. **FLOBJ vs. verb double rendering:**  
   path C (HD step 2.5) renders FLOBJs as HD texture.  
   Path B (verb system) renders the same FLOBJ as verb.  
   -> Solution: step 2.5 would have to skip FLOBJs that are already drawn as verbs.

4. **Actor AKOS cel mapping:** how are AKOS cel IDs mapped to HD PNG files?  
   Currently via `_hdCurrentCel` - but multiple limbs/DrawMany cels per frame  
   can have different cels. The HD texture must be the whole actor image  
   in one pose, not per limb. Additional problem: `_hdCurrentCel`  
   is overwritten for every limb - only the last limb cel is preserved.

5. **drawRoomObject skips FLOBJs in V8:**  
   `object.cpp ~612`: `if (_game.version <= 6 || od->fl_object_index == 0)`  
   -> FLOBJs are never drawn by the 8-bit object renderer.  
   Step 2.5 is the ONLY path that renders FLOBJs as objects -  
   there is no model in the 8-bit code for visibility control.

---

*Documentation created from ScummVM code analysis July 2026*  
*Fork: harrytyp/comiupscale - https://github.com/harrytyp/comiupscale*
