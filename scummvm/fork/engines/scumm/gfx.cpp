/* ScummVM - Graphic Adventure Engine
 *
 * ScummVM is the legal property of its developers, whose names
 * are too numerous to list here. Please refer to the COPYRIGHT
 * file distributed with this source distribution.
 *
 * This program is free software: you can redistribute it and/or modify
 * it under the terms of the GNU General Public License as published by
 * the Free Software Foundation, either version 3 of the License, or
 * (at your option) any later version.
 *
 * This program is distributed in the hope that it will be useful,
 * but WITHOUT ANY WARRANTY; without even the implied warranty of
 * MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
 * GNU General Public License for more details.
 *
 * You should have received a copy of the GNU General Public License
 * along with this program.  If not, see <http://www.gnu.org/licenses/>.
 *
 */

// We need raw fopen/fwrite for HD debug log (append mode)
#define FORBIDDEN_SYMBOL_ALLOW_ALL
#include <stdarg.h>
#include <chrono>

#include "common/system.h"
#include "scumm/actor.h"
#include "common/translation.h"
#include "common/file.h"
#include "scumm/charset.h"
#include "graphics/cursorman.h"
#ifdef ENABLE_HE
#include "scumm/he/intern_he.h"
#endif
#include "scumm/resource.h"
#include "scumm/scumm_v0.h"
#include "scumm/scumm_v5.h"
#include "scumm/scumm_v6.h"
#include "scumm/scumm_v7.h"
#include "scumm/usage_bits.h"
#include "scumm/hd_asset_manager.h"
#include "scumm/hd_path.h"
#include "scumm/hd_costume_manager.h"
#include "scumm/hd_font_manager.h"
#include "scumm/hd_object_manager.h"
#include "scumm/object.h"
#include "scumm/verbs.h"
#include "scumm/he/wiz_he.h"
#include "image/png.h"
#include "scumm/util.h"
#include "common/config-manager.h"
#include "common/algorithm.h"
#include <cstdlib>
#include <cmath>

#ifdef USE_ARM_GFX_ASM

#ifndef IPHONE
#define asmDrawStripToScreen _asmDrawStripToScreen
#define asmCopy8Col _asmCopy8Col
#endif

extern "C" void asmDrawStripToScreen(int height, int width, void const* text, void const* src, byte* dst,
	int vsPitch, int vmScreenWidth, int textSurfacePitch);
extern "C" void asmCopy8Col(byte* dst, int dstPitch, const byte* src, int height, uint8 bitDepth);
#endif /* USE_ARM_GFX_ASM */

namespace Scumm {

static void blit(byte *dst, int dstPitch, const byte *src, int srcPitch, int w, int h, uint8 bitDepth);
static void fill(byte *dst, int dstPitch, uint16 color, int w, int h, uint8 bitDepth);
#ifndef USE_ARM_GFX_ASM
static void copy8Col(byte *dst, int dstPitch, const byte *src, int height, uint8 bitDepth);
#endif
static void clear8Col(byte *dst, int dstPitch, int height, uint8 bitDepth);

enum {
	kHdAkosCodecCdatRle = 5,
	kHdAkosCodecRunMajMin = 16
};

static int hdAkosCostumeCodec(ScummEngine *vm, int costume) {
	if (!vm || costume <= 0)
		return 0;
	const byte *akos = vm->getResourceAddress(rtCostume, costume);
	if (!akos)
		return 0;
	const byte *akhd = vm->findResourceData(MKTAG('A','K','H','D'), akos);
	if (!akhd)
		return 0;
	return READ_LE_UINT16(akhd + 8);
}

struct StripTable {
	int offsets[160];
	int run[160];
	int color[160];
	int zoffsets[120];	// FIXME: Why only 120 here?
	int zrun[120];		// FIXME: Why only 120 here?
};

enum {
	kNoDelay = 0,
	// This should actually be 3 in all games using it;
	// every one of those games seems to accumulate some
	// kind of internal random delay while performing
	// the screen effect (like sound interrupts running,
	// forcing the SCUMM timer to a lower frequency).
	// I have added an extra quarter frame to emulate that.
	kPictureDelay = 4,
	kC64Delay = 6
};

#define NUM_SHAKE_POSITIONS 8
static const int8 shake_positions[NUM_SHAKE_POSITIONS] = {
	0, 1, 2, 1, 0, 2, 3, 1
};

// M1 (MASKEN-MODELL Etappe 1): Die HD-Schalter werden genau einmal gelesen.
// Boolean-Schalter stehen als Bit in der HD_DEBUG-Maske; die einzelnen Namen
// bleiben als Bitnummern erhalten, die bisherigen Sichtlaeufe setzen weiter
// die Einzelvariable (z. B. HD_TRACE_INVBOARD=1). HD_DEBUG zusaetzlich als
// Zahl (dezimal/hex) erlaubt, dieselben Bits direkt zu setzen. Wert-Schalter
// (Pfade, Zahlen) stehen einmalig im HdEnvValues-Cache. Kein Env-Zugriff mehr
// pro Pixel, Objekt oder Opcode im Zeichenweg.
enum HdDebugBit : uint32 {
	kHdDbgTraceSkip = 1u << 0,
	// Bits 1 und 2 sind mit M3 (Etappe 3, Reihenfolge aus Layer-IDs)
	// entfallen; sie werden nicht neu vergeben und nicht umnummeriert.
	kHdDbgLogFlush = 1u << 3,
	kHdDbgFgDirty = 1u << 4,
	// Bit 5 mit M4 entfallen (Gruppe 4); nicht neu vergeben.
	kHdDbgTraceCursor = 1u << 6,
	// Bit 7 mit M4 entfallen (Gruppe 4); nicht neu vergeben.
	kHdDbgDumpSteps = 1u << 8,
	kHdDbgDumpFull = 1u << 9,
	kHdDbgTraceAnim = 1u << 10,
	kHdDbgTraceMissing = 1u << 11,
	kHdDbgStateLogOff = 1u << 12,
	kHdDbgScrollTest = 1u << 13,
	kHdDbgDumpRef = 1u << 14,
	kHdDbgNoActorMap = 1u << 15,
	kHdDbgMaskAlle = 1u << 16,
	kHdDbgTrace66 = 1u << 17,
	kHdDbgTraceInvBoard = 1u << 18,
	// Bit 19 mit M4 entfallen (Gruppe 3); nicht neu vergeben.
	kHdDbgRefreshAlways = 1u << 20,
	// Bit 21 mit M4 entfallen (Gruppe 3); nicht neu vergeben.
	// Bit 22 (HD_TRACE_ACTORS) mit M5 in gfx.h (HdDbgBitExt); nicht neu vergeben.
	kHdDbgTraceObj = 1u << 23,
	kHdDbgDumpMask = 1u << 24,
	kHdDbgActorRoomGate = 1u << 25,
	kHdDbgTraceLimbs = 1u << 26,
	// Bit 27 mit M4 entfallen (Gruppe 4); nicht neu vergeben.
	// Bit 28 mit M4 entfallen (Gruppe 4); nicht neu vergeben.
	kHdDbgTraceCursorRgb = 1u << 29,
	kHdDbgAutoShots = 1u << 30,
	kHdDbgDumpBg = 1u << 31
};

// Rest der Boolean-Schalter ab Bit 32 (gleiche uint64-Maske).
enum HdDebugBit2 : uint64 {
	kHdDbgDumpClean = 1ull << 32,
	// Bit 33 (HD_TRACE_ARM) mit M5 in gfx.h (HdDbgBitExt); nicht neu vergeben.
	kHdDbgDumpSeq = 1ull << 34,
	kHdDbgCaptureInv = 1ull << 35,
	kHdDbgDumpCursor = 1ull << 36,
	// Bit 37 mit M4 entfallen (Gruppe 3); nicht neu vergeben.
	// Bit 38 (HD_TRACE_EFFEKT) mit M5 in gfx.h (HdDbgBitExt); nicht neu vergeben.
	kHdDbgTint8Bit = 1ull << 39,
	// Bits 40 (HD_SPY) und 41 (HD_TRACE_DRAW) mit M5 in gfx.h (HdDbgBitExt).
	kHdDbgNoRowspan = 1ull << 42,
	kHdDbgNoClipmask = 1ull << 43,
	kHdDbgMaskSpy = 1ull << 44,
	kHdDbgClip8Bit = 1ull << 45,
	kHdDbgNoA0Restore = 1ull << 46,
	kHdDbgNoMaskw = 1ull << 47,
	kHdDbgNoRing = 1ull << 48,
	kHdDbgNoShadowBlend = 1ull << 49,
	kHdDbgAlphaSpy = 1ull << 50,
	kHdDbgNoRest8 = 1ull << 51,
	kHdDbgLayerModel = 1ull << 52
	// Bits 53..57 mit M5 in gfx.h (HdDbgBitExt): HD_NO_OBJECTS,
	// HD_NO_ACTORS, HD_TRACE_INVKEY, HD_TRACE_INVOPEN, HD_TRACE_INVVERBS.
};

struct HdDebugFlag {
	uint64 bit;
	const char *name;
};

static const HdDebugFlag hdDebugFlags[] = {
	{ kHdDbgTraceSkip, "HD_TRACE_SKIP" },
	{ kHdDbgLogFlush, "HD_LOG_FLUSH" },
	{ kHdDbgFgDirty, "HD_FG_DIRTY" },
	{ kHdDbgTraceCursor, "HD_TRACE_CURSOR" },
	{ kHdDbgDumpSteps, "HD_DUMP_STEPS" },
	{ kHdDbgDumpFull, "HD_DUMP_FULL" },
	{ kHdDbgTraceAnim, "HD_TRACE_ANIM" },
	{ kHdDbgTraceMissing, "HD_TRACE_MISSING" },
	{ kHdDbgStateLogOff, "HD_STATE_LOG_OFF" },
	{ kHdDbgScrollTest, "HD_SCROLL_TEST" },
	{ kHdDbgDumpRef, "HD_DUMP_REF" },
	{ kHdDbgNoActorMap, "HD_NO_ACTORMAP" },
	{ kHdDbgMaskAlle, "HD_MASK_ALLE" },
	{ kHdDbgTrace66, "HD_TRACE_66" },
	{ kHdDbgTraceInvBoard, "HD_TRACE_INVBOARD" },
	{ kHdDbgRefreshAlways, "HD_REFRESH_ALWAYS" },
	{ kHdDbgTraceActors, "HD_TRACE_ACTORS" },
	{ kHdDbgTraceObj, "HD_TRACE_OBJ" },
	{ kHdDbgDumpMask, "HD_DUMP_MASK" },
	{ kHdDbgActorRoomGate, "HD_ACTOR_ROOM_GATE" },
	{ kHdDbgTraceLimbs, "HD_TRACE_LIMBS" },
	{ kHdDbgTraceCursorRgb, "HD_TRACE_CURSOR_RGB" },
	{ kHdDbgAutoShots, "HD_AUTO_SHOTS" },
	{ kHdDbgDumpBg, "HD_DUMP_BG" },
	{ kHdDbgDumpClean, "HD_DUMP_CLEAN" },
	{ kHdDbgTraceArm, "HD_TRACE_ARM" },
	{ kHdDbgDumpSeq, "HD_DUMP_SEQ" },
	{ kHdDbgCaptureInv, "HD_CAPTURE_INV" },
	{ kHdDbgDumpCursor, "HD_DUMP_CURSOR" },
	{ kHdDbgTraceEffekt, "HD_TRACE_EFFEKT" },
	{ kHdDbgTint8Bit, "HD_TINT_8BIT" },
	{ kHdDbgSpy, "HD_SPY" },
	{ kHdDbgTraceDraw, "HD_TRACE_DRAW" },
	{ kHdDbgNoRowspan, "HD_NO_ROWSPAN" },
	{ kHdDbgNoClipmask, "HD_NO_CLIPMASK" },
	{ kHdDbgMaskSpy, "HD_MASK_SPY" },
	{ kHdDbgClip8Bit, "HD_CLIP_8BIT" },
	{ kHdDbgNoA0Restore, "HD_NO_A0RESTORE" },
	{ kHdDbgNoMaskw, "HD_NO_MASKW" },
	{ kHdDbgNoRing, "HD_NO_RING" },
	{ kHdDbgNoShadowBlend, "HD_NO_SHADOWBLEND" },
	{ kHdDbgAlphaSpy, "HD_ALPHA_SPY" },
	{ kHdDbgNoRest8, "HD_NO_REST8" },
	{ kHdDbgLayerModel, "HD_LAYER_MODEL" },
	{ kHdDbgNoObjects, "HD_NO_OBJECTS" },
	{ kHdDbgNoActors, "HD_NO_ACTORS" },
	{ kHdDbgTraceInvKey, "HD_TRACE_INVKEY" },
	{ kHdDbgTraceInvOpen, "HD_TRACE_INVOPEN" },
	{ kHdDbgTraceInvVerbs, "HD_TRACE_INVVERBS" }
};

// M2b: der Migrationsschalter ist jetzt Bit 52 der HD_DEBUG-Maske (s. o. in
// Enum und Tabelle); hdLayerModelOn() unten liest nur noch die gebaute Maske.

// Die eine Alpha-Regel, einzige Stelle: maske8 = 255, wo die 8-Bit-Ebene den
// Punkt gegen die saubere Vorlage schon belegt, sonst 0; hdAlpha = Alpha der
// HD-Kontur (0..255). Ergebnis alpha = max(maske8, hdAlpha * (1 - maske8)) als
// Decke des Punktes in 0..255: die 8-Bit-Decke gewinnt, wo sie existiert,
// ausserhalb wirkt nur die HD-Decke. Gelesen wird sie in Schritt 2.6 je Punkt
// (dort ist Clean-Differenz und Besitzer bekannt). Der Schatten ist kein
// Layer (docs/RENDER-RULES.md Regel 2) und wird nicht ueber maske8 entschieden.
static inline int hdLayerAlpha(int maske8, int hdAlpha) {
	return MAX(maske8, hdAlpha * (255 - maske8) / 255);
}

static uint64 hdDebugMaskBuild() {
	uint64 mask = 0;
	if (const char *v = getenv("HD_DEBUG"))
		mask |= (uint64)strtoul(v, nullptr, 0);
	for (const HdDebugFlag &f : hdDebugFlags) {
		if (getenv(f.name))
			mask |= f.bit;
	}
	// M2b: Layer-Modell an (Bit 52, aus der HD_DEBUG-Zahl oder dem Namen in der
	// Tabelle oben): die sieben Alpha-Sonderfaelle der Gruppe 2a werden nicht
	// gesetzt, also auch nicht gefragt. Ihre Wirkung geht in der Regel auf
	// (hdLayerAlpha + Schritt 2.6/rest8 in renderHDComposite). Die Maske ist
	// hier noch im Aufbau, darum wird das Bit direkt geprueft statt ueber
	// hdLayerModelOn()/hdDbg() (die erst die fertige Maske lesen).
	if (mask & kHdDbgLayerModel)
		mask &= ~(uint64)(kHdDbgMaskAlle | kHdDbgNoMaskw | kHdDbgNoRest8 |
		                  kHdDbgNoA0Restore | kHdDbgNoRing | kHdDbgNoShadowBlend |
		                  kHdDbgClip8Bit);
	return mask;
}

static bool hdDbg(uint64 bit) {
	static const uint64 mask = hdDebugMaskBuild();
	return (mask & bit) != 0;
}

// M5: derselbe gebaute Maskenwert, offen fuer Aufrufer ausserhalb von
// gfx.cpp. Kein eigener getenv-Leseweg, kein zweiter Cache.
bool hdDbgBit(uint64 bit) {
	return hdDbg(bit);
}

// M2b (docs/MASKEN-MODELL.md, Etappe 2): der eine Migrationsschalter, jetzt
// Bit 52 der HD_DEBUG-Maske statt eines eigenen Lesewegs. Einmal gebaut wie
// alle Bits; Default aus (ohne das Bit kein Sichtverhalten geaendert).
static bool hdLayerModelOn() {
	return hdDbg(kHdDbgLayerModel);
}

// M3 (docs/MASKEN-MODELL.md Etappe 3): die sieben Layer-IDs, feste
// Nummern, aufsteigende Zeichenreihenfolge. Die Nummer ist die einzige
// Wahrheit fuer die Reihenfolge; SCHRIFT (60) bleibt die Obergrenze,
// es kommt keine Schicht darueber.
enum HdLayerId {
	kHdLayerCleanBg = 0,
	kHdLayerScene8Bit = 10,
	kHdLayerActors = 20,
	kHdLayerHdObjekte = 30,
	kHdLayerUi = 40,
	kHdLayerCursor = 50,
	kHdLayerSchrift = 60
};

// Die eine Ableitung der Zeichenreihenfolge (Etappe 3): UI (40) liegt
// ueber HD_OBJEKTE (30). Sie ersetzt die beiden frueheren Einzelschalter
// fuer Verb/Text hinter dem HD-Komposit, den 8-Bit-Stempel in Schritt
// 2.6b und die GUI-Wiederholung in Schritt 2.6e samt der Komposit-
// Sperre bei offenem Menue. SCHRIFT (60) steht ueber beiden und wird
// hier nicht angefasst (Schritt 2.7). Mit HD_LAYER_MODEL aus bleibt die
// alte Reihenfolge exakt stehen (Default aus, bis die Sichtpaare
// gesehen sind). Einzige Stelle; gfx_gui.cpp fragt dieselbe Ableitung.
bool hdLayerUiOverHd() {
	return hdLayerModelOn() && kHdLayerUi > kHdLayerHdObjekte;
}

struct HdEnvValues {
	const char *traceFg;
	const char *stateOffset;
	const char *dumpAt;
	const char *verifyObjects;
	const char *captureFrame;
	const char *captureTime;
	const char *dumpDir;
	const char *dumpDiv;
	int captureStep;
	int captureMs;
	int captureSkipMs;
	int dumpMax;
	int spanMargin;
	int clip8Tol;
};

static const HdEnvValues &hdEnvValues() {
	static const HdEnvValues werte = [] {
		HdEnvValues v{};
		v.traceFg = getenv("HD_TRACE_FG");
		v.stateOffset = getenv("HD_STATE_OFFSET");
		v.dumpAt = getenv("HD_DUMP_AT");
		v.verifyObjects = getenv("HD_VERIFY_OBJECTS");
		v.captureFrame = getenv("HD_CAPTURE_FRAME");
		v.captureTime = getenv("HD_CAPTURE_TIME");
		v.dumpDir = getenv("HD_DUMP_DIR");
		v.dumpDiv = getenv("HD_DUMP_DIV");
		const char *captureStep = getenv("HD_CAPTURE_STEP");
		v.captureStep = captureStep ? atoi(captureStep) : 3;
		const char *captureMs = getenv("HD_CAPTURE_MS");
		v.captureMs = captureMs ? atoi(captureMs) : 45;
		const char *captureSkipMs = getenv("HD_CAPTURE_SKIP_MS");
		v.captureSkipMs = captureSkipMs ? atoi(captureSkipMs) : 0;
		const char *dumpMax = getenv("HD_DUMP_MAX");
		v.dumpMax = dumpMax ? atoi(dumpMax) : 200;
		const char *spanMargin = getenv("HD_SPAN_MARGIN");
		v.spanMargin = spanMargin ? atoi(spanMargin) : 1;
		const char *clip8Tol = getenv("HD_CLIP8_TOL");
		v.clip8Tol = clip8Tol ? atoi(clip8Tol) : 1;
		return v;
	}();
	return werte;
}

/**
 * The following structs define four basic fades/transitions used by
 * transitionEffect(), each looking differently to the user.
 * Note that the stripTables contain strip numbers, and they assume
 * that the screen has 40 vertical strips (i.e. 320 pixel), and 25 horizontal
 * strips (i.e. 200 pixel). There is a hack in transitionEffect that
 * makes it work correctly in games which have a different screen height
 * (for example, 240 pixel), but nothing is done regarding the width.
 * The number of iterations is hardcoded from version 3 up to 7.
 * Version 8 doesn't have any of these effects at all.
 */
struct TransitionEffect {
	byte numOfIterations;
	int8 deltaTable[16];	// four times l / t / r / b
	byte stripTable[16];	// ditto
};

static const TransitionEffect transitionEffects[6] = {
	// Iris effect (looks like an opening/closing camera iris)
	{
		13,		// Number of iterations
		{
			1,  1, -1,  1,
		   -1,  1, -1, -1,
			1, -1, -1, -1,
			1,  1,  1, -1
		},
		{
			0,  0, 39,  0,
		   39,  0, 39, 24,
			0, 24, 39, 24,
			0,  0,  0, 24
		}
	},

	// Box wipe (a box expands from the upper-left corner to the lower-right corner)
	{
		25,		// Number of iterations
		{
			0,  1,  2,  1,
			2,  0,  2,  1,
			2,  0,  2,  1,
			0,  0,  0,  0
		},
		{
			0,  0,  0,  0,
			0,  0,  0,  0,
			1,  0,  1,  0,
		  255,  0,  0,  0
		}
	},

	// Box wipe (a box expands from the lower-right corner to the upper-left corner)
	{
		25,		// Number of iterations
		{
		   -2, -1,  0, -1,
		   -2, -1, -2,  0,
		   -2, -1, -2,  0,
			0,  0,  0,  0
		},
		{
		   39, 24, 39, 24,
		   39, 24, 39, 24,
		   38, 24, 38, 24,
		  255,  0,  0,  0
		}
	},

	// Inverse box wipe
	{
		25,		// Number of iterations
		{
			0, -1, -2, -1,
		   -2,  0, -2, -1,
		   -2,  0, -2, -1,
		    0,  0,  0,  0
		},
		{
			0, 24, 39, 24,
		   39,  0, 39, 24,
		   38,  0, 38, 24,
		  255,  0,  0,  0
		}
	},

	// Inverse iris effect, specially tailored for V1/V2 games
	{
		9,		// Number of iterations
		{
			-1, -1,  1, -1,
			-1,  1,  1,  1,
			-1, -1, -1,  1,
			 1, -1,  1,  1
		},
		{
			 7, 7, 32, 7,
			 7, 8, 32, 8,
			 7, 8,  7, 8,
			32, 7, 32, 8
		}
	},

	// Horizontal wipe (a box expands from left to right side). For MM NES
	{
		16,		// Number of iterations
		{
			  2,  0,  2,  0,
			  2,  0,  2,  0,
			  0,  0,  0,  0,
			  0,  0,  0,  0
		},
		{
			  0, 0,  0,  15,
			  1, 0,  1,  15,
			255, 0,  0,  0,
			255, 0,  0,  0
		}
	}

};


Gdi::Gdi(ScummEngine *vm) : _vm(vm) {
	_numZBuffer = 0;
	memset(_imgBufOffs, 0, sizeof(_imgBufOffs));
	_numStrips = 0;

	_paletteMod = 0;
	_roomPalette = vm->_roomPalette;
	_transparentColor = 255;
	_decomp_shr = 0;
	_decomp_mask = 0;
	_vertStripNextInc = 0;
	_zbufferDisabled = false;
	_objectMode = false;
	_distaff = false;
}

Gdi::~Gdi() {
}

GdiHE::GdiHE(ScummEngine *vm) : Gdi(vm), _tmskPtr(nullptr) {
}


GdiNES::GdiNES(ScummEngine *vm) : Gdi(vm) {
	memset(&_NES, 0, sizeof(_NES));
}

#ifdef USE_RGB_COLOR
GdiPCEngine::GdiPCEngine(ScummEngine *vm) : Gdi(vm) {
	memset(&_PCE, 0, sizeof(_PCE));
}

GdiPCEngine::~GdiPCEngine() {
	free(_PCE.roomTiles);
	free(_PCE.staffTiles);
	free(_PCE.masks);
}
#endif

GdiV1::GdiV1(ScummEngine *vm) : Gdi(vm) {
	memset(&_V1, 0, sizeof(_V1));
}

void GdiV1::setRenderModeColorMap(const byte *map) {
	_colorMap = map;
}

byte GdiV1::remapColorToRenderMode(byte col) const {
	assert(_colorMap);
	return _colorMap[col];
}

GdiV2::GdiV2(ScummEngine *vm) : Gdi(vm) {
	_roomStrips = nullptr;
}

GdiV2::~GdiV2() {
	free(_roomStrips);
}

#ifdef USE_RGB_COLOR
GdiHE16bit::GdiHE16bit(ScummEngine *vm) : GdiHE(vm) {
}
#endif

void Gdi::init() {
	_numStrips = _vm->_screenWidth / 8;

	// Increase the number of screen strips by one; needed for smooth scrolling
	if (_vm->_game.version >= 7) {
		// We now have mostly working smooth scrolling code in place for V7+ games
		// (i.e. The Dig, Full Throttle and COMI). It seems to work very well so far.
		//
		// To understand how we achieve smooth scrolling, first note that with it, the
		// virtual screen strips don't match the display screen strips anymore. To
		// overcome that problem, we simply use a screen pitch that is 8 pixel wider
		// than the actual screen width, and always draw one strip more than needed to
		// the backbuf (thus we have to treat the right border separately).
		_numStrips += 1;
	}
}

void Gdi::roomChanged(byte *roomptr) {
}

void GdiNES::roomChanged(byte *roomptr) {
	decodeNESGfx(roomptr);
}

#ifdef USE_RGB_COLOR
void GdiPCEngine::roomChanged(byte *roomptr) {
	decodePCEngineGfx(roomptr);
}
#endif

void Gdi::loadTiles(byte *roomptr) {
}

#ifdef USE_RGB_COLOR
void GdiPCEngine::loadTiles(byte *roomptr) {
	decodePCEngineTileData(_vm->findResourceData(MKTAG('T','I','L','E'), roomptr));
}
#endif

void GdiV1::roomChanged(byte *roomptr) {
	for (int i = 0; i < 4; i++){
		_V1.colors[i] = roomptr[6 + i];
	}
	decodeV1Gfx(roomptr + READ_LE_UINT16(roomptr + 10), _V1.charMap, 2048);
	decodeV1Gfx(roomptr + READ_LE_UINT16(roomptr + 12), _V1.picMap, roomptr[4] * roomptr[5]);
	decodeV1Gfx(roomptr + READ_LE_UINT16(roomptr + 14), _V1.colorMap, roomptr[4] * roomptr[5]);
	decodeV1Gfx(roomptr + READ_LE_UINT16(roomptr + 16), _V1.maskMap, roomptr[4] * roomptr[5]);

	// Read the mask data. The 16bit length value seems to always be 8 too big.
	// See bug #3458 for details on this.
	const byte *maskPtr = roomptr + READ_LE_UINT16(roomptr + 18);
	decodeV1Gfx(maskPtr + 2, _V1.maskChar, READ_LE_UINT16(maskPtr) - 8);
	_objectMode = true;
}

void GdiV2::roomChanged(byte *roomptr) {
	_roomStrips = generateStripTable(roomptr + READ_LE_UINT16(roomptr + 0x0A),
			_vm->_roomWidth, _vm->_roomHeight, _roomStrips);
}

#pragma mark -
#pragma mark --- Virtual Screens ---
#pragma mark -


void ScummEngine::initScreens(int b, int h) {
	int i;
	int adj = 0;

	for (i = 0; i < 4; i++) {
		_res->nukeResource(rtBuffer, i + 1);
		_res->nukeResource(rtBuffer, i + 5);
	}

#ifndef DISABLE_TOWNS_DUAL_LAYER_MODE
	if (_townsScreen) {
		if (!_townsClearLayerFlag && (h - b != _virtscr[kMainVirtScreen].h))
			_townsScreen->clearLayer(0);

		if (_game.id != GID_MONKEY) {
			_textSurface.fillRect(Common::Rect(0, 0, _textSurface.w * _textSurfaceMultiplier, _textSurface.h * _textSurfaceMultiplier), 0);
			_townsScreen->clearLayer(1);
		}
	}
#endif

	if (_macScreen) {
		_macScreen->fillRect(Common::Rect(_macScreen->w, _macScreen->h), 0);
		clearTextSurface();
	}

	if (_game.version >= 7) {
		initVirtScreen(kBannerVirtScreen, (_screenHeight / 2) - 10, _screenWidth, 13, false, false);
	} else if (_game.platform == Common::kPlatformFMTowns) {
		// HACK: The original only ever renders in 640x480 mode. The banners' top and bottom borders are exactly one unscaled pixel high. This will
		// still allow the text to fit in nicely. It does not work with scaled (2 pixel height) borders, though. So we add two extra pixels...
		int bannerHeight = (_textSurfaceMultiplier == 1) ? 12 : 20;
		initVirtScreen(kBannerVirtScreen, (b + adj + h) / 2 - bannerHeight / _textSurfaceMultiplier, _screenWidth * _textSurfaceMultiplier, bannerHeight, false, false);
	} else {
		initVirtScreen(kBannerVirtScreen, 80, _screenWidth, 12, false, false);
	}

	if ((_game.platform == Common::kPlatformNES) && (h != _screenHeight)) {
		// This is a hack to shift the whole screen downwards to match the original.
		// Otherwise we would have to do lots of coordinate adjustments all over
		// the code.
		adj = 16;
		initVirtScreen(kBannerVirtScreen, 0, _screenWidth, adj, false, false);
	}

	initVirtScreen(kMainVirtScreen, b + adj, _screenWidth, h - b, true, true);
	initVirtScreen(kTextVirtScreen, adj, _screenWidth, b, false, false);
	initVirtScreen(kVerbVirtScreen, h + adj, _screenWidth, _screenHeight - h - adj, false, false);
	_screenB = b;
	_screenH = h;

	_gdi->init();

#ifndef DISABLE_TOWNS_DUAL_LAYER_MODE
	// The right most visible strip for FM-Towns smooth scrolling
	_scrollFeedStrips[0] = _gdi->_numStrips - 1;
#endif
}

void ScummEngine::initVirtScreen(VirtScreenNumber slot, int top, int width, int height, bool twobufs,
													 bool scrollable) {
	VirtScreen *vs = &_virtscr[slot];
	int size;

	assert(height >= 0);
	assert((int)slot >= 0 && (int)slot < 4);

	if (_game.version >= 7) {
		if (slot == kMainVirtScreen && (_roomHeight != 0))
			height = _roomHeight;
	}

	vs->number = slot;
	vs->w = width;
	vs->topline = top;
	vs->h = height;
	vs->hasTwoBuffers = twobufs;
	vs->xstart = 0;
	vs->backBuf = nullptr;
	if (_game.features & GF_16BIT_COLOR)
		vs->format = Graphics::PixelFormat(2, 5, 5, 5, 0, 10, 5, 0, 0);
	else
		vs->format = Graphics::PixelFormat::createFormatCLUT8();
	vs->pitch = width * vs->format.bytesPerPixel;

	if (_game.version >= 7) {
		// Increase the pitch by one; needed to accommodate the extra screen
		// strip which we use to implement smooth scrolling. See Gdi::init().
		vs->pitch += 8;
	}

	size = vs->pitch * vs->h;
	if (scrollable) {
		// Allow enough spaces so that rooms can be up to 4 resp. 8 screens
		// wide. To achieve horizontal scrolling, SCUMM uses a neat trick:
		// only the offset into the screen buffer (xstart) is changed. That way
		// very little of the screen has to be redrawn, and we have a very low
		// memory overhead (namely for every pixel we want to scroll, we need
		// one additional byte in the buffer).
		if (_game.version >= 7) {
			size += vs->pitch * 8;
		} else {
			size += vs->pitch * 4;
		}
	}

	_res->createResource(rtBuffer, slot + 1, size);
	vs->setPixels(getResourceAddress(rtBuffer, slot + 1));
	if (_game.platform == Common::kPlatformNES)
		memset(vs->getBasePtr(0, 0), 0x1d, size);	// reset background (MM NES)
	else
		memset(vs->getBasePtr(0, 0), 0, size);		// reset background

	if (twobufs) {
		vs->backBuf = _res->createResource(rtBuffer, slot + 5, size);
	}

	if (slot != 3) {
		vs->setDirtyRange(0, height);
	}
}

VirtScreen *ScummEngine::findVirtScreen(int y) {
	VirtScreen *vs = _virtscr;
	int i;

	if (_forceBannerVirtScreen)
		return &vs[3];

	for (i = 0; i < 3; i++, vs++) {
		if (y >= vs->topline && y < vs->topline + vs->h) {
			return vs;
		}
	}
	return nullptr;
}

void ScummEngine::markRectAsDirty(VirtScreenNumber virt, int left, int right, int top, int bottom, int dirtybit) {
	VirtScreen *vs = &_virtscr[virt];
	int lp, rp;

	if (left > right || top > bottom)
		return;
	if (top > vs->h || bottom < 0)
		return;

	if (top < 0)
		top = 0;
	if (bottom > vs->h)
		bottom = vs->h;

	if (virt == kMainVirtScreen && dirtybit) {

		lp = left / 8 + _screenStartStrip;
		if (lp < 0)
			lp = 0;

		rp = (right + vs->xstart) / 8;
		if (_game.version >= 7) {
			if (rp > 409)
				rp = 409;
		} else {
			if (rp >= 200)
				rp = 200;
		}
		for (; lp <= rp; lp++)
			setGfxUsageBit(lp, dirtybit);
	}

	// The following code used to be in the separate method setVirtscreenDirty
	lp = left / 8;
	rp = right / 8;

	if ((lp >= _gdi->_numStrips) || (rp < 0))
		return;
	if (lp < 0)
		lp = 0;
	if (rp >= _gdi->_numStrips)
		rp = _gdi->_numStrips - 1;

	while (lp <= rp) {
		if (top < vs->tdirty[lp])
			vs->tdirty[lp] = top;
		if (bottom > vs->bdirty[lp])
			vs->bdirty[lp] = bottom;
		lp++;
	}
}

// Feine Uhr fuer die Aufteilung des Kostuempfads. g_system->getMillis() hat
// Millisekunden-Aufloesung, das ist je Eintrag zu grob (Rundung summiert sich).
static inline uint64 hdUsNow() {
	return (uint64)std::chrono::duration_cast<std::chrono::microseconds>(
	       std::chrono::steady_clock::now().time_since_epoch()).count();
}

// Vorausdeklaration: die Spur wird schon in drawDirtyScreenParts benutzt, die Definition
// steht weiter unten bei hdSkipReason.
static void hdSkipReasonf(const char *fmt, ...);

/**
 * Update all dirty screen areas. This method blits all of the internal engine
 * graphics to the actual display, as needed. In addition, the 'shaking'
 * code in the backend is controlled from here.
 */
// Zeitpunkt, an dem das aktuelle Bild begonnen hat. Wird von drawDirtyScreenParts()
// gesetzt, damit die Texturvorladung nur die Restzeit des Bildes benutzen kann.
static uint32 g_hdFrameStartMs = 0;
static inline void hdNoteFrameStart() { g_hdFrameStartMs = g_system->getMillis(); }

// Issue #36: Aufnahme des 8-Bit-Hauptpuffers unmittelbar vor drawBlastTexts().
// Der Vergleich gegen diese Aufnahme isoliert genau die Pixel, die 8-Bit-Text
// (z.B. Hover-SAY bei hdfontoff) in diesem Bild nach dem Inventarbrett malt.
// Das 8-Bit-Brett selbst liegt bereits in der Aufnahme und wird nicht wieder
// ueber das HD-Brett gestempelt.
static byte *hdPreBlastTextPixels = nullptr;
static int hdPreBlastTextPitch = 0;
static int hdPreBlastTextW = 0;
static int hdPreBlastTextH = 0;
static bool hdPreBlastTextValid = false;

void ScummEngine::drawDirtyScreenParts() {
	hdNoteFrameStart();
	// Spur fuer Raeume ohne ein einziges Bild (HD_TRACE_SKIP=1). Beantwortet die Frage,
	// ob die Zeichenstufe ueberhaupt laeuft: ohne diese Zeile wird entweder gar nicht
	// gezeichnet oder die HD-Komposition faellt an der Bedingung unten aus.
	if (hdDbg(kHdDbgTraceSkip)) {
		static int n = 0;
		n++;
		if (n == 1 || n % 30 == 0)
			hdSkipReasonf("draw n=%d room=%d hdroom=%d scale=%d bg=%d inv=%d armed=%d shots=%d",
			              n, _currentRoom, _hdCurrentRoom, (int)_hdScale,
			              _hdBackgroundSurface.getPixels() ? 1 : 0,
			              _hdInventoryOpen ? 1 : 0, _hdCaptureArmed ? 1 : 0, (int)_hdSeqWritten);
	}
	// M3 (Etappe 3): die Reihenfolge kommt aus den Layer-IDs, abgeleitet
	// an der einen Stelle hdLayerUiOverHd (UI 40 ueber HD_OBJEKTE 30).
	// An: Hauptbild, HD-Komposit, dann Verb/Text. Im Komposit faellt
	// Schritt 2.6b dann seine hdAlphaMask-Ausnahme, sodass der
	// 8-Bit-Stempel auch ueber HD-Objekte geht (Actor-BBox-Schutz bleibt).
	// Aus (Default): alte Reihenfolge exakt: Verb, Text, Hauptbild, HD.
	const bool hdUiOverHd = hdLayerUiOverHd();
	if (!hdUiOverHd) {
		// Update verbs
		updateDirtyScreen(kVerbVirtScreen);

		// Update the conversation area (at the top of the screen)
		updateDirtyScreen(kTextVirtScreen);
	}

	// Update game area ("stage")
	if (camera._last.x != camera._cur.x || (_game.version >= 7 && (camera._cur.y != camera._last.y))) {
		VirtScreen *vs = &_virtscr[kMainVirtScreen];
		drawStripToScreen(vs, 0, vs->w, 0, vs->h);
		vs->setDirtyRange(vs->h, 0);
	} else {
		updateDirtyScreen(kMainVirtScreen);
	}

	// HD composite: replace system buffer with native-resolution 32-bit composite
	// Issue #65: While the original main menu or the CoMI quit prompt is open, the
	// 8-bit frame already holds the GUI on top of the scene. Compositing HD here
	// would paint HD objects/costumes over that GUI surface, so stay 8-bit.
	// Issue #65f / M3: Liegt UI (40) ueber HD_OBJEKTE (30), laeuft das
	// Komposit trotzdem und spielt das offene GUI-Rechteck am Ende von
	// renderHDComposite (Schritt 2.6e) nach den HD-Objekten wieder auf,
	// sodass die GUI oben landet. Ohne Layer-Modell bleibt diese
	// Sperre unveraendert.
	if (_hdScale > 1 && _hdBackgroundSurface.getPixels() && (hdUiOverHd || (!_mainMenuIsActive && !_comiQuitMenuIsOpen))) {
		// M4: Die Maus fuer Messungen wird ueber den SICHT_CMD-Kanal gesetzt
		// (Befehl gmove in scumm.cpp setzt _mouse.x/_mouse.y), nicht mehr per
		// Umgebungsvariable im Zeichenweg.

		uint32 hdCompT0 = g_system->getMillis();
		renderHDComposite();
		// Der Systemcursor muss nach jedem HD-Neuaufbau neu gezeichnet werden. Sonst bleibt das
		// alte Cursorbild als Rest stehen, bis sich das Cursor-Bild selbst aendert (Issue #35).
		// E2/M4: Das Neuzeichnen des Systemcursors nach jedem HD-Neuaufbau
		// bleibt unbedingt Standard (Messung Raum 19: 0 px im Dump); ein
		// Abschalter dafuer existiert nicht mehr.
		if (CursorMan.isVisible()) {
			CursorMan.showMouse(false);
			CursorMan.showMouse(true);
		}

		// Anteil der HD-Komposition an der Bildzeit, damit klar ist, wo die Zeit bleibt.
		static uint32 hdCompSum = 0, hdCompMax = 0, hdCompN = 0;
		uint32 hdCompT = g_system->getMillis() - hdCompT0;
		hdCompSum += hdCompT;
		hdCompN++;
		if (hdCompT > hdCompMax) hdCompMax = hdCompT;
		if (hdCompN >= 30) {
			hdPrintf("hdperf: komposition gesamt %u ms im Schnitt, max %u ms (%u Bilder)",
			         hdCompSum / hdCompN, hdCompMax, hdCompN);
			hdCompSum = 0; hdCompMax = 0; hdCompN = 0;
		}
	}
	if (hdUiOverHd) {
		// M3: Verb/Text-Baender ueber dem HD-Komposit (UI 40 ueber
		// HD_OBJEKTE 30; oben vor dem Hauptbild uebersprungen). Ohne
		// Layer-Modell laeuft der Block nie: Reihenfolge Verb, Text,
		// Hauptbild, HD. SCHRIFT (60) bleibt im Komposit (2.7) oben.
		updateDirtyScreen(kVerbVirtScreen);
		updateDirtyScreen(kTextVirtScreen);
	}
	// Issue #53l: In einem Lauf ohne HD-Pack wird renderHDComposite() nie
	// aufgerufen, dann erreicht auch der hdPrintf-Puffer die Datei nie. Mit
	// HD_LOG_FLUSH wird er hier einmal pro Bild geschrieben; mit HD bleibt es
	// beim bisherigen Pfad (Puffer ist dort bereits geleert).
	if (hdDbg(kHdDbgLogFlush) && !_hdDebugLog.empty()) {
		if (!_hdLogFile)
			_hdLogFile = fopen("hd_state.log", "a");
		if (_hdLogFile) {
			FILE *lf = (FILE *)_hdLogFile;
			fwrite(_hdDebugLog.c_str(), 1, _hdDebugLog.size(), lf);
			fflush(lf);
		}
		_hdDebugLog.clear();
	}
}

void ScummEngine_v6::drawDirtyScreenParts() {
	// For the Full Throttle credits to work properly, the blast
	// texts have to be drawn before the blast objects. Unless
	// someone can think of a better way to achieve this effect.

	hdPreBlastTextValid = false;

	if (_game.version >= 7 && VAR(VAR_BLAST_ABOVE_TEXT) == 1) {
		drawBlastTexts();
		drawBlastObjects();
		if (_game.version == 8) {
			// Does this case ever happen? We need to draw the
			// actor over the blast object, so we're forced to
			// also draw it over the subtitles.
			processUpperActors();
		}
	} else {
		drawBlastObjects();
		if (_game.version == 8) {
			// Do this before drawing blast texts. Subtitles go on
			// top of the CoMI verb coin, e.g. when Murray is
			// talking to himself early in the game.
			processUpperActors();
		}
		{
			VirtScreen *vs = &_virtscr[kMainVirtScreen];
			if (vs && vs->getPixels(0, 0) && vs->w > 0 && vs->h > 0 && vs->pitch >= vs->w) {
				const int snapW = vs->w, snapH = vs->h, snapPitch = vs->pitch;
				if (!hdPreBlastTextPixels || hdPreBlastTextPitch != snapPitch || hdPreBlastTextH != snapH) {
					byte *p = (byte *)realloc(hdPreBlastTextPixels, (size_t)snapPitch * snapH);
					if (!p) {
						free(hdPreBlastTextPixels);
						hdPreBlastTextPixels = nullptr;
						hdPreBlastTextPitch = hdPreBlastTextH = 0;
					} else {
						hdPreBlastTextPixels = p;
						hdPreBlastTextPitch = snapPitch;
						hdPreBlastTextH = snapH;
					}
				}
				hdPreBlastTextW = hdPreBlastTextPixels ? snapW : 0;
				if (hdPreBlastTextPixels) {
					for (int y = 0; y < snapH; y++)
						memcpy(hdPreBlastTextPixels + (size_t)y * snapPitch, vs->getBasePtr(0, y), snapPitch);
					hdPreBlastTextValid = true;
				}
			}
		}
		drawBlastTexts();
	}

	// Call the original method.
	ScummEngine::drawDirtyScreenParts();

	// Remove all blasted objects/text again, except
	// for v7-8 which do that at a later time.
	if (_game.version < 7) {
		removeBlastTexts();
		removeBlastObjects();
	}
}

/**
 * Blit the dirty data from the given VirtScreen to the display. If the camera moved,
 * a full blit is done, otherwise only the visible dirty areas are updated.
 */
void ScummEngine::updateDirtyScreen(VirtScreenNumber slot) {
	VirtScreen *vs = &_virtscr[slot];

	// Do nothing for unused virtual screens
	if (vs->h == 0)
		return;

	// Schmutzbereiche der Spielebene festhalten, BEVOR sie unten zurueckgesetzt werden.
	// renderHDComposite laeuft erst danach und braucht sie, um Vordergrund von
	// Hintergrund zu trennen (HD_FG_DIRTY=1).
	if (slot == kMainVirtScreen) {
		const int nStr = MIN((int)_gdi->_numStrips, (int)(sizeof(_hdDirtyTop) / sizeof(_hdDirtyTop[0])));
		for (int i = 0; i < nStr; i++) {
			_hdDirtyTop[i] = vs->tdirty[i];
			_hdDirtyBot[i] = vs->bdirty[i];
		}
		_hdDirtyValid = true;
		if (hdDbg(kHdDbgFgDirty) && _hdFrameCount % 30 == 0) {
			int belegt = 0, flaeche = 0;
			for (int i = 0; i < nStr; i++)
				if (vs->bdirty[i] > vs->tdirty[i]) { belegt++; flaeche += vs->bdirty[i] - vs->tdirty[i]; }
			hdPrintf("hdDirty: streifen=%d belegt=%d flaeche=%d von %d", nStr, belegt, flaeche * 8, (int)vs->w * (int)vs->h);
		}
	}

	int i;
	int w = 8;
	int start = 0;

	for (i = 0; i < _gdi->_numStrips; i++) {
		if (vs->bdirty[i]) {
			const int top = vs->tdirty[i];
			const int bottom = vs->bdirty[i];
			vs->tdirty[i] = vs->h;
			vs->bdirty[i] = 0;
			if (i != (_gdi->_numStrips - 1) && vs->bdirty[i + 1] == bottom && vs->tdirty[i + 1] == top) {
				// Simple optimizations: if two or more neighboring strips
				// form one bigger rectangle, coalesce them.
				w += 8;
				continue;
			}
#ifndef DISABLE_TOWNS_DUAL_LAYER_MODE
			if (_game.platform == Common::kPlatformFMTowns && vs->number == kBannerVirtScreen) {
				int scl = _textSurfaceMultiplier;
				towns_drawStripToScreen(vs, start * 8 * scl, (vs->topline + top) * scl, start * 8 * scl, top * scl, w * scl, bottom - top);
			} else
#endif
				drawStripToScreen(vs, start * 8, w, top, bottom);
			w = 8;
		}
		start = i + 1;
	}
}

/**
 * Blit the specified rectangle from the given virtual screen to the display.
 * Note: t and b are in *virtual screen* coordinates, while x is relative to
 * the *real screen*. This is due to the way tdirty/vdirty work: they are
 * arrays which map 'strips' (sections of the real screen) to dirty areas as
 * specified by top/bottom coordinate in the virtual screen.
 */
void ScummEngine::drawStripToScreen(VirtScreen *vs, int x, int width, int top, int bottom) {
	// Short-circuit if nothing has to be drawn
	if (bottom <= top || top >= vs->h)
		return;

	// Some paranoia checks
	assert(top >= 0 && bottom <= vs->h);
	assert(x >= 0 && width <= vs->pitch);
	assert(_textSurface.getPixels());

	// Some extra vertical alignment for certain render modes. It matters for MI1EGA. The dithering patterns require the alignment,
	// otherwise there will be visible glitches. It can be found in the original interpreters.
	int align = (_game.version > 2 && (_renderMode == Common::kRenderCGA || _renderMode == Common::kRenderHercG || _renderMode == Common::kRenderHercA)) ? 4 : (_enableEGADithering ? 2 : 1);
	top &= ~(align - 1);
	if (bottom & (align - 1))
		bottom = (bottom + align) & ~(align - 1);

	// Perform some clipping
	if (width > vs->w - x)
		width = vs->w - x;
	if (top < _screenTop)
		top = _screenTop;
	if (bottom > _screenTop + _screenHeight)
		bottom = _screenTop + _screenHeight;

	// Convert the vertical coordinates to real screen coords
	int y = vs->topline + top - _screenTop;
	int height = bottom - top;

	if (width <= 0 || height <= 0)
		return;

	if (_macScreen && _game.version <= 3) {
		mac_drawStripToScreen(vs, top, x, y, width, height);
		return;
	}

	const void *src = vs->getPixels(x, top);
	int m = _textSurfaceMultiplier;
	int vsPitch;
	int pitch = vs->pitch;
	vsPitch = vs->pitch - width * vs->format.bytesPerPixel;

	// In MM NES If we're repainting the entire screen, just make everything black
	if ((_game.platform == Common::kPlatformNES) && width == 256 && height == 240) {
		_system->fillScreen(0x1d);
		return;
	}

	if (_game.version < 7) {
		// For The Dig, FT and COMI, we just blit everything to the screen at once.
		// For older games, things are more complicated. First off, we need to
		// deal with the _textSurface, which needs to be composited over the
		// screen contents. Secondly, a rendering mode might be active, which
		// means a filter has to be applied.

		// Compute pointer to the text surface
		assert(_compositeBuf);
		const void *text = _textSurface.getBasePtr(x * m, y * m);

		// The values x, width, etc. are all multiples of 8 at this point,
		// so loop unrolloing might be a good idea...
		assert(IS_ALIGNED(text, 4));
		assert(0 == (width & 3));

#ifndef DISABLE_TOWNS_DUAL_LAYER_MODE
		if (_game.platform == Common::kPlatformFMTowns) {
			towns_drawStripToScreen(vs, x, y, x, top, width, height);
			return;
		} else
#endif
		// Compose the text over the game graphics
		if (_outputPixelFormat.bytesPerPixel == 2) {
			const byte *srcPtr = (const byte *)src;
			const byte *textPtr = (byte *)_textSurface.getBasePtr(x * m, y * m);
			byte *dstPtr = _compositeBuf;

			for (int h = 0; h < height * m; ++h) {
				for (int w = 0; w < width * m; ++w) {
					uint16 tmp = *textPtr++;
					if (tmp == CHARSET_MASK_TRANSPARENCY) {
						tmp = READ_UINT16(srcPtr);
						WRITE_UINT16(dstPtr, tmp); dstPtr += 2;
					} else if (_game.heversion != 0) {
						error ("16Bit Color HE Game using old charset");
					} else {
						WRITE_UINT16(dstPtr, _16BitPalette[tmp]); dstPtr += 2;
					}
					srcPtr += vs->format.bytesPerPixel;
				}
				srcPtr += vsPitch;
				textPtr += _textSurface.pitch - width * m;
			}
		} else {
#ifdef USE_ARM_GFX_ASM
			asmDrawStripToScreen(height, width, text, src, _compositeBuf, vs->pitch, width, _textSurface.pitch);
#else
			// We blit four pixels at a time, for improved performance.
			const uint32 *src32 = (const uint32 *)src;
			uint32 *dst32 = (uint32 *)_compositeBuf;

			vsPitch >>= 2;

			const uint32 *text32 = (const uint32 *)text;
			const int textPitch = (_textSurface.pitch - width * m) >> 2;
			for (int h = height * m; h > 0; --h) {
				for (int w = width * m; w > 0; w -= 4) {
					uint32 temp = *text32++;

					// Generate a byte mask for those text pixels (bytes) with
					// value CHARSET_MASK_TRANSPARENCY. In the end, each byte
					// in mask will be either equal to 0x00 or 0xFF.
					// Doing it this way avoids branches and bytewise operations,
					// at the cost of readability ;).
					uint32 mask = temp ^ CHARSET_MASK_TRANSPARENCY_32;
					mask = (((mask & 0x7f7f7f7f) + 0x7f7f7f7f) | mask) & 0x80808080;
					mask = ((mask >> 7) + 0x7f7f7f7f) ^ 0x80808080;

					// The following line is equivalent to this code:
					//   *dst32++ = (*src32++ & mask) | (temp & ~mask);
					// However, some compilers can generate somewhat better
					// machine code for this equivalent statement:
					*dst32++ = ((temp ^ *src32++) & mask) ^ temp;
				}
				src32 += vsPitch;
				text32 += textPitch;
			}
#endif
		}
		src = _compositeBuf;
		pitch = width * vs->format.bytesPerPixel;

		if (_game.platform == Common::kPlatformNES) {
			// HACK: This is dirty hack which renders narrow NES rooms centered
			// NES can address negative number strips and that poses problem for
			// our code. So instead of adding zillions of fixes and potentially
			// breaking other games, we shift it right at the rendering stage.
			//
			// This hack originally checked for (vs->number == kTextVirtScreen) as well.
			// This causes bug #3594/#13107 to happen though...
			if (((_NESStartStrip > 0) && (vs->number == kMainVirtScreen))) {
				x += 16;
				while (x + width >= _screenWidth)
					width -= 16;
				if (width <= 0)
					return;

				// HACK: In this way we won't get a screen with dirty side strips when
				// loading a narrow room in a full screen room.
				if (width == 224 && height == 240 && x == 16) {
					char blackbuf[16 * 240];
					memset(blackbuf, 0, 16 * 240); // Prepare a buffer 16px wide and 240px high, to fit on a lateral strip

					width = 240; // Fix right strip
					_system->copyRectToScreen(blackbuf, 16, 0, 0, 16, 240); // Fix left strip
				}
			}
		} else if (_useCJKMode && m == 2) {
			pitch *= m;
			x *= m;
			y *= m;
			width *= m;
			height *= m;
		} else if (_enableEGADithering) {
			// EGA mode for certain VGA versions (MI2, LOOM Talkie)
			src = ditherVGAtoEGA(pitch, x, y, width, height);
		} else if (_game.platform == Common::kPlatformDOS && _game.version < 5) {
			// CGA and Hercules modes for MM/ZAK v1/v2, INDY3, LOOM, MI1EGA
			src = postProcessDOSGraphics(vs, pitch, x, y, width, height);
		}
	}

	if (_macScreen && _game.platform == Common::kPlatformMacintosh && _game.version > 3) {
		// Instead of using mac_drawStripToScreen(), we draw the entire already processed
		// video buffer to screen with the following routine, because for newer games we
		// need the text overlay to be already stamped on top of the buffer.
		mac_drawBufferToScreen((const byte *)src, pitch, x, y, width, height);
	} else {
		// Finally blit the whole thing to the screen
		// Im HD-Pfad ist _screen RGBA32 (2560x1920), hier liegen aber CLUT8-Bytes
		// aus dem VirtScreen an (Pitch 648). SurfaceSDL kopiert w*bytesPerPixel
		// Bytes je Zeile und deutet die Indizes als RGBA; das ergibt den
		// 4-Streifen-Block (640x480 links oben). Sichtbar wird er nur, weil
		// renderHDComposite beim WAITCURSOR mitten im Bild _system->updateScreen()
		// aufruft, bevor der neue HD-Stand nach _screen kopiert ist. Wenn das
		// Komposit den Schirm im selben Bild ohnehin vollstaendig ueberschreibt,
		// bleibt der bisherige gueltige HD-Stand stehen.
		const bool hdCompositeReplacesScreen =
			_hdScale > 1 && _hdBackgroundSurface.getPixels() &&
			(hdLayerUiOverHd() || (!_mainMenuIsActive && !_comiQuitMenuIsOpen)) &&
			!isSmushActive();
		if (!hdCompositeReplacesScreen)
			_system->copyRectToScreen(src, pitch, x, y, width, height);
	}
}

const byte *ScummEngine::postProcessDOSGraphics(VirtScreen *vs, int &pitch, int &x, int &y, int &width, int &height) const {
	static const byte v2VrbColMap[] =	{ 0x0, 0x5, 0x5, 0x5, 0xA, 0xA, 0xA, 0xF, 0xF, 0x5, 0x5, 0x5, 0xA, 0xA, 0xF, 0xF };
	static const byte v2TxtColMap[] =	{ 0x0, 0xF, 0xA, 0x5, 0xA, 0x5, 0x5, 0xF, 0xA, 0xA, 0xA, 0xA, 0xA, 0x5, 0x5, 0xF };
	static const byte mmv1VrbColMap[] =	{ 0x0, 0x5, 0x5, 0x5, 0xA, 0xA, 0xA, 0xF, 0xA, 0x5, 0x5, 0x5, 0xA, 0xA, 0xA, 0xF };
	static const byte v2MainColMap[] =	{ 0x0, 0x4, 0x1, 0x5, 0x8, 0xA, 0x2, 0xF, 0xC, 0x7, 0xD, 0x5, 0xE, 0xB, 0xD, 0xF };

	static const byte v3MainColMap[] =	{
		0x0, 0x4, 0x1, 0x5, 0x8, 0xA, 0x2, 0x3, 0xC, 0x7, 0xD, 0x5, 0xF, 0xB, 0x5, 0xF, 0x0, 0x1, 0x4, 0x5, 0x2, 0xA, 0x8, 0xC, 0x3, 0xD, 0x5, 0x5, 0xF, 0xE, 0x5, 0xF
	};

	static const byte v4MainColMap[] =	{
		0x0, 0x4, 0x1, 0x5, 0x2, 0xA, 0x2, 0x3, 0x0, 0x5, 0x5, 0x7, 0xF, 0xE, 0x5, 0xF, 0x0, 0x1, 0x4, 0x5, 0x8, 0xA, 0x8, 0xC, 0x0, 0x7, 0x5, 0xD, 0xF, 0xB, 0x5, 0xF,
		0x0, 0x4, 0x1, 0x5, 0x2, 0xA, 0x2, 0x3, 0x0, 0x5, 0x5, 0x7, 0xF, 0xE, 0x5, 0xF, 0x0, 0x1, 0x4, 0x5, 0x8, 0xA, 0x8, 0xC, 0x0, 0xD, 0x5, 0xD, 0xF, 0xB, 0x5, 0xF
	};

	static const byte hrcTableV4[32] = {
		0x00, 0x08, 0xAA, 0xBB, 0x55, 0x66, 0x99, 0x7F, 0x11, 0x55, 0x77, 0xEE, 0xAA, 0xEE, 0xFF, 0xFF,
		0x00, 0x80, 0xAA, 0xDD, 0x00, 0x99, 0x66, 0xF7, 0x44, 0xAA, 0xDD, 0x77, 0xFF, 0xBB, 0xBB, 0xFF
	};

	static const byte *mainColMap[] = { nullptr, nullptr, v2MainColMap, v3MainColMap, v4MainColMap };

	byte tmpTxtColMap[16];
	for (uint8 i = 0; i < ARRAYSIZE(tmpTxtColMap); ++i)
		tmpTxtColMap[i] = mmv1VrbColMap[_gdi->remapColorToRenderMode(i)];

	byte *res = _compositeBuf;
	byte *dst = _compositeBuf;
	const byte *src = res;
	bool renderHerc = (_renderMode == Common::kRenderHercA || _renderMode == Common::kRenderHercG);
	bool renderV1 = (_game.version == 1);
	bool renderV3 = _game.version > 2;

	if (!renderV1 && !renderHerc && _renderMode != Common::kRenderCGA)
		return res;

	const byte *colMap = (_game.id == GID_ZAK || _game.version == 2) ? ((vs->number == kVerbVirtScreen || renderHerc) ? v2VrbColMap : v2TxtColMap) : (vs->number == kVerbVirtScreen ? mmv1VrbColMap : tmpTxtColMap);
	const byte *colMap2 = mainColMap[_game.version];

	// For LOOM and INDY3, CGA gets dithered as 2x2 squares, for MI1EGA as 2x4 squares. Odd lines have the colors swapped, so there will be checkered patterns.
	uint8 lnMod = (_game.version > 3 && !renderHerc) ? 0x40 : 0x20;
	uint8 lnIdx = renderV3 ? ((y & ((lnMod >> 4) - 1)) << 4) : 0;

	if (_renderMode == Common::kRenderCGA || _renderMode == Common::kRenderCGAComp) {
		if (renderV3 || vs->number == kMainVirtScreen) {
			for (int h = height; h; --h) {
				for (int w = width >> 1; w; --w) {
					byte c = renderV1 ? *src : (colMap2[src[0] + lnIdx] & 0x0C) | (colMap2[src[1] + lnIdx] & 0x03);
					*dst++ = (c >> 2) & 3;
					*dst++ = c & 3;
					src += 2;
				}
				if (renderV3)
					lnIdx = (lnIdx + 0x10) % lnMod;
			}
		} else {
			for (int h = height; h; --h) {
				for (int w = width >> 1; w; --w) {
					*dst++ = (colMap[*src++] >> 2) & 3;
					*dst++ = colMap[*src++] & 3;
				}
			}
		}

	} else if (renderHerc || _renderMode == Common::kRenderCGA_BW) {
		// The monochrome rendering is very similar for Hercules and CGA b/w. For Hercules we have to do some corrections to fit into the 350 pixels height.
		// For Hercules V1/2, the text and verb vs are rendered in normal height, only the main vs gets scaled by leaving out every other line. Hercules V4
		// instead scales everything in a 4-to-7 lines ratio. And for all versions, we center the image horizontally within the 720 pixels width.
		// For CGA b/w the origial resolution is 640x200, so we just scale that to our 640x400 by repeating each line.
		pitch = renderHerc ? kHercWidth : (_screenWidth << 1);
		dst = res = _hercCGAScaleBuf;
		int pitch1 = (pitch - width) << 1;

		if (renderV3) {
			// This is for MI1EGA Hercules only
			pitch1 = pitch - (width << 1);
			int height2 = height >> 2;
			height = height2 * 7;
			y = (y << 1) - (y >> 2);

			for (int h1 = height2; h1; --h1) {
				lnIdx = 0; // The 7-lines pattern always starts from the beginning. Which works fine, since the strips get vertically aligned for Hercules and CGA.
				for (int h2 = 7; h2; --h2) {
					for (int w = width >> 2; w; --w) {
						byte c = (hrcTableV4[src[0] + lnIdx] & 0xC0) | (hrcTableV4[src[1] + lnIdx] & 0x30) | (hrcTableV4[src[2] + lnIdx] & 0x0C) | (hrcTableV4[src[3] + lnIdx] & 0x03);
						for (int i = 7; i >= 0; --i)
							*dst++ = (c >> i) & 1;
						src += 4;
					}
					dst += pitch1;
					if (lnIdx ^= 0x10)
						src -= width;
				}
				src += width;
			}

		} else if (vs->number == kMainVirtScreen) {
			// V1/2 Hercules and CGA b/w mode
			uint32 *dst2 = (uint32*)(dst + pitch);
			int pitch2 = pitch1 >> 2;
			int height2 = height;

			if (renderHerc) {
				y = (y - vs->topline) * 2 + vs->topline;
				height = MIN<int>(height << 1, kHercHeight - y);
				height2 = height >> 1;
			}

			for (int h = height2; h; --h) {
				for (int w = width >> 1; w; --w) {
					const uint32 *s = (const uint32*)dst;
					byte c = renderV1 ? *src : (colMap2[src[0]] & 0x0C) | (colMap2[src[1]] & 0x03);
					*dst++ = (c >> 3) & 1;
					*dst++ = (c >> 2) & 1;
					*dst++ = (c >> 1) & 1;
					*dst++ = c & 1;
					*dst2++ = renderHerc ? 0 : *s;
					src += 2;
				}
				dst += pitch1;
				dst2 += pitch2;
			}

		} else {
			// V1/2 Hercules and CGA b/w mode
			if (renderHerc) {
				pitch1 = kHercWidth - (width << 1);
				y -= vs->topline;
				if (vs->number == kVerbVirtScreen) {
					y += vs->topline * 2 - 16;
					height = MIN<int>(height, kHercHeight - y);
				}
			}

			uint16 *dst2 = (uint16*)(dst + pitch);
			int pitch2 = pitch1 >> 1;

			for (int h = height; h; --h) {
				for (int w = width; w; --w) {
					const uint16 *s = (const uint16*)dst;
					uint8 col = colMap[*src++];
					*dst++ = (col >> 1) & 1;
					*dst++ = col & 1;
					if (!renderHerc)
						*dst2++ = *s;
				}
				dst += pitch1;
				dst2 += pitch2;
			}
		}

		x <<= 1;
		width <<= 1;

		if (renderHerc) {
			x += 40;
		} else {
			y <<= 1;
			height <<= 1;
		}

	} else if (renderV1 && vs->number == kTextVirtScreen) {
		// For EGA, the only colors that need remapping are for the kTextVirtScreen.
		// ZAKv1 is the only game that is affected by this. The original interpreter
		// will also apply this mapping in VGA mode (as we do) but not in MCGA mode.
		// So, should we ever decide to offer a separate MCGA render mode, then we
		// should skip this for that mode...
		for (uint8 i = 0; i < ARRAYSIZE(tmpTxtColMap); ++i)
			tmpTxtColMap[i] = _gdi->remapColorToRenderMode(i);
		for (int h = height; h; --h)  {
			for (int w = width; w; --w)
				*dst++ = tmpTxtColMap[*src++];
		}
	}

	return res;
}

const byte *ScummEngine::ditherVGAtoEGA(int &pitch, int &x, int &y, int &width, int &height) const {
	pitch <<= 1;
	int pitch2 = (pitch - width) << 1;

	uint8 *dst0 = _hercCGAScaleBuf;
	uint8 *dst1 = _hercCGAScaleBuf + pitch;
	uint8 *src = _compositeBuf;

	for (int i = height, st = 1 ^ (y & 1); i; --i, st ^= 1) {
		for (int ii = width; ii; --ii) {
			byte in = *src++;
			*dst0++ = *dst1++ = _egaColorMap[st][in];
			*dst0++ = *dst1++ = _egaColorMap[st ^ 1][in];
		}
		dst0 += pitch2;
		dst1 += pitch2;
	}

	x <<= 1;
	y <<= 1;
	width <<= 1;
	height <<= 1;

	return _hercCGAScaleBuf;
}

#pragma mark -
#pragma mark --- Background buffers & charset mask ---
#pragma mark -


void ScummEngine::initBGBuffers(int height) {
	const byte *ptr;
	int size, itemsize, i;
	byte *room;

	if (_game.version >= 7) {
		// Resize main virtual screen in V7 games. This is necessary
		// because in V7, rooms may be higher than one screen, so we have
		// to accommodate for that.
		initVirtScreen(kMainVirtScreen, _virtscr[kMainVirtScreen].topline, _screenWidth, height, true, true);
	}

	if (_game.heversion >= 70)
		room = getResourceAddress(rtRoomImage, _roomResource);
	else
		room = getResourceAddress(rtRoom, _roomResource);

	if (_game.version <= 3) {
		_gdi->_numZBuffer = 2;
	} else if (_game.features & GF_SMALL_HEADER) {
		int off;
		ptr = findResourceData(MKTAG('S','M','A','P'), room);
		_gdi->_numZBuffer = 0;

		if (_game.features & GF_16COLOR)
			off = READ_LE_UINT16(ptr);
		else
			off = READ_LE_UINT32(ptr);

		while (off && _gdi->_numZBuffer < 4) {
			_gdi->_numZBuffer++;
			ptr += off;
			off = READ_LE_UINT16(ptr);
		}
	} else if (_game.version == 8) {
		// in V8 there is no RMIH and num z buffers is in RMHD
		ptr = findResource(MKTAG('R','M','H','D'), room);
		_gdi->_numZBuffer = READ_LE_UINT32(ptr + 24) + 1;
	} else if (_game.heversion >= 70) {
		ptr = findResource(MKTAG('R','M','I','H'), room);
		_gdi->_numZBuffer = READ_LE_UINT16(ptr + 8) + 1;
	} else {
		ptr = findResource(MKTAG('R','M','I','H'), findResource(MKTAG('R','M','I','M'), room));
		_gdi->_numZBuffer = READ_LE_UINT16(ptr + 8) + 1;
	}
	assert(_gdi->_numZBuffer >= 1 && _gdi->_numZBuffer <= 8);

	if (_game.version >= 7)
		itemsize = (_roomHeight + 10) * _gdi->_numStrips;
	else
		itemsize = (_roomHeight + 4) * _gdi->_numStrips;


	size = itemsize * _gdi->_numZBuffer;
	memset(_res->createResource(rtBuffer, 9, size), 0, size);

	for (i = 0; i < (int)ARRAYSIZE(_gdi->_imgBufOffs); i++) {
		if (i < _gdi->_numZBuffer)
			_gdi->_imgBufOffs[i] = i * itemsize;
		else
			_gdi->_imgBufOffs[i] = (_gdi->_numZBuffer - 1) * itemsize;
	}
}

static void hdAnimLog(const char *fmt, ...);
static void hdParseFgRegion();
static int hdFgRegionX();
static int hdFgRegionY();
static int hdFgRegionW();
static int hdFgRegionH();
static bool hdFgRegionOn();

/**
 * Redraw background as needed, i.e. the left/right sides if scrolling took place etc.
 * Note that this only updated the virtual screen, not the actual display.
 */
void ScummEngine::redrawBGAreas() {
	int i;
	int diff;
	int val = 0;
	bool bgRedrawn = false;
	hdAnimLog("BGAREAS room=%d full=%d needs=%d cam=%d", _currentRoom, _fullRedraw ? 1 : 0,
	          _bgNeedsRedraw ? 1 : 0, (int)camera._cur.x);

	if (_game.id != GID_PASS && _game.version >= 4 && _game.version <= 6) {
		// Starting with V4 games (with the exception of the PASS demo), text
		// is drawn over the game graphics (as  opposed to be drawn in a
		// separate region of the screen). So, when scrolling in one of these
		// games (pre-new camera system), if actor text is visible (as indicated
		// by the _hasMask flag), we first remove it before proceeding.
		if (camera._cur.x != camera._last.x && _charset->_hasMask)
			stopTalk();
	}

	// Redraw parts of the background which are marked as dirty.
	if (!_fullRedraw && _bgNeedsRedraw) {
		for (i = 0; i != _gdi->_numStrips; i++) {
			if (testGfxUsageBit(_screenStartStrip + i, USAGE_BIT_DIRTY)) {
				redrawBGStrip(i, 1);
				bgRedrawn = true;
			}
		}
	}

	if (_game.version >= 7) {
		diff = camera._cur.x / 8 - camera._last.x / 8;
		if (_fullRedraw || ABS(diff) >= _gdi->_numStrips) {
			_bgNeedsRedraw = false;
			redrawBGStrip(0, _gdi->_numStrips);
			bgRedrawn = true;
		} else if (diff > 0) {
			val = -diff;
			redrawBGStrip(_gdi->_numStrips - diff, diff);
			bgRedrawn = true;
		} else if (diff < 0) {
			val = -diff;
			redrawBGStrip(0, -diff);
			bgRedrawn = true;
		}
	} else {
		diff = camera._cur.x - camera._last.x;
		if (!_fullRedraw && diff == 8) {
			val = -1;
			scrollLeft();
		} else if (!_fullRedraw && diff == -8) {
			val = +1;
			scrollRight();
		} else if (_fullRedraw || diff != 0) {
			if (_game.version <= 5) {
				((ScummEngine_v5 *)this)->clearFlashlight();
			}
			_bgNeedsRedraw = false;
			redrawBGStrip(0, _gdi->_numStrips);
			bgRedrawn = true;
		}
	}

	// HD_DUMP_BGRAW war hier falsch angesetzt: fuer V6+ laeuft redrawBGAreas nur bei
	// Kamerawechsel, der Dump entstand deshalb nie. Die saubere Vorlage (HD_DUMP_CLEAN)
	// ist genau dieses Bild (Hintergrund plus Raumobjekte) und wird je Raum geschrieben.

	drawRoomObjects(val);
	_bgNeedsRedraw = false;
	// Die Referenz muss den Hintergrund samt Raumobjekten enthalten, damit sie nicht
	// als Vordergrund ueber das HD-Bild gemalt werden (Issue 26/28). Sie darf aber nur
	// dann aus dem Virt-Screen neu aufgenommen werden, wenn in diesem Durchlauf wirklich
	// Hintergrundstreifen gezeichnet wurden. Sonst enthaelt der Virt-Screen noch die
	// Figuren und Animationen des VORHERIGEN Bildes; redrawBGAreas laeuft naemlich auch
	// bei reiner Kamerabewegung ohne Streifenzeichnung (Schiffskampf 40/41: dutzende
	// solcher Aufrufe je Lauf, gemessen mit HD_TRACE_ANIM). Diese Reste landeten in der
	// Vorlage, wichen im naechsten Bild vom Bildschirm ab und wurden als Vordergrund in
	// 8 Bit ueber das HD-Bild gemalt - das Flackern im Wasser. Ohne Streifenzeichnung
	// bleibt die Vorlage unveraendert und wird nur per hdShiftCleanBackground(x/y)
	// mitgefuehrt.
	// HD_REFRESH_ALWAYS=1 stellt das alte Verhalten fuer den A/B-Vergleich wieder her.
	static const bool refreshAlways = hdDbg(kHdDbgRefreshAlways);
	if (bgRedrawn || refreshAlways)
		hdRefreshCleanBackground();
}

#ifdef ENABLE_HE
void ScummEngine_v71he::redrawBGAreas() {
	if (camera._cur.x != camera._last.x && _charset->_hasMask)
		stopTalk();

	byte *room = getResourceAddress(rtRoomImage, _roomResource) + _IM00_offs;
	if (_fullRedraw) {
		_bgNeedsRedraw = false;
		_gdi->drawBMAPBg(room, &_virtscr[kMainVirtScreen]);
	}

	drawRoomObjects(0);
	_bgNeedsRedraw = false;
}

void ScummEngine_v72he::redrawBGAreas() {
	ScummEngine_v71he::redrawBGAreas();
	_wiz->flushAWizBuffer();
}
#endif

void ScummEngine::redrawBGStrip(int start, int num) {
	byte *room;
	hdAnimLog("STRIP room=%d start=%d num=%d xstart=%d", _currentRoom, start, num, (int)_virtscr[kMainVirtScreen].xstart);

	int s = _screenStartStrip + start;

	for (int i = 0; i < num; i++)
		setGfxUsageBit(s + i, USAGE_BIT_DIRTY);

	if (_game.heversion >= 70)
		room = getResourceAddress(rtRoomImage, _roomResource);
	else
		room = getResourceAddress(rtRoom, _roomResource);

	_gdi->drawBitmap(room + _IM00_offs, &_virtscr[kMainVirtScreen], s, 0, _roomWidth, _virtscr[kMainVirtScreen].h, s, num, 0);

	// HD: save the freshly drawn room background strips as clean reference.
	// These strips contain ONLY the room image (Gdi draws no objects/actors).
	// Objects, actors, blast effects, verbs draw later and will differ from clean.
	if (_hdScale > 1 && _hdBackgroundSurface.getPixels()) {
		VirtScreen *vs = &_virtscr[kMainVirtScreen];
		int visW = MIN<int>(_screenWidth, vs->w);
		int visH = MIN<int>(_screenHeight, vs->h);
		int totalPix = visW * visH;
		if (!_hdCleanBackground.getPixels() ||
			_hdCleanBackground.w != visW ||
			_hdCleanBackground.h != visH) {
			_hdCleanBackground.free();
			_hdCleanBackground.create(visW, visH, vs->format);
			memset(_hdCleanBackground.getPixels(), 0, visW * visH);
			_hdCleanValidSize = totalPix;
			_hdCleanValid = (byte *)realloc(_hdCleanValid, totalPix);
			memset(_hdCleanValid, 0, totalPix);
		}
		// Save the num strips starting at room strip s
		int screenLeft = s * 8 - vs->xstart;
		for (int y = 0; y < visH; y++) {
			byte *src = (byte *)vs->getBasePtr(s * 8, y);
			for (int x = 0; x < num * 8; x++) {
				int sx = screenLeft + x;
				if (sx >= 0 && sx < visW) {
					*((byte *)_hdCleanBackground.getBasePtr(sx, y)) = src[x];
					_hdCleanValid[y * visW + sx] = 1;
				}
			}
		}
	}
		_hdCleanXStart = _virtscr[kMainVirtScreen].xstart;
}

/**
 * Keep the clean 8-bit background reference aligned while the camera moves.
 * _hdCleanBackground / _hdCleanValid hold viewport-space 8-bit background
 * pixels; their content is the room, which does not move with the camera, so a
 * camera move of dx viewport pixels shifts the reference by -dx. Pixels shifted
 * in from outside the previous viewport are marked invalid.
 */
// Debug-Helfer: verkleinerte Ausgabe (Box-Filter), damit eine Frameaufnahme nicht
// gigabyteweise Daten schreibt.

// Cursor ins Bild malen, nur fuer Aufnahmen. Ohne das zeigt keine Aufnahme, was der
// Cursor gerade anzeigt, und Cursorfehler sind nicht ueberpruefbar (Issue #35).
// Einmalig hochskalierte Cursorflaeche. Sie haengt nur von Inhalt und Faktor k ab,
// nicht von der Zielposition, und wird deshalb nur bei geaendertem Cursor neu gebaut.
struct HdCursorScaleCache {
	uint32 *pixels;
	int w, h, k, cw, ch, bpp, pstart, pcount;
	const byte *src, *mask, *pal;
	uint32 hash;
	bool ready;
	HdCursorScaleCache() : pixels(nullptr), w(0), h(0), k(0), cw(0), ch(0), bpp(0),
	                       pstart(0), pcount(0), src(nullptr), mask(nullptr), pal(nullptr),
	                       hash(0), ready(false) {}
};
static HdCursorScaleCache s_hdCursorScale;

static uint32 hdCursorHash(const byte *px, const byte *mask, const byte *pal,
                           int cw, int ch, int bpp, int pstart, int pcount) {
	uint32 h = 2166136261u;
	const int npix = cw * ch;
	const int nsrc = npix * (bpp >= 4 ? 4 : 1);
	for (int i = 0; i < nsrc; ++i) {
		h ^= px[i];
		h *= 16777619u;
	}
	if (mask) {
		for (int i = 0; i < npix; ++i) {
			h ^= mask[i];
			h *= 16777619u;
		}
	}
	if (pal) {
		for (int i = 0; i < pcount * 3; ++i) {
			h ^= pal[i];
			h *= 16777619u;
		}
	}
	return h;
}

// Bilineare Skalierung mit Alpha: Farben werden premultipliziert interpoliert,
// damit transparente Nachbarn keine dunklen Raender in die Kante ziehen. Das
// Ergebnis traegt weiterhin Alpha und wird beim Einsetzen ueber den Hintergrund
// geblendet. Damit bleiben volle Deckung und Hotspot unveraendert.
static void hdBuildScaledCursor(const byte *px, const byte *mask, const byte *pal,
                                int cw, int ch, int bpp, int key, int pstart, int pcount, int k) {
	HdCursorScaleCache &c = s_hdCursorScale;
	const int ow = cw * k, oh = ch * k;
	if (c.w != ow || c.h != oh || !c.pixels) {
		free(c.pixels);
		c.pixels = (uint32 *)malloc((size_t)ow * oh * sizeof(uint32));
		c.w = ow;
		c.h = oh;
	}
	c.k = k; c.cw = cw; c.ch = ch; c.bpp = bpp; c.pstart = pstart; c.pcount = pcount;
	c.src = px; c.mask = mask; c.pal = pal;

	const uint32 *p32 = (const uint32 *)px;
	auto sample = [&](int x, int y, int &r, int &g, int &b, int &a) {
		if (x < 0) x = 0; else if (x >= cw) x = cw - 1;
		if (y < 0) y = 0; else if (y >= ch) y = ch - 1;
		if (bpp >= 4) {
			const uint32 col = p32[y * cw + x];
			// 32-Bit-Cursor traegt Alpha im obersten Byte. Der Key bleibt als
			// zusaetzliche Transparenz erhalten, falls ein Pfad ihn statt Alpha setzt.
			r = col & 0xFF; g = (col >> 8) & 0xFF; b = (col >> 16) & 0xFF;
			a = (col >> 24) & 0xFF;
			if ((int)col == key || !a)
				r = g = b = a = 0;
			return;
		}
		const int off = y * cw + x;
		const byte idx = px[off];
		bool skip = false;
		if (mask) {
			if (!mask[off])
				skip = true;
		} else if ((int)idx == key) {
			skip = true;
		}
		if (skip) {
			r = g = b = a = 0;
			return;
		}
		if (pal) {
			const int ci = (idx - pstart) * 3;
			r = pal[ci]; g = pal[ci + 1]; b = pal[ci + 2];
		} else {
			r = 0xFF; g = 0x00; b = 0xFF;
		}
		a = 0xFF;
	};

	for (int oy = 0; oy < oh; ++oy) {
		const int sy = oy / k;
		for (int ox = 0; ox < ow; ++ox) {
			const int sx = ox / k;
			// Bilinear um die Pixelmitte: bei k=1 bleibt jeder Quellpixel exakt erhalten.
			int r = 0, g = 0, b = 0, a = 0;
			if (k == 1) {
				sample(sx, sy, r, g, b, a);
			} else {
				// Ganzzahlige Naeherung der Pixelmitte: u = (ox + 0.5)/k - 0.5.
				// u_num/(2k) mit u_num = (2*ox + 1) - k.
				const int u0 = (2 * ox + 1) - k;
				const int v0 = (2 * oy + 1) - k;
				int x0 = u0 / (2 * k);
				int y0 = v0 / (2 * k);
				int wx = u0 - x0 * (2 * k), wy = v0 - y0 * (2 * k);
				// Rest auf den Bereich 0..2k normieren, inklusive negativer Werte.
				if (wx < 0) { wx += 2 * k; --x0; }
				if (wy < 0) { wy += 2 * k; --y0; }
				const int x1 = x0 + 1, y1 = y0 + 1;
				const int w00 = (2 * k - wx) * (2 * k - wy);
				const int w10 = wx * (2 * k - wy);
				const int w01 = (2 * k - wx) * wy;
				const int w11 = wx * wy;
				const int wsum = (2 * k) * (2 * k);
				int r00, g00, b00, a00, r10, g10, b10, a10;
				int r01, g01, b01, a01, r11, g11, b11, a11;
				sample(x0, y0, r00, g00, b00, a00);
				sample(x1, y0, r10, g10, b10, a10);
				sample(x0, y1, r01, g01, b01, a01);
				sample(x1, y1, r11, g11, b11, a11);
				// Premultipliziert summieren, Alpha getrennt.
				const long pr = (long)r00 * a00 * w00 + (long)r10 * a10 * w10
				              + (long)r01 * a01 * w01 + (long)r11 * a11 * w11;
				const long pg = (long)g00 * a00 * w00 + (long)g10 * a10 * w10
				              + (long)g01 * a01 * w01 + (long)g11 * a11 * w11;
				const long pb = (long)b00 * a00 * w00 + (long)b10 * a10 * w10
				              + (long)b01 * a01 * w01 + (long)b11 * a11 * w11;
				const long pa = (long)a00 * w00 + (long)a10 * w10
				              + (long)a01 * w01 + (long)a11 * w11;
				a = (int)(pa / wsum);
				if (a > 0) {
					const long denom = pa * 255;
					r = (int)(pr * 255 / denom);
					g = (int)(pg * 255 / denom);
					b = (int)(pb * 255 / denom);
				} else {
					r = g = b = 0;
				}
			}
			c.pixels[oy * ow + ox] = (uint32)r | ((uint32)g << 8) | ((uint32)b << 16) | ((uint32)a << 24);
		}
	}
	c.hash = hdCursorHash(px, mask, pal, cw, ch, bpp, pstart, pcount);
	c.ready = true;
}

static void hdDrawCursorInto(Graphics::Surface *surf, int k, int mx, int my, const byte *fallbackPal) {
	const byte *px = nullptr, *mask = nullptr, *pal = nullptr;
	int cw = 0, ch = 0, hsx = 0, hsy = 0, key = -1, pstart = 0, pcount = 0, bpp = 1;
	if (!CursorMan.getCursorData(&px, &mask, &pal, &cw, &ch, &hsx, &hsy, &key, &pstart, &pcount, &bpp)) {
		static int miss = 0;
		if (++miss % 30 == 1)
			warning("CURSORDUMP: kein Cursor (%d. Aufruf)", miss);
		return;
	}
	if (!pal && fallbackPal) {
		pal = fallbackPal;
		pstart = 0;
		pcount = 256;
	}
	{ static int hit = 0; if (++hit % 30 == 1) warning("CURSORDUMP: da w=%d h=%d bpp=%d pal=%d vis=%d", cw, ch, bpp, pal ? 1 : 0, (int)CursorMan.isVisible()); }
	if (!px || !cw || !ch || k < 1)
		return;
	const int ox = (mx - hsx) * k;
	const int oy = (my - hsy) * k;
	const bool traceCur = hdDbg(kHdDbgTraceCursor);
	// M4 (Gruppe 4): der Cursor (Layer 50) wird immer mit der skalierten,
	// alpha-gewichteten Fassung gezeichnet; der fruehere Nearest-Nachbar-
	// Zweig war ein Messschalter mit Default aus und ist entfernt.
	long traceN = 0, traceSum = 0, traceDark = 0;

	if (traceCur) {
		for (int y = 0; y < ch; ++y) {
			for (int x = 0; x < cw; ++x) {
				uint32 col = 0;
				bool skip = false;
				if (bpp >= 4) {
					col = ((const uint32 *)px)[y * cw + x];
				} else {
					const byte idx = px[y * cw + x];
					if (mask) {
						if (!mask[y * cw + x])
							skip = true;
					} else if ((int)idx == key) {
						skip = true;
					}
					if (!skip && pal) {
						const int ci = (idx - pstart) * 3;
						col = (uint32)pal[ci] | ((uint32)pal[ci + 1] << 8) | ((uint32)pal[ci + 2] << 16) | (0xFFu << 24);
					} else if (!skip) {
						col = 0xFF00FFu;
					}
				}
				if (skip)
					continue;
				const int l = ((col & 0xFF) * 77 + ((col >> 8) & 0xFF) * 150 + ((col >> 16) & 0xFF) * 29) >> 8;
				traceSum += l; traceN++;
				if (l < 40)
					traceDark++;
			}
		}
	}

	HdCursorScaleCache &c = s_hdCursorScale;
	const uint32 hash = hdCursorHash(px, mask, pal, cw, ch, bpp, pstart, pcount);
	if (!c.ready || c.hash != hash || c.k != k || c.cw != cw || c.ch != ch || c.bpp != bpp)
		hdBuildScaledCursor(px, mask, pal, cw, ch, bpp, key, pstart, pcount, k);
	const int ow = c.w, oh = c.h;
	for (int y = 0; y < oh; ++y) {
		const int ty = oy + y;
		if (ty < 0 || ty >= surf->h)
			continue;
		uint32 *row = (uint32 *)surf->getBasePtr(0, ty);
		for (int x = 0; x < ow; ++x) {
			const int tx = ox + x;
			if (tx < 0 || tx >= surf->w)
				continue;
			const uint32 sp = c.pixels[y * ow + x];
			const int a = (sp >> 24) & 0xFF;
			if (!a)
				continue;
			if (a >= 255) {
				row[tx] = sp;
			} else {
				const uint32 d = row[tx];
				const int r = ((sp & 0xFF) * a + (d & 0xFF) * (255 - a)) / 255;
				const int g = (((sp >> 8) & 0xFF) * a + ((d >> 8) & 0xFF) * (255 - a)) / 255;
				const int b = (((sp >> 16) & 0xFF) * a + ((d >> 16) & 0xFF) * (255 - a)) / 255;
				row[tx] = (uint32)r | ((uint32)g << 8) | ((uint32)b << 16) | (0xFFu << 24);
			}
		}
	}

	if (traceCur) {
		static int traceCnt = 0;
		if (++traceCnt % 30 == 1)
			warning("CURSORTRACE mx=%d my=%d hs=(%d,%d) ox=%d oy=%d cw=%d ch=%d k=%d n=%ld mean=%ld dunkel=%ld bpp=%d",
			        mx, my, hsx, hsy, ox, oy, cw, ch, k, traceN,
			        traceN ? traceSum / traceN : -1L, traceN ? traceDark * 100 / traceN : -1L, bpp);
	}
}

static bool hdWriteCompositeShotScaled(Graphics::Surface *surf, const char *path, int step) {
	Common::String tmpPath = Common::String(path) + ".part";
	FILE *f = fopen(tmpPath.c_str(), "wb");
	if (!f || step < 1)
		return false;
	int w = surf->w / step, h = surf->h / step;
	fprintf(f, "P6\n%d %d\n255\n", w, h);
	int n = step * step;
	for (int y = 0; y < h; y++) {
		for (int x = 0; x < w; x++) {
			int r = 0, g = 0, b = 0;
			for (int dy = 0; dy < step; dy++) {
				uint32 *row = (uint32 *)surf->getBasePtr(0, y * step + dy);
				for (int dx = 0; dx < step; dx++) {
					uint32 px = row[x * step + dx];
					r += px & 0xFF;
					g += (px >> 8) & 0xFF;
					b += (px >> 16) & 0xFF;
				}
			}
			fputc(r / n, f);
			fputc(g / n, f);
			fputc(b / n, f);
		}
	}
	fclose(f);
	// Erst nach dem vollstaendigen Schreiben umbenennen, damit nie eine halbe
	// Aufnahme liegen bleibt (der Lauf wird am Ende beendet).
	remove(path);
	return rename(tmpPath.c_str(), path) == 0;
}

static void hdWriteCompositeShot(Graphics::Surface *surf, const char *path) {
	Common::String tmpPath = Common::String(path) + ".part";
	FILE *f = fopen(tmpPath.c_str(), "wb");
	if (!f)
		return;
	fprintf(f, "P6\n%d %d\n255\n", surf->w, surf->h);
	for (int y = 0; y < surf->h; y++) {
		uint32 *row = (uint32 *)surf->getBasePtr(0, y);
		for (int x = 0; x < surf->w; x++) {
			uint32 px = row[x];
			fputc(px & 0xFF, f);
			fputc((px >> 8) & 0xFF, f);
			fputc((px >> 16) & 0xFF, f);
		}
	}
	fclose(f);
	// Erst nach dem vollstaendigen Schreiben umbenennen, damit nie eine halbe
	// Aufnahme liegen bleibt (der Lauf wird am Ende beendet).
	remove(path);
	rename(tmpPath.c_str(), path);
}

// Debug: die Maskenebenen des Raums als PGM ablegen (HD_DUMP_MASK=1). Jede Ebene ist
// ein Bit je Bildpunkt; 255 heisst "gesetzt", also "der 8-Bit-Zeichner schneidet die
// Figur hier ab" (bompApplyMask). Damit laesst sich zeigen, welche Bildpunkte hinter
// einem Vordergrund liegen, statt es aus Koordinaten zu schliessen.
// Zusaetzlich wird die eigene 8-Bit-Spur abgelegt (hd_fg_8bit.pgm): 255 heisst, der
// 8-Bit-Zeichner hat an diesem Punkt etwas gemalt (Vordergrund gegen die saubere
// Vorlage). Das ist die Silhouette, an der sich das HD-Kostuem messen lassen muss.
static byte *hdFg8Map = nullptr;
static int hdFg8Size = 0;

static void hdDumpMaskPlanes(ScummEngine *vm, int visW, int visH) {
	const int stripBase = (int)vm->_virtscr[kMainVirtScreen].xstart / 8;
	for (int z = 0; z < vm->_gdi->_numZBuffer && z < 4; z++) {
		char path[128];
		snprintf(path, sizeof(path), "/opt/data/projects/comi-hd/work/dumps/hd_mask_%d.pgm", z);
		Common::String tmpPath = Common::String(path) + ".part";
		FILE *f = fopen(tmpPath.c_str(), "wb");
		if (!f)
			continue;
		fprintf(f, "P5\n%d %d\n255\n", visW, visH);
		for (int y = 0; y < visH; y++) {
			for (int x = 0; x < visW; x++) {
				// Adressierung wie drawBomp (bomp.cpp:256/258): Byte = xstart/8 + Spalte/8,
				// Bit = revBitMask(Spalte & 7). Nicht ScummEngine::getMaskBuffer benutzen:
				// das addiert xstart und teilt die Summe ab, was bei xstart 46 eine
				// Maschinenspalte daneben liegt.
				const byte b = *vm->_gdi->getMaskBuffer(stripBase + (x >> 3), y, z);
				fputc((b & revBitMask(x & 7)) ? 255 : 0, f);
			}
		}
		fclose(f);
		remove(path);
		rename(tmpPath.c_str(), path);
	}

	// Eigene Spur der 8-Bit-Ebene: wo hat der 8-Bit-Zeichner gemalt?
	if (hdFg8Map) {
		char path[128];
		snprintf(path, sizeof(path), "/opt/data/projects/comi-hd/work/dumps/hd_fg_8bit.pgm");
		Common::String tmpPath = Common::String(path) + ".part";
		FILE *f = fopen(tmpPath.c_str(), "wb");
		if (f) {
			fprintf(f, "P5\n%d %d\n255\n", visW, visH);
			for (int y = 0; y < visH; y++)
				for (int x = 0; x < visW; x++)
					fputc(hdFg8Map[y * visW + x] ? 255 : 0, f);
			fclose(f);
			remove(path);
			rename(tmpPath.c_str(), path);
		}
	}
}

// Debug: einen Zwischenstand des Composites ablegen, um zu sehen, welcher Zeichenschritt den
// Hintergrund uebermalt. Nur mit HD_DUMP_STEPS=1 aktiv.
static void hdDumpStep(Graphics::Surface *surf, const char *name) {
	if (!hdDbg(kHdDbgDumpSteps))
		return;
	// HD_DUMP_FULL=1 legt die Stufen in voller Aufloesung ab (2560x1920 statt 1280x960).
	// Die 2x2-Mittelung verschiebt Kanten um bis zu einen halben 8-Bit-Punkt und macht aus
	// einem einzelnen verdeckten Punkt einen "geaenderten". Fuer Zaehlungen an
	// Maskenkanten (Figur ueber Mauer) ist die volle Aufloesung noetig.
	const int step = hdDbg(kHdDbgDumpFull) ? 1 : 2;
	char path[128];
	snprintf(path, sizeof(path), "/opt/data/projects/comi-hd/work/dumps/hd_step_%s.ppm", name);
	hdWriteCompositeShotScaled(surf, path, step);
}

// Debug: den 8-Bit-Bildschirm (das Original) ablegen, und zwar im selben Bild wie die
// Schritte oben. Nur mit HD_DUMP_REF=1 aktiv, damit sich Original und HD-Komposition
// Bild fuer Bild nebeneinander legen lassen. Der Ausschnitt ist der sichtbare Bereich,
// also dieselbe Geometrie, die die Komposition als Vordergrund liest.
static void hdDumpReference(const char *path, const byte *pixels, int pitch, int w, int h, const byte *palette) {
	Common::String tmpPath = Common::String(path) + ".part";
	FILE *f = fopen(tmpPath.c_str(), "wb");
	if (!f)
		return;
	fprintf(f, "P6\n%d %d\n255\n", w, h);
	for (int y = 0; y < h; y++) {
		const byte *row = pixels + y * pitch;
		for (int x = 0; x < w; x++) {
			byte idx = row[x];
			fputc(palette[idx * 3], f);
			fputc(palette[idx * 3 + 1], f);
			fputc(palette[idx * 3 + 2], f);
		}
	}
	fclose(f);
	// Erst nach dem vollstaendigen Schreiben umbenennen, damit nie eine halbe
	// Aufnahme liegen bleibt (der Lauf wird am Ende beendet).
	remove(path);
	rename(tmpPath.c_str(), path);
}

/**
 * Refresh the clean 8-bit background reference from the current virt screen.
 *
 * Called after the room objects are drawn and before the actors, so the reference holds
 * everything that belongs to the background, including the animation parts the game draws
 * as room objects. What is drawn after this call, actors and blast effects, stays
 * foreground and gets composited from the 8-bit layer on top of the HD background.
 */
/**
 * Fensteranfang im Raum, in 8-Bit-Pixeln. Hintergrundkopie UND Vordergrundpruefung
 * muessen denselben Wert benutzen: rechnen sie verschieden, erklaert die Vordergrund-
 * pruefung bei jeder Kamerabewegung das ganze Bild fuer Vordergrund, und die 8-Bit-Ebene
 * wirft die HD-Ebene weg (Raum 41 ab Bild 40: gar kein HD mehr).
 *
 * vs->xstart ist der Index im Streifenring, kein linearer Raumabstand: beim Scrollen laeuft
 * der Ring um und der Wert springt. Genau dort entstand die senkrechte Naht mit
 * Hintergrundversatz in der Seeschlacht. In den Schiffskampfkarten folgt dagegen die Kamera
 * dem Schiff, waehrend der Ring stehenbleibt — dort ist xstart richtig. Deshalb beide
 * Quellen mit Pruefung statt einer festen Wahl.
 */
int ScummEngine::hdWindowLeft() const {
	const VirtScreen *vs = &_virtscr[kMainVirtScreen];
	const int scale = MAX(1, (int)_hdScale);
	const int visW = MAX(1, MIN<int>(_screenWidth, vs->w));
	const int maxLinks = MAX(0, (int)_roomWidth - _screenWidth);
	const int kameraLinks = CLIP((int)camera._cur.x - _screenWidth / 2, 0, maxLinks);
	const int xstartPixel = (int)vs->xstart;
	const int bgBreite = (int)_hdBackgroundSurface.w;
	int links = xstartPixel;
	if (bgBreite > 0 && (xstartPixel >= bgBreite / scale || xstartPixel * scale + visW * scale > bgBreite))
		links = kameraLinks;
	else if (ABS(kameraLinks - xstartPixel) <= 2)
		links = kameraLinks;
	// M4 (Gruppe 3): die Kammer-Rechnung oben (Kamera links) ist die einzige;
	// der fruehere Schalter zurueck auf xstart war ein Messschalter (Default aus).
	return links;
}

void ScummEngine::hdRefreshCleanBackground(const char *grund) {
	VirtScreen *vs = &_virtscr[kMainVirtScreen];
	int visW = MIN<int>(_screenWidth, vs->w);
	int visH = MIN<int>(_screenHeight, vs->h);
	if (!_hdBackgroundSurface.getPixels() || !_hdCleanBackground.getPixels() || !_hdCleanValid ||
	    _hdCleanBackground.w != visW || _hdCleanBackground.h != visH || visW <= 0 || visH <= 0)
		return;
	// Die Vorlage ist in Fensterspalten abgelegt: Spalte 0 ist die Spalte, an der das
	// sichtbare Fenster im Puffer beginnt (hdWindowLeft, in Raum 44 die 46). Vorher stand
	// hier Pufferspalte 0, dadurch war die Vorlage gegen den Bildschirm versetzt und der
	// Vordergrundvergleich las zwei verschiedene Raumstellen.
	const int refLeft = hdWindowLeft();
	visW = MIN(visW, MAX(0, (int)vs->w - refLeft));
	if (visW <= 0)
		return;
	const int refTop = ((int)_roomHeight > _screenHeight)
	                   ? CLIP((int)_screenTop, 0, (int)_roomHeight - (int)_screenHeight) : 0;
	// HD_TRACE_ANIM: wie viele Punkte die neue Aufnahme gegenueber der bisherigen Vorlage
	// aendert. Bei einer Aufnahme aus einem Bild mit Figuren/Animationen ist das die
	// Kontamination, die der Vordergrundtest spaeter als 8-Bit-Vordergrund sieht.
	int changed = 0;
	if (hdDbg(kHdDbgTraceAnim)) {
		for (int y = 0; y < visH; y++) {
			const byte *src = (const byte *)vs->getBasePtr(refLeft, y + refTop);
			const byte *alt = (const byte *)_hdCleanBackground.getBasePtr(0, y);
			for (int x = 0; x < visW; x++)
				if (src[x] != alt[x])
					changed++;
		}
	}
	for (int y = 0; y < visH; y++)
		memcpy(_hdCleanBackground.getBasePtr(0, y), vs->getBasePtr(refLeft, y + refTop), visW);
	hdAnimLog("REFRESH reason=%s room=%d xstart=%d changed=%d", grund, _currentRoom, (int)vs->xstart, changed);
	memset(_hdCleanValid, 1, (size_t)visW * visH);
	_hdCleanXStart = refLeft;
	_hdCleanYStart = refTop;
}

/**
 * Senkrechtes Gegenstueck zu hdShiftCleanBackground. Ohne ihn ist die Vorlage nach dem
 * ersten senkrechten Schritt ungueltig: in den Schiffskampfkarten (40-43) und den hohen
 * Raeumen (77, 79, 82) gilt dann jedes Pixel als Vordergrund, das Inventarbrett (Objekt 114)
 * wird als fehlendes Objekt maskiert und die 8-Bit-Ebene ersetzt die HD-Ebene
 * (gemessen Raum 40: fg=94 Prozent ab dem ersten Schritt, vorher 3).
 * Arbeitet nur innerhalb der vorhandenen Flaeche (memmove), legt nichts an und gibt nichts
 * frei; die neu sichtbaren Zeilen werden als ungueltig markiert, nicht erfunden.
 */
void ScummEngine::hdShiftCleanBackgroundY(int dy) {
	const int w = MIN<int>(_screenWidth, _hdCleanBackground.w);
	const int h = MIN<int>(_screenHeight, _hdCleanBackground.h);
	if (w <= 0 || h <= 0 || !_hdCleanValid || !_hdCleanBackground.getPixels())
		return;
	const int pitch = _hdCleanBackground.pitch;
	byte *base = (byte *)_hdCleanBackground.getPixels();
	if (dy >= h || dy <= -h) {
		// Sprung um eine ganze Bildhoehe: nichts ist wiederverwendbar.
		memset(base, 0, (size_t)pitch * h);
		memset(_hdCleanValid, 0, (size_t)_hdCleanValidSize);
		_hdCleanYStart = -1;
		return;
	}
	if (dy > 0) {
		memmove(base, base + (size_t)dy * pitch, (size_t)(h - dy) * pitch);
		memmove(_hdCleanValid, _hdCleanValid + (size_t)dy * w, (size_t)(h - dy) * w);
		memset(base + (size_t)(h - dy) * pitch, 0, (size_t)dy * pitch);
		memset(_hdCleanValid + (size_t)(h - dy) * w, 0, (size_t)dy * w);
	} else {
		const int ady = -dy;
		memmove(base + (size_t)ady * pitch, base, (size_t)(h - ady) * pitch);
		memmove(_hdCleanValid + (size_t)ady * w, _hdCleanValid, (size_t)(h - ady) * w);
		memset(base, 0, (size_t)ady * pitch);
		memset(_hdCleanValid, 0, (size_t)ady * w);
	}
	_hdCleanYStart += dy;
}

void ScummEngine::hdShiftCleanBackground(int dx) {
	int w = MIN<int>(_screenWidth, _hdCleanBackground.w);
	int h = MIN<int>(_screenHeight, _hdCleanBackground.h);
	if (w <= 0 || h <= 0 || !_hdCleanValid)
		return;
	if (dx >= w || dx <= -w) {
		// Camera jumped by a full screen: nothing can be reused.
		memset(_hdCleanBackground.getPixels(), 0, w * h);
		memset(_hdCleanValid, 0, _hdCleanValidSize > 0 ? _hdCleanValidSize : w * h);
		_hdCleanXStart = -1;
		return;
	}
	for (int y = 0; y < h; y++) {
		byte *row = (byte *)_hdCleanBackground.getBasePtr(0, y);
		byte *valid = _hdCleanValid + y * w;
		if (dx > 0) {
			memmove(row, row + dx, w - dx);
			memmove(valid, valid + dx, w - dx);
			memset(row + (w - dx), 0, dx);
			memset(valid + (w - dx), 0, dx);
		} else {
			const int adx = -dx;
			memmove(row + adx, row, w - adx);
			memmove(valid + adx, valid, w - adx);
			memset(row, 0, adx);
			memset(valid, 0, adx);
		}
	}	_hdCleanXStart += dx;
}

// Warum die HD-Komposition ausfaellt, in eine Datei (das Protokoll geht beim Abschneiden
// des Laufs verloren). Ohne das blieb unklar, warum ganze Raeume in 8 Bit erscheinen.
static void hdSkipReason(const char *grund) {
	FILE *f = fopen("/opt/data/projects/comi-hd/work/dumps/hd_skip.log", "a");
	if (f) {
		fprintf(f, "%s\n", grund);
		fclose(f);
	}
}

// HD_TRACE_ANIM=1: Spuren fuer die Frage, wer die 8-Bit-Ebene animiert (Raumhintergrund,
// Raumobjekt, Zeichen-Warteschlange). Nur mit der Variable aktiv.
static void hdAnimLog(const char *fmt, ...) {
	if (!hdDbg(kHdDbgTraceAnim))
		return;
	FILE *f = fopen("/opt/data/projects/comi-hd/work/dumps/hd_anim.log", "a");
	if (!f)
		return;
	va_list ap;
	va_start(ap, fmt);
	vfprintf(f, fmt, ap);
	va_end(ap);
	fputc('\n', f);
	fclose(f);
}

// HD_TRACE_FG=x,y,w,h: je Bild Vordergrundpixel und Abweichungen von der Vorlage in
// diesem 8-Bit-Fenster (Koordinaten wie die Komposition sie liest) nach hd_fg_region.log.
// Damit laesst sich ein Wasserbereich vor und nach einem Fix mit derselben Zahl messen.
struct HdFgRegion { int x, y, w, h; bool on; };
static HdFgRegion hdFgRegion = {0, 0, 0, 0, false};
static bool hdFgRegionOn() { return hdFgRegion.on; }
static int hdFgRegionX() { return hdFgRegion.x; }
static int hdFgRegionY() { return hdFgRegion.y; }
static int hdFgRegionW() { return hdFgRegion.w; }
static int hdFgRegionH() { return hdFgRegion.h; }
static void hdParseFgRegion() {
	static int init = 0;
	if (init)
		return;
	init = 1;
	const char *v = hdEnvValues().traceFg;
	if (!v || !*v)
		return;
	if (sscanf(v, "%d,%d,%d,%d", &hdFgRegion.x, &hdFgRegion.y, &hdFgRegion.w, &hdFgRegion.h) == 4 &&
	    hdFgRegion.w > 0 && hdFgRegion.h > 0)
		hdFgRegion.on = true;
}

// Dieselbe Datei mit Formatierung. Nur fuer die env-gesteuerte Spur (HD_TRACE_SKIP=1),
// damit ohne die Variable nichts zusaetzlich rechnet oder schreibt.
static void hdSkipReasonf(const char *fmt, ...) {
	char buf[256];
	va_list ap;
	va_start(ap, fmt);
	vsnprintf(buf, sizeof(buf), fmt, ap);
	va_end(ap);
	hdSkipReason(buf);
}

// Issue #47e: dieselbe, eng begrenzte Actor-Spur fuer den HD-Zeichenweg.
// Nur die Fenster F=14..40 und F=95..130, nur Akteure 18..30, nur mit HD_TRACE_ACTORS=1.
static bool hdTraceActorWindow(ScummEngine *vm) {
	static const bool hdTraceActors = hdDbg(kHdDbgTraceActors);
	if (!hdTraceActors)
		return false;
	const int f = vm->_hdFrameCount;
	return (f >= 14 && f <= 40) || (f >= 95 && f <= 359);
}

// renderHDComposite ist zwar Member, aber der Aufruf steht in verschachtelten
// Schleifen; direkt schreiben haelt das Zeilenformat identisch zum 8-Bit-Pfad.
static void hdTraceActorHCWrite(ScummEngine *vm, const Actor *a, const char *skip) {
	FILE *f = fopen("hd_state.log", "a");
	if (!f)
		return;
	fprintf(f, "DRAWHC f=%d i=%d room=%d vis=%d costume=%04d skip=%s\n",
	        vm->_hdFrameCount, (int)a->_number, (int)a->_room,
	        a->_visible ? 1 : 0, (int)a->_costume, skip);
	fclose(f);
}

int ScummEngine::hdPackState(int objState) const {
	if (objState < 0)
		return 0;
	static int aus = -1;
	if (aus < 0) {
		const char *v = hdEnvValues().stateOffset;
		aus = (v && *v && atoi(v) == 0) ? 1 : 0;
	}
	if (aus || _game.version != 8 || objState == 0)
		return objState;
	return objState - 1;
}

// Issue #64: SMUSH-Videobilder sind nativ 640x480. Im HD-Betrieb wurden sie bisher
// per Nachbarvervielfachung auf 2560x1920 gestreckt und blieben dadurch als
// 8-Bit-Hochskalierung sichtbar. Diese Funktion skaliert sie im selben HD-Mass wie
// den Hintergrund: Lanczos3 auf hdW x hdH, danach eine maessige Unscharf-Maske,
// damit die Videokanten nicht in 4x4-Bloecken zerfallen. Kein neuer Schalter.
static double hdLanczos3(double x) {
	const double pi = 3.14159265358979323846;
	double ax = x < 0 ? -x : x;
	if (ax < 0.000001)
		return 1.0;
	if (ax >= 3.0)
		return 0.0;
	return (sin(pi * x) / (pi * x)) * (sin(pi * x / 3.0) / (pi * x / 3.0));
}

void hdScaleSmushFrame(const byte *src, int srcStride, int srcW, int srcH,
                       const byte *pal, uint32 *dst, int hdW, int hdH) {
	if (!src || !pal || !dst || srcW <= 0 || srcH <= 0 || hdW <= 0 || hdH <= 0)
		return;
	static uint32 *hbuf = nullptr;
	static int hbufCap = 0;
	static uint32 *blurH = nullptr;
	static int blurCap = 0;
	static int *colSums = nullptr;
	static int colCap = 0;
	static int *hIdx = nullptr, *vIdx = nullptr;
	static float *hW = nullptr, *vW = nullptr;
	static int hwCap = 0, vwCap = 0;
	const int hNeeded = hdW * srcH;
	if (hbufCap < hNeeded) {
		free(hbuf);
		hbuf = (uint32 *)malloc((size_t)hNeeded * 4);
		hbufCap = hbuf ? hNeeded : 0;
	}
	const int bNeeded = hdW * hdH;
	if (blurCap < bNeeded) {
		free(blurH);
		blurH = (uint32 *)malloc((size_t)bNeeded * 4);
		blurCap = blurH ? bNeeded : 0;
	}
	if (colCap < hdW * 3) {
		free(colSums);
		colSums = (int *)malloc((size_t)hdW * 3 * sizeof(int));
		colCap = colSums ? hdW * 3 : 0;
	}
	if (hwCap < hdW) {
		free(hIdx); free(hW);
		hIdx = (int *)malloc((size_t)hdW * 6 * sizeof(int));
		hW = (float *)malloc((size_t)hdW * 6 * sizeof(float));
		hwCap = (hIdx && hW) ? hdW : 0;
	}
	if (vwCap < hdH) {
		free(vIdx); free(vW);
		vIdx = (int *)malloc((size_t)hdH * 6 * sizeof(int));
		vW = (float *)malloc((size_t)hdH * 6 * sizeof(float));
		vwCap = (vIdx && vW) ? hdH : 0;
	}
	if (!hbuf || !blurH || !colSums || !hIdx || !hW || !vIdx || !vW)
		return;

	for (int x = 0; x < hdW; x++) {
		const double sx = ((x + 0.5) * srcW / hdW) - 0.5;
		const int x0 = (int)floor(sx);
		double sum = 0.0;
		for (int k = 0; k < 6; k++) {
			const double w = hdLanczos3(sx - (x0 + k - 2));
			hW[x * 6 + k] = (float)w;
			sum += w;
		}
		if (sum == 0.0)
			sum = 1.0;
		for (int k = 0; k < 6; k++) {
			hW[x * 6 + k] = (float)(hW[x * 6 + k] / sum);
			hIdx[x * 6 + k] = CLIP(x0 + k - 2, 0, srcW - 1);
		}
	}
	for (int y = 0; y < hdH; y++) {
		const double sy = ((y + 0.5) * srcH / hdH) - 0.5;
		const int y0 = (int)floor(sy);
		double sum = 0.0;
		for (int k = 0; k < 6; k++) {
			const double w = hdLanczos3(sy - (y0 + k - 2));
			vW[y * 6 + k] = (float)w;
			sum += w;
		}
		if (sum == 0.0)
			sum = 1.0;
		for (int k = 0; k < 6; k++) {
			vW[y * 6 + k] = (float)(vW[y * 6 + k] / sum);
			vIdx[y * 6 + k] = CLIP(y0 + k - 2, 0, srcH - 1);
		}
	}

	for (int y = 0; y < srcH; y++) {
		const byte *row = src + (size_t)y * srcStride;
		uint32 *out = hbuf + (size_t)y * hdW;
		for (int x = 0; x < hdW; x++) {
			float r = 0.0f, g = 0.0f, b = 0.0f;
			const int *xi = hIdx + x * 6;
			const float *ww = hW + x * 6;
			for (int k = 0; k < 6; k++) {
				const float w = ww[k];
				if (w == 0.0f)
					continue;
				const byte p = row[xi[k]];
				r += w * pal[p * 3 + 0];
				g += w * pal[p * 3 + 1];
				b += w * pal[p * 3 + 2];
			}
			out[x] = (uint32)CLIP((int)(r + 0.5f), 0, 255)
			       | ((uint32)CLIP((int)(g + 0.5f), 0, 255) << 8)
			       | ((uint32)CLIP((int)(b + 0.5f), 0, 255) << 16);
		}
	}
	for (int y = 0; y < hdH; y++) {
		uint32 *out = dst + (size_t)y * hdW;
		const int *yi = vIdx + y * 6;
		const float *ww = vW + y * 6;
		for (int x = 0; x < hdW; x++) {
			float r = 0.0f, g = 0.0f, b = 0.0f;
			for (int k = 0; k < 6; k++) {
				const float w = ww[k];
				if (w == 0.0f)
					continue;
				const uint32 p = hbuf[(size_t)yi[k] * hdW + x];
				r += w * (p & 0xFF);
				g += w * ((p >> 8) & 0xFF);
				b += w * ((p >> 16) & 0xFF);
			}
			out[x] = (uint32)CLIP((int)(r + 0.5f), 0, 255)
			       | ((uint32)CLIP((int)(g + 0.5f), 0, 255) << 8)
			       | ((uint32)CLIP((int)(b + 0.5f), 0, 255) << 16) | 0xFF000000u;
		}
	}
	const int R = 4;
	const int side = 2 * R + 1;
	for (int y = 0; y < hdH; y++) {
		const uint32 *in = dst + (size_t)y * hdW;
		uint32 *out = blurH + (size_t)y * hdW;
		int sr = 0, sg = 0, sb = 0;
		for (int x = -R; x <= R; x++) {
			const uint32 p = in[CLIP(x, 0, hdW - 1)];
			sr += p & 0xFF; sg += (p >> 8) & 0xFF; sb += (p >> 16) & 0xFF;
		}
		for (int x = 0; x < hdW; x++) {
			out[x] = (uint32)((sr * 7282) >> 16) | ((uint32)((sg * 7282) >> 16) << 8) | ((uint32)((sb * 7282) >> 16) << 16);
			const uint32 po = in[CLIP(x - R, 0, hdW - 1)];
			const uint32 pi = in[CLIP(x + R + 1, 0, hdW - 1)];
			sr += (int)(pi & 0xFF) - (int)(po & 0xFF);
			sg += (int)((pi >> 8) & 0xFF) - (int)((po >> 8) & 0xFF);
			sb += (int)((pi >> 16) & 0xFF) - (int)((po >> 16) & 0xFF);
		}
	}
	memset(colSums, 0, (size_t)hdW * 3 * sizeof(int));
	for (int y = -R; y <= R; y++) {
		const uint32 *row = blurH + (size_t)CLIP(y, 0, hdH - 1) * hdW;
		for (int x = 0; x < hdW; x++) {
			const uint32 p = row[x];
			colSums[x * 3 + 0] += p & 0xFF;
			colSums[x * 3 + 1] += (p >> 8) & 0xFF;
			colSums[x * 3 + 2] += (p >> 16) & 0xFF;
		}
	}
	for (int y = 0; y < hdH; y++) {
		uint32 *out = dst + (size_t)y * hdW;
		for (int x = 0; x < hdW; x++) {
			const uint32 p = out[x];
			const int orr = p & 0xFF, og = (p >> 8) & 0xFF, ob = (p >> 16) & 0xFF;
			const int br = (colSums[x * 3 + 0] * 7282) >> 16;
			const int bg = (colSums[x * 3 + 1] * 7282) >> 16;
			const int bb = (colSums[x * 3 + 2] * 7282) >> 16;
			const int r = CLIP((int)(orr + 1.5 * (orr - br)), 0, 255);
			const int g = CLIP((int)(og + 1.5 * (og - bg)), 0, 255);
			const int b = CLIP((int)(ob + 1.5 * (ob - bb)), 0, 255);
			out[x] = (uint32)r | ((uint32)g << 8) | ((uint32)b << 16) | 0xFF000000u;
		}
		const uint32 *rold = blurH + (size_t)CLIP(y - R, 0, hdH - 1) * hdW;
		const uint32 *rnew = blurH + (size_t)CLIP(y + R + 1, 0, hdH - 1) * hdW;
		for (int x = 0; x < hdW; x++) {
			const uint32 po = rold[x], pn = rnew[x];
			colSums[x * 3 + 0] += (int)(pn & 0xFF) - (int)(po & 0xFF);
			colSums[x * 3 + 1] += (int)((pn >> 8) & 0xFF) - (int)((po >> 8) & 0xFF);
			colSums[x * 3 + 2] += (int)((pn >> 16) & 0xFF) - (int)((po >> 16) & 0xFF);
		}
	}
}

void ScummEngine::renderHDComposite() {
	// E6: Die 19 Aufrufe des Akteurspfads (17 Zeilen, HD_SPY dreimal,
	// die beiden atoi-Zeilen je zweimal) liefen je Akteur und Frame. Sie
	// werden einmal gelesen - beim ersten Aufruf dieser Funktion, danach
	// nur noch als Felder. Kein Name und keine Vorgabe aendert sich; die
	// beiden atoi-Werte behalten ihre Vorgabe 1.
	struct HdActorFlags {
		bool spy, traceDraw, noRowspan, noClipmask, maskSpy, clip8;
		bool keinA0Restore, keineMaske, ringAn, keinShadowBlend, alphaSpy;
		bool noRest8, uiOverHd, traceActors, traceMissing, layerModel;
		int spanMargin, clip8Tol;
	};
	static const HdActorFlags actorFlags = [] {
		HdActorFlags f;
		f.spy = hdDbg(kHdDbgSpy);
		f.traceDraw = hdDbg(kHdDbgTraceDraw);
		f.noRowspan = hdDbg(kHdDbgNoRowspan);
		f.noClipmask = hdDbg(kHdDbgNoClipmask);
		f.maskSpy = hdDbg(kHdDbgMaskSpy);
		// M2: HD_LAYER_MODEL an heisst, die sieben Alpha-Sonderfaelle werden
		// nicht abgefragt. Die Regel (hdLayerAlpha, Schritt 2.6 und rest8)
		// setzt ihre Werte so, wie sie ohne die Schalter (Default aus) waren:
		// kein Silhouetten-Schnitt, Alpha-0-Punkte stellen HD-Hintergrund
		// wieder her, eigene 8-Bit-Reste gelten nicht als Inhalt darunter,
		// Schatten dunkelt ab, die Alpha-Maske wird gesetzt, rest8 laeuft.
		f.layerModel = hdLayerModelOn();
		if (f.layerModel) {
			f.clip8 = false;
			f.keinA0Restore = false;
			f.keineMaske = false;
			f.ringAn = true;
			f.keinShadowBlend = false;
			f.noRest8 = false;
		} else {
			f.clip8 = hdDbg(kHdDbgClip8Bit);
			f.keinA0Restore = hdDbg(kHdDbgNoA0Restore);
			f.keineMaske = hdDbg(kHdDbgNoMaskw);
			f.ringAn = !hdDbg(kHdDbgNoRing);
			f.keinShadowBlend = hdDbg(kHdDbgNoShadowBlend);
			f.noRest8 = hdDbg(kHdDbgNoRest8);
		}
		f.spanMargin = hdEnvValues().spanMargin;
		f.clip8Tol = hdEnvValues().clip8Tol;
		f.alphaSpy = hdDbg(kHdDbgAlphaSpy);
		// M3: Reihenfolge aus der Layer-ID (UI 40 ueber HD_OBJEKTE 30),
		// eine Ableitung fuer 2.6b und 2.6e statt zweier Schalter.
		f.uiOverHd = hdLayerUiOverHd();
		f.traceActors = hdDbg(kHdDbgTraceActors);
		f.traceMissing = hdDbg(kHdDbgTraceMissing);
		return f;
	}();
	if (!hdDbg(kHdDbgStateLogOff)) {
		static FILE *hdStateFile = nullptr;
		if (!hdStateFile)
			hdStateFile = fopen("hd_state.log", "a");
		if (hdStateFile) {
			fprintf(hdStateFile, "FRAMESTATE t=%u mx=%d my=%d userPut=%d inv=%d verb=%dx%d\n",
			        g_system->getMillis(),
			        _mouse.x, _mouse.y, (int)_userPut, _hdInventoryOpen ? 1 : 0,
			        _hdVerbSurface.w, _hdVerbSurface.h);
			fflush(hdStateFile);
		}
	}

	// Issue #47c: echte Actor-Slots je Bild ausgeben, damit sich "neuer Slot" von
	// "HD-Geist" unterscheiden laesst. Nur mit HD_TRACE_ACTORS=1, sonst kein Aufwand.
	if (actorFlags.traceActors) {
		for (int ai = 0; ai < _numActors; ai++) {
			Actor *a = _actors[ai];
			if (!a)
				continue;
			bool dup = false;
			if (a->_costume) {
				for (int aj = 0; aj < _numActors; aj++) {
					if (aj != ai && _actors[aj] && _actors[aj]->_costume == a->_costume) {
						dup = true;
						break;
					}
				}
			}
			hdPrintf("ACTORS i=%d num=%d costume=%04d room=%d number=%d visible=%d dup=%d",
			         ai, (int)_numActors, a->_costume, (int)a->_room,
			         (int)a->_number, a->_visible ? 1 : 0, dup ? 1 : 0);
		}
	}

	// Waehrend einer Zwischensequenz zeigt das Spiel ein Video. Dann darf keine HD-Ebene
	// darueber: der HD-Hintergrund des Raums und die HD-Figuren kaemen ueber das Videobild,
	// und es entstuende eine Mischung aus zwei Szenen (Banjo-Sequenz: Banjo in HD, dahinter
	// der Himmel des Raums, davor die Szene am Hotel).
	// Zeitgeber fuer die drei Abschnitte, die von den vorhandenen Posten nicht erfasst
	// werden (Vorstufe, Maskenaufbau, Zwischenschritt vor 2.5). In Raum 85 stehen 104 ms
	// Komposition gegen 45 ms in den gemessenen Schritten; ohne diese Aufteilung ist der
	// Rest nur eine Vermutung.
	uint32 hdStufeT0 = g_system->getMillis();

	if (isSmushActive()) {
		hdSkipReason("smush");
		return;
	}

	_hdInventoryOpen = false;

	// M4 (Gruppe 3): HD wird nicht mehr per Umgebungsvariable bis zu einem
	// Spielzeitpunkt abgeschaltet. Sichtpaare 8-Bit/HD entstehen aus den
	// r-/h-Dumps desselben Laufs (Verfahren M2/M3) oder aus getrennten
	// Laeufen ohne HD-Assets.

	// Prozent der Stichproben, in denen die Vergleichsvorlage nicht mehr zum Bildschirm
	// passt (Heilungspruefung weiter unten). -1 = in diesem Bild nicht geprueft. Wird je
	// Aufnahme nach cam.txt geschrieben, damit sich eine veraltete Vorlage (und damit ein
	// Bild, das fast nur aus 8 Bit besteht) von einem wirklich fehlerfreien Raum trennen
	// laesst.
	int hdHealPct = -1;
	int hdRefW = 0, hdRefH = 0;
	int hdCw = -1, hdCh = -1;
	if (_hdCleanBackground.getPixels()) {
		hdRefW = _hdCleanBackground.w;
		hdRefH = _hdCleanBackground.h;
	}


	// Selbstheilung der Vergleichsvorlage: stimmt sie kaum noch mit dem Bildschirm
	// ueberein, ist sie veraltet (anderer Raumzustand, Kamerawechsel). Dann wird sie hier
	// neu aufgenommen — zu diesem Zeitpunkt enthaelt der Bildschirm Hintergrund und
	// Raumobjekte, aber noch keine Figuren. Ohne das gilt jedes Pixel als Vordergrund und
	// die 8-Bit-Ebene malt das ganze Bild zu (Raum 47: 98,3 Prozent, mit HD_TINT_8BIT belegt).
	//
	// Vorsicht, gemessen: die Groessenpruefung verlangt die *sichtbare* Breite
	// (640 - Kamera), die eine 640 breite Vorlage nie hat. In geschwenkten Fenstern heilt die
	// Vorlage deshalb nie (hdHealPct = -2 in cam.txt). Das ist ein echter Fehler, aber der
	// naheliegende Umbau (Pruefung gegen die Vorlagenbreite, Block hinter den Kameraantrieb)
	// wurde GEBAUT UND ZURUECKGENOMMEN: dann heilt die Vorlage jeden Frame aus dem fertigen
	// Bild, also mit Figuren darin, und Raum 25 ging von 0,000 auf 68,198 Prozent
	// (sweep10_healfix_scroll.csv). Ein richtiger Fix muss die Vorlage im Zeichenablauf
	// erneuern (room.cpp nach drawRoomObjects) oder aus einer Aufnahme ohne Figuren.
	// Issue #53ab: Das offene Inventarbrett wird immer aus der Heilaufnahme
	// ausgenommen. Frueher hing das an einem Schalter; ohne ihn kopierte
	// die Heilung in Raum 29 das Brett in die Vorlage, obj114 galt danach als
	// unsichtbar (vis=0) und der verzoegerte HD-Overlay wurde nie scharf. Der
	// Zeichenweg bleibt unveraendert, die #52-Sperre (nur mit Blast-Treffer)
	// greift weiterhin.
	if (_hdCleanValid && _hdCleanBackground.getPixels() && _hdCurrentRoom == _currentRoom) {
		VirtScreen *vCheck = &_virtscr[kMainVirtScreen];
		const int cLeft = hdWindowLeft();
		const int cW = MIN<int>(MIN<int>(_screenWidth, vCheck->w), MAX(0, (int)vCheck->w - cLeft));
		const int cH = MIN<int>(_screenHeight, vCheck->h);
		hdCw = cW; hdCh = cH;
		const int cTop = ((int)_roomHeight > _screenHeight)
		                 ? CLIP((int)_screenTop, 0, (int)_roomHeight - (int)_screenHeight) : 0;
		if (cW > 0 && cH > 0 && _hdCleanBackground.w == cW && _hdCleanBackground.h == cH) {
			// Issue #53: Das Inventarbrett (Objekt 114) darf nicht in die Vorlage
			// geheilt werden. Es ist ein bildschirmfuellendes Overlay (640x472),
			// das der 8-Bit-Engine direkt in den Hauptscreen zeichnet; weder
			// _hdVerbDrawCount noch der Objekt-Zeichenstempel sind im Heilbild
			// gesetzt (gemessen: beide 0 im 86-Prozent-Bild). Direkt messbar ist
			// dagegen die Verteilung der Abweichung: das Brett deckt fast das
			// ganze Fenster, der schmale Streifen ausserhalb bleibt Hintergrund
			// und stimmt mit der Vorlage ueberein. Genau dieses Muster (aussen
			// ruhig, innen fast alles anders) ist das offene Brett.
			int invVerbSlot = -1;
			for (int vi = 1; vi < _numVerbs; vi++) {
				const VerbSlot *vslot = &_verbs[vi];
				if (vslot->hd_obj_nr == 114 && vslot->verbid != 0 && vslot->curmode != 0) {
					invVerbSlot = vi;
					break;
				}
			}
			int invObj = getObjectIndex(114);
			int invStamp = (invObj > 0 && invObj < _hdObjDrawCap) ? (int)_hdObjDrawStamp[invObj] : 0;
			int bx0 = 0, by0 = 0, bx1 = 0, by1 = 0;
			if (invObj > 0) {
				const ObjectData &iod = _objs[invObj];
				bx0 = iod.x_pos; by0 = iod.y_pos;
				bx1 = bx0 + iod.width; by1 = by0 + iod.height;
			}
			int geprueft = 0, anders = 0;
			int inCnt = 0, inDiff = 0, outCnt = 0, outDiff = 0;
			for (int y = 0; y < cH; y += 8) {
				const byte *vRow = (const byte *)vCheck->getBasePtr(cLeft, y + cTop);
				const byte *cRow = (const byte *)_hdCleanBackground.getBasePtr(0, y);
				for (int x = 0; x < cW; x += 8) {
					geprueft++;
					const bool diff = (vRow[x] != cRow[x]);
					if (diff)
						anders++;
					const bool innen = (invObj > 0) && (cLeft + x >= bx0) && (cLeft + x < bx1) &&
					                   (y + cTop >= by0) && (y + cTop < by1);
					if (innen) {
						inCnt++;
						if (diff) inDiff++;
					} else {
						outCnt++;
						if (diff) outDiff++;
					}
				}
			}
			const bool boardMuster = (invObj > 0) && inCnt > 0 && inDiff * 2 > inCnt;
			if (hdDbg(kHdDbgTraceInvBoard)) {
				FILE *hf = fopen("/opt/data/projects/comi-hd/work/dumps/hd_heal.log", "a");
				if (hf) {
					fprintf(hf, "heal? geprueft=%d anders=%d (%.1f%%) top=%d cTop=%d invVerb=%d draw=%d objState=%d stamp=%d nr=%u in=%d/%d out=%d/%d\n",
					        geprueft, anders, 100.0 * anders / MAX(1, geprueft),
					        (int)_screenTop, cTop, invVerbSlot, _hdVerbDrawCount,
					        (invObj > 0) ? (int)_objs[invObj].state : -1, invStamp,
					        (unsigned)_hdObjDrawNr, inDiff, inCnt, outDiff, outCnt);
					fclose(hf);
				}
			}
			const bool invBoardOpen = (invVerbSlot > 0) || (invStamp != 0) || boardMuster;
			if (geprueft > 0 && anders * 10 > geprueft * 6) {
				if (invBoardOpen) {
					hdAnimLog("HEAL skip inv-open room=%d frame=%d invVerb=%d in=%d/%d out=%d/%d",
					          _currentRoom, (int)_hdFrameCount, invVerbSlot, inDiff, inCnt, outDiff, outCnt);
				} else {
					hdRefreshCleanBackground("heal");
				}
			}
			if (geprueft > 0)
				hdHealPct = (int)(100.0 * anders / geprueft + 0.5);
		} else {
			hdHealPct = -2;	// Groesse der Vorlage passt nicht zum Fenster
		}
	}

	uint32 _hdFrameStartTime = _system->getMillis();
	// Aufteilung des Raumeintritts (Aufgabe 11, Schritt 16). Bisher war nur die Wanduhr je
	// Raum bekannt; "Hintergrund, Erstzugriffe oder Vorladung" war damit eine Vermutung.
	// Die Uhr startet beim ersten Bild, das fuer diesen Raum wirklich komponiert, die
	// Vorladung misst sich in diesem Bild mit, die Zeile schreibt die Uebergabe unten.
	static uint32 hdEntryStamp = 0;
	static uint32 hdEntryFrameT0 = 0;
	static uint32 hdEntryPrewarmStart = 0;
	static uint32 hdEntryPrewarmMs = 0;
	if (_hdEntryRoom == _currentRoom && _hdCurrentRoom == _currentRoom &&
	    _hdEntryStartMs != 0 && _hdEntryStartMs != hdEntryStamp) {
		hdEntryStamp = _hdEntryStartMs;
		hdEntryFrameT0 = _hdFrameStartTime;
		hdEntryPrewarmStart = 0;
		hdEntryPrewarmMs = 0;
	}
	VirtScreen *vs = &_virtscr[kMainVirtScreen];

	// Issue #37: Das Inventarbrett (Objekt 114) wird nicht mehr im fruehen
	// Objektschritt gezeichnet. Dort konnte es von spaeter gezeichneten
	// Raumobjekten uebermalt werden und war im Sprunglauf nur als 8-Bit-Ebene
	// vorhanden. Stattdessen wird die HD-Textur gemerkt und nach Schritt 2.6b
	// (also nach Raumobjekten, Kostuemen und 8-Bit-UI) als oberste Ebene
	// komponiert. Schritt 2.8b zeichnet danach die Inventarsymbole darauf.
	const Graphics::Surface *hdInvBoardSurf = nullptr;
	int hdInvBoardX = 0, hdInvBoardY = 0;
	bool hdInvBoardDeferred = false;
	// Issue #36: Merken, ob 2.6c das HD-Brett in diesem Bild wirklich gezeichnet hat.
	bool hdInvBoardDrawn = false;
	// Issue #52c: Das verzogerte HD-Brett (2.6c) darf nur erscheinen, wenn die
	// 8-Bit-Engine das Brett in diesem Bild wirklich zeichnet. Objekt 114 liegt
	// dann in der Blast-Queue (superBlastObject). Die Pixelzaehlung allein
	// zaehlt auch Lade-/Menueinhalt im Brettbereich als "sichtbar".
	bool hdInvBoardInBlast = false;
	// Issue #53u: Inventarobjekte aus Schritt 2.5b werden gemerkt, weil das
	// verzoegerte Brett (2.6c) sie sonst deckend uebermalt. Nach dem Brett
	// werden genau diese Rechtecke erneut in _hdComposite geschrieben; damit
	// bleibt das Brett ueber Raumobjekten (#37) und die Items liegen wie im
	// 8-Bit-Bild darueber.
	struct HdInvItemDrawRect {
		const Graphics::Surface *surf;
		int x, y, w, h;
	};
	Common::Array<HdInvItemDrawRect> hdInvItemDraws;
	// Issue #15: Inventar in diesem Bild sichtbar? Wird beim Brett (114) gesetzt und
	// vom Blast-Pfad (2.5b) benutzt, der ausserhalb des Objektblocks liegt.
	bool hdInventoryActiveThisFrame = false;

	// COMI V8 uses the Verb system (drawVerbBitmap) for inventory rendering.
	// _hdVerbSurfaceValid is the native "inventory open" signal.
	// Step 2.8 composites _hdVerbSurface for large overlays.
	// (No Verb VirtScreen signal used — COMI V8 allocates it with height 0.)

	// During SMUSH cutscenes, skip HD compositing to avoid overwriting
	// the video frames. SMUSH handles its own screen updates.
	if (isSmushActive())
		return;

	int hdW, hdH;

	// ── HD Debug Summary (once per frame) ──────────────────────
	if (_hdFrameCount % 30 == 0) {
		hdPrintf("room=%d hdRoom=%d bg=%d objMgr=%d/%d costMgr=%d/%d fontMgr=%d/%d fontChars=%d",
			_currentRoom, _hdCurrentRoom,
			_hdBackgroundSurface.getPixels() ? 1 : 0,
			_hdObjectManager ? 1 : 0, _hdObjectManager ? _hdObjectManager->isEnabled() : 0,
			_hdCostumeManager ? 1 : 0, _hdCostumeManager ? _hdCostumeManager->isEnabled() : 0,
			_hdFontManager ? 1 : 0, _hdFontManager ? _hdFontManager->isEnabled() : 0,
			(int)_hdFontChars.size());
	}

	// HD background is guaranteed by caller (gfx.cpp:557), no early-return needed.

	// The composite is the HD *viewport* (screen size x asset scale), exactly
	// like the 8-bit virt screen, which is also viewport sized. Every 8-bit
	// coordinate therefore maps to HD with a plain x scale, and only the
	// background read needs the camera offset. (The old room sized composite
	// made hdW/_screenWidth give 5984/640 = 9 instead of 4 in wide rooms.)
	const int scale = MAX(1, (int)_hdScale);
	// Versuch vom 19.10.2026, die Breite aus dem Virtuellbild zu nehmen (vs->w), ist
	// zurueckgenommen: Raum 41 verschlechterte sich von 2,7 auf 12,0 Prozent, Raum 44 von
	// 0,0 auf 67,5 Prozent verrutscht. Die Komposition ist bewusst bildschirmbreit; bei den
	// schmalen Raeumen fehlt die richtige *Platzierung*, nicht die Breite.
	int visW = _screenWidth;
	int visH = _screenHeight;
	hdW = visW * scale;
	hdH = visH * scale;
	// Testantrieb: Kamera steht jetzt in scummLoop (vor dem Zeichnen, HD_SCROLL_TEST).
	// Im Renderpfad gesetzt, war die 8-Bit-Ebene ein Fenster hinterher: die Aufnahme
	// zeigte zwei verschiedene Fenster und wich ueber 42 Prozent des ganzen Bildes ab
	// (Raum 40). Hier bleibt nur, was die Oberflaeche betrifft, die das Raumskript im
	// Sprunglauf nicht abschaltet.
	if (hdDbg(kHdDbgScrollTest))
		_userPut = 0;
	// Eine Quelle fuer den Fensteranfang, fuer Hintergrund und Vordergrund gleich.
	const int sdLeft = hdWindowLeft();
	const int camX = sdLeft * scale;	// camera offset in HD pixels
	// Vertikaler Kameraversatz. Die Schiffskampfkarten (Raeume 40 bis 43) und die
	// hochkanten Raeume 77, 79, 82 sind hoeher als der Bildschirm, hier fehlte die
	// Achse bisher ganz: der HD-Hintergrund stand still, waehrend die Figuren
	// darueber hinwegscrollten.
	// Wichtig: der Wert bleibt null, wenn der Raum nicht hoeher ist als der Bildschirm.
	// Sonst wuerden alle Stellen, die ihn benutzen, in normalen Raeumen aus falschen
	// Zeilen lesen. Genau das hat der Pixelvergleich zunaechst als Abweichung von 8,7
	// aufgedeckt.
	// Senkrecht ist _screenTop der Anfang des sichtbaren Fensters im Raum (camera._cur.y ist
	// dessen Mitte). Mit der Mitte stand die HD-Ebene eine halbe Bildschirmhoehe zu tief,
	// gemessen an den Schiffskarten und den hohen Raeumen. Nur bei Raeumen, die hoeher sind
	// als der Bildschirm: in normalen Raeumen ist der Puffer nur bildschirmhoch, ein Versatz
	// wuerde dort ueber das Ende hinaus lesen.
	const int sdTop = ((int)_roomHeight > _screenHeight)
	                  ? CLIP((int)_screenTop, 0, (int)_roomHeight - (int)_screenHeight) : 0;
	const int camY = sdTop * scale;

	// Waagerecht derselbe Versatz wie senkrecht mit sdTop. Die 8-Bit-Ebene steht in
	// Pufferspalten, und Pufferspalte 0 ist Raumspalte 0 (gemessen: Vorlagen aus
	// hd/backgrounds/0044_armsdlr.png liegen im Puffer auf ihrer eigenen Raumspalte,
	// an 0, 250 und 500 mit scharfem Treffer). Das sichtbare Fenster beginnt aber bei
	// sdLeft (in Raum 44 die 46). Jede 8-Bit-Zeile wird deshalb ab sdLeft gelesen, sonst
	// klebt die 8-Bit-Ebene eine Kamerabreite neben dem HD-Hintergrund ein und der
	// Vordergrundvergleich stellt zwei verschiedene Raumstellen gegeneinander.
	//
	// Achtung, Zeilengrenze: drawStripToScreen kappt width auf vs->w - x und liest
	// nicht ueber das Zeilenende. Die 8 Extrabytes aus initVirtScreen liegen im pitch
	// (Spaltenpolster fuer das weiche Scrollen), nicht als Extrazeilen. Ein lineares
	// visRow[sx] ab sdX wuerde deshalb ab sdX+sx >= vs->w das Polster und ab dem
	// pitch die naechste Bildzeile lesen; die 8-Bit-Maske waere um eine Bildzeile
	// versetzt. Ein Ringindex (sdX+sx) % vs->w loest das hier nicht: die saubere
	// Vergleichsvorlage enthaelt nur die Fensterspalten ab sdX und keine gewrappte
	// Haelfte, der Ringindex stellt die rechte Fensterhaelfte also gegen ungueltige
	// Vorlagenpixel und malt fast das ganze Bild als Vordergrund (gemessen Raum 25:
	// fg 87,2 statt 45,6 Prozent, Raum 44: 10,1 statt 3,9). Deshalb bleibt der Deckel
	// auf vs->w - sdX: die rechte, im Puffer gewrappte Fensterhaelfte wird in 8 Bit
	// nicht verglichen, dort bleibt der HD-Hintergrund stehen. Der Banjo-Koerper
	// (AKOS 0146) liegt mit seiner sichtbaren Flaeche vollstaendig in den linken
	// 296 Spalten und wird ueber das HD-Kostuem gezeichnet.
	const int sdX = sdLeft;
	const int visX = MIN(visW, MAX(0, (int)vs->w - sdX));

	if (_hdFrameCount % 30 == 0)
		hdPrintf("hdgeom: scale=%d camX=%d camY=%d bg=%dx%d room=%dx%d comp=%dx%d xstart=%d vs=%dx%d pitch=%d",
			scale, camX, camY, (int)_hdBackgroundSurface.w, (int)_hdBackgroundSurface.h,
			(int)_roomWidth, (int)_roomHeight, hdW, hdH, (int)vs->xstart,
			(int)vs->w, (int)vs->h, (int)vs->pitch);

	if (visW <= 0 || visH <= 0) {
		if (hdDbg(kHdDbgTraceSkip))
			hdSkipReasonf("vis leer visW=%d visH=%d room=%d", visW, visH, _currentRoom);
		return;
	}

	// Originalbild ablegen (nur mit HD_DUMP_REF=1), damit es sich Bild fuer Bild neben die
	// HD-Komposition legen laesst. Breite auf den Virt-Screen begrenzt, sonst liest die
	// Zeile ueber den Puffer hinaus.
	// Aufnahmen nur zu einem festen Bild (HD_DUMP_AT=<bild>). Ohne die Beschraenkung
	// schreibt jeder Frame, und bei scrollenden Szenen haengt das Ergebnis am Moment der
	// Aufnahme: Raum 40 schwankte dadurch zwischen 3,8 und 8,8 Prozent Abweichung.
	auto hdDumpNow = [this]() -> bool {
		static int schwelle = -2;
		if (schwelle == -2) {
			const char *v = hdEnvValues().dumpAt;
			schwelle = v ? atoi(v) : -1;
		}
		if (schwelle < 0)
			return true;
		// Spielzeit statt Bildzahl: Bilder brauchen je nach Szene unterschiedlich lange,
		// Bild 60 ist deshalb in zwei Laeufen ein anderer Moment (8,8 gegen 0,3 Prozent).
		if (VAR_TIMER_TOTAL != 0xFF)
			return (int)VAR(VAR_TIMER_TOTAL) >= schwelle;
		return (int)_hdFrameCount == schwelle;
	};

	if (hdDbg(kHdDbgDumpRef) && (int)vs->w > sdX && (int)vs->h > 0) {
		int dumpW = MIN(visW, (int)vs->w - sdX);
		int dumpH = MIN(visH, (int)vs->h);
		if (dumpW > 0 && dumpH > 0)
		if (hdDumpNow())
			hdDumpReference("/opt/data/projects/comi-hd/work/dumps/hd_ref.ppm", (const byte *)vs->getBasePtr(sdX, sdTop),
			                vs->pitch, dumpW, dumpH, _currentPalette);
	}

	Graphics::PixelFormat rgbaFmt(4, 8, 8, 8, 8, 0, 8, 16, 24);

	// Allocate HD composite surface once
	if (!_hdComposite.getPixels() ||
		_hdComposite.w != hdW ||
		_hdComposite.h != hdH) {
		_hdComposite.free();
		_hdComposite.create(hdW, hdH, rgbaFmt);
	}

	// Step 1: Copy HD background to composite surface (RGB→RGBA)
	// PNG decoder returns 3-bpp RGB; composite uses 4-bpp RGBA.
	// Fast path: for 4-bpp sources, just memcpy (no pixel conversion needed)
	// Copy the visible window of the (room sized) HD background: source is
	// offset by the camera, destination is always x=0 of the HD viewport.
	int bgBpp = _hdBackgroundSurface.format.bytesPerPixel;
	int srcBgX = MIN(camX, MAX(0, _hdBackgroundSurface.w - hdW));
	int srcBgY = MIN(camY, MAX(0, _hdBackgroundSurface.h - hdH));
	uint32 hdT0 = g_system->getMillis();
	static uint32 hdT1Sum = 0, hdT2Sum = 0, hdFrameN = 0;
	static uint32 hdT1Max = 0, hdT2Max = 0;
	static uint32 hdVorSum = 0;
	static int hdVorN = 0;
	hdVorSum += g_system->getMillis() - hdStufeT0;
	hdVorN++;
	for (int y = 0; y < hdH; y++) {
		const int sy = srcBgY + y;
		if (sy >= _hdBackgroundSurface.h)
			break;
		const byte *src = (const byte *)_hdBackgroundSurface.getBasePtr(srcBgX, sy);
		uint32 *dst = (uint32 *)_hdComposite.getBasePtr(0, y);
		if (bgBpp == 4) {
			// Fast path: RGBA → RGBA (no conversion needed)
			memcpy(dst, src, hdW * 4);
		} else {
			// Slow path: 24-bit RGB → 32-bit RGBA (pixel-by-pixel)
			for (int x = 0; x < hdW; x++) {
				uint8 r = src[x * 3 + 0];
				uint8 g = src[x * 3 + 1];
				uint8 b = src[x * 3 + 2];
				dst[x] = r | (g << 8) | (b << 16) | (0xFF << 24);
			}
		}
	}
	uint32 hdT1 = g_system->getMillis() - hdT0;
	hdFrameN++;
	hdT1Sum += hdT1;
	if (hdT1 > hdT1Max) hdT1Max = hdT1;
	if (hdFrameN >= 30) {
		hdPrintf("hdperf: hintergrund %u ms im Schnitt, max %u ms (%u Bilder)",
		         hdT1Sum / hdFrameN, hdT1Max, hdFrameN);
		hdT1Sum = 0; hdT2Sum = 0; hdT1Max = 0; hdFrameN = 0;
	}

	if (hdDumpNow())
		hdDumpStep(&_hdComposite, "1_hintergrund");

	// Abschnitt Maskenaufbau (Raumobjekte ohne HD-Bild, Sichtbarkeitsprobe, Fuellen der
	// Maskenflaechen) - dieser Block lief bisher in keinem Posten mit.
	uint32 hdMaskT0 = g_system->getMillis();
	static uint32 hdMaskSum = 0;
	static int hdMaskN = 0;

	// Die Referenzkopie des Hintergrunds ist auf den Ausschnitt bezogen, in dem sie geschrieben
	// wurde. Passt der nicht mehr zur Kamera, gilt in der Vordergrundpruefung unten jedes Pixel
	// als Vordergrund und die 8-Bit-Ebene malt den ganzen HD-Hintergrund zu (Raum 25 wird auf
	// xstart 344 betreten, die Referenz entstand bei 0). Deshalb hier auf den aktuellen
	// Ausschnitt nachziehen, bevor verglichen wird.
	// Senkrecht gibt es hier bewusst nichts. Ein Verwerfen der Referenz bei jeder senkrechten
	// Kamerabewegung hat den Heap beschaedigt und Raum 77 mit "munmap_chunk: invalid pointer"
	// zum Absturz gebracht, ohne das eigentliche Problem zu loesen. Siehe Issue 26.
	if (_hdCleanValid && _hdCleanXStart >= 0 && _hdCleanXStart != hdWindowLeft())
		hdShiftCleanBackground(hdWindowLeft() - _hdCleanXStart);
	// Senkrecht dasselbe. Ohne diesen Aufruf bleibt die Vorlage ab dem ersten Y-Schritt
	// ungueltig und die 8-Bit-Ebene uebernimmt das Bild (siehe hdShiftCleanBackgroundY).
	if (_hdCleanValid && _hdCleanYStart >= 0 && _hdCleanYStart != sdTop)
		hdShiftCleanBackgroundY(sdTop - _hdCleanYStart);

	// Step 2: Composite game content (8-bit → 32-bit via palette) over HD background
	// Diff against clean background to only overlay foreground pixels.

	// Raumobjekte ohne HD-Bild sammeln. Ihre 8-Bit-Fassung muss im Vordergrundtest unten
	// als Vordergrund gelten, sonst verschwinden sie ganz: die Vergleichsvorlage wird nach
	// den Objekten aufgenommen, enthaelt sie also schon, und ohne HD-Bild zeichnet sie
	// niemand mehr. Genau so fehlte die Figur auf dem Kamm in Raum 89.
	static byte *hdMissingMask = nullptr;
	static int hdMissingMaskSize = 0;
	// Zaehler fuer die Quelle der 8-Bit-Pixel (HD_TINT_8BIT): Figur, Objekt, sonstiges.
	static int tintAkteur = 0, tintObjekt = 0, tintSonst = 0;
	tintAkteur = tintObjekt = tintSonst = 0;
	// Besitzer je 8-Bit-Pixel: Index des Akteurs, dessen Rechteck den Punkt enthaelt
	// (255 = keiner). Schritt 2 fuellt die Karte, Schritt 2.6 liest sie. Sie trennt den
	// eigenen 8-Bit-Rest einer Figur von fremdem Inhalt: der eigene darf weg (das
	// HD-Kostuem ist die Fassung derselben Figur, nur ein paar Bildpunkte daneben),
	// fremder Inhalt bleibt stehen. Ohne diese Unterscheidung bleibt ein 8-Bit-Saum um
	// jede Figur, deren HD-Silhouette nicht punktgleich mit dem 8-Bit-Cel ist.
	static byte *hdActorMap = nullptr;
	static int hdActorMapSize = 0;
	if (visW * visH > hdActorMapSize) {
		hdActorMap = (byte *)realloc(hdActorMap, (size_t)visW * visH);
		hdActorMapSize = visW * visH;
	}
	memset(hdActorMap, 255, (size_t)visW * visH);
	// Besitzerkarte einmal je Bild aus den Akteursrechtecken fuellen, statt je
	// Vordergrundpixel alle Akteure zu pruefen. Gemessen (Raum 85, 150 Bilder):
	// Schritt 2 205 ms, ohne diesen Block 72 ms - 133.767 Vordergrundpixel x
	// Akteurschleife waren der Posten. Absteigend malen, damit wie bisher der
	// kleinste Akteursindex gewinnt; beide Leser in Schritt 2.6 pruefen die
	// 8-Bit-Silhouette (hdFg8Map) selbst, ein Eintrag ausserhalb wird nicht gelesen
	// (nachgeprueft an gfx.cpp:3694 und :3753).
	if (!hdDbg(kHdDbgNoActorMap)) {
		for (int ai = (int)_numActors - 1; ai >= 1; ai--) {
			const Actor *ac = _actors[ai];
			if (!ac || !ac->isInCurrentRoom() || ac->_costume == 0)
				continue;
			const Common::Point op = ac->getPos();
			const int ohw = ac->_width / 2;
			const int ohh = MAX(1, ac->_bottom - ac->_top);
			const int ax0 = MAX(0, op.x - ohw - sdLeft);
			const int ax1 = MIN(visX, op.x + ohw - sdLeft);
			const int ay0 = MAX(0, op.y - ohh - sdTop);
			const int ay1 = MIN(visH, op.y - sdTop);
			if (ax1 <= ax0 || ay1 <= ay0)
				continue;
			for (int ay = ay0; ay < ay1; ay++)
				memset(hdActorMap + (size_t)ay * visW + ax0, (byte)ai, (size_t)(ax1 - ax0));
		}
	}
	// Eigene Spur der 8-Bit-Ebene (Vordergrund gegen die saubere Vorlage). Schritt 2 fuellt
	// sie, Schritt 2.6 liest sie als Silhouette: was das Original nicht malt, malt das
	// HD-Kostuem auch nicht (HD_CLIP_8BIT).
	if (visW * visH > hdFg8Size) {
		hdFg8Map = (byte *)realloc(hdFg8Map, (size_t)visW * visH);
		hdFg8Size = visW * visH;
	}
	if (hdFg8Map)
		memset(hdFg8Map, 0, (size_t)visW * visH);
	if (visW * visH > hdMissingMaskSize) {
		hdMissingMask = (byte *)realloc(hdMissingMask, (size_t)visW * visH);
		hdMissingMaskSize = visW * visH;
	}
	memset(hdMissingMask, 0, (size_t)visW * visH);
	int hdMissingRects = 0;
	long hdMaskPx = 0;
	if (_hdObjectManager && _hdObjectManager->isEnabled()) {
		for (int oi = _numLocalObjects - 1; oi > 0; oi--) {
			ObjectData &mod = _objs[oi];
			// (Rechteck unten aus x_pos/y_pos und Groesse)
			if (mod.obj_nr == 0)
				continue;
			// Das Inventarbrett (obj 114) wird von den dedizierten deferred Pfaden
			// (2.6c, Blast-Queue) gezeichnet, nicht von dieser Maske. Es rutschte
			// trotzdem durch: fl_object_index=3 nahm es von der Raum-Regel unten
			// aus, und die HD-Pruefung fragte nur den aktuellen Raum, waehrend
			// sein HD-Bild in Raum 3 liegt (s. Alt-Raum-Pruefung nach der
			// HD-Abfrage, #66: 456 SD-Frames in 900).
			// Ein Raumobjekt, das nicht mehr im Raum liegt (z.B. ins Inventar aufgenommen),
			// darf keine 8-Bit-Maske mehr bekommen. Sonst zwingt die Maske den alten
			// Objektkasten als 8-Bit-Vordergrund ueber das HD-Bild (Issue #16: der
			// Diamant bleibt nach dem Aufnehmen stehen).
			if (mod.fl_object_index == 0 && whereIsObject(mod.obj_nr) != WIO_ROOM)
				continue;
			// HD_TRACE_MISSING=1: jeden Kandidaten nennen. Ohne diese Zeile war nicht zu
			// sehen, warum ein Objekt ohne HD-Bild keine Maske bekommt (Raum 70: die
			// blasse Figur steht im 8-Bit-Bild, aber in keiner HD-Stufe).
			if (actorFlags.traceMissing)
				hdPrintf("MASKE? obj=%d state=%d p=(%d,%d) sz=%dx%d hd=%d bild=%d",
				         mod.obj_nr, mod.state, mod.x_pos - sdLeft, mod.y_pos - sdTop,
				         mod.width, mod.height,
				         _hdObjectManager->getObjectSurface(mod.obj_nr, _currentRoom, hdPackState(mod.state & 0xF)) ? 1 : 0,
				         getObjectImage(getOBIMFromObjectData(mod), mod.state & 0xF) ? 1 : 0);
			if (_hdObjectManager->getObjectSurface(mod.obj_nr, _currentRoom, hdPackState(mod.state & 0xF)))
				continue;
			// FLOBJs (fl_object_index != 0), deren HD-Bild unter einem anderen
			// Raum liegt (Inventar: Brett 114 und Symbole in Raum 3), zeichnet
			// Schritt 2.5 ueber dieselbe Alternativraum-Suche bzw. die deferred
			// Inventarpfade - sie sind keine Objekte ohne HD-Bild und brauchen
			// keine SD-Maske. Vorher fehlte diese Pruefung hier, sodass das
			// geschlossene Brett im Dialogfall (Raum 30, >25% Bilddifferenz)
			// als Vollbild-Maske den Hintergrund auf SD zog (#66).
			if (mod.fl_object_index != 0) {
				const int altRoom = _hdObjectManager->findObjectRoom(mod.obj_nr);
				if (altRoom >= 0 && altRoom != _currentRoom &&
				    (_hdObjectManager->hasObject(mod.obj_nr, altRoom, hdPackState(mod.state & 0xF)) ||
				     _hdObjectManager->hasObject(mod.obj_nr, altRoom, 0)))
					continue;
			}
			// Hat das Objekt in den Spieldaten ueberhaupt ein Bild? Viele OBIM tragen nur einen
			// Kopf; ScummVM zeichnet sie dann nicht, sie sind Teil des Raumbilds und die
			// HD-Ebene deckt sie bereits ab. Eine Maske darauf erzeugt einen falschen Rest
			// (Raum 44: obj 849, 352x304, 2,78 Prozent).
			if (!getObjectImage(getOBIMFromObjectData(mod), mod.state & 0xF))
				continue;
			int rx = mod.x_pos - sdLeft;
			int ry = mod.y_pos - sdTop;
			// Sichtbarkeit mit der Regel der Zeichenstufe: zaehle die Pixel im Kasten, die
			// sich vom sauberen Hintergrund unterscheiden. Geschlossenes Inventar (Objekt
			// 114) hat rund 640 sichtbare Pixel, offen sechsstellig; unter einem Viertel
			// gilt es als nicht sichtbar. Ohne diese Pruefung deckt die Maske den ganzen
			// Bildschirm, weil die deklarierte Groesse 640x472 ist.
			// M2: mit HD_LAYER_MODEL laeuft die Sichtbarkeitspruefung immer
			// (Regel-Default); HD_MASK_ALLE wird dann nicht abgefragt.
			if ((actorFlags.layerModel || !hdDbg(kHdDbgMaskAlle)) && _hdCleanValid && _hdCleanBackground.getPixels() &&
			    _hdCleanBackground.w == visW && _hdCleanBackground.h == visH) {
				int sichtbar = 0, geprueft = 0;
				for (int y = MAX(0, ry); y < MIN(visH, ry + mod.height); y += 4) {
					const byte *vRow = (const byte *)vs->getBasePtr(sdX, y + sdTop);
					const byte *cRow = (const byte *)_hdCleanBackground.getBasePtr(0, y);
					for (int x = MAX(0, rx); x < MIN(visX, rx + mod.width); x += 4) {
						geprueft++;
						if (vRow[x] != cRow[x])
							sichtbar++;
					}
				}
				if (geprueft > 0 && sichtbar * 4 < geprueft) {
					if (actorFlags.traceMissing)
						hdPrintf("MASKE obj=%d verworfen sichtbar=%d/%d p=(%d,%d) sz=%dx%d",
						         mod.obj_nr, sichtbar, geprueft, rx, ry, mod.width, mod.height);
					continue;
				}
			}
			// Issue #66: per-frame trace of every object that actually fills the mask.
			if (hdDbg(kHdDbgTrace66)) {
				static FILE *f66m = nullptr;
				if (!f66m)
					f66m = fopen("hd66.log", "a");
				if (f66m) {
					fprintf(f66m, "66MASK frame=%d room=%d obj=%d state=%d pack=%d rx=%d ry=%d w=%d h=%d fl=%d\n",
					        (int)_hdFrameCount, _currentRoom, mod.obj_nr, mod.state,
					        hdPackState(mod.state & 0xF), rx, ry, mod.width, mod.height,
					        (int)mod.fl_object_index);
					fflush(f66m);
				}
			}
			// HD_SPY=1: welches Objekt die Maske fuellt (Nummer, Groesse, Lage).
			if (actorFlags.spy) {
				FILE *of = fopen("/opt/data/projects/comi-hd/work/dumps/hd_maskobj.log", "a");
				if (of) {
					fprintf(of, "MASKE obj=%d w=%d h=%d rx=%d ry=%d state=%d fl=%d vis=%dx%d\n",
					        mod.obj_nr, mod.width, mod.height, rx, ry, mod.state & 0xF,
					        (int)mod.fl_object_index, visW, visH);
					fclose(of);
				}
			}
			for (int y = MAX(0, ry); y < MIN(visH, ry + mod.height); y++)
				for (int x = MAX(0, rx); x < MIN(visW, rx + mod.width); x++)
					hdMissingMask[y * visW + x] = 1;
			// Flaechensumme der Masken: nur damit laesst sich pruefen, ob ein hoher
			// Vordergrundanteil aus der Vorlage stammt oder aus einem Objekt ohne HD-Bild.
			hdMaskPx += MAX(0, MIN(visH, ry + mod.height) - MAX(0, ry)) *
			            MAX(0, MIN(visW, rx + mod.width) - MAX(0, rx));
			hdMissingRects++;
		}
	}
	if (actorFlags.traceMissing)
		hdPrintf("OBJ OHNE HD: raum=%d objekte=%d", _currentRoom, hdMissingRects);

int step2_fgPixels = 0;
	int step2_invFg = 0, step2_invTotal = 0;
	hdParseFgRegion();
	const bool regOn = hdFgRegionOn();
	const int regX0 = hdFgRegionX(), regY0 = hdFgRegionY();
	const int regX1 = regX0 + hdFgRegionW(), regY1 = regY0 + hdFgRegionH();
	int regFg = 0, regDiff = 0, regTotal = 0;
	hdMaskSum += g_system->getMillis() - hdMaskT0;
	hdMaskN++;
	uint32 hdStep2T0 = g_system->getMillis();
	static uint32 hdStep2Sum = 0, hdStep2Max = 0, hdStep2N = 0;

	// Step 2 (optimized): Composite 8-bit foreground over HD background
	// Instead of iterating HD pixels (5M for 2560x1920), iterate 8-bit pixels (307K)
	// and expand each foreground 8-bit pixel to its covering HD rect.
	// This reduces the outer loop by ~16× for our 4× scale.
	{
		// Precompute HD rect for each 8-bit pixel line to avoid per-pixel division
		int *hdYStart = new int[visH + 1];
		int *hdXStart = new int[visW + 1];
		for (int sy = 0; sy <= visH; sy++)
			hdYStart[sy] = sy * hdH / visH;
		for (int sx = 0; sx <= visW; sx++)
			hdXStart[sx] = sx * hdW / visW;	// viewport → HD (camera handled in Step 1)
		int dirtyCount = 0;
		// Pro Bild einmal statt pro Pixel: Palettentabelle und Composite-Zeiger.
		// Vorher liefen je Vordergrundpixel drei Palettenzugriffe und je Zeile ein
		// getBasePtr mit Multiplikation.
		uint32 palFg[256];
		for (int i = 0; i < 256; i++)
			palFg[i] = (uint32)_currentPalette[i * 3] | ((uint32)_currentPalette[i * 3 + 1] << 8)
			         | ((uint32)_currentPalette[i * 3 + 2] << 16) | 0xFF000000u;
		const int compStride = _hdComposite.pitch / 4;
		uint32 *compBase = (uint32 *)_hdComposite.getPixels();
		// Flag array: mark which 8-bit rows have at least one foreground pixel
		// so we can later skip fully-empty rows
		bool *rowHasFg = new bool[visH]();
		for (int sy = 0; sy < visH; sy++) {
			int hdY0 = hdYStart[sy], hdY1 = hdYStart[sy + 1];
			if (hdY1 <= hdY0) continue;
			// Die 8-Bit-Ebene steht in Pufferspalten (Pufferspalte 0 = Raumspalte 0), das
			// sichtbare Fenster beginnt bei sdX. visX ist auf vs->w - sdX begrenzt, damit
			// die Zeile nicht in Polster oder Folgezeile laeuft (siehe oben).
			const uint8 *visRow = (const uint8 *)vs->getBasePtr(sdX, sy + sdTop);
			const uint8 *cleanRow = (const uint8 *)_hdCleanBackground.getPixels()
				? (const uint8 *)_hdCleanBackground.getBasePtr(0, sy) : nullptr;
			bool useClean = (_hdCurrentRoom == _currentRoom && _hdCleanValid && cleanRow);
			if (sy == 0)
				hdPrintf("step2info: useClean=%d cleanValid=%d hdRoom=%d curRoom=%d xstart=%d vorlageAusschnitt=%d userPut=%d",
				         useClean ? 1 : 0, _hdCleanValid ? 1 : 0, _hdCurrentRoom, _currentRoom,
				         (int)vs->xstart, _hdCleanXStart, (int)_userPut);
			bool rowHadFg = false;
			for (int sx = 0; sx < visX; sx++) {
				uint8 curPix = visRow[sx];
				// Check if pixel differs from clean background
				bool isForeground;
				if (hdMissingMask[sy * visW + sx])
					isForeground = true;
				else if (useClean) {
					int pos = sy * visW + sx;
					if (_hdCleanValid[pos]) {
						isForeground = (curPix != cleanRow[sx]);
					} else {
						isForeground = false;
					}
				} else {
					// Keine gueltige Vergleichsvorlage: NICHT als Vordergrund werten.
					// Vorher stand hier "true", und damit galt jedes Pixel als Vordergrund:
					// die 8-Bit-Ebene malte das ganze Bild zu und die HD-Ebene war weg
					// (Raum 47: 98,3 Prozent Vordergrund, gemessen mit HD_TINT_8BIT).
					// "Ich weiss es nicht" darf nicht "alles in 8 Bit" bedeuten.
					isForeground = false;
				}
				// HD_FG_DIRTY=1: Vordergrund zusaetzlich an die Schmutzbereiche binden.
				// Die Pixel-Schwelle gegen die Vorlage allein haelt jede veraltete Stelle der
				// Vorlage fuer Vordergrund; die Streifen sagen, wo in diesem Bild ueberhaupt
				// gezeichnet wurde. Nur dort darf 8-Bit-Inhalt ueber den HD-Hintergrund.
				if (isForeground) {
					static int fgDirty = -1;
					if (fgDirty < 0)
						fgDirty = hdDbg(kHdDbgFgDirty) ? 1 : 0;
					if (fgDirty) {
						const int strip = sx >> 3;
						const int vy = sy + sdTop;
						const bool dirty = _hdDirtyValid && strip < (int)_gdi->_numStrips
							&& vy >= _hdDirtyTop[strip] && vy < _hdDirtyBot[strip];
						if (!dirty)
							isForeground = false;
					}
				}
				// HD_SPY=1: die ersten 20 Vordergrundpixel mit Koordinaten und beiden
				// Farbindizes mitschreiben. Damit ist belegt, was der Vergleich wirklich
				// sieht, statt die naechste Hypothese zu bauen.
				// HD_SPY: je Pixel ein getenv zu fragen kostet messbar (Raum 85: 75.019
				// Vordergrundpixel, je Aufruf ein Durchlauf durch die Umgebung). Einmal
				// lesen statt je Pixel.
				static const bool hdSpy = actorFlags.spy;
				if (isForeground && hdSpy) {
					static int fgSpy = 0;
					if (fgSpy < 20) {
						FILE *df = fopen("/opt/data/projects/comi-hd/work/dumps/hd_fgspy.log", "a");
						if (df) {
							fprintf(df, "FG sx=%d sy=%d cur=%d clean=%d maske=%d useClean=%d\n",
							        sx, sy, (int)curPix,
							        (useClean && cleanRow) ? (int)cleanRow[sx] : -1,
							        (int)hdMissingMask[sy * visW + sx], useClean ? 1 : 0);
							fclose(df);
						}
						fgSpy++;
					}
				}
				// Skip AKOS transparent color (index 255)
				if (isForeground && curPix == 255)
					isForeground = false;
				if (regOn && sx >= regX0 && sx < regX1 && sy >= regY0 && sy < regY1) {
					regTotal++;
					if (isForeground)
						regFg++;
					if (useClean && cleanRow && curPix != cleanRow[sx])
						regDiff++;
				}
				// Spur der 8-Bit-Ebene merken (Schritt 2.6 schneidet daran ab).
				if (hdFg8Map)
					hdFg8Map[sy * visW + sx] = isForeground ? 1 : 0;
				// Track foreground pixels in inventory area (top-left 640x280 in 8-bit)
				if (sx < 640 && sy < 280) {
					step2_invTotal++;
					if (isForeground)
						step2_invFg++;
				}
				if (isForeground) {
					rowHadFg = true;
					step2_fgPixels++;
					// Die Besitzerkarte wird oben einmal je Bild gefuellt; hier blieb
					// frueher eine Akteurschleife je Vordergrundpixel (Raum 85: 133 ms).
					// HD_TINT_8BIT faerbt jedes Pixel aus der 8-Bit-Ebene magenta. Damit ist
					// exakt sichtbar und zaehlbar, wo noch 8-Bit-Grafik im Bild steht — ohne
					// Schaetzung, ohne statistisches Mass. Standardverfahren fuer fehlende
					// Texturen (Signalfarbe) und fuer Deckungsmessungen (Instrumentierung).
					static const bool tint8 = hdDbg(kHdDbgTint8Bit);
					uint32 color = tint8 ? 0xFFFF00FFu : palFg[curPix];
					if (tint8) {
						// Quelle bestimmen: liegt an dieser Stelle eine Figur, ein Objekt oder
						// etwas anderes (Bedienung)? Damit ist belegbar, was die 8-Bit-Pixel
						// malt, statt es aus Protokollen zu erraten.
						const int wx = sx + sdLeft, wy = sy + sdTop;
						bool istAkt = false;
						for (int ai = 1; ai < _numActors && !istAkt; ai++) {
							const Actor *ac = _actors[ai];
							if (!ac || !ac->isInCurrentRoom())
								continue;
							const Common::Point p = ac->getPos();
							const int hw = ac->_width / 2, hh = MAX(1, ac->_bottom - ac->_top);
							if (wx >= p.x - hw && wx < p.x + hw && wy >= p.y - hh && wy < p.y)
								istAkt = true;
						}
						if (istAkt) {
							tintAkteur++;
						} else {
							bool istObj = false;
							for (int oi = 1; oi < _numLocalObjects && !istObj; oi++) {
								const ObjectData &ob = _objs[oi];
								if (ob.obj_nr == 0)
									continue;
								if (wx >= ob.x_pos && wx < ob.x_pos + ob.width &&
								    wy >= ob.y_pos && wy < ob.y_pos + ob.height)
									istObj = true;
							}
							if (istObj)
								tintObjekt++;
							else
								tintSonst++;
						}
					}
					int hdX0 = hdXStart[sx], hdX1 = hdXStart[sx + 1];
					const int rowLen = hdX1 - hdX0;
					uint32 *colTop = compBase + hdX0 + hdY0 * compStride;
					if (rowLen == 4) {
						// Haeufigster Fall bei Stufe 4: entrollt schreiben
						for (int dy = hdY0; dy < hdY1; dy++) {
							uint32 *dst = colTop + (dy - hdY0) * compStride;
							dst[0] = color; dst[1] = color; dst[2] = color; dst[3] = color;
						}
					} else {
						for (int dy = hdY0; dy < hdY1; dy++) {
							uint32 *dst = colTop + (dy - hdY0) * compStride;
							for (int dx = 0; dx < rowLen; dx++)
								dst[dx] = color;
						}
					}
					dirtyCount++;
				}
			}
			if (rowHadFg) rowHasFg[sy] = true;
		}
		delete[] hdYStart;
		delete[] hdXStart;
		delete[] rowHasFg;
	}
	if (hdFgRegionOn()) {
		FILE *rf = fopen("/opt/data/projects/comi-hd/work/dumps/hd_fg_region.log", "a");
		if (rf) {
			fprintf(rf, "frame=%d room=%d fg=%d diff=%d total=%d rect=%d,%d,%d,%d xstart=%d clean=%d\n",
			        (int)_hdFrameCount, _currentRoom, regFg, regDiff, regTotal,
			        hdFgRegionX(), hdFgRegionY(), hdFgRegionW(), hdFgRegionH(),
			        sdX, (_hdCurrentRoom == _currentRoom && _hdCleanValid) ? 1 : 0);
			fclose(rf);
		}
	}
	// Issue #66: per-frame trace of the step2 foreground decision + clean-template state.
	if (hdDbg(kHdDbgTrace66)) {
		static FILE *f66 = nullptr;
		if (!f66)
			f66 = fopen("hd66.log", "a");
		if (f66) {
			fprintf(f66, "66A frame=%d room=%d fg=%d fgPct=%.2f mask=%d maskPx=%ld heal=%d clean=%d hdRoom=%d cleanX=%d sdL=%d sdT=%d cam=%d,%d userPut=%d bg=%dx%d inv=%d mouse=%d,%d\n",
			        (int)_hdFrameCount, _currentRoom, step2_fgPixels,
			        100.0 * step2_fgPixels / MAX(1, visW * visH), hdMissingRects, hdMaskPx,
			        hdHealPct, (_hdCurrentRoom == _currentRoom && _hdCleanValid) ? 1 : 0,
			        _hdCurrentRoom, _hdCleanXStart, sdLeft, sdTop,
			        (int)camera._cur.x, (int)camera._cur.y, (int)_userPut,
			        (int)_hdBackgroundSurface.w, (int)_hdBackgroundSurface.h,
			        _hdInventoryOpen ? 1 : 0, _mouse.x, _mouse.y);
			fflush(f66);
		}
	}
	{
		uint32 hdStep2T = g_system->getMillis() - hdStep2T0;
		hdStep2Sum += hdStep2T;
		hdStep2N++;
		if (hdStep2T > hdStep2Max) hdStep2Max = hdStep2T;
		if (hdStep2N >= 30) {
			hdPrintf("hdperf: vordergrund %u ms im Schnitt, max %u ms, %d Vordergrundpixel (%u Bilder)",
			         hdStep2Sum / hdStep2N, hdStep2Max, step2_fgPixels, hdStep2N);
			hdStep2Sum = 0; hdStep2Max = 0; hdStep2N = 0;
		}
	}

	uint32 hdMidT0 = g_system->getMillis();

	if (_hdFrameCount % 30 == 0) {
		// Eigene Datei mit Flush: das grosse Protokoll wird erst beim Beenden
		// geschrieben, dadurch waren die Zeilen im Lauf nicht lesbar.
		FILE *fg = fopen("/opt/data/projects/comi-hd/work/dumps/hd_fg.log", "a");
		if (fg) {
			fprintf(fg, "frame=%d room=%d hdRoom=%d useClean=%d fgVon8bit=%d von8bit=%d (%.1f%%) xstart=%d camLinks=%d quelle: akteur=%d objekt=%d sonst=%d\n",
			        _hdFrameCount, _currentRoom, _hdCurrentRoom,
			        (_hdCurrentRoom == _currentRoom && _hdCleanValid) ? 1 : 0,
			        step2_fgPixels, visW * visH,
			        100.0 * step2_fgPixels / MAX(1, visW * visH), (int)vs->xstart, sdLeft,
			        tintAkteur, tintObjekt, tintSonst);
			fclose(fg);
		}
	}

	// Step 2 debug: count foreground pixels in inventory area (0,0 to 640,280 in 8-bit)
	// Inventory-bg-object (114) sits at (0,0) size 640x472.
	// If the 8-bit engine draws inventory pixels even when closed, we'll see them here.
	if (_hdFrameCount % 30 == 0) {
		int invW_8 = 640, invH_8 = 280; // conservative check
		int invFg = 0;
		int invTotal = 0;
		for (int dy = 0; dy < hdH && dy < invH_8 * hdH / visH; dy++) {
			int sy = dy * visH / hdH;
			for (int dx = 0; dx < hdW && dx < invW_8 * hdW / visW; dx++) {
				int sx = dx * visW / hdW;
				if (sx < 0 || sx >= visX || sy < 0 || sy >= visH) continue;
				uint8 curPix = *(const uint8 *)vs->getBasePtr(sdX + sx, sy + sdTop);
				bool fg = true;
				if (_hdCurrentRoom == _currentRoom && _hdCleanValid && sy < _hdCleanValidSize / visW) {
					int pos = sy * visW + sx;
					if (_hdCleanValid[pos]) {
						uint8 cleanPix = *(const uint8 *)_hdCleanBackground.getBasePtr(sx, sy);
						fg = (curPix != cleanPix);
					} else {
						fg = false;
					}
				} else {
					fg = (curPix != 255);
				}
				if (fg) invFg++;
				invTotal++;
			}
		}
		hdPrintf("step2 invArea: fg=%d/%d (%.1f%%) hdRoom=%d curRoom=%d cleanValid=%d verbDraw=%d",
			invFg, invTotal, invTotal > 0 ? invFg * 100.0 / invTotal : 0.0,
			_hdCurrentRoom, _currentRoom, _hdCleanValid ? 1 : 0, _hdVerbDrawCount);
	}
	
	// Allocate HD alpha mask early — Step 2.5 (objects) and Step 2.6 (costumes)
	// both need to mark their pixels so Step 2.6b doesn't overwrite them.
	// Pool-reuse: _hdAlphaMask persists across frames to avoid calloc/free per frame.
	{
		static uint32 hdMidSum = 0;
		static int hdMidN = 0;
		hdMidSum += g_system->getMillis() - hdMidT0;
		hdMidN++;
		if (hdVorN >= 30) {
			hdPrintf("hdperf: vorstufe %u ms, maskenaufbau %u ms, zwischenschritt %u ms (%d Bilder)",
			         hdVorSum / hdVorN, hdMaskSum / MAX(1, hdMaskN), hdMidSum / MAX(1, hdMidN), hdVorN);
			hdVorSum = 0; hdVorN = 0;
			hdMaskSum = 0; hdMaskN = 0;
			hdMidSum = 0; hdMidN = 0;
		}
	}
	int alphaMaskBytes = hdW * hdH;
	if (alphaMaskBytes > _hdAlphaMaskSize) {
		free(_hdAlphaMask);
		_hdAlphaMask = (byte *)malloc(alphaMaskBytes);
		_hdAlphaMaskSize = alphaMaskBytes;
	}
	memset(_hdAlphaMask, 0, alphaMaskBytes);
	byte *hdAlphaMask = _hdAlphaMask;

	if (hdDumpNow())
		hdDumpStep(&_hdComposite, "2_vordergrund");
	// Step 2.5: Overlay HD object textures on top of composite (after 8-bit compositing)
	// Zeitmessung fuer alles ab hier bis vor Schritt 3: Objekte, Inventar, Kostueme,
	// Schrift und Overlays. Die beiden Kopierschritte oben sind mit je 1-2 ms gemessen,
	// die Gesamtzeit der Komposition liegt aber bei 36 bis 56 ms, also steckt sie hier.
	uint32 hdObjT0 = g_system->getMillis();
	uint32 hd25T0 = hdObjT0;	// Aufteilung: 2.5 (Objekte) gegen 2.6 (Kostueme)
	static uint32 hdObjSum = 0, hdObjMax = 0, hdObjN = 0;
	int step25_randOpak = 0;   // Randpunkte mit Teilalpha, die deckend geschrieben wurden
	int step25_randHalb = 0;   // Randpunkte mit Teilalpha, die geblendet wurden
	int step25_loaded = 0, step25_skipped = 0, step25_culled = 0;
	if (_hdObjectManager && _hdObjectManager->isEnabled()) {
		// Room-change debug: print all objects with their states
		static int prevRoom = -1;
		if (_currentRoom != prevRoom || _hdForceRoomRefresh) {
			prevRoom = _currentRoom;
			_hdForceRoomRefresh = false;
			// Neue Szene, neue Zeichenreihenfolge: die Stempel des vorigen Raums gelten
			// nicht mehr, sonst erben Objekte ihre alte Lage von einem fremden Objekt.
			hdResetObjectDrawStamps();
			hdPrintf("ROOM CHANGE: entering room %d, %d objects:", _currentRoom, _numLocalObjects);
			for (int di = _numLocalObjects - 1; di > 0; di--) {
				ObjectData &dod = _objs[di];
				if (dod.obj_nr == 0) continue;
				hdPrintf("ROOM OBJ: oi=%d obj=%d fl=%d state=%d pos=(%d,%d) sz=(%dx%d) name=%s",
					di, dod.obj_nr, dod.fl_object_index, dod.state & 0xF,
					dod.x_pos, dod.y_pos, dod.width, dod.height,
					_hdObjectManager ? _hdObjectManager->getObjectName(dod.obj_nr).c_str() : "");
			}

			// ── JEV HARNESS state dump (projects/comi-hd/harness) ──
			// Interactable objects (those with verb entrypoints) + ego position + inventory,
			// so the harness can offer real actions instead of background segments.
			{
				if (VAR_EGO != 0xFF && _actors && VAR(VAR_EGO) > 0 && VAR(VAR_EGO) < _numActors) {
					const Common::Point jevEgoPos = _actors[VAR(VAR_EGO)]->getPos();
					hdPrintf("JEV EGO: actor=%d x=%d y=%d room=%d", VAR(VAR_EGO), jevEgoPos.x, jevEgoPos.y, _currentRoom);
				}
				Common::String jevInv;
				for (int ji = 0; ji < _numInventory && ji < 64; ji++) {
					if (!_inventory[ji])
						continue;
					if (!jevInv.empty())
						jevInv += ",";
					jevInv += Common::String::format("%d", _inventory[ji]);
				}
				hdPrintf("JEV INV: count=%d objs=%s", getInventoryCount(VAR(VAR_EGO)), jevInv.c_str());
				// Inventory items with their screen positions, so the harness can click them in the bar
				// and build two-object sentences ("use the ramrod with the cannon").
				for (int ji = 0; ji < _numInventory && ji < 64; ji++) {
					int jio = _inventory[ji];
					if (!jio)
						continue;
					for (int jk = 1; jk < _numLocalObjects; jk++) {
						if (_objs[jk].obj_nr != jio)
							continue;
						hdPrintf("JEV INVOBJ: obj=%d pos=(%d,%d) sz=(%dx%d) state=%d where=%d",
							jio, _objs[jk].x_pos, _objs[jk].y_pos, _objs[jk].width, _objs[jk].height,
							_objs[jk].state & 0xF, whereIsObject(jio));
						break;
					}
				}
				for (int ji = 1; ji < _numLocalObjects; ji++) {
					ObjectData &jevObj = _objs[ji];
					if (jevObj.obj_nr == 0)
						continue;
					Common::String jevVerbs;
					for (int jv = 1; jv <= 20; jv++) {
						if (getVerbEntrypoint(jevObj.obj_nr, jv)) {
							if (!jevVerbs.empty())
								jevVerbs += ",";
							jevVerbs += Common::String::format("%d", jv);
						}
					}
					if (!jevVerbs.empty())
						hdPrintf("JEV ACT: obj=%d name=%s pos=(%d,%d) sz=(%dx%d) verbs=%s where=%d untouch=%d",
							jevObj.obj_nr, _hdObjectManager ? _hdObjectManager->getObjectName(jevObj.obj_nr).c_str() : "",
							jevObj.x_pos, jevObj.y_pos, jevObj.width, jevObj.height, jevVerbs.c_str(), whereIsObject(jevObj.obj_nr), getClass(jevObj.obj_nr, kObjectClassUntouchable) ? 1 : 0);
				}
			}

			// ── HD wait cursor (hourglass) during room-enter loading ──
			// The original game shows an hourglass while loading; we show
			// the HD wait icon (obj 257 = 0003_system-wait-icon, room 3)
			// as the OS cursor during the prewarm decode.
			// Die Vorladung darunter blockiert. Deshalb wird die Sanduhr vorher
			// gesetzt und das Bild sofort ausgegeben; erst nach der Vorladung wird
			// der vorher geltende Cursor wiederhergestellt. Frueher hing das am
			// naechsten setCursorFromImg — das kommt nach einem Raumwechsel oft
			// nicht, dann blieb die Sanduhr stehen (Issue #32).
			bool hdWaitShown = false;
			const bool hdGameWantsWait = (_hdCursorObject == 257);
			{
				const Graphics::Surface *waitSurf = _hdObjectManager->getObjectSurface(257, 3, 0);
				if (waitSurf && waitSurf->getPixels()) {
					// Das HD-Symbol ist bereits 320x224. dontScale haelt es in dieser
					// Groesse; die frueher hier benutzte 1/4-Fassung (80x56) war viermal
					// kleiner als jeder andere Cursor und erschien als Punkte/Streifen.
					CursorMan.replaceCursor(*waitSurf, waitSurf->w / 2, waitSurf->h / 2, 0, true);
					hdWaitShown = true;
					hdPrintf("WAITCURSOR an frame=%d room=%d t=%u sz=%dx%d",
					         _hdFrameCount, _currentRoom, g_system->getMillis(), waitSurf->w, waitSurf->h);
					// Sofort ausgeben, damit die Sanduhr waehrend der blockierenden
					// Vorladung auf dem Schirm steht und nicht erst danach.
					_system->updateScreen();
				}
			}

			// ── HD room prewarm (Issue #14 v2) ───────────────────
			// Only the current room's OBJECT textures load synchronously
			// (small, needed immediately). Costumes are prefetched
			// time-sliced per frame (see prefetch loop at frame end);
			// other rooms' objects load lazily in the background when
			// the prefetch budget has nothing better to do.
			static bool hdObjQueueInit = false;
			const uint32 hdEntryPrewarmT0 = g_system->getMillis();
			if (hdEntryFrameT0 != 0)
				hdEntryPrewarmStart = hdEntryPrewarmT0;
			if (!hdObjQueueInit && _hdObjectManager) {
				hdObjQueueInit = true;
				_hdObjectManager->queueAllObjects();
			}
			int prewarmObjs = 0;
			if (_hdObjectManager && _hdObjectManager->isEnabled())
				prewarmObjs = _hdObjectManager->preloadRoom(_currentRoom);

			// Costumes: preload the CURRENT cels of visible actors plus a
			// short head start on the playing animation. The per-frame
			// prefetch fills the rest in; the budget cache keeps it all
			// resident, so switching back to this room costs nothing.
			// Der Vorlauf war 30 Bilder je Figur und damit der Grund fuer die
			// gemessenen Ruckler von 300 bis 700 ms beim Raumwechsel: 142 Bilder
			// wurden dort in einem einzigen Bild dekodiert. Jetzt sind es 8.
			int prewarmCostumes = 0;
			if (_hdCostumeManager && _hdCostumeManager->isEnabled()) {
				Graphics::Surface tmpSurf;
				for (int ai = 0; ai < _numActors; ai++) {
					Actor *a = _actors[ai];
					if (!a || a->_costume == 0 || !a->_visible)
						continue;
					int maxCel = 0;
					for (int li = 0; li < a->_hdNumLimbs && li < 16; li++) {
						int cel = a->_hdLimbCel[li];
						if (cel <= 0)
							continue;
						maxCel = MAX(maxCel, cel);
						if (!_hdCostumeManager->isFrameCached(a->_costume, cel)) {
							_hdCostumeManager->loadCostume(a->_costume, cel, tmpSurf, nullptr, nullptr, nullptr, nullptr, "prewarm-raum");
							tmpSurf.free();
							prewarmCostumes++;
						}
					}
					// M4 (Gruppe 3): Beim Raumeintritt gilt fest der Raumfenster-
					// Vorlauf unten (8 zurueck, 48 voraus). Die beiden A/B-Zweige
					// aus Aufgabe 11 (gebatcht in Threads bzw. Hintergrund-Worker
					// beim Eintritt) hatten Default aus und sind entfernt; die
					// Decke von 48 war schon die Vorgabe ohne Schalter.
					{
						// Issue #14: statt nur der naechsten 8 Bilder den ganzen
						// Animationsausschnitt um das aktuelle Cel vorbereiten (8 zurueck,
						// 48 voraus, gedeckelt). Der Satz laeuft mehrfaeddig ueber
						// hdPreloadCels; damit dekodiert die erste Animationsrunde nicht
						// mehr im Renderpfad. Vorher ruckelte Raum 10 bei F=1 mit 119 ms
						// kalter Cels (akos=45 frame=5 83 ms, akos=35 frame=4 36 ms),
						// weil diese Bilder knapp ausserhalb des 8-Bild-Vorlaufs lagen.
						const int pwVoraus = 48;
						{
							const int pwFrom = MAX(0, maxCel - 8);
							const int pwTo = maxCel + pwVoraus;
							prewarmCostumes += _hdCostumeManager->preloadCostumeRange(a->_costume, pwFrom, pwTo);
						}
					}
				}
			}
			if (prewarmObjs || prewarmCostumes)
				hdPrintf("PREWARM: room %d — %d objects, %d costume frames cached", _currentRoom, prewarmObjs, prewarmCostumes);
			if (hdEntryPrewarmStart != 0)
				hdEntryPrewarmMs = g_system->getMillis() - hdEntryPrewarmStart;
			// Sanduhr beenden: das Spiel hat vor dem Laden bereits seinen normalen
			// Cursor gesetzt (in COMI img=105). Den hier wiederherstellen, statt auf
			// einen spaeteren setCursorFromImg zu hoffen (Issue #32).
			if (hdWaitShown) {
				if (hdGameWantsWait) {
					// Das Spiel hat 257 selbst gesetzt und noch nicht ersetzt. Dann bleibt
					// unsere 320x224-Fassung als Cursor stehen (nicht die 4x vergroesserte
					// 8-Bit-Fassung); der HD-Pfad zeichnet sie nicht ein zweites Mal.
					_hdCursorObject = 0;
					_hdCursorRoom = 0;
				} else {
					updateCursor();
				}
				hdPrintf("WAITCURSOR aus frame=%d room=%d t=%u bleibt=%d", _hdFrameCount, _currentRoom,
				         g_system->getMillis(), hdGameWantsWait ? 1 : 0);
			}
		}
	// ── Inventory Active Detection ──────────────────────────
		// Uses cursor (obj=105) visibility in the 8-bit composite:
		// cursor FLOBJ has 0 visible pixels when inventory is closed,
		// ~3000 visible pixels when open. Checked per-object in the loop.
		bool inventoryActive = false;

		// V8 (COMI): objects drawn in reverse ID order — highest ID = behind, lowest ID = front
		// Match the original engine (object.cpp line 640-643) for correct z-ordering.
		// M4 (Gruppe 3): Die Ordnung aus den Zeichenstempeln gilt fest; die
		// alte Rueckfall-Ordnung (hoher Index hinten) bleibt nur noch der
		// Gleichstand bei Objekten, die in diesem Bild nicht gezeichnet wurden.
		//
		// Regulaer gilt: die 8-Bit-Engine sortiert Objekte nicht nach Index, sondern
		// zeichnet sie in der Reihenfolge ihrer Zeichen-Aufrufe — Raumobjekte in
		// drawRoomObjects, Nachzuegler ueber die Zeichen-Warteschlange in processDrawQue
		// (object.cpp:1217/1230). Jeder Aufruf von drawObject stempelt seinen Index
		// (hdStampObjectDraw, object.cpp); hier wird nach diesem Stempel aufsteigend
		// komponiert. Der zuletzt gezeichnete Eintrag liegt oben, genau wie in 8 Bit.
		static Common::Array<int> hdObjOrder;
		hdObjOrder.clear();
		hdObjOrder.resize(_numLocalObjects);
		for (int oi = 0; oi < _numLocalObjects; oi++)
			hdObjOrder[oi] = oi;
		Common::sort(hdObjOrder.begin(), hdObjOrder.end(),
			[this](int a, int b) {
				const uint32 sa = (a > 0 && a < _hdObjDrawCap) ? _hdObjDrawStamp[a] : 0;
				const uint32 sb = (b > 0 && b < _hdObjDrawCap) ? _hdObjDrawStamp[b] : 0;
				if (sa != sb)
					return sa < sb;   // frueher gezeichnet = weiter hinten
				return a > b;         // nie gezeichnet: alte Ordnung, hoher Index hinten
			});
		// Nur in Bildern mit Zeichenaufrufen spuruen (und dann jedes): der 20-Bilder-Takt
		// fiel mit Bildern ohne Zeichnen zusammen, dadurch stand in der Spur nie eine
		// Reihenfolge neben den 8BITDRAW-Zeilen desselben Bildes.
		static uint32 hdOrderTraceNr = 0;
		if (actorFlags.traceDraw && _hdObjDrawNr != hdOrderTraceNr) {
			hdOrderTraceNr = _hdObjDrawNr;
			Common::String ord;
			for (uint k = 0; k < hdObjOrder.size(); k++) {
				const int oi2 = hdObjOrder[k];
				if (oi2 <= 0 || _objs[oi2].obj_nr == 0)
					continue;
				ord += Common::String::format("%d=%d/%d ", oi2, _objs[oi2].obj_nr,
					(int)((oi2 < _hdObjDrawCap) ? _hdObjDrawStamp[oi2] : 0));
			}
			hdPrintf("QORDER room=%d alt=0 nr=%u reihenfolge=%s", _currentRoom,
				(unsigned)_hdObjDrawNr, ord.c_str());
		}
		for (uint hoi = 0; hoi < hdObjOrder.size(); hoi++) {
			const int oi = hdObjOrder[hoi];
			ObjectData &od = _objs[oi];
			if (od.obj_nr == 0)
				continue;

			// Debug: log every object entering Step 2.5 for the first 10 frames
			if (_hdFrameCount <= 10 && od.fl_object_index != 0) {
				hdPrintf("step2.5 FLOBJ: oi=%d obj=%d fl=%d state=%d pos=(%d,%d) sz=(%dx%d) room=%d",
					oi, od.obj_nr, od.fl_object_index, od.state & 0xF, od.x_pos, od.y_pos, od.width, od.height, _currentRoom);
			}

			// Skip objects with state == 0 in the 8-bit engine (they are invisible)
			if ((od.state & 0xF) == 0) {
				if (_game.version <= 6)
					continue;
				// V8 COMI: inventory FLOBJs always have state=0 and locked=1.
				// Don't gate on state - rely on pixel culling + inventory active flag.
			}
			// Non-FLOBJ state=0: skip (8-bit engine never draws them)
			if (od.fl_object_index == 0 && (od.state & 0xF) == 0)
				continue;
			// Ein Raumobjekt, das nicht mehr im Raum liegt (z.B. ins Inventar aufgenommen),
			// darf auch als HD-Textur nicht mehr an seiner alten Stelle erscheinen. Der
			// Zustand allein reicht nicht: COMI setzt beim Aufnehmen putState(obj, 1), die
			// Kachel bleibt also sichtbar, obwohl das Objekt im Inventar liegt. Vorher
			// zeichnete der HD-Pfad den Diamanten aus Raum 12 nach dem Aufnehmen weiter
			// (Issue #16).
			if (od.fl_object_index == 0 && whereIsObject(od.obj_nr) != WIO_ROOM) {
				step25_skipped++;
				if (actorFlags.traceDraw)
					hdPrintf("SKIP raumobj obj=%d grund=nicht_im_raum where=%d room=%d",
					         od.obj_nr, whereIsObject(od.obj_nr), _currentRoom);
				continue;
			}
			// Dasselbe fuer Objekte mit eigener Ebene (FLOBJ, fl_object_index != 0): die liefen
			// an der Pruefung oben vorbei. Im Schatzraum (12) ist der Ring so ein Objekt, er wurde
			// nach dem Aufnehmen weiter als HD-Textur gezeichnet, obwohl er im Inventar liegt
			// (Issue #16). Nur der Fall "liegt im Inventar" wird verworfen, damit FLOBJs, die aus
			// anderen Gruenden nicht WIO_ROOM sind, unveraendert bleiben.
			if (od.fl_object_index != 0 && whereIsObject(od.obj_nr) == WIO_INVENTORY) {
				step25_skipped++;
				if (actorFlags.traceDraw)
					hdPrintf("SKIP flobj obj=%d grund=im_inventar room=%d", od.obj_nr, _currentRoom);
				continue;
			}

			int objRoom = _currentRoom;
			int objState = getState(od.obj_nr);
			if (objState < 0) objState = 0;
			objState = hdPackState(objState);

			if (!_hdObjectManager->hasObject(od.obj_nr, objRoom, objState)) {
				// Fallback: try state=0 if the exact state isn't available.
				if (objState != 0 && _hdObjectManager->hasObject(od.obj_nr, objRoom, 0)) {
					objState = 0;
				} else if (od.fl_object_index != 0) {
						// Inventory items: their HD PNGs live in a single room
						// (e.g. room 3 for all inventory icons) regardless of the
						// player's current room. Try alternate rooms from mapping.
						int altRoom = _hdObjectManager->findObjectRoom(od.obj_nr);
						if (altRoom >= 0 && altRoom != objRoom) {
							if (_hdObjectManager->hasObject(od.obj_nr, altRoom, objState)) {
								objRoom = altRoom;
							} else if (objState != 0 && _hdObjectManager->hasObject(od.obj_nr, altRoom, 0)) {
								objRoom = altRoom;
								objState = 0;
							} else {
								step25_skipped++;
								continue;
							}
						} else {
							step25_skipped++;
							continue;
						}
					} else {
						step25_skipped++;
						if (_hdFrameCount % 30 == 0) {
							const char *name = _hdObjectManager->getObjectName(od.obj_nr).c_str();
							hdPrintf("step2.5 SKIP: obj=%d(%s) state=%d pos=(%d,%d) sz=(%d,%d) room=%d fl=%d",
								od.obj_nr, name, objState, od.x_pos, od.y_pos, od.width, od.height, _currentRoom, od.fl_object_index);
						}
						continue;
					}
			}

			const Graphics::Surface *hdObjSurfPtr = _hdObjectManager->getObjectSurface(od.obj_nr, objRoom, objState, "render-raumobj");
			if (!hdObjSurfPtr) {
				hdPrintf("MISS obj=%d(%s) room=%d state=%d fl=%d — loadObject failed",
					od.obj_nr, _hdObjectManager->getObjectName(od.obj_nr).c_str(),
					objRoom, objState, od.fl_object_index);
				continue;
			}

			// Skip full-HD textures (pre-composited layer files).
			// Layer files are the exact size of the HD canvas and
			// are meant to replace the entire background, not to be
			// rendered as standalone object overlays.
			if (hdObjSurfPtr->w >= _hdBackgroundSurface.w && hdObjSurfPtr->h >= _hdBackgroundSurface.h && od.fl_object_index == 0) {
				if (actorFlags.traceDraw)
					hdPrintf("SKIP raumobj obj=%d grund=ebenenbild surf=%dx%d bg=%dx%d room=%d",
					         od.obj_nr, (int)hdObjSurfPtr->w, (int)hdObjSurfPtr->h,
					         (int)_hdBackgroundSurface.w, (int)_hdBackgroundSurface.h, _currentRoom);
				continue;
			}

			// Use _screenWidth/_screenHeight for HD object positioning to match
			// the 8-bit compositing coordinate system in Step 2. _roomWidth/_roomHeight
			// can differ from _screenWidth/_screenHeight for some rooms (e.g. room 87,
			// the easyhard screen), which would offset HD object positions incorrectly.
			// Inventory FLOBJs (obj_nr >= 105) have their real screen position in the
			// blast queue cache. Override the FLOBJ's (0,0) position with it.
			int blastX = -1, blastY = -1;
			if (od.x_pos == 0 && od.y_pos == 0 && od.obj_nr > 0) {
				Common::HashMap<int, Common::Point>::iterator it = _inventoryHDPositions.find(od.obj_nr);
				if (it != _inventoryHDPositions.end()) {
					blastX = it->_value.x;
					blastY = it->_value.y;
				}
			}
			// od.x_pos/y_pos are room coordinates (drawObject blits them via
			// strips, i.e. relative to _screenStartStrip). The blast cache stores
			// x screen based and y as a room row (see script_v8 superBlastObject),
			// so x comes straight across while y needs the camera row subtracted.
			// For inventory/cursor objects the old, unscrolled path is kept.
			// Senkrecht muss die Kamera ebenso abgezogen werden. Vorher fehlte das,
			// weshalb in senkrecht scrollenden Raeumen jedes Objekt auf seiner
			// Raumzeile stand und mit der Kamera durchs Bild wanderte (die Fahne in
			// den Schiffskampfkarten). Nur wenn der Raum hoeher ist als der
			// Bildschirm, sonst bleibt es bei der alten Rechnung.
			const int camYSd = sdTop;
			const bool blastIstInventar = (od.obj_nr >= 105 && od.obj_nr <= 274);
			int xPos = (blastX >= 0) ? blastX : od.x_pos - sdLeft;
			int yPos = (blastY >= 0) ? (blastY - (blastIstInventar ? 0 : camYSd))
			                          : od.y_pos - camYSd;
			int64 hdX = (int64)xPos * hdW / MAX(1, visW);
			int64 hdY = (int64)yPos * hdH / MAX(1, visH);
			int hdObjW = MIN<int>(hdObjSurfPtr->w, (int)(hdW - hdX));
			int hdObjH = MIN<int>(hdObjSurfPtr->h, (int)(hdH - hdY));

			// CULL: only render HD object if the 8-bit screen has visible
			// foreground pixels in this area. For FLOBJs (floating objects
			// in COMI V8), use a percentage-based threshold (2% of area)
			// to filter out noise from overlapping objects. For large
			// FLOBJs (>50% screen = obj=114), also check inventory state
			// from verb slot activity.
			// Nur fuer FLOBJs. Fuer ein Raumobjekt (fl==0) taugt "Puffer gleich
			// Vorlage" nicht als Sichtbarkeitsbeweis: die Vorlage entsteht in
			// redrawBGAreas nach drawRoomObjects (hdRefreshCleanBackground) und
			// enthaelt die Raumobjekte selbst, bei geschnittenen Texturen ist sie
			// sogar bildgleich. Gemessen in Raum 61 (Kamera 56, 96 Bilder): fuenf
			// Raumobjekte wurden damit in jedem Bild verworfen (974, 977, 996,
			// 997, 1005/1006), gezeichnet wurde keines. Die Sichtbarkeit von
			// Raumobjekten entscheidet der Texturabgleich weiter unten, der ohne
			// Vorlage auskommt.
			if (od.fl_object_index != 0) {
				int sx = xPos;
				int sy = yPos;
				// xPos/yPos tragen die Blast-Position bereits (y mit Kamera);
				// ein zweites Einsetzen von blastY wuerde die Senkrechte wieder
				// auf die Raumzeile zuruecksetzen.
				int sw = MIN<int>(od.width, visX - sx);
				int sh = MIN<int>(od.height, visH - sy);
				int visiblePixels = 0;
				// Sparse sampling: stride=4 reduces pixel checks by 16x
				// (every 4th row, every 4th column). visiblePixels * stride^2
				// approximates the real count for threshold comparisons.
				const int pxStep = 4;
				if (sw > 0 && sh > 0 && _hdCleanValid) {
					for (int row = 0; row < sh; row += pxStep) {
						for (int col = 0; col < sw; col += pxStep) {
							int pos = (sy + row) * visW + (sx + col);
							if (_hdCleanValid[pos]) {
								byte curPix = *(const byte *)vs->getBasePtr(sdX + sx + col, sy + row + sdTop);
								byte cleanPix = *(const byte *)_hdCleanBackground.getBasePtr(sx + col, sy + row);
								if (curPix != cleanPix)
									visiblePixels++;
							}
						}
					}
					// Scale up to approximate full-resolution count
					visiblePixels *= (pxStep * pxStep);
				}
				// Real-time inventory detection using cursor (obj=105) visibility.
				// In the 8-bit composite, the system-cursor-icon FLOBJ only has
				// visible pixels when the inventory overlay is open. When closed,
				// the cursor is drawn by the hardware/software cursor, not in the
				// 8-bit composite at (0,0). This is the most reliable binary signal.
				// Robustere Erkennung: die Sichtbarkeit des Inventarobjekts selbst statt
				// die des Cursors. Das Cursorobjekt ist auch in Raumbildern sichtbar, in
				// denen das Inventar geschlossen ist, und hat dort fast alle seine Pixel
				// (gemessen 4448 von 4480 in den Schiffskampfkarten), womit die alte
				// Schwelle von 100 sofort griff und das Inventar ungewollt gezeichnet wurde.
				// Geschlossen hat das Inventarobjekt gemessen 640 sichtbare Pixel, offen
				// mehrere Hunderttausend, deshalb ist ein Viertel seiner Flaeche eindeutig.
				// Ein Raum, der per boot-param angesprungen wird, hat sein eigenes Skript nie
				// durchlaufen. Genau dieses Skript blendet die Oberflaeche aus (SO_USERPUT_OFF,
				// script_v5.cpp:870). Im Sprung bleibt die Oberflaeche also sichtbar, das
				// Inventarobjekt 114 liegt mit 56 Prozent Flaeche ueber dem Raumbild und
				// ueberschreibt die Grossaufnahme (Raum 25: Abweichung 9,6 nach Schritt 2,
				// 64,0 nach dem Objektschritt). Deshalb gilt das Inventar beim Sprung als
				// geschlossen.
				// Die Oberflaeche entscheidet mit: ohne Bedienleiste (_userPut == 0) kann das
				// Inventar nicht offen sein. Die Pixelzaehlung allein reicht nicht, weil in
				// Raum 25 die Grossaufnahme darueber liegt und das Objekt dadurch sichtbar
				// erscheint (gemessen 171536 von 302080 Pixeln).
				const bool bootJumpNoUi = (_bootParam != 0);
				if (!bootJumpNoUi && _userPut != 0 && od.obj_nr == 114 && od.fl_object_index != 0 &&
				    visiblePixels > sw * sh / 4) {
					inventoryActive = true;
					hdInventoryActiveThisFrame = true;
					// One-shot dump of ALL objects when inventory first opens
					{
						static bool invDumped = false;
						if (!invDumped) {
							invDumped = true;
							for (int di = _numLocalObjects - 1; di > 0; di--) {
								ObjectData &dod = _objs[di];
								if (dod.obj_nr == 0) continue;
								hdPrintf("INVOBJ: oi=%d obj=%d fl=%d state=%d parent=%d pos=(%d,%d) sz=(%dx%d)",
									di, dod.obj_nr, dod.fl_object_index, dod.state & 0xF,
									dod.parent, dod.x_pos, dod.y_pos, dod.width, dod.height);
							}
						}
					}
				}

				// Issue #37: Das Inventarbrett selbst nie frueh zeichnen. Ist es
				// sichtbar (deutlich mehr als ein Viertel seiner Flaeche im 8-Bit-Bild),
				// wird die HD-Textur fuer den spaeten Overlay-Schritt gemerkt; sonst
				// bleibt es wie bisher unsichtbar. Der 8-Bit-Anteil (Schritt 2.6b)
				// wird spaeter vollstaendig vom HD-Brett ueberdeckt.
				// Issue #52: Das Merken/Zeichnen darf nur bei wirklich offenem
				// Inventar geschehen. Die reine Pixelzaehlung greift auch bei
				// geschlossenem Inventar waehrend Laden/Raumwechsel und liess das
				// Brett ohne Spielereingabe erscheinen. Deshalb hier - konsistent
				// zu den Inventarsymbolen unten - zusaetzlich inventoryActive.
				if (od.obj_nr == 114 && od.fl_object_index != 0) {
					if (hdDbg(kHdDbgTraceInvBoard))
						hdPrintf("INVBOARD obj114 vis=%d sw=%d sh=%d need=%d invActive=%d invOpen=%d room=%d userPut=%d frame=%d",
						         visiblePixels, sw, sh, sw * sh / 4, inventoryActive ? 1 : 0,
						         _hdInventoryOpen ? 1 : 0, _currentRoom, _userPut, (int)_hdFrameCount);
					if (inventoryActive && sw > 0 && sh > 0 && visiblePixels > sw * sh / 4) {
						hdInvBoardSurf = hdObjSurfPtr;
						// Das Inventarbrett steht in Bildschirmkoordinaten. Der
						// generische Objektpfad zieht die Kamera ab (in Raum 25
						// xstart=344 -> hdX=-1376); fuer das Brett gilt (0,0),
						// solange die Blast-Queue keine Bildschirmposition liefert.
						hdInvBoardX = (blastX >= 0) ? (int)hdX : 0;
						hdInvBoardY = (blastY >= 0) ? (int)hdY : 0;
						// Issue #52f: hdInvBoardDeferred wird NICHT mehr aus dieser
						// Pixelzaehlung gesetzt. Beim Laden ist das Brett hier sichtbar,
						// ohne dass die 8-Bit-Engine es zeichnet (Lade-Phantom). Das
						// Merken haengt jetzt am echten Blast-Eintrag 114 (siehe 2.5b).
						hdInventoryActiveThisFrame = true;
					} else {
						step25_culled++;
					}
					continue;
				}

				// Determine threshold: for FLOBJs use 2% of object area,
				// for normal objects just 2 pixels (noise floor).
				int threshold = 2;
				if (od.fl_object_index != 0 && sw > 0 && sh > 0) {
					threshold = MAX(2, sw * sh / 50); // 2% of object area
				}
				// Issue #15: Inventarsymbole (117..274) gehoeren nur ins Bild, wenn das
				// Inventarbrett (114) in diesem Bild wirklich sichtbar ist. Die reine
				// Pixelzaehlung im Objektbereich kann durch Rauminhalt ueber 33 Prozent
				// steigen und liess die HD-Symbole dann im Spielbild stehen. Das Brett
				// wird in Zeichenreihenfolge vor den Symbolen verarbeitet und setzt
				// inventoryActive; ohne dieses Signal wird jedes Inventarsymbol verworfen.
				const bool istInventarSymbol = (od.obj_nr >= 117 && od.obj_nr <= 274);
				if (istInventarSymbol && !inventoryActive)
					threshold = visiblePixels + 1; // force cull
				// COMI V8 FLOBJs at position (0,0): these are inventory objects.
				// The 8-bit engine (Step 2) renders them at correct positions
				// via script-driven GDI calls. When the inventory is CLOSED,
				// skip them to avoid HD textures at wrong position (top-left).
				// When the inventory IS open (>33% foreground in area), allow
				// rendering so the HD inventory appears.
				if (od.fl_object_index != 0 && od.x_pos == 0 && od.y_pos == 0) {
					if (visiblePixels < sw * sh / 3) // less than 33% = inventory closed
						threshold = visiblePixels + 1; // force cull
					// Grosse Objekte an (0,0) sind das Inventar. Die Vordergrundzaehlung
					// taugt dort nicht als Nachweis: in Raum 25 liegt die Grossaufnahme
					// darueber, dadurch meldet die Zaehlung ueber 33 Prozent und das
					// Inventarobjekt 114 (640x472) wurde gezeichnet und ueberschrieb die
					// Grossaufnahme (Abweichung nach Schritt 2: 9,6, nach dem Objektschritt
					// 64,0). Bei geschlossenem Inventar wird es deshalb nicht gezeichnet.
					if (sw * sh >= visW * visH / 2 && !inventoryActive)
						threshold = visiblePixels + 1; // force cull
				}
				// Large FLOBJs (>=50% screen): scene content always produces
				// 15-20% foreground pixels even with inventory closed.
				// Use a higher threshold (50% of area) for these,
				// AND gate on inventory activity signal.
				// NOTE: obj=114 (inventory-bg-object) was previously special-cased
				// to always render, causing a persistent HD inventory overlay even
				// when the inventory was closed. Now it follows the same logic.
				if (od.fl_object_index != 0 && sw * sh >= visW * visH / 2) {
					threshold = MAX(threshold, sw * sh / 2); // 50% of area for full-screen objects
					// When inventory is NOT active, use stricter threshold
					if (!inventoryActive)
						threshold = MAX(threshold, visiblePixels + 1); // force cull
				}
				// Track CULL/RENDER transitions for FLOBJs (log only changes)
				static int flCullState[8] = {-1,-1,-1,-1,-1,-1,-1,-1};
				if (visiblePixels < threshold) {
					step25_culled++;
					if (od.fl_object_index != 0) {
						int fli = od.fl_object_index;
						if (fli >= 0 && fli < 8 && flCullState[fli] != 0) {
							flCullState[fli] = 0;
							hdPrintf("CULL obj=%d fl=%d visible=%d invActive=%d", od.obj_nr, fli, visiblePixels, inventoryActive ? 1 : 0);
						}
					}
					
					continue;
				}
				if (od.fl_object_index != 0) {
					int fli = od.fl_object_index;
					if (fli >= 0 && fli < 8 && flCullState[fli] != 1) {
						flCullState[fli] = 1;
						// Das Inventarobjekt 114 ist geschlossen 640 Pixel gross und offen
						// mehrere hunderttausend. Wird es gross gezeichnet, ist die
						// Oberflaeche offen, das wird fuer den Aufnahmelauf gemerkt.
						if (od.obj_nr == 114 && visiblePixels > 5000)
							_hdInventoryOpen = true;
						hdPrintf("RENDER obj=%d fl=%d visible=%d invActive=%d", od.obj_nr, fli, visiblePixels, inventoryActive ? 1 : 0);
					}
				}
			}

			// Remove the old large-FLOBJ gate since culling now handles it
			// via the 50% threshold + inventoryActive check above.

			// Ein Objekt, das im Original nicht zu sehen ist, darf auch in HD nicht
			// gezeichnet werden. Sonst ueberdeckt es Inhalte, die im 8-Bit-Bild davor
			// liegen. Raum 25: das Inventarhintergrund-Objekt 114 (640x472) legte sich
			// ueber die Grossaufnahme, die Schritt 2 korrekt gezeichnet hatte (Abweichung
			// 9,6 nach Schritt 2, 64,0 nach dem Objektschritt). Gemessen wird der Anteil
			// der 8-Bit-Pixel im Objektbereich, die sich vom sauberen Raumpuffer
			// unterscheiden. Ist er verschwindend klein, ist das Objekt im Original
			// verdeckt oder unsichtbar.
			// Dieselbe Einschraenkung wie beim CULL darueber, aus demselben Grund: die
			// Vorlage enthaelt die Raumobjekte selbst. In Raum 61 hat dieser Abgleich das
			// Rezeptbuch (977) in 32 Bildern und das Portraet (996) in 81 Bildern
			// verworfen, beide mit diff=1 von 96 Stichproben.
			if (od.fl_object_index != 0 &&
			    _hdCleanValid && _hdCurrentRoom == _currentRoom && od.width > 0 && od.height > 0) {
				int diffN = 0, total = 0;
				for (int yy = 0; yy < od.height; yy += 4) {
					const int sy = od.y_pos - sdTop + yy;
					if (sy < 0 || sy >= visH)
						continue;
					for (int xx = 0; xx < od.width; xx += 4) {
						const int sx = od.x_pos - sdLeft + xx;
						if (sx < 0 || sx >= visX)
							continue;
						const uint8 *vrow = (const uint8 *)vs->getBasePtr(sdX + sx, sy + sdTop);
						const uint8 *crow = (const uint8 *)_hdCleanBackground.getBasePtr(sx, sy);
						total++;
						if (*vrow != *crow)
							diffN++;
					}
				}
				if (total > 0 && diffN * 100 / total < 2)
					continue;
			}

			// Sichtbarkeitsabgleich: das HD-Objekt gegen das 8-Bit-Bild stellen. Ist das
			// Objekt im Original verdeckt (Grossaufnahme, Figur davor), passen die Farben
			// nicht zusammen und es wird nicht gezeichnet. Die Pixelzaehlung allein reicht
			// nicht: in Raum 25 liegt die Grossaufnahme ueber dem Inventarobjekt 114, das
			// dadurch mit 56 Prozent sichtbar erscheint und dann das Bild ueberschreibt
			// (Abweichung nach dem Vordergrund 1,4, nach den Objekten 54,4).
			if (_hdCleanValid && _hdCurrentRoom == _currentRoom && od.width > 0 && od.height > 0 &&
			    hdObjSurfPtr) {
				int treffer = 0, proben = 0;
				const int stufe = 1; (void)stufe;
				for (int yy = 0; yy < od.height; yy += 4) {
					const int sy8 = od.y_pos - sdTop + yy;
					if (sy8 < 0 || sy8 >= visH)
						continue;
					for (int xx = 0; xx < od.width; xx += 4) {
						const int sx8 = od.x_pos + xx;
						if (sx8 < 0 || sx8 >= visW)
							continue;
						const int hxs = xx * (int)hdObjSurfPtr->w / MAX(1, (int)od.width);
						const int hys = yy * (int)hdObjSurfPtr->h / MAX(1, (int)od.height);
						if (hxs < 0 || hxs >= (int)hdObjSurfPtr->w || hys < 0 ||
						    hys >= (int)hdObjSurfPtr->h)
							continue;
						const uint32 hdp = *(const uint32 *)hdObjSurfPtr->getBasePtr(hxs, hys);
						if (((hdp >> 24) & 0xFF) < 128)
							continue;   // durchsichtig, sagt nichts aus
						const uint8 *vrow8 = (const uint8 *)vs->getBasePtr(0, sy8 + sdTop);
						const uint8 idx8 = vrow8[sx8];
						proben++;
						const int dr = ABS((int)(hdp & 0xFF) - (int)_currentPalette[idx8 * 3]);
						const int dg = ABS((int)((hdp >> 8) & 0xFF) - (int)_currentPalette[idx8 * 3 + 1]);
						const int db = ABS((int)((hdp >> 16) & 0xFF) - (int)_currentPalette[idx8 * 3 + 2]);
						if (MAX(dr, MAX(dg, db)) <= 64)
							treffer++;
					}
				}
				// Schwelle fuer "Objekt im Original verdeckt": Attribut je Objekt in
				// object_map.json (treffer_min); ohne Feld gilt die Vorgabe 35.
				int trefferMin = _hdObjectManager ? _hdObjectManager->objectTrefferMin(od.obj_nr) : -1;
				if (trefferMin < 0)
					trefferMin = 35;
				if (proben >= 8 && treffer * 100 / proben < trefferMin) {
					if (actorFlags.traceDraw)
						hdPrintf("SKIP obj=%d verdeckt (Treffer %d von %d)", od.obj_nr, treffer, proben);
					continue;
				}
			}
			// Blit HD object with alpha transparency
			step25_loaded++;
			if (od.obj_nr == 114 && _hdFrameCount % 60 == 0) {
				const char *name = _hdObjectManager->getObjectName(od.obj_nr).c_str();
				hdPrintf("LOAD obj=114(%s) pos=(%d,%d) hdPos=(%d,%d) sz=(%dx%d) surf=(%dx%d)",
					name, od.x_pos, od.y_pos, (int)hdX, (int)hdY, od.width, od.height, (int)hdObjSurfPtr->w, (int)hdObjSurfPtr->h);
			}
			// Auf den sichtbaren Teil begrenzen, wie beim Inventarpfad unten. Ohne das
			// schreibt ein negativer Startpunkt ausserhalb der Komposition.
			const int oy0 = MAX<int>(0, (int)hdY), oy1 = MIN<int>((int)hdH, (int)hdY + hdObjH);
			const int ox0 = MAX<int>(0, (int)hdX), ox1 = MIN<int>((int)hdW, (int)hdX + hdObjW);
			if (oy0 >= oy1 || ox0 >= ox1)
				continue;
			// Spur fuer Raumobjekte (fl==0). Bis hier gab es nur "DRAW kostuem" und
			// "DRAW objekt" (Inventar/Blast), deshalb war bei einem Raumobjekt nicht zu
			// trennen, ob es gar nicht gezeichnet wurde oder falsch. Mit dieser Zeile
			// steht je Bild das endgueltige HD-Rechteck neben dem 8-Bit-Rechteck.
			if (actorFlags.traceDraw)
				hdPrintf("DRAW raumobj obj=%d room=%d state=%d hd=(%d,%d) 8bit=(%d,%d) sz=%dx%d surf=%dx%d fl=%d",
				         od.obj_nr, objRoom, objState, (int)hdX, (int)hdY, xPos, yPos,
				         hdObjW, hdObjH, (int)hdObjSurfPtr->w, (int)hdObjSurfPtr->h,
				         od.fl_object_index);
			if (hdDbg(kHdDbgTraceObj) && ox1 > 280 && ox0 < 600 && oy1 > 124 && oy0 < 352) {
				long n = 0, sum = 0, dark = 0;
				for (int my = oy0; my < oy1; my++) {
					uint32 *srcRow = (uint32 *)hdObjSurfPtr->getBasePtr(0, my - (int)hdY);
					for (int mx = ox0; mx < ox1; mx++) {
						uint32 pix = srcRow[mx - (int)hdX];
						if (((pix >> 24) & 0xFF) == 0)
							continue;
						const int l = ((pix & 0xFF) * 77 + ((pix >> 8) & 0xFF) * 150 + ((pix >> 16) & 0xFF) * 29) >> 8;
						sum += l; n++;
						if (l < 40)
							dark++;
					}
				}
				hdPrintf("OBJTRACE pfad=raum obj=%d room=%d state=%d rect=(%d,%d,%d,%d) surf=(%dx%d) n=%ld mean=%ld dunkel=%ld",
				         od.obj_nr, objRoom, objState, (int)hdX, (int)hdY, hdObjW, hdObjH,
				         (int)hdObjSurfPtr->w, (int)hdObjSurfPtr->h, n,
				         n ? sum / n : -1L, n ? dark * 100 / n : -1L);
			}
			{
				if (_hdObjectManager && _hdObjectManager->isSuppressed(od.obj_nr)) {
					hdPrintf("OBJSUPPRESS pfad=raum obj=%d room=%d state=%d", od.obj_nr, objRoom, objState);
					continue;
				}
			}
			for (int my = oy0; my < oy1; my++) {
				uint32 *srcRow = (uint32 *)hdObjSurfPtr->getBasePtr(0, my - (int)hdY);
				uint32 *dstRow = (uint32 *)_hdComposite.getBasePtr(0, my);
				for (int mx = ox0; mx < ox1; mx++) {
					uint32 pix = srcRow[mx - (int)hdX];
					const uint8 oa = (pix >> 24) & 0xFF;
					if (oa == 255) {
						dstRow[mx] = pix;
					} else if (oa > 0) {
						// Randpunkt mit Teilalpha: blenden statt deckend schreiben.
						// Vorher (>= 128) wurde die Randfarbe der Textur vollstaendig
						// geschrieben und lag als harter Saum um das Objekt.
						step25_randHalb++;
						const uint32 dst = dstRow[mx];
						const uint8 dr = dst & 0xFF, dg = (dst >> 8) & 0xFF, db = (dst >> 16) & 0xFF;
						const uint8 sr = pix & 0xFF, sg = (pix >> 8) & 0xFF, sb = (pix >> 16) & 0xFF;
						dstRow[mx] = ((sr * oa + dr * (255 - oa)) / 255)
						           | (((sg * oa + dg * (255 - oa)) / 255) << 8)
						           | (((sb * oa + db * (255 - oa)) / 255) << 16)
						           | (0xFFu << 24);
					}
					// Mark in alpha mask so Step 2.6b won't overwrite with 8-bit
					// Cover ALL pixels within HD object bounding box, not just opaque.
					hdAlphaMask[my * hdW + mx] = 1;
				}
			}

			// Was im Original VOR dem Objekt liegt (Figuren, Grossaufnahmen), wieder darueber
			// legen: das 8-Bit-Bild hat die richtige Reihenfolge, das HD-Objekt wird aber nach
			// dem Vordergrund gezeichnet. Raum 25: das Inventarobjekt 114 deckte die
			// Grossaufnahme zu (Abweichung nach dem Vordergrund 1,4, nach den Objekten 57,8).
			if (_hdCleanValid && _hdCurrentRoom == _currentRoom) {
				for (int my = oy0; my < oy1; my++) {
					const int sy8 = my / scale;
					if (sy8 < 0 || sy8 >= visH)
						continue;
					const uint8 *vrow = (const uint8 *)vs->getBasePtr(sdX, sy8 + sdTop);
					const uint8 *crow = (const uint8 *)_hdCleanBackground.getBasePtr(0, sy8);
					uint32 *dstRow = (uint32 *)_hdComposite.getBasePtr(0, my);
					for (int mx = ox0; mx < ox1; mx++) {
						const int sx8 = mx / scale;
						if (sx8 < 0 || sx8 >= visX)
							continue;
						if (!_hdCleanValid[sy8 * visW + sx8])
							continue;
						const uint8 idx = vrow[sx8];
						if (idx == crow[sx8])
							continue;   // Hintergrund, kein Vordergrund
						dstRow[mx] = (uint32)_currentPalette[idx * 3]
						           | ((uint32)_currentPalette[idx * 3 + 1] << 8)
						           | ((uint32)_currentPalette[idx * 3 + 2] << 16)
						           | (0xFFu << 24);
					}
				}
			}

#ifndef NDEBUG
			// ── VERIFY Block (debug-only) ──────────────────────────
			// In-memory pixel verification: is the loaded texture HD, right size,
			// and positioned correctly? Uses three checks instead of vision models.
			// Kostet je gezeichnetem Objekt eine volle Farbzaehlung (ca. 5000 Proben
			// in eine HashMap), Namensabfrage und 20 Zufallsvergleiche. Deshalb nur
			// auf Anforderung: HD_VERIFY_OBJECTS=1. Einmal gelesen, damit der
			// Normalfall keine getenv-Abfrage je Objekt zahlt.
			{
				static int hdVerifyObjects = -1;
				if (hdVerifyObjects < 0) {
					const char *v = hdEnvValues().verifyObjects;
					hdVerifyObjects = (v && *v) ? atoi(v) : 0;
				}
				if (hdVerifyObjects) {
					const char *vname = _hdObjectManager->getObjectName(od.obj_nr).c_str();
					int srcW = (int)hdObjSurfPtr->w, srcH = (int)hdObjSurfPtr->h;
					int expW = od.width * _hdScale, expH = od.height * _hdScale;

					// 1. SIZE: does texture size match expected (±4px tolerance)?
					bool sizeOK = (abs(srcW - expW) <= 4 && abs(srcH - expH) <= 4);

					// 2. IS_HD: unique color count → >256 colors = real HD texture
					Common::HashMap<uint32, bool> seen;
					int step = MAX(1, (srcW * srcH) / 5000);
					for (int sy = 0; sy < srcH; sy += step)
						for (int sx = 0; sx < srcW; sx += step) {
							uint32 px = *(uint32*)hdObjSurfPtr->getBasePtr(sx, sy);
							if (((px >> 24) & 0xFF) >= 128) seen.setVal(px & 0x00FFFFFF, true);
						}
					bool isHD = seen.size() > 256;

					// 3. POSITION: sample opaque source pixels, check they landed in composite
					int matches = 0, checks = 0;
					for (int i = 0; i < 40 && checks < 20; i++) {
						int sx = _rnd.getRandomNumber(srcW - 1), sy = _rnd.getRandomNumber(srcH - 1);
						uint32 srcPx = *(uint32*)hdObjSurfPtr->getBasePtr(sx, sy);
						if (((srcPx >> 24) & 0xFF) < 128) continue;
						int dx = (int)hdX + sx, dy = (int)hdY + sy;
						if (dx < 0 || dx >= hdW || dy < 0 || dy >= hdH) { checks++; continue; }
						uint32 cmpPx = *(uint32*)_hdComposite.getBasePtr(dx, dy);
						if ((srcPx & 0x00FFFFFF) == (cmpPx & 0x00FFFFFF)) matches++;
						checks++;
					}
					bool posOK = (matches > 0);

					hdPrintf("VERIFY obj=%d(%s) src=%dx%d exp=%dx%d sizeOK=%d isHD=%d colors=%d posOK=%d matches=%d/%d",
						od.obj_nr, vname, srcW, srcH, expW, expH, sizeOK, isHD, (int)seen.size(), posOK, matches, checks);
				}
			}
#endif

			
		}
	}
	if (_hdFrameCount % 30 == 0)
		hdPrintf("step2.5 objects: loaded=%d skipped=%d culled=%d randdeckend=%d randhalb=%d",
			step25_loaded, step25_skipped, step25_culled, step25_randOpak, step25_randHalb);

	uint32 hd25T = g_system->getMillis() - hd25T0;
	// Step 2.5b: Render inventory items from blast queue
	// Inventory items (obj_nr 117-274) are NOT in _objs[] for the current room.
	// They exist only in the blast queue, drawn by superBlastObject().
	{
		ScummEngine_v6 *v6 = static_cast<ScummEngine_v6 *>(this);
		int blastCount = v6->getBlastCount();
		int step25b_loaded = 0, step25b_skipped = 0;
		int hdInvBoardBlastIdx = -1;
		for (int bi = 0; bi < blastCount; bi++) {
			const auto &eo = v6->getBlastObject(bi);
			int obj_nr = eo.number;
			// Issue #52c: 8-Bit-Brett in diesem Bild tatsaechlich gezeichnet?
			// Issue #52f: Genau dieser Blast-Eintrag unterscheidet die echte
			// Oeffnung vom Lade-Phantom. Beim Laden liegt 114 nur in _objs
			// (Pixelzaehlung), aber nicht in der Blast-Queue; beim Oeffnen per
			// Taste i umgekehrt. Deshalb wird das verzogert gezeichnete HD-Brett
			// hier am Blast-Eintrag gemerkt und nicht mehr an der Pixelzaehlung.
			if (obj_nr == 114) {
				hdInvBoardInBlast = true;
				hdInvBoardBlastIdx = bi;
				int boardRoom = _currentRoom;
				int boardState = getState(obj_nr);
				if (boardState < 0) boardState = 0;
				boardState = hdPackState(boardState);
				if (!_hdObjectManager->hasObject(obj_nr, boardRoom, boardState)) {
					int altRoom = _hdObjectManager->findObjectRoom(obj_nr);
					if (altRoom >= 0) {
						boardRoom = altRoom;
						if (!_hdObjectManager->hasObject(obj_nr, boardRoom, boardState) &&
						    boardState != 0 && _hdObjectManager->hasObject(obj_nr, boardRoom, 0))
							boardState = 0;
					}
				}
				if (_hdObjectManager->hasObject(obj_nr, boardRoom, boardState)) {
					const Graphics::Surface *boardSurf = _hdObjectManager->getObjectSurface(obj_nr, boardRoom, boardState, "render-board");
					if (boardSurf) {
						hdInvBoardSurf = boardSurf;
						hdInvBoardX = (eo.rect.left >= 0) ? (int)((int64)eo.rect.left * hdW / MAX(1, visW)) : 0;
						hdInvBoardY = (eo.rect.top >= 0) ? (int)((int64)eo.rect.top * hdH / MAX(1, visH)) : 0;
						hdInvBoardDeferred = true;
					}
				}
				if (hdDbg(kHdDbgTraceInvBoard))
					hdPrintf("INVBOARD signal obj114 blastIdx=%d room=%d state=%d surf=%d deferred=%d pos=(%d,%d) frame=%d",
					         hdInvBoardBlastIdx, boardRoom, boardState, hdInvBoardSurf ? 1 : 0,
					         hdInvBoardDeferred ? 1 : 0, hdInvBoardX, hdInvBoardY, (int)_hdFrameCount);
			}
			// Zwei Arten von Eintraegen:
			//  - Inventar/Cursor (105..274): stehen NICHT in _objs, existieren nur hier.
			//  - Raumobjekte (z.B. die Windsaecke der Schiffskampfkarten 829..842): haben
			//    ObjectData, aber mit x_pos/y_pos = 0 und Zustand 0; gezeichnet werden sie
			//    ausschliesslich ueber das Blast-Verzeichnis. Der gezeichnete Zustand steht
			//    nur im Eintrag selbst (eo.image ist derselbe Index, den drawBlastObject an
			//    getObjectImage gibt), die Textur liegt unter dem fuehrenden Raum 39. Vorher
			//    fielen diese Eintraege am Filter 105..274 heraus und in HD zeichnete sie
			//    niemand, waehrend die 8-Bit-Ebene sie malte.
			const bool inventar = (obj_nr >= 105 && obj_nr <= 274);
			// Issue #15: Ein Inventar-Eintrag in der Blast-Queue darf nur gezeichnet
			// werden, solange das Inventarbrett sichtbar ist. Vorher hing dieser Pfad
			// allein am Queue-Inhalt und malte Symbole auch in geschlossene Raumbilder
			// (kein CULL im gesamten 2.5b-Pfad).
			// Issue #53ir: Der Blast-Eintrag 114 (Brett wirklich in diesem Bild
			// gezeichnet) ist bereits der offene Zustand. Die Object-Pfad-Pruefung
			// kann ihn bei xstart >= Bildbreite verfehlen: visX = MAX(0, vs->w - sdX)
			// wird dann 0, visiblePixels bleibt 0 und hdInventoryActiveThisFrame
			// false, obwohl das Brett in der Blast-Queue liegt. Dann wurde das Brett
			// in 2.6c gezeichnet, die Items hier aber verworfen.
			if (inventar && !hdInventoryActiveThisFrame && !hdInvBoardInBlast) {
				step25b_skipped++;
				continue;
			}
			int objState;
			if (inventar) {
				objState = getState(obj_nr);
			} else {
				if (getObjectIndex(obj_nr) < 0)           // kein Objekt dieses Raums
					continue;
				if (eo.mode == 3)                         // Schatten: eigene Remap, keine Textur
					continue;
				// Skalierte Eintraege bleiben aussen vor: fuer sie gibt es in HD keinen
				// belegten Zeichenweg, und ein falsch skalierter Kasten waere schlechter
				// als der 8-Bit-Rest.
				if (eo.scaleX != 255 || eo.scaleY != 255)
					continue;
				objState = (int)eo.image;
			}
			if (objState < 0) objState = 0;
			objState = hdPackState(objState);
			int objRoom = _hdObjectManager->findObjectRoom(obj_nr);
			if (objRoom < 0) objRoom = _currentRoom;
			if (!_hdObjectManager->hasObject(obj_nr, objRoom, objState)) {
				step25b_skipped++;
				continue;
			}
			const Graphics::Surface *hdObjSurfPtr = _hdObjectManager->getObjectSurface(obj_nr, objRoom, objState, "render-blast");
			if (!hdObjSurfPtr) {
				step25b_skipped++;
				continue;
			}
			int blastX = eo.rect.left;
			int blastY = eo.rect.top;
			// Inventar steht in Bildschirmkoordinaten. Bei Raumobjekten traegt rect.top
			// bereits _screenTop (enqueueObject) und ist damit eine Raumzeile, waehrend die
			// Komposition beim Fensteranfang sdTop beginnt. X laesst die Engine unveraendert
			// (sie addiert nur _screenTop), also bleibt X in beiden Faellen Bildschirmspalte.
			if (!inventar)
				blastY -= sdTop;
			int64 hdX = (int64)blastX * hdW / MAX(1, visW);
			int64 hdY = (int64)blastY * hdH / MAX(1, visH);
			int hdObjW = MIN<int>(hdObjSurfPtr->w, (int)(hdW - hdX));
			int hdObjH = MIN<int>(hdObjSurfPtr->h, (int)(hdH - hdY));
			if (hdObjW <= 0 || hdObjH <= 0) {
				
				continue;
			}
			step25b_loaded++;
			if (actorFlags.traceDraw)
				hdPrintf("DRAW objekt obj=%d hd=(%d,%d) 8bit=(%d,%d) sz=(%dx%d)", obj_nr,
				         (int)hdX, (int)hdY, (int)(hdX / scale), (int)(hdY / scale), hdObjW, hdObjH);
			// Auf den sichtbaren Teil begrenzen. Ein negativer Startpunkt schreibt sonst
			// links beziehungsweise oberhalb der Komposition, und weder getBasePtr() noch
			// dstRow[ox] pruefen die Grenzen: im Release-Build gibt es keinen Assert.
			// Das war der Absturz in Raum 77 (Issue 26).
			const int oy0 = MAX<int>(0, (int)hdY), oy1 = MIN<int>((int)hdH, (int)hdY + hdObjH);
			const int ox0 = MAX<int>(0, (int)hdX), ox1 = MIN<int>((int)hdW, (int)hdX + hdObjW);
			if (oy0 >= oy1 || ox0 >= ox1)
				continue;
			if (hdDbg(kHdDbgTraceObj) && ox1 > 280 && ox0 < 600 && oy1 > 124 && oy0 < 352) {
				long n = 0, sum = 0, dark = 0;
				for (int my = oy0; my < oy1; my++) {
					uint32 *srcRow = (uint32 *)hdObjSurfPtr->getBasePtr(ox0 - (int)hdX, my - (int)hdY);
					for (int mx = ox0; mx < ox1; mx++) {
						uint32 pix = srcRow[mx - ox0];
						if (((pix >> 24) & 0xFF) == 0)
							continue;
						const int l = ((pix & 0xFF) * 77 + ((pix >> 8) & 0xFF) * 150 + ((pix >> 16) & 0xFF) * 29) >> 8;
						sum += l; n++;
						if (l < 40)
							dark++;
					}
				}
				hdPrintf("OBJTRACE pfad=blast obj=%d room=%d state=%d art=%s rect=(%d,%d,%d,%d) surf=(%dx%d) n=%ld mean=%ld dunkel=%ld",
				         obj_nr, objRoom, objState, inventar ? "inv" : "raum", (int)hdX, (int)hdY, hdObjW, hdObjH,
				         (int)hdObjSurfPtr->w, (int)hdObjSurfPtr->h, n,
				         n ? sum / n : -1L, n ? dark * 100 / n : -1L);
			}
			{
				if (_hdObjectManager && _hdObjectManager->isSuppressed(obj_nr)) {
					hdPrintf("OBJSUPPRESS pfad=blast obj=%d room=%d state=%d", obj_nr, objRoom, objState);
					continue;
				}
			}
			// Issue #53u: Inventaritems (ohne das Brett 114) fuer das erneute
			// Zeichnen nach dem verzoegerten Brett merken.
			if (inventar && obj_nr != 114)
				hdInvItemDraws.push_back(HdInvItemDrawRect{hdObjSurfPtr, (int)hdX, (int)hdY, hdObjW, hdObjH});
			for (int my = oy0; my < oy1; my++) {
				uint32 *srcRow = (uint32 *)hdObjSurfPtr->getBasePtr(ox0 - (int)hdX, my - (int)hdY);
				uint32 *dstRow = (uint32 *)_hdComposite.getBasePtr(0, my);
				for (int mx = ox0; mx < ox1; mx++) {
					uint32 pix = srcRow[mx - ox0];
					const bool deckend = ((pix >> 24) & 0xFF) >= 128;
					if (deckend)
						dstRow[mx] = pix;
					// Die Maske sagt dem 8-Bit-Rest "hier steht schon HD". Fuer Inventar
					// wird der ganze Kasten markiert, fuer Raumobjekte nur die wirklich
					// geschriebenen Pixel: die Windsack-Textur ist zu grossen Teilen
					// durchsichtig, und ein vollflaechig markierter Kasten unterdrueckt
					// dort den 8-Bit-Inhalt, der dann ersatzlos fehlt (Segel am unteren
					// Bildrand in Raum 42, gemessen 1210 Pixel Abweichung).
					if (inventar || deckend)
						hdAlphaMask[my * hdW + mx] = 1;
				}
			}
			
			hdPrintf("INV-BLAST obj=%d art=%s room=%d img=%d pstate=%d mode=%d pos=(%d,%d) loaded=%d skip=%d sz=(%dx%d)",
				obj_nr, inventar ? "inv" : "raum", objRoom, (int)eo.image, objState, eo.mode,
				blastX, blastY, step25b_loaded, step25b_skipped, hdObjW, hdObjH);
		}
		if (hdDbg(kHdDbgTraceInvBoard) && (hdInvBoardBlastIdx >= 0 || _hdFrameCount % 30 == 0))
			hdPrintf("INVBOARD blast obj114 idx=%d count=%d room=%d frame=%d",
			         hdInvBoardBlastIdx, blastCount, _currentRoom, (int)_hdFrameCount);
		// Debug: dump ALL blast entries every 30 frames (including skipped/non-inventory)
		if (_hdFrameCount % 30 == 0 && blastCount > 0) {
			ScummEngine_v6 *v6b = static_cast<ScummEngine_v6 *>(this);
			int bc = v6b->getBlastCount();
			for (int bi = 0; bi < bc; bi++) {
				const auto &be = v6b->getBlastObject(bi);
				if (be.number != 0)
					hdPrintf("BLAST_DUMP[%d] obj=%d mode=%d pos=(%d,%d) img=%d",
						bi, be.number, be.mode, be.rect.left, be.rect.top, be.image);
			}
		}
		if (_hdFrameCount % 30 == 0 && step25b_loaded > 0)
			hdPrintf("step2.5b blast-inventory: loaded=%d skipped=%d", step25b_loaded, step25b_skipped);
	}

	if (hdDumpNow())
		hdDumpStep(&_hdComposite, "3_objekte");
	if (hdDumpNow() && hdDbg(kHdDbgDumpMask) && _gdi->_numZBuffer > 0)
		hdDumpMaskPlanes(this, visW, visH);
	uint32 hd26T0 = g_system->getMillis();
	// Step 2.6: Overlay HD costume textures on top of composite
	// Uses AKOS-determined cel index (_hdCurrentCel) and relX/relY offsets.
	// Transparency is derived from the original extracted 8-bit PNG's palette
	// index 0 (the AKOS transparent color), nearest-neighbor mapped to HD.
	// NOTE: HD costumes are composited BEFORE non-actor foreground elements.
	// This ensures UI overlays (title cards, verbs, text) that were drawn AFTER
	// actors in the 8-bit engine will correctly appear ON TOP of HD costumes.
	int step26_loaded = 0, step26_skipped = 0;
	int step26_clipped = 0;
	// Randpunkte der HD-Kostuemtexturen: Teilalpha deckend geschrieben (Fehler) bzw.
	// geblendet (richtig). Zahl je Bild, damit vorher/nachher vergleichbar ist.
	int step26_randOpak = 0, step26_randHalb = 0;
	int step26_ring = 0;
	// Besuchte HD-Bildpunkte und aus dem 8-Bit-Rest zurueckgeholte Punkte. Ohne diese
	// Zahl ist eine Beschleunigung nur eine Behauptung (Backlog 11).
	int step26_px = 0, step26_rest8 = 0;
	// Schattenpunkte, die aus der 8-Bit-Ebene als Abdunklung des HD-Bildes uebernommen
	// wurden (Issue 29). Getrennt gezaehlt, damit der Anteil des Schattens an den
	// durchsichtigen Kostuemstellen messbar ist.
	int step26_shadow = 0;
	int step26_noCostume = 0, step26_noCel = 0, step26_noHdCostume = 0, step26_loadFail = 0;
	// Feinaufteilung des Kostuempfads je Eintrag (Backlog 11, Schritt 3): erst damit ist
	// "10 ms je Eintrag" belegt statt vermutet. Summen seit Start, Ausgabe alle 30 Bilder.
	static uint64 s26LoadUs = 0, s26PrepUs = 0, s26LoopUs = 0, s26Rest8Us = 0;
	static int s26Eintraege = 0, s26PxSum = 0, s26Zeilen = 0, s26RestFlaeche = 0;
	// HD alpha mask was allocated before Step 2.5; objects already marked it.
	// Dump all actors with costumes on first frame for debugging
	if (_hdFrameCount == 1 || _hdFrameCount == 30) {
		for (int ai = 0; ai < _numActors; ai++) {
			Actor *a = _actors[ai];
			if (a && a->_costume != 0 && a->_visible) {
				int cel = a->_hdCurrentCel;
				bool hasHd = _hdCostumeManager && _hdCostumeManager->isEnabled() && _hdCostumeManager->hasCostume(a->_costume, cel);
				hdPrintf("ACTOR: id=%d costume=%04d cel=%d pos=(%d,%d) elev=%d xstart=%d scale=(%d,%d) w=%d top=%d bot=%d room=%d hd=%d rel=(%d,%d) limb0=(%d,%d) nLimb=%d face=%d",
					ai, a->_costume, cel, (int)a->getPos().x, (int)a->getPos().y,
					a->getElevation(), vs->xstart,
					a->_scalex, a->_scaley, a->_width, a->_top, a->_bottom,
					a->_room, hasHd ? 1 : 0, a->_hdRelX, a->_hdRelY,
					a->_hdLimbDrawX[0], a->_hdLimbDrawY[0], a->_hdNumLimbs,
					a->_hdFacingRight ? 1 : 0);
			}
		}
	}
	// Merkt sich, welche Figur in diesem Bild wirklich als HD-Kostuem gezeichnet wurde.
	// Nur deren Bereich darf von der 8-Bit-Nachzeichnung ausgenommen werden. Fehlt das
	// HD-Bild (noch nicht geladen oder uebersprungen), bliebe sonst auch die 8-Bit-Fassung
	// aus und die Figur verschwindet ganz. Genau das war in Raum 89 zu sehen.
	static byte hdActorDrawn[256];
	memset(hdActorDrawn, 0, sizeof(hdActorDrawn));

	struct HdCostumeEntry {
		Actor *actor;
		int ai;
		int cel;
		int limb;
		int drawX, drawY; // per-limb AKOS drawing position
		int sortKey; // y - layer * 2000
	};
	HdCostumeEntry entries[256];
	int numEntries = 0;
	if (_hdCostumeManager && _hdCostumeManager->isEnabled()) {
		// Collect all visible actors with HD costumes, then sort by z-order
		// (same sorting as ScummEngine::processActors: y - layer * 2000)

		for (int ai = 0; ai < _numActors && numEntries < 256; ai++) {
			Actor *a = _actors[ai];
			const int aiEntriesBefore = numEntries;
			if (actorFlags.spy && a) {
				// Welche Akteure erreichen den Sammelschritt, und mit welchen Daten? Ohne diese
				// Zeile war nicht zu sehen, warum ein Akteur mit vorhandenem HD-Kostuem keinen
				// Eintrag bekommt (Raum 86: 16 Kostueme vorhanden, 2 Eintraege).
				FILE *af = fopen("/opt/data/projects/comi-hd/work/dumps/hd_actor_probe.log", "a");
				if (af) {
					fprintf(af, "AKTEUR ai=%d akos=%d sichtbar=%d schatten=%d limbs=%d cel0=%d cel1=%d raum=%d rel=%d,%d\n",
					        ai, (int)a->_costume, (int)(a->_visible ? 1 : 0), (int)a->_shadowMode,
					        (int)a->_hdNumLimbs, (int)a->_hdLimbCel[0], (int)a->_hdLimbCel[1],
					        (int)a->_room, (int)a->_hdRelX, (int)a->_hdRelY);
					fclose(af);
				}
			}
			if (!a || a->_costume == 0 || !a->_visible) {
				if (a && hdTraceActorWindow(this) && a->_number >= 18 && a->_number <= 30)
					hdTraceActorHCWrite(this, a, a->_costume == 0 ? "no_costume" : "invisible");
				step26_noCostume++;
				step26_skipped++;
				continue;
			}

			// #47u: A/B-Schalter fuer die Vermutung, dass die HD-Sammelschleife
			// Akteure aus einem anderen Raum mit veralteten _hdRelX/_hdRelY
			// aufnimmt. Nur mit HD_ACTOR_ROOM_GATE=1 wird uebersprungen.
			static const bool hdActorRoomGate = hdDbg(kHdDbgActorRoomGate);
			if (hdActorRoomGate && a->_room != _currentRoom) {
				step26_skipped++;
				continue;
			}

			// ── Complete character heuristic ──────────────────────────
			// If all limbs reference the same cel, the HD texture contains the
			// complete character pre-composited into one PNG. Draw it once at
			// the actor's base position. If limbs reference different cels,
			// draw each limb separately (individual parts mode).
			bool sameCel = true;
			int firstCel = a->_hdLimbCel[0];
			for (int li = 1; li < a->_hdNumLimbs && li < 16; li++) {
				if (a->_hdLimbCel[li] > 0 && a->_hdLimbCel[li] != firstCel) {
					sameCel = false;
					break;
				}
			}

			bool foundAnyLimb = false;

			// Spur fuer #44: welche Cels liefert die Limb-Erkennung fuer diesen Akteur?
			// Nur mit HD_TRACE_DRAW, damit der Normallauf unberuehrt bleibt.
			if (actorFlags.traceDraw && hdDbg(kHdDbgTraceLimbs)) {
				char celBuf[96];
				int pos = 0;
				celBuf[0] = '\0';
				for (int li = 0; li < a->_hdNumLimbs && li < 8; li++)
					pos += snprintf(celBuf + pos, sizeof(celBuf) - pos, "%s%d", li ? "," : "", a->_hdLimbCel[li]);
				hdPrintf("LIMBS ai=%d akos=%04d n=%d cels=%s sameCel=%d", ai, a->_costume,
				         a->_hdNumLimbs, celBuf, (int)sameCel);
			}

			if (sameCel && firstCel > 0 && _hdCostumeManager->hasCostume(a->_costume, firstCel)) {
				// Complete character: single entry at actor's base position
				int sortKey = (int)a->getPos().y - (int)a->_layer * 2000;
				entries[numEntries].actor = a;
				entries[numEntries].ai = ai;
				entries[numEntries].cel = firstCel;
				entries[numEntries].limb = 0;
				entries[numEntries].drawX = a->_hdRelX;
				entries[numEntries].drawY = a->_hdRelY;
				entries[numEntries].sortKey = sortKey;
				numEntries++;
				foundAnyLimb = true;
			} else {
				// Individual limbs: collect every sub-cel the 8-bit renderer painted.
				// One AKOS limb can consist of several cels in the same frame (e.g.
				// head and hat); using only the last one dropped the others in HD.
				for (int li = 0; li < a->_hdNumLimbs && li < 16 && numEntries < 256; li++) {
					for (int si = 0; si < a->_hdLimbSubCount[li] && numEntries < 256; si++) {
						int cel = a->_hdLimbSubCel[li][si];
						if (cel <= 0) continue;
						if (!_hdCostumeManager->hasCostume(a->_costume, cel)) {
							step26_noHdCostume++;
							continue;
						}
						int sortKey = (int)a->getPos().y - (int)a->_layer * 2000;
						entries[numEntries].actor = a;
						entries[numEntries].ai = ai;
						entries[numEntries].cel = cel;
						entries[numEntries].limb = li;
						entries[numEntries].drawX = a->_hdLimbSubDrawX[li][si];
						entries[numEntries].drawY = a->_hdLimbSubDrawY[li][si];
						entries[numEntries].sortKey = sortKey;
						numEntries++;
						foundAnyLimb = true;
					}
				}
			}
			// Fallback: if no limb was found but costume exists, try frame 0
			if (!foundAnyLimb && a->_costume != 0) {
				int cel = 0; // try frame 0
				bool hasHd = _hdCostumeManager && _hdCostumeManager->isEnabled() && _hdCostumeManager->hasCostume(a->_costume, cel);
				if (hasHd) {
					int sortKey = (int)a->getPos().y - (int)a->_layer * 2000;
					entries[numEntries].actor = a;
					entries[numEntries].ai = ai;
					entries[numEntries].cel = cel;
					entries[numEntries].limb = 0;
					// Use HD relative position for fallback (actor hasn't been rendered by AKOS)
					entries[numEntries].drawX = a->_hdRelX;
					entries[numEntries].drawY = a->_hdRelY;
					entries[numEntries].sortKey = sortKey;
					numEntries++;
					foundAnyLimb = true;
				}
			}
			if (!foundAnyLimb) {
				step26_skipped++;
				// Die Figur hat HD-Bilder, nur dieses Cel fehlt. Dann bleibt die Stelle
				// leer: der 8-Bit-Rueckfall wuerde sie zwischen zwei Bildern abwechselnd
				// zeigen und ausblenden. Das war das Flimmern von Guybrush unter der
				// Sequenz, in der er gar nicht zu sehen sein soll.
				if (_hdCostumeManager->hasCostumeId(a->_costume))
					hdActorDrawn[ai & 0xFF] = 2;
			}
			if (hdTraceActorWindow(this) && a->_number >= 18 && a->_number <= 30 &&
			    numEntries == aiEntriesBefore) {
				const char *skip;
				if (a->_hdNumLimbs == 0)
					skip = "no_redraw";
				else if (_hdCostumeManager && !_hdCostumeManager->hasCostumeId(a->_costume))
					skip = "no_costume";
				else
					skip = "other";
				hdTraceActorHCWrite(this, a, skip);
			}
		}

		// Bubble sort by sortKey (same as original engine — stable, works for <100 objects)
		// #67: Der fruehere Doppelloop (Tausch i<->j bei jedem groesseren Schluessel)
		// war nicht stabil: Eintraege mit gleichem sortKey (alle Glieder eines
		// Akteurs, gfx.cpp:4147) wurden dabei gegen andere Akteure vertauscht und
		// in der Figur verwuerfelt. Die Sammelreihenfolge (li,si) ist die
		// 8-Bit-Malreihenfolge (base-costume.cpp:55, akos.cpp:335ff), also nur
		// benachbarte Eintraege tauschen und nur bei echtem ">" — dann bleibt die
		// Reihenfolge innerhalb gleicher sortKey erhalten.
		for (int j = numEntries; j > 0; j--) {
			for (int i = 0; i < j - 1; i++) {
				if (entries[i].sortKey > entries[i + 1].sortKey) {
					HdCostumeEntry tmp = entries[i];
					entries[i] = entries[i + 1];
					entries[i + 1] = tmp;
				}
			}
		}

	}
	// Treffer und Dekodes dieses Bildes festhalten, damit die Ladezeit zuordenbar ist.
	int s26HitStart = 0, s26DekStart = 0;
	if (_hdCostumeManager && _hdCostumeManager->isEnabled())
		HdCostumeManager::hdCostumeStats(s26HitStart, s26DekStart);
	// Verb-Coin (Actor mit _layer < 0) wird wie in processUpperActors erst NACH
	// Step 2.6c/2.6d gezeichnet, damit das HD-Inventarbrett ihn nicht zudeckt.
	for (int ei = 0; ei < numEntries; ei++)
		if (entries[ei].actor->_layer < 0)
			hdActorDrawn[entries[ei].ai & 0xFF] = 1;
	auto drawCostumeEntries = [&](bool upperPass) {
		// Composite in z-sorted order
		for (int ei = 0; ei < numEntries; ei++) {
			Actor *a = entries[ei].actor;
			if ((a->_layer < 0) != upperPass)
				continue;
			int ai = entries[ei].ai;
			int cel = entries[ei].cel;
			// Ein Schatten ist ein eigener Akteur mit gesetztem Schattenmodus (_shadowMode,
			// per Skript gesetzt). Der 8-Bit-Zeichner wendet dafuer die Schattentabelle an
			// und remappt die Farben des Untergrunds, deshalb ist seine Darstellung die
			// richtige. Die HD-Textur enthaelt dagegen einen festen Braunwert aus dem Bild,
			// aus dem sie extrahiert wurde, und wirkt auf jedem anderen Hintergrund falsch.
			// Deshalb hier auslassen und die 8-Bit-Ebene darunter durchscheinen lassen.
			// Siehe Issue 29.
			// Schatten werden NICHT mehr ausgelassen. Frueher stand hier ein `continue`,
			// weil die HD-Textur einen festen Braunwert enthaelt und auf fremdem Hintergrund
			// falsch wirkt. Stattdessen wird die HD-Flaeche als Maske genommen und abgedunkelt
			// gezeichnet (siehe unten) — scharf und hintergrundunabhaengig.
			// Nur Modus 1 ist ein echter Schatten. Der Wert 3 traegt auch normale Figuren
			// (Raum 44: akos=2, die Spielfigur) — die duerfen nicht schwarz uebermalt werden.
			const bool istSchatten = (a->_shadowMode == 1);

			Graphics::Surface hdCostumeScratch;
			const Graphics::Surface *hdCostumeSurfPtr = nullptr;
			// Zeilenbereiche des Bildes, das loadCostume wirklich zurueckgibt (erste und
			// letzte gedeckte Spalte je Quellzeile). Passend zum geladenen Unterbild, damit
			// die Begrenzung im Zeichenweg nicht auf ein anderes Koerperteil zeigt.
			const uint16 *rowFirst = nullptr, *rowLast = nullptr;
			int spanRows = 0;
			const uint64 s26T0 = hdUsNow();
			const int s26PxVorher = step26_px;
			const bool s26Geladen = _hdCostumeManager->loadCostume(a->_costume, cel, hdCostumeScratch, &hdCostumeSurfPtr,
			                                    &rowFirst, &rowLast, &spanRows, "render");
			s26LoadUs += hdUsNow() - s26T0;
			const uint64 s26T1 = hdUsNow();
			if (!s26Geladen) {
				// Diagnose: hasCostume() sagt "vorhanden", das Laden scheitert trotzdem — dann
				// bleibt die Figur in 8 Bit, ohne dass irgendwo etwas auffaellt.
				if (actorFlags.spy) {
					FILE *lf = fopen("/opt/data/projects/comi-hd/work/dumps/hd_costume_loadfail.log", "a");
					if (lf) {
						fprintf(lf, "LOADFAIL akos=%d cel=%d actor=%d room=%d shadow=%d\n",
						        (int)a->_costume, cel, ai, _currentRoom, (int)a->_shadowMode);
						fclose(lf);
					}
				}
				if (hdTraceActorWindow(this) && a->_number >= 18 && a->_number <= 30 &&
				    hdActorDrawn[ai & 0xFF] != 1)
					hdTraceActorHCWrite(this, a, "no_costume");
				continue;
			}
			// Bei einem Treffer im Cache zeigt hdCostumeSurfPtr direkt auf die
			// zwischengespeicherte Flaeche. Nur die eigene Kopie darf freigegeben werden.
			const bool hdCostumeOwn = (hdCostumeSurfPtr == nullptr);
			// Schatten: eigene Kopie, damit der Zwischenspeicher unveraendert bleibt.
			Graphics::Surface schattenKopie;
			if (istSchatten && !hdCostumeOwn)
				schattenKopie.copyFrom(*hdCostumeSurfPtr);
			const Graphics::Surface &hdCostumeSurf = hdCostumeOwn ? hdCostumeScratch
				: (istSchatten ? schattenKopie : *hdCostumeSurfPtr);
			// #41x: Alpha an einer Koerperstelle der geladenen HD-Flaeche. Ab der Mitte
			// nach aussen die erste Zeile mit einem gedeckten Punkt nehmen, dort den
			// mittleren gedeckten Punkt. Nur mit HD_TRACE_DRAW, damit der Normallauf
			// unberuehrt bleibt.
			const bool hdTraceDraw41x = actorFlags.traceDraw;
			auto sampleHdAlpha = [&](const Graphics::Surface &s, int &bx, int &by) -> int {
				const int y0 = s.h / 2;
				for (int r = 0; r < s.h; r++) {
					const int py = (r & 1) ? y0 + (r + 1) / 2 : y0 - r / 2;
					if (py < 0 || py >= s.h)
						continue;
					int xa = 0, xb = s.w - 1;
					if (rowFirst && rowLast && py < spanRows && rowFirst[py] <= rowLast[py]) {
						xa = rowFirst[py];
						xb = rowLast[py];
					}
					const uint32 *row = (const uint32 *)s.getBasePtr(0, py);
					const int mid = (xa + xb) / 2;
					for (int o = 0; o <= xb - xa; o++) {
						const int qx = mid + ((o & 1) ? (o + 1) / 2 : -(o / 2));
						if (qx < xa || qx > xb)
							continue;
						const int av = (row[qx] >> 24) & 0xFF;
						if (av > 0) {
							bx = qx;
							by = py;
							return av;
						}
					}
				}
				bx = by = -1;
				return 0;
			};
			int hdTraceBodyX = -1, hdTraceBodyY = -1, hdTraceAlphaOrig = -1;
			if (hdTraceDraw41x && hdCostumeSurf.w > 0 && hdCostumeSurf.h > 0)
				hdTraceAlphaOrig = sampleHdAlpha(hdCostumeSurf, hdTraceBodyX, hdTraceBodyY);
			uint32 hdShT0 = g_system->getMillis();
			if (istSchatten) {
				// Abdunkeln: RGB auf knapp die Haelfte, Deckkraft auf 150/255. Damit wirkt die
				// Figur als Schatten auf dem HD-Hintergrund, unabhaengig von dessen Farben.
				Graphics::Surface &sz = hdCostumeOwn ? hdCostumeScratch : schattenKopie;
				for (uint sy2 = 0; sy2 < sz.h; sy2++) {
					uint32 *row = (uint32 *)sz.getBasePtr(0, sy2);
					for (uint sx2 = 0; sx2 < sz.w; sx2++) {
						const uint32 c = row[sx2];
						if (!(c >> 24))
							continue;
						// Reiner Schatten: schwarz, Deckkraft aus der Maske. Frueher wurden die
						// Kostuemfarben abgedunkelt — dadurch blieb der Farbton der Figur
						// sichtbar und der Schatten wirkte braeunlich statt transparent.
						const uint32 a = (c >> 24) * 55 / 100;
						row[sx2] = (a << 24);
					}
				}
			}
			// Schatten kosten eine Vollbildkopie und einen Vollbilddurchlauf je Eintrag und
			// Bild (2560x1920). Ohne diese Zahl ist "Kostuempfad ist teuer" nur eine Annahme.
			if (istSchatten) {
				static uint32 hdShSum = 0;
				static int hdShN = 0;
				hdShSum += g_system->getMillis() - hdShT0;
				hdShN++;
				if (hdShN >= 5) {
					hdPrintf("hdperf: schatten %u ms im Schnitt, %d Eintraege (letzte 5)",
					         hdShSum / hdShN, hdShN);
					hdShSum = 0; hdShN = 0;
				}
			}

			if (hdTraceDraw41x) {
				int hdTraceAlphaBody = hdTraceAlphaOrig;
				if (hdTraceBodyX >= 0 && hdTraceBodyY >= 0 && hdTraceBodyY < hdCostumeSurf.h &&
				    hdTraceBodyX < hdCostumeSurf.w) {
					const uint32 *row = (const uint32 *)hdCostumeSurf.getBasePtr(0, hdTraceBodyY);
					hdTraceAlphaBody = (row[hdTraceBodyX] >> 24) & 0xFF;
				}
				const char *hdTraceBranch = istSchatten ? "schatten"
					: (hdTraceAlphaBody == 255 ? "normal"
					: (hdTraceAlphaBody > 0 ? "alpha" : "alpha0"));
				hdPrintf("TRACE41 actor=%d number=%d akos=%04d cel=%d shadowMode=%d sichtbar=%d layer=%d "
				         "alphaBody=%d alphaOrig=%d body=(%d,%d) surf=%dx%d branch=%s",
				         ai, (int)a->_number, (int)a->_costume, cel, (int)a->_shadowMode,
				         (int)(a->_visible ? 1 : 0), (int)a->_layer, hdTraceAlphaBody, hdTraceAlphaOrig,
				         hdTraceBodyX, hdTraceBodyY, (int)hdCostumeSurf.w, (int)hdCostumeSurf.h, hdTraceBranch);
			}

			// Validate surface
			if (actorFlags.spy) {
				// Deckungsmessung: HD-Flaeche gegen die Flaeche, die die Engine als Figur fuehrt.
				FILE *bf = fopen("/opt/data/projects/comi-hd/work/dumps/hd_cost_bounds.log", "a");
				if (bf) {
					fprintf(bf, "ENTRY ai=%d akos=%d cel=%d hd=%dx%d engine=%dx%d top=%d bottom=%d pos=%d,%d\n",
					        ai, (int)a->_costume, cel, (int)hdCostumeSurf.w, (int)hdCostumeSurf.h,
					        (int)a->_width, (int)(a->_bottom - a->_top), (int)a->_top, (int)a->_bottom,
					        a->getPos().x, a->getPos().y);
					fclose(bf);
				}
			}
			if (hdCostumeSurf.w <= 0 || hdCostumeSurf.h <= 0 ||
				hdCostumeSurf.format.bytesPerPixel != 4) {
				if (hdCostumeOwn) hdCostumeScratch.free();
				continue;
			}

			// Use per-limb drawing position from the entry
			Common::Point actorPos = a->getPos();
			// Anker in Raumkoordinaten. Der Komposit zeigt das Fenster ab sdLeft/sdTop
			// (Hintergrundkopie 1673-1686, Objekte 1751-1752 und 2274-2275), also wird
			// derselbe Versatz abgezogen. sdTop ist 0 in Raeumen, die nicht hoeher sind
			// als der Bildschirm; der fruehere Sonderfall "nur bei
			// _roomHeight > _screenHeight" faellt damit weg, ohne dass ein Raum ihn
			// braucht. Vorher stand dort camera._cur.y, also die Fenstermitte statt des
			// Fensteranfangs.
			const int drawX = actorPos.x - sdLeft;
			const int drawY = actorPos.y - a->getElevation() - sdTop;
			// Ein Bodenschatten liegt unter den Fuessen, nicht im ganzen Kostuemkasten.
			// Nur dort darf ein durchsichtiger HD-Punkt als Schatten gedeutet werden;
			// sonst wuerden grosse transparente Flaechen (Segel, Hand) zufaellig
			// abgedunkelt. 16 Achtbitpunkte ueber der Fusslinie decken den Ansatz
			// des Schattens ab (Raum 44: Schatten beginnt 8 Punkte ueber den Fuessen).
			const int shadowMinY = (drawY - 16) * hdH / MAX(1, visH);
			// Apply facing direction: in 8-bit, paintCelByleRLECommon negates
			// xMoveCur when !_drawActorToRight, then compData.x += xMoveCur.
			// This means: facing right → screenX = actorX + xMoveCur
			//             facing left  → screenX = actorX - xMoveCur
			// Actor scaling: the 8-bit engine scales costumes via the scale
			// table (paintCelByleRLECommon). HD must apply the same scale to
			// position AND blit size, otherwise scaled actors (e.g. distant
			// boats in room 10, scale 100-220) render far too large.
			int sclX = MAX(1, (int)a->_scalex);
			int sclY = MAX(1, (int)a->_scaley);
			const int akosCodec = hdAkosCostumeCodec(this, a->_costume);
			if (akosCodec == kHdAkosCodecCdatRle || akosCodec == kHdAkosCodecRunMajMin) {
				sclX = 255;
				sclY = 255;
			}
			bool mirror = !a->_hdFacingRight;
			int limbDrawX = entries[ei].drawX;
			if (mirror)
				limbDrawX = -limbDrawX;
			// Getestet und verworfen: drawX wegzulassen (Verdacht auf doppelten Cel-Hotspot)
			// macht es schlechter — Raum 44 von 3,87 auf 4,30 Prozent. Also ist drawX richtig.
			//
			// Beide Zeichenwege enden hier: complete-character (ein Eintrag, drawX/drawY
			// aus _hdRelX/_hdRelY) und per-limb (ein Eintrag je Glied, drawX/drawY aus
			// _hdLimbDrawX/Y) unterscheiden sich nur in der Zahl der Eintraege, nicht in
			// der Rechnung. Deshalb gibt es genau diesen einen Anker und keine
			// Sonderfaelle je Raum, Kostuem oder Figur.
			//
			// Der Cel-Hotspot (relX/relY aus dem AKOS-Kopf) steckt bereits in
			// entries[ei].drawX/drawY; ein zweites Einrechnen wurde gemessen und verworfen
			// (Raum 44: 3,40 Prozent, also schlechter als 0,78).
			//
			// Frueher stand hier ohne sdLeft, weil die 8-Bit-Ebene selbst um eine
			// Kamerabreite versetzt eingeklebt wurde und beide Ebenen so gemeinsam
			// danebenlagen; gegen den HD-Hintergrund blieb der Fehler trotzdem sichtbar
			// (3,87 Prozent magenta in Raum 44). Seit 12f1a869 liest Schritt 2 die
			// 8-Bit-Ebene ab sdLeft (gfx.cpp:1828), also zieht der Kostuemanker denselben
			// Versatz ab wie Hintergrund und Objekte.
			int64 hdCX = (int64)(drawX + limbDrawX * sclX / 255) * hdW / MAX(1, visW);
			int64 hdCY = (int64)(drawY + entries[ei].drawY * sclY / 255) * hdH / MAX(1, visH);

			// Nur den echten Ladezustand (Anker exakt 0,0) verwerfen. Vorher stand hier
			// <= 0 fuer beide Achsen; damit fiel jedes Kostuem weg, dessen linker Rand
			// links vom Bildschirm liegt und dessen Oberkante genau auf 0 sitzt. In Raum 25
			// ist das die Banjo-Figur (actor 5, akos 0146): Anker hdCX=-1376, hdCY=0. Sie
			// wurde geladen, aber nie gezeichnet (Trace: kein DRAW kostuem fuer 0146),
			// waehrend das HD-Bild 1184x1920 sichtbar gewesen waere. Der Banjo-Koerper
			// fehlte dadurch im HD-Bild (#27). Das spaetere Clipping unten verwirft
			// ohnehin alles, was ganz ausserhalb liegt.
			if (hdCX == 0 && hdCY == 0) {
				if (hdTraceActorWindow(this) && a->_number >= 18 && a->_number <= 30 &&
				    hdActorDrawn[ai & 0xFF] != 1)
					hdTraceActorHCWrite(this, a, "offscreen");
				if (hdCostumeOwn) hdCostumeScratch.free();
				continue;
			}

			// Scaled blit size. In 8-bit, a mirrored costume is drawn from
			// (compData.x - width) to compData.x — the anchor is the RIGHT
			// edge and the image is horizontally flipped. Without this,
			// mirrored actors (facing left) render offset by a full width.
			int blitW = hdCostumeSurf.w * sclX / 255;
			int blitH = hdCostumeSurf.h * sclY / 255;
			int64 hdX0 = mirror ? (hdCX - blitW) : hdCX;
			int blitX = MAX(0, (int)hdX0);
			int blitY = MAX(0, (int)hdCY);
			int srcOffX = MAX(0, (int)(blitX - hdX0));
			int srcOffY = MAX(0, (int)(blitY - hdCY));
			blitW = MIN(blitW - srcOffX, (int)(hdW - blitX));
			blitH = MIN(blitH - srcOffY, (int)(hdH - blitY));

			if (blitW <= 0 || blitH <= 0) {
				warning("hd_trace: costume %04d frame %d off-screen (pos=%d,%d surf=%dx%d blit=%dx%d)",
					a->_costume, a->_frame, (int)hdCX, (int)hdCY,
					hdCostumeSurf.w, hdCostumeSurf.h, blitW, blitH);
				if (hdTraceActorWindow(this) && a->_number >= 18 && a->_number <= 30 &&
				    hdActorDrawn[ai & 0xFF] != 1)
					hdTraceActorHCWrite(this, a, "offscreen");
				if (hdCostumeOwn) hdCostumeScratch.free();
				continue;
			}

			step26_loaded++;
			const bool hdTraceFirstDraw = (hdActorDrawn[ai & 0xFF] != 1);
			hdActorDrawn[ai & 0xFF] = 1;
			if (hdTraceFirstDraw && hdTraceActorWindow(this) && a->_number >= 18 && a->_number <= 30)
				hdTraceActorHCWrite(this, a, "-");
			if (actorFlags.traceDraw)
				hdPrintf("DRAW kostuem actor=%d costume=%04d cel=%d hd=(%d,%d) 8bit=(%d,%d) blit=%dx%d sort=%d",
				         ai, a->_costume, cel, (int)hdCX, (int)hdCY, (int)(hdCX / scale), (int)(hdCY / scale),
				         blitW, blitH, entries[ei].sortKey);
			if (_hdFrameCount % 30 == 0)
				hdPrintf("costume HIT: actor=%d costume=%04d cel=%d pos=(%d,%d) surf=%dx%d sort=%d scl=%d,%d blit=%dx%d",
					ai, a->_costume, cel, (int)hdCX, (int)hdCY, hdCostumeSurf.w, hdCostumeSurf.h, entries[ei].sortKey,
					sclX, sclY, blitW, blitH);
			// Quellspalten einmal je Bild berechnen statt je Bildpunkt. Vorher lief hier
			// (srcOffX + ox) * 255 / sclX pro Pixel, bei einem 200x300-Bild also 60000
			// Divisionen je Einzelbild und Figur. Der Zeiger auf die Zielzeile wird
			// ebenfalls einmal geholt und dann über den Zeilenabstand weitergezählt.
			// Gedeckte Spalten je Quellzeile, beim Laden bestimmt (hdComputeRowSpans).
			// Die Texturen sind Vollbildaufnahmen: die Figur belegt darin oft nur ein
			// Zwanzigstel, die Schleife lief aber ueber alle 4,9 Mio Punkte je Figur und
			// Bild. HD_NO_ROWSPAN=1 stellt den alten vollen Durchlauf fuer den A/B her.
			const bool haveSpans = !actorFlags.noRowspan &&
				rowFirst && rowLast && spanRows >= hdCostumeSurf.h &&
				hdCostumeSurf.w > 0 && blitW > 0;
			Common::Array<int> srcCols;
			srcCols.resize(blitW);
			for (int ox = 0; ox < blitW; ox++) {
				int sx = MIN(hdCostumeSurf.w - 1, (srcOffX + ox) * 255 / sclX);
				if (mirror)
					sx = hdCostumeSurf.w - 1 - sx;
				srcCols[ox] = sx;
			}
			// Tiefenreihenfolge: der 8-Bit-Zeichner schneidet die Figur an der
			// Maskenebene des Raums ab (bompApplyMask in akos.cpp, die Ebene kommt aus
			// getMaskFromBox/_zbuf des Akteurs). Diese Maske fehlte hier, deshalb deckte
			// das HD-Kostuem Vordergruende zu, die im Original davor stehen (Raum 44:
			// der Fuss der Figur steht vor der Steinmauer). Geprueft wird je Bildpunkt
			// dieselbe Maske wie dort; getroffen heisst: Punkt weglassen, damit die
			// Mauer bzw. der 8-Bit-Vordergrund darunter stehen bleibt.
			const byte clipZ = actorFlags.noClipmask ? 0 : a->getClipZPlane();
			Common::Array<int> maskOfs;
			Common::Array<byte> maskBit;
			// Adressierung wie drawBomp (bomp.cpp:251 bis 255): Maschinenbyte ist
			// xstart/8 + Spalte/8, Bit ist revBitMask(Spalte & 7). ScummEngine::
			// getMaskBuffer addiert xstart VOR der Division, drawBomp teilt beide
			// Summanden getrennt. Das ist nicht dasselbe: sobald
			// (xstart & 7) + (Spalte & 7) >= 8 ist, liegt das Ergebnis ein
			// Maschinenbyte daneben, also 8 Punkte. Deshalb hier beide Teile getrennt
			// rechnen und den Strip-Index fertig an Gdi::getMaskBuffer geben; das ist
			// bitgleich mit dem 8-Bit-Zeichner.
			const int stripBase = (int)vs->xstart / 8;
			// HD_MASK_SPY: rechnet je Bildpunkt beide Adressierungen (die alte ueber
			// ScummEngine::getMaskBuffer und die neue wie drawBomp) und zaehlt, wo sie
			// sich unterscheiden. Damit ist die Groesse des alten Versatzes je Bild
			// messbar, ohne zwei Laeufe mit gleichem Bildinhalt zu brauchen.
			const bool maskSpy = actorFlags.maskSpy;
			Common::Array<int> maskAltOfs;
			if (clipZ) {
				maskOfs.resize(blitW);
				maskBit.resize(blitW);
				if (maskSpy)
					maskAltOfs.resize(blitW);
				const int x0 = blitX / scale;
				for (int ox = 0; ox < blitW; ox++) {
					const int x8 = (blitX + ox) / scale;
					maskOfs[ox] = stripBase + (x8 >> 3);
					maskBit[ox] = revBitMask(x8 & 7);
					if (maskSpy)
						maskAltOfs[ox] = ((x0 + (int)vs->xstart) >> 3) + (x8 >> 3) - (x0 >> 3);
				}
			}
			int geclippt = 0, spyAltSichtbar = 0, spyAltVerdeckt = 0;
			// HD_CLIP_8BIT: das Kostuem zusaetzlich an der 8-Bit-Silhouette abschneiden. Die
			// Maske deckt nur Vordergruende ab, an denen der 8-Bit-Zeichner die Figur
			// abschneidet. Wo er gar nichts malt (Mauerwerk, das im Hintergrund steht), deckt
			// sie nicht, und das HD-Kostuem malt dort seine eigenen Randpunkte ueber das
			// Mauerwerk. HD_CLIP8_TOL ist die Toleranz in 8-Bit-Punkten (Standard 1), damit
			// ein Punkt Versatz zwischen Cel und Textur die Silhouette nicht aushoehlt.
			const bool clip8 = actorFlags.clip8;
			// Diagnose (Backlog 11): die beiden Schreibpfade einzeln abschaltbar, um ihren
			// Anteil an den Punkten zu messen. Vorgabe: beide an, Bild unveraendert.
			const bool keinA0Restore = actorFlags.keinA0Restore;
			const bool keineMaske = actorFlags.keineMaske;
			const bool ringAn = actorFlags.ringAn;
			// HD_NO_SHADOWBLEND stand als getenv() im Bildpunktpfad und wurde fuer
			// jeden durchsichtigen Punkt einer Vollbildtextur erneut ausgewertet.
			// Einmal je Eintrag reicht; das Ergebnis aendert das Bild nicht.
			const bool keinShadowBlend = actorFlags.keinShadowBlend;
			// M2-Regel (hdLayerAlpha): im Layer-Modell setzt jeder gemalte
			// Punkt die Alpha-Maske; HD_NO_MASKW wird dann nicht abgefragt.
			// Fuer hdAlpha > 0 ist die Regel-Decke ohnehin > 0, fuer
			// hdAlpha == 0 entscheidet sie im Alpha-0-Zweig unten.
			const bool layerModel = actorFlags.layerModel;
			const bool setztMaske = layerModel || !keineMaske;
			const int bgBpp = _hdBackgroundSurface.format.bytesPerPixel;
			const int bgBreite = (int)_hdBackgroundSurface.w;
			const int spanRand = actorFlags.spanMargin;
			const int clip8Tol = actorFlags.clip8Tol;
			int geclippt8 = 0;
			const int hdDstStride = _hdComposite.pitch / 4;
			uint32 *hdDstBase = (uint32 *)_hdComposite.getBasePtr(blitX, blitY);
			// HD_ALPHA_SPY: zaehlt je Kostuem, was mit den Bildpunkten passiert, deren
			// Quelldatei Alpha 0 hat. Das ist die Gegenprobe zur Frage, ob der
			// Alpha-Kanal ueberhaupt ausgewertet wird.
			const bool alphaSpy = actorFlags.alphaSpy;
			int spyA0 = 0, spyA0Bg = 0, spyA0Keep = 0, spyA0Hd = 0, spyA0Shadow = 0, spyOpak = 0, spyHalb = 0;
			const uint64 s26T2 = hdUsNow();
			s26PrepUs += s26T2 - s26T1;
			for (int oy = 0; oy < blitH; oy++) {
				int srcY = MIN(hdCostumeSurf.h - 1, (srcOffY + oy) * 255 / sclY);
				uint32 *srcRow = (uint32 *)hdCostumeSurf.getBasePtr(0, srcY);
				uint32 *dstRow = hdDstBase + oy * hdDstStride;
				const byte *maskRow = clipZ ? _gdi->getMaskBuffer(0, (blitY + oy) / scale, clipZ) : nullptr;
				// Der durchsichtige Zweig (alpha == 0) kostete je Bildpunkt zwei Divisionen,
				// ein getenv, mehrere getBasePtr und Multiplikationen, obwohl Zeile und
				// 8-Bit-Zeile feststehen. Alles Zeilenfeste hier einmal rechnen (Backlog 11).
				const int maskY = blitY + oy;
				uint8 *maskDst = hdAlphaMask + (size_t)maskY * hdW + blitX;
				const int sy8Zeile = maskY / scale;
				const bool zeile8Ok = sy8Zeile >= 0 && sy8Zeile < visH && hdActorMap && _hdCleanValid &&
				                      _hdCleanBackground.getPixels() && _hdBackgroundSurface.getPixels();
				const size_t zeile8Basis = zeile8Ok ? (size_t)sy8Zeile * visW : 0;
				const byte *actorRow8 = zeile8Ok ? hdActorMap + zeile8Basis : nullptr;
				const byte *cleanValidRow = zeile8Ok ? _hdCleanValid + zeile8Basis : nullptr;
				const byte *cleanRowBasis = zeile8Ok ? (const byte *)_hdCleanBackground.getBasePtr(0, sy8Zeile) : nullptr;
				const byte *src8Row = zeile8Ok ? (const byte *)vs->getBasePtr(0, sy8Zeile + sdTop) : nullptr;
				const int bgRY = zeile8Ok ? MIN(MAX(0, maskY + camY), _hdBackgroundSurface.h - 1) : 0;
				const byte *bgZeile = zeile8Ok ? (const byte *)_hdBackgroundSurface.getBasePtr(0, bgRY) : nullptr;
				// Zielspalten, die in dieser Zeile ueberhaupt Deckung haben. srcCols ist
				// monoton, deshalb ist der Bereich zusammenhaengend; ein Punkt Rand je
				// Seite bleibt als Reserve gegen die Rundung von (sx * 255 / sclX).
				int oxA = 0, oxB = blitW;
				if (haveSpans) {
					const int sf = (int)rowFirst[srcY];
					const int sl = (int)rowLast[srcY];
					if (sf > sl) {
						oxA = oxB = 0;
					} else {
						int qf = sf, ql = sl;
						if (mirror) {
							qf = hdCostumeSurf.w - 1 - sl;
							ql = hdCostumeSurf.w - 1 - sf;
						}
						// srcCols[ox] = (srcOffX + ox) * 255 / sclX, also ist
						// ox = srcX * sclX / 255 - srcOffX. Die Umkehrung darf srcOffX NICHT
						// mit skalieren: bei sclX != 255 (Schiffskampf, 100 bis 220) sass der
						// Bereich sonst um (sclX/255 - 1) * srcOffX daneben, und ein Teil der
						// Figur wurde nicht mehr gezeichnet (Raum 10, gemessen).
						oxA = CLIP(qf * sclX / 255 - srcOffX - spanRand, 0, blitW);
						oxB = CLIP(ql * sclX / 255 - srcOffX + spanRand + 1, 0, blitW);
						if (oxB <= oxA)
							oxA = oxB = 0;
					}
					step26_px += oxB - oxA;
				}
				// 8-Bit-Spalte dieses Punktes: blitX/scale einmal, danach hochzaehlen.
				int x8Lauf = (blitX + oxA) / scale;
				int remLauf = (blitX + oxA) - x8Lauf * scale;
				for (int ox = oxA; ox < oxB; ox++, remLauf++) {
					if (remLauf == scale) {
						remLauf = 0;
						x8Lauf++;
					}
					int srcX = srcCols[ox];
					uint32 pix = srcRow[srcX];
					uint8 alpha = (pix >> 24) & 0xFF;
					const int maskX = blitX + ox;
					if (maskRow && maskSpy && maskAltOfs[ox] >= 0 && alpha > 0) {
						const bool neu = (maskRow[maskOfs[ox]] & maskBit[ox]) != 0;
						const bool alt = (maskRow[maskAltOfs[ox]] & maskBit[ox]) != 0;
						if (neu != alt) {
							if (alt)
								spyAltSichtbar++;	// alte Rechnung liess stehen, was hierher gehoert
							else
								spyAltVerdeckt++;	// alte Rechnung deckte zu, was sichtbar waere
						}
					}
					if (maskRow && (maskRow[maskOfs[ox]] & maskBit[ox])) {
						// Hinter einem Vordergrund: der 8-Bit-Zeichner haette diesen
						// Punkt nicht gezeichnet, also bleibt der Untergrund stehen.
						// Gezaehlt werden nur sichtbare Punkte; durchsichtige kosten
						// nichts und wuerden die Zahl verfaelschen.
						if (alpha > 0)
							geclippt++;
						continue;
					}
					if (!layerModel && clip8) {
						// Silhouette der 8-Bit-Ebene: nur malen, wo der 8-Bit-Zeichner selbst
						// etwas gemalt hat (Toleranz clip8Tol Punkte ringsum).
						const int sx8 = maskX / scale;
						const int sy8 = maskY / scale;
						bool erlaubt = false;
						for (int dy = -clip8Tol; dy <= clip8Tol && !erlaubt; dy++)
							for (int dx = -clip8Tol; dx <= clip8Tol && !erlaubt; dx++) {
								const int nx8 = sx8 + dx, ny8 = sy8 + dy;
								if (hdFg8Map && nx8 >= 0 && nx8 < visX && ny8 >= 0 && ny8 < visH &&
								    hdFg8Map[ny8 * visW + nx8])
									erlaubt = true;
							}
						if (!erlaubt) {
							if (alpha > 0)
								geclippt8++;
							continue;
						}
					}
					// Issue 8: Der Kostuemschatten (_shadowMode == 3) liegt in der
					// HD-Textur als deckender Braunwert (140..205 / 30..80 / <=15).
					// Im Zielpuffer steht an dieser Stelle bereits der weiche
					// 8-Bit-Schatten. Diesen Braunwert nicht noch einmal schreiben
					// oder abdunkeln, sondern stehen lassen und die Alpha-Maske
					// setzen, damit der spaetere rest8-Durchlauf ihn nicht durch
					// HD-Hintergrund ersetzt.
					if (alpha == 255 && a->_shadowMode == 3 && maskY >= shadowMinY) {
						const uint8 sr = pix & 0xFF;
						const uint8 sg = (pix >> 8) & 0xFF;
						const uint8 sb = (pix >> 16) & 0xFF;
						if (sr >= 140 && sr <= 205 && sg >= 30 && sg <= 80 && sb <= 15) {
							if (setztMaske)
								hdAlphaMask[maskY * hdW + maskX] = 1;
							step26_shadow++;
							continue;
						}
					}
					if (alpha == 255) {
						// Voll deckender HD-Punkt: Komposit ueberschreiben.
						// Frueher stand hier >= 128, damit gingen alle Randpunkte mit
						// Teilalpha 128..254 als DECKEND ins Bild: ihre Farbe (bei den
						// aufskalierten Texturen hell bzw. schwarz) wurde vollstaendig
						// geschrieben und um Figur und Wasser lag ein harter Saum.
						// Gemessen in Raum 44: 25.264 solche Punkte je Bild.
						spyOpak++;
						dstRow[ox] = pix;
						if (setztMaske)
							hdAlphaMask[maskY * hdW + maskX] = 1;
					} else if (alpha > 0) {
						spyHalb++;
						step26_randHalb++;
						// Semi-transparent: alpha-blend with existing composite.
						// Preserves HD objects (Step 2.5) and other HD costumes
						// (z-sorted ToD) underneath the current costume.
						uint32 dst = dstRow[ox];
						uint8 dr = dst & 0xFF;
						uint8 dg = (dst >> 8) & 0xFF;
						uint8 db = (dst >> 16) & 0xFF;
						uint8 sr = pix & 0xFF;
						uint8 sg = (pix >> 8) & 0xFF;
						uint8 sb = (pix >> 16) & 0xFF;
						dstRow[ox] = 
							((sr * alpha + dr * (255 - alpha)) / 255) |
							(((sg * alpha + dg * (255 - alpha)) / 255) << 8) |
							(((sb * alpha + db * (255 - alpha)) / 255) << 16) |
							(0xFF << 24);
						if (setztMaske)
							hdAlphaMask[maskY * hdW + maskX] = 1;
					} else {
						// alpha == 0: check if something is behind (HD object or
						// earlier z-sorted HD costume). If so, preserve it.
						// Otherwise, restore HD background to prevent 8-bit artifacts.
						spyA0++;
						if ((layerModel || !keinA0Restore) && maskX >= 0 && maskX < hdW && maskY >= 0 && maskY < hdH) {
							if (maskDst[ox] == 0) {
								// Liegt darunter 8-Bit-Vordergrund (Figur, Objekt), bleibt er
								// stehen. Sonst wird eine Figur, die unter einem durchsichtigen
								// Teil eines grossen Kostuems liegt, durch Hintergrund ersetzt
								// und verschwindet. Genau das war die Figur auf dem Kamm in
								// Raum 89: die Hand ist ein 1296x1164 grosses HD-Kostuem, die
								// Figur steckt in der 8-Bit-Ebene darunter.
								bool foregroundBelow = false;
								bool havePair = false;
								byte curP = 0, cleanP = 0;
								const int sx8 = x8Lauf;
								if (zeile8Ok && (size_t)zeile8Basis + (size_t)sx8 < (size_t)_hdCleanValidSize &&
								    cleanValidRow[sx8]) {
									curP = src8Row[sdX + sx8];
									cleanP = cleanRowBasis[sx8];
									foregroundBelow = (curP != cleanP);
									havePair = true;
								}
								// Der eigene 8-Bit-Rest ist kein "Inhalt darunter": das HD-Kostuem
								// ist die Fassung derselben Figur, nur ein paar Bildpunkte
								// daneben. Bliebe er stehen, umlaeuft die Figur ein 8-Bit-Saum
								// (Raum 44 mit HD_TINT_8BIT: 342 Magenta-Punkte, 96 Prozent
								// davon in der Figur). Fremder Inhalt (andere Figur, Objekt
								// ohne HD-Bild) bleibt weiterhin stehen.
								const byte besitzer = (zeile8Ok && ringAn && sx8 >= 0 && sx8 < visW) ? actorRow8[sx8] : (byte)255;
								if (besitzer == (byte)ai) {
									step26_ring++;
									foregroundBelow = false;
								}
								// Issue 29: Der Schatten einer Figur steckt im 8-Bit-Cel als
								// Palettenindex < 8. Der 8-Bit-Zeichner ersetzt ihn durch
								// _shadowPalette[(stufe << 8) + Hintergrundindex], also durch
								// eine abgedunkelte Fassung des Untergrunds (base-costume.cpp,
								// _shadowMode == 3). Deshalb ist der Schatten im Original
								// durchscheinend: die Textur darunter bleibt sichtbar.
								// Die HD-Textur enthaelt dagegen einen festen Braunwert aus der
								// Extraktion. Statt diesen Braunwert zu zeigen oder den Schatten
								// ganz zu entfernen, wird der gemessene Grad der Abdunklung auf
								// den HD-Hintergrund angewendet. Damit bleibt der Schatten
								// transparent und traegt keine eigene Farbe.
								bool shadowApplied = false;
								// Issue 29: Auf der Alpha-0-Schattenflaeche einer Figur mit
								// ShadowMode 3 steht im 8-Bit-Paar ein dunkler Palettenindex
								// gegen den sauberen Hintergrund (foregroundBelow). Fehlt der
								// exakte Schattentabelleneintrag (shadowLevel < 0), bleibt dieser
								// 8-Bit-Rest im Layer-Modell bisher stehen. Stattdessen wird der
								// HD-Hintergrund mit dem Luma-Verhaeltnis von curP/cleanP
								// abgedunkelt; ohne dunkelbaren Wert wird er wiederhergestellt.
								// Die Hoehengrenze shadowMinY gilt nur dem Bodenschatten unter den
								// Fuessen; die restlichen Alpha-0-Schattenpunkte oberhalb davon
								// liefen sonst in den Layer-Zweig und wurden als fremder 8-Bit-
								// Vordergrund stehen gelassen (a0keep8 statt 0). Deshalb hier
								// ohne maskY-Grenze, weiter nur im Layer-Modell und bei
								// shadowMode 3.
								const bool a0Schatten = layerModel && a->_shadowMode == 3 &&
								                        foregroundBelow;
								if ((layerModel || !keinShadowBlend) && havePair && _shadowPalette &&
								    (maskY >= shadowMinY || a0Schatten) && curP != cleanP &&
								    (besitzer == (byte)ai || besitzer == (byte)255 || a0Schatten)) {
									int shadowLevel = -1;
									for (int lvl = 0; lvl < NUM_SHADOW_PALETTE; lvl++) {
										if (_shadowPalette[(lvl << 8) + cleanP] == curP) {
											shadowLevel = lvl;
											break;
										}
									}
									if (shadowLevel >= 0 || a0Schatten) {
										const byte *sc = _currentPalette + curP * 3;
										const byte *cc = _currentPalette + cleanP * 3;
										const int sl = 3 * sc[0] + 6 * sc[1] + sc[2];
										const int cl = 3 * cc[0] + 6 * cc[1] + cc[2];
										int sa = (cl > 0 && sl < cl) ? (cl - sl) * 255 / cl : 0;
										if (sa > 0) {
											if (sa > 255)
												sa = 255;
											// Nicht den schon in der Komposition stehenden 8-Bit-
											// Schatten weiter abdunkeln, sondern den HD-Hintergrund
											// mit demselben Grad verdunkeln. Damit ist die
											// Textur des HD-Bodens durch den Schatten sichtbar
											// und es bleibt kein Palettenbraun stehen.
											const int bgRX = MIN(maskX + camX, bgBreite - 1);
											const byte *bgPix = bgZeile + (size_t)bgRX * bgBpp;
											const uint32 k = 255 - sa;
											const uint8 dr = bgPix[0];
											const uint8 dg = bgPix[1];
											const uint8 db = bgPix[2];
											dstRow[ox] = ((dr * k) / 255)
											           | (((dg * k) / 255) << 8)
											           | (((db * k) / 255) << 16)
											           | (0xFFu << 24);
											if (setztMaske)
												maskDst[ox] = 1;
											spyA0Shadow++;
											step26_shadow++;
											shadowApplied = true;
										}
									}
								}
								if (shadowApplied) {
									// Schon als transparente Abdunklung gezeichnet.
									// Regel 2 (RENDER-RULES): Schatten dunkelt ab, malt nichts Eigenes.
								} else if (a0Schatten) {
									// Kein dunkelbarer Luma-Wert (sa == 0): den 8-Bit-Rest
									// nicht stehen lassen, sondern den HD-Hintergrund holen.
									const int bgRX = MIN(maskX + camX, bgBreite - 1);
									const byte *bgPix = bgZeile + (size_t)bgRX * bgBpp;
									dstRow[ox] = bgPix[0] | (bgPix[1] << 8) | (bgPix[2] << 16) | (0xFF << 24);
									if (setztMaske)
										maskDst[ox] = 1;
									spyA0Bg++;
								} else if (layerModel) {
									// M2-Regel an dieser einen Stelle: maske8 ist die
									// Clean-Differenz dieses Punktes, hdAlpha ist hier 0.
									// alpha = max(maske8, 0) = maske8. Die 8-Bit-Decke
									// gewinnt nur, wenn sie fremd ist (Besitzer != ai);
									// der eigene Rest ist dieselbe Figur und wird vom
									// HD-Kostuem abgeloest (HD-Hintergrund zurueck).
									// Damit sind HD_NO_A0RESTORE und HD_NO_RING ersetzt.
									const int maske8 = (havePair && curP != cleanP) ? 255 : 0;
									if (hdLayerAlpha(maske8, 0) == 255 && besitzer != (byte)ai) {
										spyA0Keep++;
									} else {
										const int bgRX = MIN(maskX + camX, bgBreite - 1);
										const byte *bgPix = bgZeile + (size_t)bgRX * bgBpp;
										dstRow[ox] = bgPix[0] | (bgPix[1] << 8) | (bgPix[2] << 16) | (0xFF << 24);
										if (setztMaske)
											maskDst[ox] = 1;
										spyA0Bg++;
									}
								} else if (!foregroundBelow) {
									// Nothing behind → restore HD background
									// Senkrecht gehoert der Kameraversatz ebenfalls dazu. Ohne ihn
									// wird der Ozean aus einer ganz anderen Zeile zurueckgeholt und
									// um das Boot herum erscheint ein Rechteck mit anderem Wasser.
									const int bgRX = MIN(maskX + camX, bgBreite - 1);
									const byte *bgPix = bgZeile + (size_t)bgRX * bgBpp;
									dstRow[ox] = bgPix[0] | (bgPix[1] << 8) | (bgPix[2] << 16) | (0xFF << 24);
									if (setztMaske)
										maskDst[ox] = 1;
									spyA0Bg++;
								} else {
									spyA0Keep++;
								}
							} else {
								spyA0Hd++;
							}
						}
					}
					// Die Maske wird jetzt nur dort gesetzt, wo das Kostuem wirklich
					// gezeichnet hat (oben in den beiden Alpha-Zweigen). Vorher war der
					// ganze Kasten des Kostuems geschuetzt. Ein grosses Kostuem hat damit
					// alles unter sich aus der 8-Bit-Nachzeichnung genommen, auch Figuren
					// ohne eigenes HD-Bild; in Raum 89 verschwand dadurch die Figur auf
					// dem Kamm. Wo das HD-Kostuem durchsichtig ist, holt der Zweig oben
					// (alpha == 0) weiterhin den HD-Hintergrund zurueck.
				}
			}

			const uint64 s26T3 = hdUsNow();
			s26LoopUs += s26T3 - s26T2;

			// Der 8-Bit-Rest derselben Figur ausserhalb der gedeckten Stellen wurde oben
			// Punkt fuer Punkt ueber die ganze Textur zurueckgeholt. Das geht in
			// 8-Bit-Aufloesung: nur wo die 8-Bit-Ebene wirklich Vordergrund dieses
			// Akteurs zeigt (hdActorMap, aus Schritt 2), wird der 4x4-Block aus dem
			// HD-Hintergrund wiederhergestellt. Dieselben Bedingungen wie im Zweig
			// alpha == 0 oben: nichts wiederherstellen, was hinter einer Maske steht
			// oder wo schon eine HD-Ebene liegt.
			// M2: rest8 ist die Regel auf Blockebene (eigene 8-Bit-Reste ohne
			// HD-Decke zurueck auf den HD-Hintergrund); HD_NO_REST8 wird mit
			// HD_LAYER_MODEL nicht abgefragt.
			if (haveSpans && (actorFlags.layerModel || !actorFlags.noRest8) && hdFg8Map && hdActorMap && _hdCleanValid && _hdBackgroundSurface.getPixels()) {
				const int y8a = MAX(0, blitY / scale);
				const int y8b = MIN(visH, (blitY + blitH + scale - 1) / scale);
				const int x8a = MAX(0, blitX / scale);
				const int x8b = MIN(visX, (blitX + blitW + scale - 1) / scale);
				s26RestFlaeche += (y8b - y8a) * (x8b - x8a);
				const int bgBpp2 = _hdBackgroundSurface.format.bytesPerPixel;
				const int bgW = (int)_hdBackgroundSurface.w, bgH = (int)_hdBackgroundSurface.h;
				for (int y8 = y8a; y8 < y8b; y8++) {
					const int hy0 = y8 * hdH / MAX(1, visH);
					const int hy1 = MIN(hdH, (y8 + 1) * hdH / MAX(1, visH));
					const int bgY0 = MIN(MAX(0, hy0 + camY), bgH - 1);
					const byte *maskRow8 = clipZ ? _gdi->getMaskBuffer(0, y8, clipZ) : nullptr;
					for (int x8 = x8a; x8 < x8b; x8++) {
						const int p8 = y8 * visW + x8;
						if (!hdFg8Map[p8] || hdActorMap[p8] != (byte)ai)
							continue;
						if (!_hdCleanValid[p8] || p8 >= _hdCleanValidSize)
							continue;
						if (maskRow8 && (maskRow8[stripBase + (x8 >> 3)] & revBitMask(x8 & 7)))
							continue;
						const int hx0 = x8 * hdW / MAX(1, visW);
						const int hx1 = MIN(hdW, (x8 + 1) * hdW / MAX(1, visW));
						const int bgX0 = MIN(hx0 + camX, MAX(0, bgW - (hx1 - hx0)));
						for (int hy = hy0; hy < hy1; hy++) {
							const int by = MIN(bgY0 + (hy - hy0), bgH - 1);
							const byte *brow = (const byte *)_hdBackgroundSurface.getBasePtr(bgX0, by);
							uint32 *dstRow8 = (uint32 *)_hdComposite.getBasePtr(0, hy);
							const int maskOff = hy * hdW;
							for (int hx = hx0; hx < hx1; hx++) {
								if (hdAlphaMask[maskOff + hx])
									continue;
								const byte *b = brow + (size_t)(hx - hx0) * bgBpp2;
								dstRow8[hx] = b[0] | (b[1] << 8) | (b[2] << 16) | (0xFFu << 24);
								hdAlphaMask[maskOff + hx] = 1;
								step26_rest8++;
							}
						}
					}
				}
			}

			const uint64 s26T4 = hdUsNow();
			s26Rest8Us += s26T4 - s26T3;
			s26Eintraege++;
			s26PxSum += step26_px - s26PxVorher;
			s26Zeilen += blitH;

			if (alphaSpy) {
				// Nur Eintraege mit durchsichtigen Bildpunkten protokollieren, sonst
				// laeuft die Datei voll. Grenze 400 Zeilen je Lauf reicht fuer Raum 44.
				static int spyZeilen = 0;
				if (spyA0 > 0 && spyZeilen < 400) {
					spyZeilen++;
					hdPrintf("ALPHASPY ai=%d akos=%d cel=%d schatten=%d blit=%dx%d@%d,%d a0=%d a0bg=%d a0keep8=%d a0hd=%d a0schatten=%d opak=%d halb=%d",
					         ai, (int)a->_costume, cel, (int)a->_shadowMode, blitW, blitH, blitX, blitY,
					         spyA0, spyA0Bg, spyA0Keep, spyA0Hd, spyA0Shadow, spyOpak, spyHalb);
				}
			}

			if (actorFlags.spy && (geclippt > 0 || spyAltSichtbar > 0 || spyAltVerdeckt > 0)) {
				if (maskSpy)
					hdPrintf("CLIP kostuem ai=%d akos=%d cel=%d z=%d geclippt=%d von %d sil8=%d alt_sichtbar=%d alt_verdeckt=%d",
					         ai, (int)a->_costume, cel, (int)clipZ, geclippt, blitW * blitH,
					         geclippt8, spyAltSichtbar, spyAltVerdeckt);
				else
					hdPrintf("CLIP kostuem ai=%d akos=%d cel=%d z=%d geclippt=%d von %d sil8=%d",
					         ai, (int)a->_costume, cel, (int)clipZ, geclippt, blitW * blitH,
					         geclippt8);
			}
			step26_clipped += geclippt;

			if (hdCostumeOwn) hdCostumeScratch.free();
		}
	};
	drawCostumeEntries(false);
		if (_hdFrameCount % 30 == 0)
			hdPrintf("step2.6 costumes: loaded=%d skipped=%d (noCostume=%d noCel=%d noHdCostume=%d loadFail=%d) maskiert=%d saum=%d randdeckend=%d randhalb=%d px=%d rest8=%d schatten=%d", step26_loaded, step26_skipped, step26_noCostume, step26_noCel, step26_noHdCostume, step26_loadFail, step26_clipped, step26_ring, step26_randOpak, step26_randHalb, step26_px, step26_rest8, step26_shadow);

		// ── HD Debug Overlay ──────────────────────────────────────
		// Visualizes costume entry positioning on screen.
		// Gated behind 'hd_debug_overlay' config (set it like 'hd_trace').
		if (_hdFrameCount % 30 == 0) {
			int s26H = 0, s26D = 0;
			HdCostumeManager::hdCostumeStats(s26H, s26D);
			hdPrintf("hdperf: kostuempfad je Eintrag laden=%llu vorbereiten=%llu punkte=%llu rest8=%llu us",
			         (unsigned long long)(s26LoadUs / (uint64)MAX(1, s26Eintraege)),
			         (unsigned long long)(s26PrepUs / (uint64)MAX(1, s26Eintraege)),
			         (unsigned long long)(s26LoopUs / (uint64)MAX(1, s26Eintraege)),
			         (unsigned long long)(s26Rest8Us / (uint64)MAX(1, s26Eintraege)));
			hdPrintf("hdperf: kostuempfad %d Eintraege, %d Punkte, %d Zeilen, rest8-Flaeche=%d, gesamt %llu ms, dies Bild Treffer %d Dekodes %d",
			         s26Eintraege, s26PxSum, s26Zeilen, s26RestFlaeche,
			         (unsigned long long)((s26LoadUs + s26PrepUs + s26LoopUs + s26Rest8Us) / 1000),
			         s26H - s26HitStart, s26D - s26DekStart);
		}
		if (ConfMan.getBool("hd_debug_overlay", _targetName)) {
			auto drawRect = [&](int x, int y, int w, int h, uint32 color) {
				int l = MAX(0, x), t = MAX(0, y);
				int r = MIN(hdW - 1, x + w), b = MIN(hdH - 1, y + h);
				for (int px = l; px <= r; px++) {
					*((uint32*)_hdComposite.getBasePtr(px, t)) = color;
					*((uint32*)_hdComposite.getBasePtr(px, b)) = color;
				}
				for (int py = t + 1; py < b; py++) {
					*((uint32*)_hdComposite.getBasePtr(l, py)) = color;
					*((uint32*)_hdComposite.getBasePtr(r, py)) = color;
				}
			};
			auto drawLabel = [&](int x, int y, const char *text) {
				int lx = MAX(0, x), ly = MAX(0, y);
				int len = (int)strlen(text);
				for (int dy = 0; dy < 7 && ly + dy < hdH; dy++)
					for (int dx = 0; dx < len * 6 && lx + dx < hdW; dx++)
						*((uint32*)_hdComposite.getBasePtr(lx + dx, ly + dy)) = 0xFFFFFFFF;
			};
			// Summary
			char sum[128];
			snprintf(sum, sizeof(sum), "HD STEP2.6 F%d actors=%d/%d entries=%d", _hdFrameCount, _numActors, numEntries, numEntries);
			drawLabel(8, 8, sum);
			// Per-entry overlay
			for (int ei = 0; ei < numEntries; ei++) {
				Actor *ea = entries[ei].actor;
				int64 hdEX = (int64)(ea->getPos().x + entries[ei].drawX) * hdW / MAX(1, visW);
			if (actorFlags.spy) {
				// Doppel-Asset-Diagnose: 8-Bit-Position, Versatz und HD-Zielposition nebeneinander.
				FILE *pf = fopen("/opt/data/projects/comi-hd/work/dumps/hd_place.log", "a");
				if (pf) {
					fprintf(pf, "PLACE ai=%d akos=%d cel=%d pos=%d,%d sdLeft=%d draw=%d,%d hdX=%d hdW=%d visW=%d\n",
					        entries[ei].ai, (int)ea->_costume, entries[ei].cel,
					        ea->getPos().x, ea->getPos().y, sdLeft,
					        entries[ei].drawX, entries[ei].drawY, (int)hdEX, hdW, visW);
					fclose(pf);
				}
			}
				int64 hdEY = (int64)(ea->getPos().y - ea->getElevation() + entries[ei].drawY) * hdH / MAX(1, visH);
				bool isComplete = (entries[ei].drawX == ea->_hdRelX);
				uint32 boxCol = isComplete ? 0x00FF00FF : 0x00FFFF80;
				drawRect((int)hdEX, (int)hdEY, 6, 6, boxCol);
				char label[64];
				snprintf(label, sizeof(label), "A%d C%d F%d %s",
					ea->_number, ea->_costume, entries[ei].cel, isComplete ? "C" : "I");
				drawLabel((int)hdEX + 8, (int)hdEY, label);
			}
		}
	uint32 hd26T = g_system->getMillis() - hd26T0;
	// Build actor bounding box mask (P2: static buffer, no calloc per frame)
	// Issue #36: auch nach 2.6c fuer die Rueckholung des 8-Bit-Textes nutzen.
	const int bboxMaskSize = visW * visH;
	static byte *actorBBoxMask = nullptr;
	static int actorBBoxMaskSize = 0;
	if (!actorBBoxMask || actorBBoxMaskSize < bboxMaskSize) {
		actorBBoxMask = (byte *)realloc(actorBBoxMask, bboxMaskSize);
		actorBBoxMaskSize = bboxMaskSize;
	}
	memset(actorBBoxMask, 0, bboxMaskSize);
	for (int ai = 0; ai < _numActors; ai++) {
		Actor *a = _actors[ai];
		if (!a || a->_costume == 0 || !a->_visible)
			continue;
		// Nur Figuren schuetzen, deren HD-Kostuem auch gezeichnet wurde. Sonst bleibt
		// der Bereich leer: die 8-Bit-Fassung wird hier ausgelassen und das HD-Bild fehlt.
		if (!hdActorDrawn[ai & 0xFF])
			continue;
		Common::Point pos = a->getPos();
		int actX = pos.x - a->_width / 2 - 40;
		int actY = a->_top - 40;
		int actH = (a->_bottom - a->_top) + 80;
		int actW = a->_width + 80;
		if (actH <= 0) actH = a->_width;
		int startX = MAX(0, actX);
		int startY = MAX(0, actY);
		int endX = MIN(visW, actX + actW);
		int endY = MIN(visH, actY + actH);
		for (int y = startY; y < endY; y++)
			for (int x = startX; x < endX; x++)
				actorBBoxMask[y * visW + x] = 1;
	}
	// Step 2.6b: Re-overlay 8-bit UI on top of HD costumes. [OPTIMIZED]
	// Instead of scanning all 4.8M HD pixels, iterate 8-bit pixels (302K)
	// Only pixels that differ from the clean background are processed.
	// For each dirty 8-bit pixel, fill the corresponding 4x4 HD block.
	// This is 16x fewer outer loop iterations + pre-computed palette lookup.
	if (_hdCleanBackground.getPixels() && _hdCleanValid && hdAlphaMask) {
		uint32 hd26bT0 = g_system->getMillis();
		static uint32 hd26bSum = 0, hd26bMax = 0;
		static int hd26bN = 0;
		int step26b_count = 0;

		// Pre-compute palette lookup table (8-bit index → 32-bit RGBA)
		uint32 palLookup[256];
		for (int pi = 0; pi < 256; pi++) {
			palLookup[pi] = _currentPalette[pi * 3 + 0]
				| (_currentPalette[pi * 3 + 1] << 8)
				| (_currentPalette[pi * 3 + 2] << 16)
				| (0xFF << 24);
		}

		// M3: UI (40) ueber HD_OBJEKTE (30): die hdAlphaMask-Ausnahme
		// unten faellt, der 8-Bit-Diff stempelt auch ueber HD-Objekte/
		// -Kostueme. Der Actor-BBox-Schutz bleibt, der eigene
		// 8-Bit-Rest malt nicht ueber das eigene HD-Kostuem.
		// Einmal je Bild gelesen (Cel-Flags), nie je Pixel.
		const bool hdUiOverHd26b = actorFlags.uiOverHd;

		// Iterate 8-bit pixels instead of HD pixels — 16x fewer iterations
		for (int sy = 0; sy < visH; sy++) {
			// Pre-compute HD Y range for this 8-bit row
			int dy_start = sy * hdH / visH;
			int dy_end = (sy + 1) * hdH / visH;
			if (dy_end > hdH) dy_end = hdH;

			const uint8 *srcRow = (const uint8 *)vs->getBasePtr(sdX, sy + sdTop);
			const uint8 *cleanRow = (const uint8 *)_hdCleanBackground.getBasePtr(0, sy);
			// Schnellpfad: ganze Zeile unveraendert gegenueber der sauberen Vorlage.
			// Bei Gleichheit wuerde die Schleife unten fuer kein Pixel schreiben
			// (auch nicht bei ungueltigen Reinpositions, dort wird ebenfalls nur
			// uebersprungen). Nur abweichende Zeilen werden pixelweise geprueft.
			if (memcmp(srcRow, cleanRow, visX) == 0)
				continue;
			for (int sx = 0; sx < visX; sx++) {
				int mpos = sy * visW + sx;

				// Skip if clean background not captured for this pixel
				if (mpos >= _hdCleanValidSize || !_hdCleanValid[mpos])
					continue;

				// Read 8-bit pixel value
				uint8 curPix = srcRow[sx];

				// Check if pixel differs from clean background
				uint8 cleanPix = cleanRow[sx];
				if (curPix == cleanPix)
					continue;

				// Skip if inside any actor bounding box
				if (actorBBoxMask[mpos])
					continue;

				// Pre-compute HD X range for this 8-bit column
				int dx_start = sx * hdW / visW;
				int dx_end = (sx + 1) * hdW / visW;
				if (dx_end > hdW) dx_end = hdW;

				// Look up 32-bit RGBA from pre-computed palette table
				uint32 rgba = palLookup[curPix];

				// Fill HD block (scaled pixels)
				// Skip HD pixels protected by alpha mask (HD costume/object)
				bool wroteAny = false;
				for (int dy = dy_start; dy < dy_end; dy++) {
					uint32 *dstRow = (uint32 *)_hdComposite.getBasePtr(dx_start, dy);
					int maskOff = dy * hdW;
					for (int dx = dx_start; dx < dx_end; dx++) {
						if (hdAlphaMask[maskOff + dx] && !hdUiOverHd26b)
							continue;
						dstRow[dx - dx_start] = rgba;
						wroteAny = true;
					}
				}
				if (wroteAny)
					step26b_count++;
			}
		}

		uint32 hd26bDt = g_system->getMillis() - hd26bT0;
		hd26bSum += hd26bDt; hd26bN++;
		if (hd26bDt > hd26bMax) hd26bMax = hd26bDt;
		if (_hdFrameCount % 30 == 0) {
			hdPrintf("step2.6b ui-overlay: pixels=%d (optimized: 8-bit scan) zeit %u ms im Schnitt, max %u ms (%d Bilder)", step26b_count, hd26bSum / hd26bN, hd26bMax, hd26bN);
			hd26bSum = 0; hd26bMax = 0; hd26bN = 0;
		}
	}
	// Issue #37: Inventarbrett als HD-Ebene nach Raumobjekten, Kostuemen und
	// 8-Bit-UI. Damit liegt es deckend ueber dem Raum (auch in Sprunglaeufen,
	// in denen die 8-Bit-Erkennung das Brett als geschlossen ansah) und kann
	// nicht mehr von einem spaeter gezeichneten HD-Raumobjekt uebermalt werden.
	// Issue #52c: Das deferred Brett nur zeichnen, wenn das 8-Bit-Brett in
	// diesem Bild wirklich in der Blast-Queue lag (dort gezeichnet wurde).
	if (hdInvBoardDeferred && hdInvBoardSurf && hdInvBoardInBlast) {
		hdInvBoardDrawn = true;
		if (hdDbg(kHdDbgTraceInvBoard))
			hdPrintf("INVBOARD overlay deferred=1 surf=%dx%d pos=(%d,%d) room=%d frame=%d",
			         (int)hdInvBoardSurf->w, (int)hdInvBoardSurf->h, hdInvBoardX, hdInvBoardY,
			         _currentRoom, (int)_hdFrameCount);
		const int bw = MIN<int>((int)hdInvBoardSurf->w, (int)hdW - hdInvBoardX);
		const int bh = MIN<int>((int)hdInvBoardSurf->h, (int)hdH - hdInvBoardY);
		const int bx0 = MAX<int>(0, hdInvBoardX), by0 = MAX<int>(0, hdInvBoardY);
		const int bx1 = MIN<int>((int)hdW, hdInvBoardX + bw);
		const int by1 = MIN<int>((int)hdH, hdInvBoardY + bh);
		int drawn = 0;
		for (int my = by0; my < by1; my++) {
			const uint32 *srcRow = (const uint32 *)hdInvBoardSurf->getBasePtr(hdInvBoardX >= 0 ? 0 : -hdInvBoardX, my - hdInvBoardY);
			uint32 *dstRow = (uint32 *)_hdComposite.getBasePtr(0, my);
			for (int mx = bx0; mx < bx1; mx++) {
				const uint32 pix = srcRow[mx - hdInvBoardX];
				if (((pix >> 24) & 0xFF) >= 128) {
					dstRow[mx] = pix;
					drawn++;
				} else if (_hdBackgroundSurface.getPixels()) {
					// Issue #61: Der Rand des Bretts ist im HD-Asset durchsichtig und
					// soll den Raum zeigen. Step 2 hatte dort bereits die 8-Bit-Ebene
					// (hochskaliert) eingetragen; 2.6c deckt nur Alpha >= 128 ab und
					// liess sie stehen. Deshalb hier den HD-Hintergrund aus demselben
					// Ausschnitt wie in Step 1 einsetzen -- aber nur, wo noch der
					// 8-Bit-Wert steht. Ein bereits gezeichnetes HD-Objekt oder -Kostuem
					// hat eine andere Farbe und bleibt dadurch erhalten.
					const int sx8 = MIN(visX - 1, mx * visW / MAX(1, hdW));
					const int sy8 = MIN(visH - 1, my * visH / MAX(1, hdH));
					if (sx8 >= 0 && sy8 >= 0) {
						const uint8 curIdx = *(const uint8 *)vs->getBasePtr(sdX + sx8, sy8 + sdTop);
						const uint32 acht = (uint32)_currentPalette[curIdx * 3]
						                  | ((uint32)_currentPalette[curIdx * 3 + 1] << 8)
						                  | ((uint32)_currentPalette[curIdx * 3 + 2] << 16) | 0xFF000000u;
						if (dstRow[mx] == acht) {
							const int bgx = srcBgX + mx, bgy = srcBgY + my;
							if (bgx >= 0 && bgy >= 0 && bgx < _hdBackgroundSurface.w && bgy < _hdBackgroundSurface.h) {
								const byte *bp = (const byte *)_hdBackgroundSurface.getBasePtr(bgx, bgy);
								if (bgBpp == 4) {
									dstRow[mx] = *(const uint32 *)bp;
								} else {
									dstRow[mx] = (uint32)bp[0] | ((uint32)bp[1] << 8) | ((uint32)bp[2] << 16) | 0xFF000000u;
								}
								drawn++;
							}
						}
					}
				}
			}
		}
		_hdInventoryOpen = true;
		if (_hdFrameCount % 30 == 0)
			hdPrintf("step2.6c inv-board: deferred=1 pos=(%d,%d) surf=%dx%d drawn=%d",
			         hdInvBoardX, hdInvBoardY, (int)hdInvBoardSurf->w, (int)hdInvBoardSurf->h, drawn);
		// Issue #53u: Die in 2.5b gezeichneten Inventaritems lagen unter dem
		// Brett. Jetzt, nach dem Brett, dieselben Rechtecke erneut deckend
		// schreiben. Nur deckende Texelpixel (Alpha >= 128), wie in 2.5b.
		if (!hdInvItemDraws.empty()) {
			int step26dDrawn = 0;
			for (uint di = 0; di < hdInvItemDraws.size(); di++) {
				const HdInvItemDrawRect &d = hdInvItemDraws[di];
				const int oy0 = MAX<int>(0, d.y), oy1 = MIN<int>(hdH, d.y + d.h);
				const int ox0 = MAX<int>(0, d.x), ox1 = MIN<int>(hdW, d.x + d.w);
				for (int my = oy0; my < oy1; my++) {
					const uint32 *srcRow = (const uint32 *)d.surf->getBasePtr(ox0 - d.x, my - d.y);
					uint32 *dstRow = (uint32 *)_hdComposite.getBasePtr(0, my);
					for (int mx = ox0; mx < ox1; mx++) {
						const uint32 pix = srcRow[mx - ox0];
						if (((pix >> 24) & 0xFF) >= 128) {
							dstRow[mx] = pix;
							step26dDrawn++;
						}
					}
				}
			}
			if (_hdFrameCount % 30 == 0)
				hdPrintf("step2.6d inv-items-over-board: items=%d drawn=%d",
				         (int)hdInvItemDraws.size(), step26dDrawn);
		}
		hdInvBoardDeferred = false;
	}
	// Step 2.6e (Issue #65f, M3: nur bei UI 40 ueber HD_OBJEKTE 30):
	// Replay the open original
	// GUI over the HD composite after steps 2.5/2.6/2.6b, without the
	// hdAlphaMask exception of step 2.6b (gfx.cpp:5099), which is what let
	// the HD cannon cover the menu/quit prompt in #65e. Rectangles are the
	// ones the engine itself drew into the VirtScreen:
	// - main menu: GUI_CTRL_OUTER_BOX from setUpMainMenuControls
	//   (v6 setup inherited by v8, gfx_gui.cpp:3928ff; rect stored by
	//   setUpInternalGUIControl, gfx_gui.cpp:683ff)
	// - quit prompt: main box from queryQuit (gfx_gui.cpp:951-969:
	//   anchor 320-boxWidth/2,190 to boxWidth/2+319, effY 280 from y=-90),
	//   boxWidth recomputed with the same formula/charset as there.
	// Source mapping and scaling are exactly step 2's: viewport pixel
	// (sx,sy) is read from vs->getBasePtr(sdX+sx, sy+sdTop) and fills
	// [sx*hdW/visW,(sx+1)*hdW/visW) x [sy*hdH/visH,(sy+1)*hdH/visH).
	// Runs before step 2.7 fonts and the step 2.9 cursor, so those stay
	// on top. Ohne Layer-Modell laeuft dieser Block nie.
	if (actorFlags.uiOverHd && (_mainMenuIsActive || _comiQuitMenuIsOpen) && _hdComposite.getPixels()) {
		struct HdGuiRect { int x0, y0, x1, y1; };
		HdGuiRect guiRects[2];
		int guiRectCount = 0;
		if (_mainMenuIsActive) {
			const InternalGUIControl &outer = _internalGUIControls[GUI_CTRL_OUTER_BOX];
			if (outer.relativeCenterX != -1) {
				guiRects[guiRectCount++] = {outer.relativeCenterX, outer.relativeCenterY, outer.xPos, outer.yPos};
			}
		}
		if (_comiQuitMenuIsOpen) {
			char msgLabelPtr[512];
			convertMessageToString((const byte *)getGUIString(gsQuitPrompt), (byte *)msgLabelPtr, sizeof(msgLabelPtr));
			int oldId = _charset->getCurID();
			_charset->setCurID(1);
			int boxWidth = ((getGUIStringWidth(msgLabelPtr) + 32) & 0xFFF0) + 8;
			if (boxWidth <= 400)
				boxWidth = 400;
			if (oldId)
				_charset->setCurID(oldId);
			guiRects[guiRectCount++] = {_screenWidth / 2 - boxWidth / 2, 190,
			                            _screenWidth / 2 - 1 + boxWidth / 2, 280};
		}
		uint32 palGui[256];
		for (int pi = 0; pi < 256; pi++) {
			palGui[pi] = _currentPalette[pi * 3 + 0]
				| (_currentPalette[pi * 3 + 1] << 8)
				| (_currentPalette[pi * 3 + 2] << 16)
				| (0xFF << 24);
		}
		const int compStrideGui = _hdComposite.pitch / 4;
		uint32 *compBaseGui = (uint32 *)_hdComposite.getPixels();
		int guiPixels = 0;
		for (int ri = 0; ri < guiRectCount; ri++) {
			const int rx0 = MAX(0, guiRects[ri].x0), rx1 = MIN(guiRects[ri].x1, visX - 1);
			const int ry0 = MAX(0, guiRects[ri].y0), ry1 = MIN(guiRects[ri].y1, MIN(visH - 1, (int)vs->h - 1 - sdTop));
			for (int sy = ry0; sy <= ry1; sy++) {
				const int hdY0 = (int)((int64)sy * hdH / visH), hdY1 = (int)((int64)(sy + 1) * hdH / visH);
				const uint8 *srcRow = (const uint8 *)vs->getBasePtr(sdX, sy + sdTop);
				for (int sx = rx0; sx <= rx1; sx++) {
					const uint8 curPix = srcRow[sx];
					if (curPix == 255)
						continue;	// step 2 transparent sentinel
					const int hdX0 = (int)((int64)sx * hdW / visW), hdX1 = (int)((int64)(sx + 1) * hdW / visW);
					const uint32 color = palGui[curPix];
					for (int dy = hdY0; dy < hdY1; dy++) {
						uint32 *dst = compBaseGui + hdX0 + dy * compStrideGui;
						for (int dx = hdX0; dx < hdX1; dx++)
							dst[dx - hdX0] = color;
					}
					guiPixels++;
				}
			}
		}
		if (_hdFrameCount % 30 == 0) {
			hdPrintf("step2.6e gui-over-hd: rects=%d menu=%d prompt=%d pixels=%d firstRect=(%d,%d)-(%d,%d)",
			         guiRectCount, _mainMenuIsActive ? 1 : 0, _comiQuitMenuIsOpen ? 1 : 0, guiPixels,
			         guiRectCount > 0 ? guiRects[0].x0 : -1, guiRectCount > 0 ? guiRects[0].y0 : -1,
			         guiRectCount > 0 ? guiRects[0].x1 : -1, guiRectCount > 0 ? guiRects[0].y1 : -1);
		}
	}
	// Verb-Coin nach dem HD-Inventarbrett (Spiegel von processUpperActors).
	drawCostumeEntries(true);
	// Issue #36: 8-Bit-Vordergrund (Hover-SAY bei hdfontoff) ueber dem
	// verzoegerten HD-Inventarbrett (2.6c) wieder herstellen. Der Vergleich
	// gegen die Aufnahme unmittelbar vor drawBlastTexts() liefert nur die
	// Pixel, die drawBlastTexts seitdem in den 8-Bit-Hauptpuffer geschrieben
	// hat, also den Text und nicht das 8-Bit-Brett (das schon in der Aufnahme
	// liegt). Die hdAlphaMask-Ausnahme entspricht Schritt 2.6b, damit die
	// Voreinstellung "8-Bit-UI unter HD-Objekten/Kostuemen" erhalten bleibt.
	// Nur im Brettkasten anwenden, ausserhalb hat 2.6c nichts verdeckt.
	if (hdInvBoardDrawn && hdPreBlastTextValid && hdPreBlastTextPixels && hdInvBoardSurf) {
		const int bw = MIN<int>((int)hdInvBoardSurf->w, (int)hdW - hdInvBoardX);
		const int bh = MIN<int>((int)hdInvBoardSurf->h, (int)hdH - hdInvBoardY);
		const int bx0 = MAX<int>(0, hdInvBoardX), by0 = MAX<int>(0, hdInvBoardY);
		const int bx1 = MIN<int>((int)hdW, hdInvBoardX + bw);
		const int by1 = MIN<int>((int)hdH, hdInvBoardY + bh);
		uint32 palUi[256];
		for (int pi = 0; pi < 256; pi++) {
			palUi[pi] = (uint32)_currentPalette[pi * 3 + 0]
			          | ((uint32)_currentPalette[pi * 3 + 1] << 8)
			          | ((uint32)_currentPalette[pi * 3 + 2] << 16)
			          | (0xFFu << 24);
		}
		const bool uiOverHd = actorFlags.uiOverHd;
		int restored = 0;
		for (int my = by0; my < by1; my++) {
			const int sy8 = my / scale;
			if (sy8 < 0 || sy8 >= visH)
				continue;
			const int vsY = sy8 + sdTop;
			if (vsY < 0 || vsY >= hdPreBlastTextH || vsY >= (int)vs->h)
				continue;
			const uint8 *srcRow = (const uint8 *)vs->getBasePtr(sdX, vsY);
			const uint8 *snapRow = hdPreBlastTextPixels + (size_t)vsY * hdPreBlastTextPitch;
			uint32 *dstRow = (uint32 *)_hdComposite.getBasePtr(0, my);
			const int boardY = my - hdInvBoardY;
			const uint32 *boardRow = (boardY >= 0 && boardY < (int)hdInvBoardSurf->h)
			                       ? (const uint32 *)hdInvBoardSurf->getBasePtr(0, boardY) : nullptr;
			for (int mx = bx0; mx < bx1; mx++) {
				const int sx8 = mx / scale;
				if (sx8 < 0 || sx8 >= visX)
					continue;
				const int vsX = sdX + sx8;
				if (vsX < 0 || vsX >= hdPreBlastTextW)
					continue;
				if (srcRow[sx8] == snapRow[vsX])
					continue;
				const int mpos = sy8 * visW + sx8;
				if (!_hdCleanValid || !_hdCleanBackground.getPixels() || mpos >= _hdCleanValidSize || !_hdCleanValid[mpos])
					continue;
				if (actorBBoxMask && actorBBoxMask[mpos])
					continue;
				const int boardX = mx - hdInvBoardX;
				const bool boardDeckend = boardRow && boardX >= 0 && boardX < (int)hdInvBoardSurf->w &&
				                          (((boardRow[boardX] >> 24) & 0xFF) >= 128);
				if (hdAlphaMask && hdAlphaMask[my * hdW + mx] && !uiOverHd && !boardDeckend)
					continue;
				dstRow[mx] = palUi[srcRow[sx8]];
				restored++;
			}
		}
		if (_hdFrameCount % 30 == 0)
			hdPrintf("step2.6g inv-board-blast-text: restored=%d rect=(%d,%d)-(%d,%d)",
			         restored, bx0, by0, bx1, by1);
	}
	// Alpha mask persists across frames (pool-reuse in _hdAlphaMask)

	// Step 2.7: Render HD font characters recorded during 8-bit drawing
	int step27_drawn = 0;
	if (_hdFontManager && _hdFontManager->isEnabled() && _hdFontGlyphs > 0) {
		for (Common::List<HdFontChar>::iterator fi = _hdFontChars.begin(); fi != _hdFontChars.end(); ++fi) {
			int hdX = fi->x * hdW / MAX(1, visW);
			int hdY = fi->y * hdH / MAX(1, visH);
			// (fi->x is already viewport based: the composite is the HD viewport,
			// so no camera offset is needed here.)
			// Tint the HD glyph with the game text color (palette index)
			byte tR = 255, tG = 255, tB = 255;
			if (fi->col >= 0 && fi->col < 256) {
				tR = _currentPalette[fi->col * 3 + 0];
				tG = _currentPalette[fi->col * 3 + 1];
				tB = _currentPalette[fi->col * 3 + 2];
			}
			// Issue #36: The font hook counts every glyph it really drew in this
			// frame (_hdFontGlyphs) and stamps it with _hdFrameCount. Trust that
			// record instead of probing the 8-bit buffer: the Nut hook skips the
			// 8-bit draw, so the old hatText probe always saw a clean background
			// and discarded the HD glyph. Stale entries from an earlier frame
			// (e.g. a former title text) are rejected by the frame stamp.
			if (fi->frame != _hdFrameCount)
				continue;

			if (_hdFontManager->drawChar(fi->fontSlot, fi->chr, _hdComposite, hdX, hdY, tR, tG, tB))
				step27_drawn++;
		}
		if (_hdFrameCount % 30 == 0)
			hdPrintf("step2.7 fonts: chars=%d glyphs=%d drawn=%d fontMgr=%d",
				(int)_hdFontChars.size(), _hdFontGlyphs, step27_drawn, _hdFontManager->isEnabled());
		_hdFontChars.clear();
		_hdFontGlyphs = 0;
	}

	if (hdDumpNow())
		hdDumpStep(&_hdComposite, "4_kostueme");
	// Step 2.8: Composite HD verb overlay (e.g. inventory background panel).
	// Step 2.8: Composite HD verb overlay (e.g. inventory background panel).
	// Full-screen verb textures are stored in _hdVerbSurface by drawVerbBitmap
	// and composited here directly in HD to avoid HD→SD→HD quality loss.
	if (_hdVerbSurfaceValid && _hdVerbSurface.getPixels()) {
		int overlayW = MIN((int)_hdVerbSurface.w, hdW);
		int overlayH = MIN((int)_hdVerbSurface.h, hdH);
		hdPrintf("step2.8 verb-overlay: size=%dx%d hdCanvas=%dx%d valid=%d",
			overlayW, overlayH, hdW, hdH, _hdVerbSurfaceValid);
		for (int oy = 0; oy < overlayH; oy++) {
			uint32 *srcRow = (uint32 *)_hdVerbSurface.getBasePtr(0, oy);
			uint32 *dstRow = (uint32 *)_hdComposite.getBasePtr(0, oy);
			for (int ox = 0; ox < overlayW; ox++) {
				uint32 pix = srcRow[ox];
				uint8 alpha = (pix >> 24) & 0xFF;
				if (alpha >= 128)
					dstRow[ox] = pix;
			}
		}
	}
	// Step 2.8b: Composite HD inventory item icons at verb positions.
	// Inventory items are drawn by drawVerbBitmap but no longer scaled HD→SD.
	// Instead, the original SD verb images show in the 8-bit composite, and we
	// overlay the HD versions here at the correct HD positions.
	{
		int step28b_drawn = 0;
		for (int vi = 0; vi < _numVerbs; vi++) {
			VerbSlot *vst = &_verbs[vi];
			if (!vst->hd_obj_nr || vst->hd_obj_nr == 114) // skip bg (handled by 2.8)
				continue;
			int hdRoom = vst->hd_room;
			// Try current room first, then fall back to alternate room
			if (!_hdObjectManager->hasObject(vst->hd_obj_nr, hdRoom, 0)) {
				int altRoom = _hdObjectManager->findObjectRoom(vst->hd_obj_nr);
				if (altRoom < 0 || !_hdObjectManager->hasObject(vst->hd_obj_nr, altRoom, 0))
					continue;
				hdRoom = altRoom;
			}
			const Graphics::Surface *hdItemSurfPtr = _hdObjectManager->getObjectSurface(vst->hd_obj_nr, hdRoom, 0);
			if (!hdItemSurfPtr)
				continue;
			// Scale verb SD position to HD
			int64 hdX = (int64)vst->curRect.left * hdW / MAX(1, visW);
			int64 hdY = (int64)vst->curRect.top * hdH / MAX(1, visH);
			int maxW = MIN<int>(hdItemSurfPtr->w, (int)(hdW - hdX));
			int maxH = MIN<int>(hdItemSurfPtr->h, (int)(hdH - hdY));
			for (int oy = 0; oy < maxH; oy++) {
				uint32 *srcRow = (uint32 *)hdItemSurfPtr->getBasePtr(0, oy);
				uint32 *dstRow = (uint32 *)_hdComposite.getBasePtr((int)hdX, (int)hdY + oy);
				for (int ox = 0; ox < maxW; ox++) {
					uint32 pix = srcRow[ox];
					if ((pix >> 24) >= 128)
						dstRow[ox] = pix;
				}
			}
			
			step28b_drawn++;
		}
		if (_hdFrameCount % 30 == 0 && step28b_drawn > 0)
			hdPrintf("step2.8b verb-items: drawn=%d", step28b_drawn);
	}

	// Step 2.9: (reserved)

	// drawVerbBitmap may have set it before the background was ready, or it may
	// have been set in a previous frame when the inventory was closed.
	if (_hdVerbSurfaceValid) {
		_hdVerbSurface.free();
		_hdVerbSurfaceValid = false;
	}
	// Reset verb draw counter — will be incremented again next frame if
	// drawVerbBitmap is called (indicating the verb menu is active).
	_hdVerbDrawCount = 0;
	// Step 2.9: HD cursor overlay — render drag item at mouse position
	// When an inventory item is dragged (setCursorFromImg fired with obj_nr > 105),
	// render its HD texture at the cursor position with hotspot offset.
	// MUST be last rendering step (before copy to screen) to appear on top of everything.
	// M4 (Gruppe 4): Kein Mess-Eingriff mehr in die Cursor-Objektwahl.
	// Es gilt fest: ist kein HD-Cursorobjekt gesetzt, wird unten die
	// CursorMan-Flaeche gezeichnet; ist eines gesetzt (Spiel/Skript), das
	// HD-Objekt. Halten des letzten Objekts, Erzwingen eines Objekts und
	// Erzwingen der SD-Flaeche waren Messschalter mit Default aus.
	// Ladecursor beenden, sobald der HD-Hintergrund des Raums steht. Die Sanduhr (257) gehoert
	// in die Ladezeit; bleibt sie danach stehen, liegt sie ueber der fertigen Szene (Issue #35).
	if (_hdCursorObject == 257 && _hdCurrentRoom == _currentRoom && _hdBackgroundSurface.getPixels()) {
		hdPrintf("CURSOR_HD_LOADENDE obj=257 room=%d", _currentRoom);
		_hdCursorObject = 0;
		_hdCursorRoom = 0;
	}

	// Der Backend-Cursor wird vor dieser Komposition in die Bildflaeche gemalt und hier
	// ueberschrieben. Deshalb wird er hier mitgezeichnet; sonst fehlt er im fertigen Bild
	// oder bleibt als Rest der vorigen Szene stehen (Issue #35).
	if (_hdCursorObject == 0 && _hdComposite.getPixels())
		hdDrawCursorInto(&_hdComposite, _hdScale, _mouse.x, _mouse.y, _currentPalette);

	// Vor dem Blanken pruefen, ob es fuer das Cursorobjekt in diesem Raum eine Flaeche gibt.
	// Fehlte sie, blieb der Systemcursor geblankt stehen und das Symbol war weg (Issue #35).
	if (_hdCursorObject > 0) {
		// Issue #48b: Der Systemcursor 105 ist kein Raumobjekt; getState(105) bleibt 0,
		// waehrend das Skript den roten Zustand ueber den Bildindex setzt (idx=2).
		// Nur fuer 105 kommt der Pack-Zustand deshalb aus _hdCursorImage.
		int probeState;
		if (_hdCursorObject == 105) {
			probeState = hdPackState(_hdCursorImage);
		} else {
			probeState = getState(_hdCursorObject);
			if (probeState < 0) probeState = 0;
			probeState = hdPackState(probeState);
		}
		int probeRoom = _hdObjectManager ? _hdObjectManager->findObjectRoom(_hdCursorObject) : -1;
		// Kein Rueckfall auf den aktuellen Raum: genau der lieferte in Raum 9 eine 320x224
		// grosse Objektflaeche als "Cursor" (Issue #35).
		const Graphics::Surface *probeSurf = (probeRoom >= 0 && _hdObjectManager)
			? _hdObjectManager->getObjectSurface(_hdCursorObject, probeRoom, probeState) : nullptr;
		if (!probeSurf) {
			hdPrintf("CURSOR_HD_DROP obj=%d room=%d cur=%d sz=%dx%d", _hdCursorObject, probeRoom,
			         _currentRoom, probeSurf ? probeSurf->w : 0, probeSurf ? probeSurf->h : 0);
			_hdCursorObject = 0;
			_hdCursorRoom = 0;
		}
	}
	if (_hdCursorObject > 0) {
		byte blank[4] = {0,0,0,0}; CursorMan.replaceCursor(blank, 1, 1, 0, 0, 0, true);																																																																																										// blank cursor instead of hiding
		int cursorObj = _hdCursorObject;
		// _hdCursorObject persists across frames; setCursorFromImg clears it
		int objState;
		if (cursorObj == 105) {
			// Issue #48b: Zustand des Systemcursors folgt dem Cursor-Bildindex
			// (idx=2 -> Pack-Zustand 1, das rote Asset), nicht getState(105).
			objState = hdPackState(_hdCursorImage);
		} else {
			objState = getState(cursorObj);
			if (objState < 0) objState = 0;
			objState = hdPackState(objState);
		}
		int objRoom = _hdObjectManager->findObjectRoom(cursorObj);

		const Graphics::Surface *hdObjSurfPtr = _hdObjectManager->getObjectSurface(cursorObj, objRoom, objState);
		if (hdObjSurfPtr) {
			int imageX = _mouse.x - _cursor.hotspotX;
			int imageY = _mouse.y - _cursor.hotspotY;
			int64 hdX = (int64)imageX * hdW / MAX(1, visW);
			int64 hdY = (int64)imageY * hdH / MAX(1, visH);
			// Issue #57: Der Startpunkt wurde bisher nur an der rechten/unteren Kante
			// beschnitten. Bei negativem hdX/hdY zeigte getBasePtr vor den Pufferanfang,
			// und die Zeilenschleife schrieb dort hinein (Windows: 0xc0000005, sobald
			// der Cursor an den oberen Rand kommt). Deshalb auch links/oben beschneiden:
			// srcX/srcY verschieben den Quellausschnitt, dstX/dstY bleiben im Puffer.
			int srcX = 0, srcY = 0;
			int dstX = (int)hdX, dstY = (int)hdY;
			int hdObjW = (int)hdObjSurfPtr->w;
			int hdObjH = (int)hdObjSurfPtr->h;
			if (dstX < 0) { srcX = -dstX; hdObjW -= srcX; dstX = 0; }
			if (dstY < 0) { srcY = -dstY; hdObjH -= srcY; dstY = 0; }
			hdObjW = MIN<int>(hdObjW, (int)hdW - dstX);
			hdObjH = MIN<int>(hdObjH, (int)hdH - dstY);
			if (hdObjW > 0 && hdObjH > 0) {
				for (int oy = 0; oy < hdObjH; oy++) {
					uint32 *srcRow = (uint32 *)hdObjSurfPtr->getBasePtr(srcX, srcY + oy);
					uint32 *dstRow = (uint32 *)_hdComposite.getBasePtr(dstX, dstY + oy);
					for (int ox = 0; ox < hdObjW; ox++) {
						uint32 pix = srcRow[ox];
						if (((pix >> 24) & 0xFF) >= 128)
							dstRow[ox] = pix;
					}
				}
				hdPrintf("CURSOR_HD obj=%d mpos=(%d,%d) hotspot=(%d,%d) imgPos=(%d,%d) hdPos=(%d,%d) sz=(%dx%d) src=(%d,%d) dst=(%d,%d)",
					cursorObj, _mouse.x, _mouse.y, _cursor.hotspotX, _cursor.hotspotY,
					imageX, imageY, (int)hdX, (int)hdY, hdObjW, hdObjH, srcX, srcY, dstX, dstY);
			}
			
		}
	}

	{
		uint32 hdObjT = g_system->getMillis() - hdObjT0;
		hdObjSum += hdObjT;
		hdObjN++;
		if (hdObjT > hdObjMax) hdObjMax = hdObjT;
		// Aufteilung des Blocks: ohne sie ist "Objekte oder Kostueme" nur eine Vermutung.
		static uint32 hd25Sum = 0, hd26Sum = 0;
		hd25Sum += hd25T;
		hd26Sum += hd26T;
		if (hdObjN >= 30) {
			hdPrintf("hdperf: objekte+kostueme+schrift %u ms im Schnitt, max %u ms (%u Bilder)",
			         hdObjSum / hdObjN, hdObjMax, hdObjN);
			{
				// Trennt "Bild wird jedes Mal neu dekodiert" von "Zeichnen ist teuer".
				int hdKt = 0, hdKd = 0;
				HdCostumeManager::hdCostumeStats(hdKt, hdKd);
				hdPrintf("hdperf: kostuemzugriffe treffer=%d dekode=%d (seit Start)", hdKt, hdKd);
				uint64 dpPng = 0, dpFill = 0, dpCopy = 0, dpDest = 0, dpPrune = 0, dpPix = 0;
				uint64 dpDek = 0, dpKonv = 0, dpFringe = 0;
				hdCostumeLoadDetail(dpPng, dpFill, dpCopy, dpDest, dpPrune, dpPix, dpDek, dpKonv, dpFringe);
				if (hdKd > 0)
					hdPrintf("hdperf: celdekode je Cel laden=%.1f (png=%.1f konv=%.1f franse=%.1f) "
					         "loecher=%.1f kopie=%.1f dest=%.1f prune=%.1f ms, %.2f MPix je Cel, "
					         "%.2f ms/MPix Dekode",
					         dpPng / 1000.0 / hdKd, dpDek / 1000.0 / hdKd, dpKonv / 1000.0 / hdKd,
					         dpFringe / 1000.0 / hdKd, dpFill / 1000.0 / hdKd, dpCopy / 1000.0 / hdKd,
					         dpDest / 1000.0 / hdKd, dpPrune / 1000.0 / hdKd,
					         dpPix / 1e6 / hdKd,
					         dpPix > 0 ? (dpDek / 1000.0) / (dpPix / 1e6) : 0.0);
			}
			hdPrintf("hdperf: step2.5 objekte %u ms, step2.6 kostueme %u ms (%u Bilder)",
			         hd25Sum / hdObjN, hd26Sum / hdObjN, hdObjN);
			hdObjSum = 0; hdObjMax = 0; hdObjN = 0;
			hd25Sum = 0; hd26Sum = 0;
		}
	}

	// Issue #48b: Trace der tatsaechlich im fertigen Komposit gezeichneten
	// Cursorflaeche. Nur mit HD_TRACE_CURSOR_RGB=1, sonst keine Wirkung.
	// Zeigt Cursorobjekt, getState/hdPackState (die der HD-Zweig benutzt) und
	// den von setCursorFromImg gemerkten Bildindex (_hdCursorImage) getrennt.
	if (hdDbg(kHdDbgTraceCursorRgb) && _hdComposite.getPixels()) {
		int traceObj = _hdCursorObject;
		// Issue #48b: fuer den Systemcursor 105 zeigt die Spur den Bildindex,
		// aus dem der gezeichnete Pack-Zustand kommt (siehe Zeichenzweig oben).
		int traceState = traceObj == 105 ? _hdCursorImage
		              : (traceObj > 0 ? getState(traceObj) : -1);
		int tracePack = traceState >= 0 ? hdPackState(traceState) : -1;
		int rx = 0, ry = 0, rw = 0, rh = 0;
		bool hdAsset = false;
		if (traceObj > 0 && _hdObjectManager) {
			int objRoom = _hdObjectManager->findObjectRoom(traceObj);
			const Graphics::Surface *s = objRoom >= 0
				? _hdObjectManager->getObjectSurface(traceObj, objRoom, tracePack) : nullptr;
			if (s) {
				rx = (int)((int64)(_mouse.x - _cursor.hotspotX) * hdW / MAX(1, visW));
				ry = (int)((int64)(_mouse.y - _cursor.hotspotY) * hdH / MAX(1, visH));
				rw = s->w; rh = s->h; hdAsset = true;
			}
		}
		if (!hdAsset) {
			const byte *tpx = nullptr, *tmask = nullptr, *tpal = nullptr;
			int tw = 0, th = 0, thsx = 0, thsy = 0, tkey = -1, tps = 0, tpc = 0, tbpp = 1;
			if (CursorMan.getCursorData(&tpx, &tmask, &tpal, &tw, &th, &thsx, &thsy,
			                            &tkey, &tps, &tpc, &tbpp) && tw > 0 && th > 0) {
				rx = (_mouse.x - thsx) * (int)_hdScale;
				ry = (_mouse.y - thsy) * (int)_hdScale;
				rw = tw * (int)_hdScale; rh = th * (int)_hdScale;
			}
		}
		// Eigene Cursorflaeche (CursorMan), so wie die Engine sie liefert:
		// 1 Byte/Pixel = Palette (pal), >=4 Byte/Pixel = RGBA.
		double csr = 0, csg = 0, csb = 0, csn = 0, csred = 0;
		{
			const byte *cpx = nullptr, *cmask = nullptr, *cpal = nullptr;
			int cw = 0, ch2 = 0, chsx = 0, chsy = 0, ckey = -1, cps = 0, cpc = 0, cbpp = 1;
			if (CursorMan.getCursorData(&cpx, &cmask, &cpal, &cw, &ch2, &chsx, &chsy,
			                            &ckey, &cps, &cpc, &cbpp) && cpx) {
				for (int y = 0; y < ch2; y++) {
					for (int x = 0; x < cw; x++) {
						int r = 0, g = 0, b = 0;
						if (cbpp >= 4) {
							uint32 p = ((const uint32 *)cpx)[y * cw + x];
							r = p & 0xFF; g = (p >> 8) & 0xFF; b = (p >> 16) & 0xFF;
						} else {
							byte idx = cpx[y * cw + x];
							if (cmask ? !cmask[y * cw + x] : (int)idx == ckey)
								continue;
							if (cpal) {
								int ci = (idx - cps) * 3;
								r = cpal[ci]; g = cpal[ci + 1]; b = cpal[ci + 2];
							} else {
								r = 255; g = 0; b = 255;
							}
						}
						csr += r; csg += g; csb += b; csn++;
						if (r > 150 && r * 2 > g * 3) csred++;
					}
				}
			}
		}
		if (rw > 0 && rh > 0) {
			int x0 = MAX(0, rx), y0 = MAX(0, ry);
			int x1 = MIN((int)_hdComposite.w, rx + rw);
			int y1 = MIN((int)_hdComposite.h, ry + rh);
			uint64 sr = 0, sg = 0, sb = 0, sn = 0, sred = 0;
			for (int y = y0; y < y1; y++) {
				uint32 *row = (uint32 *)_hdComposite.getBasePtr(0, y);
				for (int x = x0; x < x1; x++) {
					uint32 p = row[x];
					int r = p & 0xFF, g = (p >> 8) & 0xFF, b = (p >> 16) & 0xFF;
					sr += r; sg += g; sb += b; sn++;
					if (r > 150 && r * 2 > g * 3) sred++;
				}
			}
			hdPrintf("CURSOR_TRACE obj=%d state=%d pack=%d img=%d hd=%d rect=(%d,%d,%dx%d) "
			         "mpos=(%d,%d) n=%llu mean=(%.1f,%.1f,%.1f) red=%llu redPct=%.2f "
			         "surfN=%.0f surfMean=(%.1f,%.1f,%.1f) surfRedPct=%.2f",
			         traceObj, traceState, tracePack, _hdCursorImage, hdAsset ? 1 : 0,
			         rx, ry, rw, rh, _mouse.x, _mouse.y, (unsigned long long)sn,
			         sn ? (double)sr / sn : 0.0, sn ? (double)sg / sn : 0.0,
			         sn ? (double)sb / sn : 0.0, (unsigned long long)sred,
			         sn ? 100.0 * sred / sn : 0.0, csn,
			         csn ? csr / csn : 0.0, csn ? csg / csn : 0.0, csn ? csb / csn : 0.0,
			         csn ? 100.0 * csred / csn : 0.0);
		}
	}

	// Issue #66: final composite vs HD background in a pure-background sample
	// (game x 8..120, y 8..72). Mismatch ~100% means an SD layer painted over
	// the HD background in this frame, whichever step did it.
	if (hdDbg(kHdDbgTrace66)) {
		static FILE *f66b = nullptr;
		if (!f66b)
			f66b = fopen("hd66.log", "a");
		if (f66b && _hdBackgroundSurface.getPixels() && _hdComposite.getPixels()) {
			const int sc = MAX(1, (int)_hdScale);
			const int bBpp = _hdBackgroundSurface.format.bytesPerPixel;
			int bn = 0, bdiff = 0;
			for (int gy = 8; gy < 72; gy += 2) {
				for (int gx = 8; gx < 120; gx += 2) {
					const int hx = gx * sc, hy = gy * sc;
					const int bx = srcBgX + hx, by = srcBgY + hy;
					if (hx < 0 || hy < 0 || hx >= _hdComposite.w || hy >= _hdComposite.h ||
						bx < 0 || by < 0 || bx >= _hdBackgroundSurface.w || by >= _hdBackgroundSurface.h)
						continue;
					const uint32 cp = *(const uint32 *)_hdComposite.getBasePtr(hx, hy);
					uint32 bp;
					if (bBpp == 4) {
						bp = *(const uint32 *)_hdBackgroundSurface.getBasePtr(bx, by);
					} else {
						const byte *bs = (const byte *)_hdBackgroundSurface.getBasePtr(bx, by);
						bp = (uint32)bs[0] | ((uint32)bs[1] << 8) | ((uint32)bs[2] << 16) | 0xFF000000u;
					}
					const int dr = (int)(cp & 0xFF) - (int)(bp & 0xFF);
					const int dg = (int)((cp >> 8) & 0xFF) - (int)((bp >> 8) & 0xFF);
					const int db = (int)((cp >> 16) & 0xFF) - (int)((bp >> 16) & 0xFF);
					if (dr > 16 || dr < -16 || dg > 16 || dg < -16 || db > 16 || db < -16)
						bdiff++;
					bn++;
				}
			}
			fprintf(f66b, "66B frame=%d room=%d bgDiff=%d bgN=%d bgDiffPct=%.2f\n",
			        (int)_hdFrameCount, _currentRoom, bdiff, bn,
			        bn ? 100.0 * bdiff / bn : 0.0);
			fflush(f66b);
		}
	}

	// Step 3: Copy the entire HD composite to the system buffer
	// Clamp to screen dimensions to avoid assertion failure on small displays
	uint32 hdUpT0 = g_system->getMillis();
	static uint32 hdUpSum = 0, hdUpMax = 0, hdUpN = 0;
	{
		int copyW = MIN(hdW, (int)_system->getWidth());
		int copyH = MIN(hdH, (int)_system->getHeight());
		if (copyW > 0 && copyH > 0)
			_system->copyRectToScreen(_hdComposite.getPixels(), _hdComposite.pitch,
			                          0, 0, copyW, copyH);
	}
	// Step 3b: Overwrite SD cursor area with HD pixels (post-composite overlay fix)
	if (_hdCursorObject > 0) {
		int cx = _mouse.x - _cursor.hotspotX;
		int cy = _mouse.y - _cursor.hotspotY;
		int64 chdX = (int64)cx * hdW / MAX(1, visW);
		int64 chdY = (int64)cy * hdH / MAX(1, visH);
		// Der nachzuziehende Bereich ist der des Cursorobjekts, nicht der des ganzen Bildes.
		// Hier standen vorher hdW und hdH, damit wurde pro Bild ein zweites Mal der komplette
		// Schirm in die Grafikausgabe geladen, bei 2560x1920 rund 20 Millisekunden je Bild.
		int curState = getState(_hdCursorObject);
		if (curState < 0)
			curState = 0;
		curState = hdPackState(curState);
		int curRoom = _hdObjectManager ? _hdObjectManager->findObjectRoom(_hdCursorObject) : -1;
		if (curRoom < 0)
			curRoom = _currentRoom;
		const Graphics::Surface *curSurf = _hdObjectManager
			? _hdObjectManager->getObjectSurface(_hdCursorObject, curRoom, curState) : nullptr;
		int64 srcX = MAX<int64>(0, chdX);
		int64 srcY = MAX<int64>(0, chdY);
		int64 right = curSurf
			? MIN<int64>(MIN<int64>((int64)_hdComposite.w, chdX + curSurf->w), (int64)_system->getWidth())
			: 0;
		int64 bottom = curSurf
			? MIN<int64>(MIN<int64>((int64)_hdComposite.h, chdY + curSurf->h), (int64)_system->getHeight())
			: 0;
		int chdW = (int)(right - srcX);
		int chdH = (int)(bottom - srcY);
		if (chdW > 0 && chdH > 0)
			_system->copyRectToScreen(
				_hdComposite.getBasePtr((int)srcX, (int)srcY),
				_hdComposite.pitch, (int)srcX, (int)srcY, chdW, chdH);
	}
	{
		uint32 hdUpT = g_system->getMillis() - hdUpT0;
		hdUpSum += hdUpT;
		hdUpN++;
		if (hdUpT > hdUpMax) hdUpMax = hdUpT;
		if (hdUpN >= 30) {
			hdPrintf("hdperf: uebergabe an die grafik %u ms im Schnitt, max %u ms (%u Bilder)",
			         hdUpSum / hdUpN, hdUpMax, hdUpN);
			hdUpSum = 0; hdUpMax = 0; hdUpN = 0;
		}
	}
	// Erste fertige Bild des Raums: alle Abschnitte des Eintritts in einer Zeile.
	// bg = HD-Hintergrund (room.cpp), davor = Bildbeginn bis zum Start der Vorladung
	// (Hintergrundkopie, Vordergrund, Objektmasken dieses Bildes), vorladung = Vorladung
	// selbst, erstes_bild = ab Raumeintritt, dekodes = Kostuem-Dekodes seit dem
	// Raumeintritt (Erstzugriffe).
	if (hdEntryFrameT0 != 0) {
		const uint32 hdEntryNow = g_system->getMillis();
		int hdEntryKt = 0, hdEntryKd = 0;
		HdCostumeManager::hdCostumeStats(hdEntryKt, hdEntryKd);
		const uint32 hdEntryTotal = hdEntryNow - _hdEntryStartMs;
		const uint32 hdEntryBefore = hdEntryPrewarmStart > hdEntryFrameT0
		                             ? hdEntryPrewarmStart - hdEntryFrameT0 : 0;
		const uint32 hdEntryAfter = hdEntryTotal > _hdEntryBgMs + hdEntryBefore + hdEntryPrewarmMs
		                            ? hdEntryTotal - _hdEntryBgMs - hdEntryBefore - hdEntryPrewarmMs : 0;
		hdPrintf("hdperf: raumeintritt room=%d t0=%u bg=%u ms davor=%u ms vorladung=%u ms "
		         "rest=%u ms erstes_bild=%u ms dekodes=%d",
		         _currentRoom, _hdEntryStartMs, _hdEntryBgMs, hdEntryBefore, hdEntryPrewarmMs,
		         hdEntryAfter, hdEntryTotal, hdEntryKd - _hdEntryDecodes0);
		hdEntryFrameT0 = 0;
	}

	// HD debug dump — trigger dump when _hdDebugDumpCount >= 3
	_hdFrameCount++;

	// HD screenshot. F10 writes a numbered file; with HD_AUTO_SHOTS=1 a scrolling room
	// (here 14 = fortbase) drops numbered frames while it pans, so the scroll behaviour can
	// be measured frame by frame. Without the environment variable nothing happens.
	if (_keyPressed.keycode == Common::KEYCODE_F10) {
		static int hdShotNo = 0;
		char path[128];
		snprintf(path, sizeof(path), "/opt/data/projects/comi-hd/work/dumps/hd_shot_%03d_cam%d.ppm", ++hdShotNo, (int)camera._cur.x);
		hdWriteCompositeShot(&_hdComposite, path);
		warning("HD SCREENSHOT: F10 saved %s (%dx%d) cam=%d", path,
		        _hdComposite.w, _hdComposite.h, (int)camera._cur.x);
	}
	// Debug: einmalige Zustandsmeldung, damit die Werte im Log stehen (nur im Testlauf relevant).
	// Achtung: jeder %d braucht sein Argument. Hier fehlte die Hoehe der Kompositflaeche,
	// dadurch las der Formatstring die naechsten Werte von der falschen Stelle: die Hoehe
	// zeigte die 0/1 von HD_AUTO_SHOTS (also 0 im Normalfall, siehe "comp=2560x0") und die
	// Bildnummer einen Rest vom Stapel (autoshots=591221504). Die Flaeche selbst war nie
	// kaputt — die Stufenaufnahmen daneben sind 2560x1920.
	if (_hdFrameCount == 30)
		warning("HD DEBUG: frame=%d bg=%dx%d screen=%dx%d comp=%dx%d autoshots=%d",
		        _hdFrameCount, _hdBackgroundSurface.w, _hdBackgroundSurface.h,
		        _screenWidth, _screenHeight, _hdComposite.w, _hdComposite.h,
		        hdDbg(kHdDbgAutoShots) ? 1 : 0);
	// Debug: fuer die Videoaufnahme einen gleichmaessigen Schwenk ueber den Kameraweg fahren.
	// Kamerafahrt fuer die Videoaufnahme liegt jetzt oben bei der Berechnung von camX/camY.
	// Debug: die geladene Hintergrundflaeche einmal ablegen, um zu sehen, welche Datei die
	// Engine fuer den Raum wirklich haelt (nur mit HD_DUMP_BG=1).
	if (hdDbg(kHdDbgDumpBg)) {
		static bool bgDumped = false;
		if (!bgDumped && _hdBackgroundSurface.getPixels()) {
			bgDumped = true;
			hdWriteCompositeShotScaled(&_hdBackgroundSurface, "/opt/data/projects/comi-hd/work/dumps/hd_bg_loaded.ppm", 2);
			warning("HD DUMP: geladener Hintergrund raum=%d groesse=%dx%d", _currentRoom,
			        _hdBackgroundSurface.w, _hdBackgroundSurface.h);
		}
	}
	// Debug: die Vergleichsvorlage einmal ablegen (HD_DUMP_CLEAN=1).
	if (hdDbg(kHdDbgDumpClean)) {
		// Je Raum einmal statt nur einmal im Lauf: sonst entsteht die Aufnahme fuer
		// Raum 87 (Titelszene) und der angefragte Raum bleibt ohne Beleg.
		static int cleanDumpedRoom = -1;
		if (cleanDumpedRoom != _currentRoom && _hdCleanBackground.getPixels()) {
			cleanDumpedRoom = _currentRoom;
			hdWriteCompositeShotScaled(&_hdCleanBackground, "/opt/data/projects/comi-hd/work/dumps/hd_clean.ppm", 2);
			// Zusaetzlich in voller Groesse und mit Palette: die Vorlage ist CLUT8, ein
			// Abdumpen als 32-Bit-Bild ergibt nur Rauschen. Diese Fassung ist der Rauminhalt
			// ohne Figuren und damit die richtige Quelle fuer ein fehlendes Hintergrund-Asset
			// (Raum 89).
			if (_hdCleanBackground.format.bytesPerPixel == 1)
				hdDumpReference("/opt/data/projects/comi-hd/work/dumps/hd_clean_full.ppm",
				                (const byte *)_hdCleanBackground.getPixels(),
				                _hdCleanBackground.pitch, _hdCleanBackground.w, _hdCleanBackground.h,
				                _currentPalette);
			int validCount = 0;
			for (int i = 0; i < _hdCleanValidSize; i++)
				validCount += _hdCleanValid[i] ? 1 : 0;
			warning("HD CLEAN: Vorlage raum=%d xstart=%d vorlageAusschnitt=%d gueltig=%d von %d",
			        _currentRoom, (int)vs->xstart, _hdCleanXStart, validCount, _hdCleanValidSize);
		}
	}
	// Debug: fuer die Pruefung scrollender Raeume jeden Frame mitschreiben (Echtzeit-Video).
	if (hdDbg(kHdDbgAutoShots) && _hdBackgroundSurface.w > _screenWidth) {
		static int hdAutoNo = 0;
		if (hdAutoNo == 0)
			warning("HD_AUTO_SHOTS: aktiv, bg=%dx%d screen=%dx%d raum=%d",
			        _hdBackgroundSurface.w, _hdBackgroundSurface.h, _screenWidth, _screenHeight);
		if (hdAutoNo < 150) {
			// Ist das Inventar offen, wird kein Bild geschrieben. Der Raumsprung per
			// boot-param laesst die Oberflaeche offen, das Inventarbrett waere sonst im
			// Video. Die Farbe des Bretts als Filter zu nehmen hat nicht gereicht, weil
			// braune Bruecken und Nachtszenen denselben Anteil erreichen.
			if (!_hdInventoryOpen) {
				int shotNo = hdAutoNo++;
				char path[128];
				// Raum mit in den Dateinamen: ein boot-param-Lauf spielt eine Sequenz ab (Intro,
				// Raumwechsel), ohne den Raum im Namen lassen sich die Frames nicht zuordnen.
				snprintf(path, sizeof(path), "/opt/data/projects/comi-hd/work/dumps/hd_scan/s%03d_raum%d_cam%d.ppm",
				         shotNo, _currentRoom, (int)camera._cur.x);
				hdWriteCompositeShotScaled(&_hdComposite, path, 2);
				// Dieselbe Stelle im Original ablegen. Eigenes Verzeichnis, sonst zieht die
				// Montage die Referenzbilder mit ins Video (ihr Suchmuster ist *_raumN_*).
				// Die Vorlage muss dasselbe Fenster lesen wie die Komposition (sdLeft/sdTop),
				// nicht (0,0): in hohen Raeumen ist Zeile 0 die Raumkante, nicht der
				// Fensteranfang, und die Vorlage stand still, waehrend die Kamera fuhr.
				const int refLeft = hdWindowLeft();
				const int refTop = ((int)_roomHeight > _screenHeight)
				                   ? CLIP((int)_screenTop, 0, (int)_roomHeight - (int)_screenHeight) : 0;
				int refW = MIN(_screenWidth, (int)vs->w - refLeft);
				int refH = MIN(_screenHeight, (int)vs->h - refTop);
				if (refW > 0 && refH > 0) {
					char rpath[128];
					snprintf(rpath, sizeof(rpath), "/opt/data/projects/comi-hd/work/dumps/hd_refscan/r%03d_raum%d_cam%d.ppm",
					         shotNo, _currentRoom, (int)camera._cur.x);
					hdDumpReference(rpath, (const byte *)vs->getBasePtr(refLeft, refTop),
					                vs->pitch, refW, refH, _currentPalette);
				}
			}
		}
	}

	// Debug: fuer Aufnahmen eine Bildfolge ablegen (HD_DUMP_SEQ=1). Jedes 20. Bild eins,
	// hoechstens 200, in /tmp/hd_seq. Paarweise mit dem Original, damit sich jedes Bild
	// gegen die SD-Engine stellen laesst.
	// Spur, warum trotz HD_DUMP_SEQ kein Bild entsteht: offenes Inventar ist der stille
	// Ausstieg (der Sprung per boot-param laesst die Oberflaeche offen).
	if (hdDbg(kHdDbgTraceSkip) && hdDbg(kHdDbgDumpSeq) && _hdInventoryOpen && _hdCaptureArmed) {
		static int m = 0;
		if (m++ % 30 == 0)
			hdSkipReasonf("capture-skip inv=1 frame=%d room=%d comp=%dx%d",
			              (int)_hdFrameCount, _currentRoom, _hdComposite.w, _hdComposite.h);
	}
	// Aufgabe 5: das Inventar ist der zweite Zustand je Raum. Ohne HD_CAPTURE_INV bleibt es
	// beim alten Verhalten (kein Bild bei offener Oberflaeche); mit der Variable wird
	// aufgenommen, damit sich der Inventarzustand ueberhaupt messen laesst.
	static int hdCapInv = -1;
	if (hdCapInv < 0)
		hdCapInv = hdDbg(kHdDbgCaptureInv) ? 1 : 0;
	// Aufgabe 5a: Aufnahme an einen Frame-Zaehler ab Raumeintritt binden statt an "jedes
	// dritte komponierte Bild" (HD_CAPTURE_FRAME=1). Anker ist _hdCaptureArmFrame, also die
	// Bildnummer beim startScene des Zielraums. Mit HD_FIXED_DELTA ist die Spielzeit dann
	// eine reine Funktion der Bildnummer. Ohne die Variable bleibt es beim alten Verhalten.
	// Erste Messung mit dem Anker "erste Komposition" war NICHT reproduzierbar (Raum 40,
	// zwei Laeufe: Kamera fenster 640 gegen 486 px breit bei gleicher Bildnummer); der
	// Versatz zwischen Raumeintritt und erster Komposition ist die Ladezeit.
	// Die Komposition muss zum angefragten Raum gehoeren (_hdCurrentRoom), sonst steht dort
	// noch das Bild des vorigen Raums. Solche Bilder werden uebersprungen, nicht verschoben,
	// damit die Phasen erhalten bleiben.
	static int hdCapFrame = -1;      // 1 = Frame-Takt
	static int hdCapStep = 0;        // Abstand in Bildern
	static int hdCapTime = -1;       // 1 = Zeit-Takt (Spielzeit ab Raumeintritt)
	static int hdCapMs = 0;          // Abstand im Zeit-Takt in ms Spielzeit
	static int hdCapLastK = -1;      // zuletzt aufgenommener Zeitabschnitt
	if (hdCapFrame < 0) {
		const char *capFrame = hdEnvValues().captureFrame;
		const char *capTime = hdEnvValues().captureTime;
		hdCapFrame = (capFrame && *capFrame && strcmp(capFrame, "0") != 0) ? 1 : 0;
		hdCapTime = (capTime && *capTime && strcmp(capTime, "0") != 0) ? 1 : 0;
		hdCapStep = hdEnvValues().captureStep;
		if (hdCapStep < 1)
			hdCapStep = 1;
		hdCapMs = hdEnvValues().captureMs;
		if (hdCapMs < 1)
			hdCapMs = 1;
	}
	if (hdDbg(kHdDbgTraceArm) && hdDbg(kHdDbgDumpSeq)) {
		static int hdArmTrace = 0, hdArmLast = -1;
		const int hdArmState = (_hdCaptureArmed ? 1 : 0) * 16
		                     + (_hdInventoryOpen ? 1 : 0) * 8
		                     + (hdCapInv ? 4 : 0)
		                     + (_hdCurrentRoom == _currentRoom ? 2 : 0)
		                     + (_hdComposite.w > 0 && _hdComposite.h > 0 ? 1 : 0);
		if (hdArmState != hdArmLast || hdArmTrace++ % 60 == 0)
			warning("hd_trace-arm: capture room=%d armed=%d inv=%d capInv=%d hdCur=%d comp=%dx%d shots=%d",
			        _currentRoom, _hdCaptureArmed ? 1 : 0, _hdInventoryOpen ? 1 : 0, hdCapInv,
			        _hdCurrentRoom, _hdComposite.w, _hdComposite.h, (int)_hdSeqWritten);
		hdArmLast = hdArmState;
	}
	if (hdDbg(kHdDbgDumpSeq) && (hdCapInv || !_hdInventoryOpen) && _hdCaptureArmed) {
		// Zielordner fuer die Bildfolge. HD_DUMP_DIR ist in docs/DEBUG-FEATURES.md
		// dokumentiert; ohne die Variable bleibt der bisherige globale Pfad.
		const char *hdSeqDir = hdEnvValues().dumpDir;
		if (!hdSeqDir || !*hdSeqDir)
			hdSeqDir = "/opt/data/projects/comi-hd/work/dumps/hd_seq";
		static int hdSeqNo = 0, hdSeqTick = 0;
		bool nimm;
		if (hdCapTime && _hdCaptureArmTime >= 0) {
			// Zeit-Takt: ein Bild je Zeitabschnitt, gezaehlt in Spielzeit ab Raumeintritt.
			// Nur die Spielzeit treibt Skripte, Kamera und Animationen; der Bildzaehler
			// laeuft je nach Rechenlast nicht synchron dazu.
			nimm = _hdCurrentRoom == _currentRoom && _hdComposite.w > 0 && _hdComposite.h > 0;
			if (nimm) {
				const int t = _hdGameMs - _hdCaptureArmTime;
				// HD_CAPTURE_SKIP_MS: die ersten Millisekunden nach dem Sprung ueberspringen.
				// In dieser Zeit ist die HD-Ebene noch nicht auf den neuen Raum umgestellt; die
				// Bilder sind punktgleich mit der 8-Bit-Ebene und lesen sich als 0,000 Prozent
				// (Raum 40: 5 von 12 Aufnahmen bei 250 ms Takt).
				static int hdCapSkip = -1;
				if (hdCapSkip < 0)
					hdCapSkip = hdEnvValues().captureSkipMs;
				if (t < 0 || t < hdCapSkip) {
					nimm = false;
				} else {
					const int k = t / hdCapMs;
					nimm = (k != hdCapLastK);
					if (nimm)
						hdCapLastK = k;
				}
			}
		} else if (hdCapFrame) {
			nimm = _hdCaptureArmFrame >= 0 && _hdCurrentRoom == _currentRoom
			        && _hdComposite.w > 0 && _hdComposite.h > 0
			        && ((int)_hdFrameCount - _hdCaptureArmFrame) % hdCapStep == 0;
		} else {
			// Jede dritte Komposition ein Bild. Ein fester Abstand nach _hdFrameCount liefert in
			// kurzen Laeufen nur ein oder zwei Bilder, weil die HD-Schicht langsam rechnet.
			// Nur im geladenen HD-Raum aufnehmen. Ohne diese Bedingung schrieb der Lauf
			// Bilder, bevor die HD-Ebene den neuen Raum uebernommen hatte; die waren
			// punktgleich mit der 8-Bit-Ebene und lasen sich als perfekte 0,000 Prozent
			// (Raum 40, zwei von fuenf Laeufen am 22.11.).
			nimm = _hdCurrentRoom == _currentRoom && hdSeqTick++ % 3 == 0;
		}
		// Issue #66: HD_DUMP_MAX hebt die 200er-Grenze fuer dichte Aufnahmen
		// (HD_CAPTURE_STEP=1) an; ohne die Variable bleibt es bei 200.
		static int hdDumpMax = hdEnvValues().dumpMax;
		if (nimm && hdSeqNo < hdDumpMax) {
			char spath[512], rpath[512];
			snprintf(spath, sizeof(spath), "%s/h%05d.ppm", hdSeqDir, hdSeqNo);
			snprintf(rpath, sizeof(rpath), "%s/r%05d.ppm", hdSeqDir, hdSeqNo);
			// HD_DUMP_DIV=1 schreibt die Komposition in voller Groesse (2560x1920), damit sich
			// Texturen 1:1 beurteilen lassen. Ohne die Variable bleibt es beim halben Mass.
			static int hdDumpDiv = -1;
			if (hdDumpDiv < 0) {
				const char *dv = hdEnvValues().dumpDiv;
				hdDumpDiv = (dv && atoi(dv) > 0) ? atoi(dv) : 2;
			}
			const bool geschrieben = hdWriteCompositeShotScaled(&_hdComposite, spath, hdDumpDiv);
			if (hdDbg(kHdDbgDumpCursor)) {
				Graphics::Surface mitCursor;
				mitCursor.copyFrom(_hdComposite);
				hdDrawCursorInto(&mitCursor, 4, _mouse.x, _mouse.y, _currentPalette);
				char cpath[512];
				snprintf(cpath, sizeof(cpath), "%s/h%05d_cur.ppm", hdSeqDir, hdSeqNo);
				hdWriteCompositeShotScaled(&mitCursor, cpath, 2);
				mitCursor.free();
			}
			// Nur eine Flaeche mit echter Hoehe ist eine Aufnahme; eine 0 hohe Flaeche
			// schreibt eine Kopfzeile ohne Bildpunkte — genau das sah wie "Bilder da" aus.
			// Und seit 22.11. zaehlt nur, was wirklich auf der Platte liegt: fehlte das
			// Aufnahmeverzeichnis, meldete der Lauf vorher "36 Aufnahmen" ohne eine Datei.
			if (geschrieben && _hdComposite.w > 0 && _hdComposite.h > 0)
				_hdSeqWritten++;
			// Referenz muss dasselbe Fenster sein, das die Komposition liest (sdX, sdTop).
			// Vorher stand hier (0,0); in scrollenden und hohen Raeumen lag die Vorlage damit
			// eine Kamerabreite bzw. einen Kameraabschnitt neben dem HD-Bild, und der
			// Vergleich meldete Vollbildfehler, die keine waren.
			int seqW = MIN(_screenWidth, (int)vs->w - sdX);
			int seqH = MIN(_screenHeight, (int)vs->h - sdTop);
			if (seqW > 0 && seqH > 0)
				hdDumpReference(rpath, (const byte *)vs->getBasePtr(sdX, sdTop),
				                vs->pitch, seqW, seqH, _currentPalette);
			// Kamera des Bildes mitschreiben: fuer Raeume, die breiter oder hoeher als der
			// Schirm sind, laesst sich der Hintergrund nur mit dem Fenster des jeweiligen
			// Bildes reparieren. Ohne diese Zeile ist der Bezug zwischen Bild und Raumstelle
			// unbekannt und jeder Patch waere geraten.
			{
				char cpath2[512];
				snprintf(cpath2, sizeof(cpath2), "%s/cam.txt", hdSeqDir);
				FILE *cf = fopen(cpath2, hdSeqNo == 0 ? "w" : "a");
				if (cf) {
					// Aktivkennzeichen je Aufnahme (fg=, clean=): Anteil der 8-Bit-Vordergrundpixel
					// an der Komposition. Steht er bei 100 Prozent, besteht das Bild nur aus der
					// 8-Bit-Ebene und die HD-Schicht ist inaktiv; solche Aufnahmen sind punktgleich
					// mit der hochskalierten Vorlage und von einem perfekten Raum durch
					// Pixelvergleich nicht zu trennen (WORKLOG 22.11. 01:00). clean= sagt, ob die
					// saubere Vergleichsvorlage fuer dieses Bild ueberhaupt galt.
					fprintf(cf, "%05d %d %d %d %d fg=%.1f clean=%d heal=%d mask=%d ref=%dx%d cw=%dx%d maskpx=%ld",
					        hdSeqNo, sdX, sdTop, (int)_screenWidth, (int)_screenHeight,
					        100.0 * step2_fgPixels / MAX(1, visW * visH),
					        (_hdCurrentRoom == _currentRoom && _hdCleanValid &&
					         _hdCleanBackground.getPixels()) ? 1 : 0,
					        hdHealPct, hdMissingRects, hdRefW, hdRefH, hdCw, hdCh, hdMaskPx);
					fputc(10, cf);
					fclose(cf);
				}
			}
			// Bildnummer mitschreiben: nur damit laesst sich pruefen, ob zwei Laeufe wirklich
			// dieselbe Spielzeit aufgenommen haben (Frame-Takt ab Raumeintritt).
			{
				char fpath[512];
				snprintf(fpath, sizeof(fpath), "%s/frames.txt", hdSeqDir);
				FILE *ff = fopen(fpath, hdSeqNo == 0 ? "w" : "a");
				if (ff) {
					fprintf(ff, "%05d frame=%d arm=%d t=%d\n", hdSeqNo, (int)_hdFrameCount, _hdCaptureArmFrame, _hdGameMs - _hdCaptureArmTime);
					fclose(ff);
				}
			}
			hdSeqNo++;
		}
	}

	// JEV HARNESS: frame recording for the play video (downscaled 4x -> 640x480 PPM)
	if (_jevRecording) {
		_jevRecFrame++;
		if (_jevRecEvery > 0 && (_jevRecFrame % _jevRecEvery) == 0 && _jevRecCount < 20000) {
			char jpath[80];
			snprintf(jpath, sizeof(jpath), "/tmp/jev_rec/f%06d.ppm", _jevRecCount);
			FILE *jf = fopen(jpath, "wb");
			if (jf) {
				_jevRecCount++;
				int jw = _hdComposite.w / 4, jh = _hdComposite.h / 4;
				fprintf(jf, "P6\n%d %d\n255\n", jw, jh);
				for (int y = 0; y < jh; y++) {
					uint32 *row = (uint32 *)_hdComposite.getBasePtr(0, y * 4);
					for (int x = 0; x < jw; x++) {
						uint32 px = row[x * 4];
						fputc(px & 0xFF, jf);
						fputc((px >> 8) & 0xFF, jf);
						fputc((px >> 16) & 0xFF, jf);
					}
				}
				fclose(jf);
			}
		}
	}


	if (_hdDebugDumpCount >= 3) {
		if (_hdFrameCount > 10) {
			hdDebugDump();
		}
	}
	
		// ── HD Debug Log: flush buffer to file every frame ──
	// Uses persistent file handle to avoid fopen/fclose overhead (60 ops/s).
	// File is opened lazily on first write and stays open for the session.
	{
		if (!_hdDebugLog.empty()) {
			if (!_hdLogFile)
				_hdLogFile = fopen("hd_state.log", "a");
			if (_hdLogFile) {
				FILE *lf = (FILE *)_hdLogFile;
				fwrite(_hdDebugLog.c_str(), 1, _hdDebugLog.size(), lf);
				fflush(lf);
			}
			_hdDebugLog.clear();
		}
	}

	// HD frame timing
	static uint32 hdAccumMs = 0;
	static int hdAccumFrames = 0;
	static int hdMaxMs = 0;
	uint32 hdNow = _system->getMillis();
	uint32 hdThisMs = hdNow - _hdFrameStartTime;
	hdAccumMs += hdThisMs;
	hdAccumFrames++;
	if (hdThisMs > (uint32)hdMaxMs) hdMaxMs = hdThisMs;
	if (hdAccumFrames >= 30) {
		int avgMs = hdAccumMs / hdAccumFrames;
		hdPrintf("FRAME-TIMING: avg=%dms max=%dms FPS=%.1f (%d frames)", avgMs, hdMaxMs, avgMs > 0 ? 1000.0/avgMs : 0.0, hdAccumFrames);
		// JEV HARNESS: current ego position, state feedback for the play loop
		if (VAR_EGO != 0xFF && _actors && VAR(VAR_EGO) > 0 && VAR(VAR_EGO) < _numActors) {
			const Common::Point jevEgo = _actors[VAR(VAR_EGO)]->getPos();
			hdPrintf("F=%d JEV EGO: actor=%d x=%d y=%d room=%d", _hdFrameCount, VAR(VAR_EGO), jevEgo.x, jevEgo.y, _currentRoom);
		}
		// Inventar im Takt mitschreiben: der Playthrough braucht einen Beleg, wann der Haken
		// wirklich aufgenommen wurde, sonst ist "Fortschritt" nur eine Behauptung.
		{
			Common::String jevTick;
			for (int jq = 0; jq < _numInventory && jq < 64; jq++) {
				if (!_inventory[jq])
					continue;
				if (!jevTick.empty())
					jevTick += ",";
				jevTick += Common::String::format("%d", _inventory[jq]);
			}
			hdPrintf("F=%d JEV INVTICK: count=%d objs=%s", _hdFrameCount, getInventoryCount(VAR(VAR_EGO)), jevTick.c_str());
			// Leistenpositionen aller Inventar-/Cursorobjekte: sie stehen nicht in den
			// Objektdaten, sondern im HD-Cache aus dem superBlastObject-Opcode.
			for (Common::HashMap<int, Common::Point>::iterator jit = _inventoryHDPositions.begin();
			     jit != _inventoryHDPositions.end(); ++jit) {
				hdPrintf("F=%d JEV INVPOS: obj=%d x=%d y=%d", _hdFrameCount, jit->_key, jit->_value.x, jit->_value.y);
			}
			// Nimmt das Spiel ueberhaupt Eingaben an? userPut==0 heisst: Skript/Cutscene blockiert
			// den Spieler, dann verpufft jeder Klick und der Harness sieht aus wie ein schlechter Spieler.
			hdPrintf("F=%d JEV INPUT: userPut=%d cutsceneDepth=%d leftBtn=%d",
				_hdFrameCount, _userPut, vm.cutSceneStackPointer, _leftBtnPressed ? 1 : 0);
			// Position jedes Inventargegenstands in der Leiste: nur damit kann der Harness
			// einen Zwei-Objekt-Satz bilden ("Gegenstand anklicken, dann das Ziel").
			for (int jr = 0; jr < _numInventory && jr < 64; jr++) {
				int jro = _inventory[jr];
				if (!jro)
					continue;
				for (int jk2 = 1; jk2 < _numLocalObjects; jk2++) {
					if (_objs[jk2].obj_nr != jro)
						continue;
					hdPrintf("F=%d JEV INVOBJ: obj=%d name=%s pos=(%d,%d) sz=(%dx%d) state=%d where=%d",
						_hdFrameCount, jro, (_hdObjectManager ? _hdObjectManager->getObjectName(jro).c_str() : ""),
						_objs[jk2].x_pos, _objs[jk2].y_pos,
						_objs[jk2].width, _objs[jk2].height, _objs[jk2].state & 0xF,
						whereIsObject(jro));
					break;
				}
			}
		}
		hdAccumMs = 0;
		hdAccumFrames = 0;
		hdMaxMs = 0;
	}

	// ── Time-sliced prefetch (Issue #14 v2) ──────────────────────────
	// Runs AFTER the frame was composited and timed, so it never blocks
	// rendering and stays out of the FRAME-TIMING measurement.
	// Priority 1: the CURRENT cels of visible actors (needed next frame).
	// Priority 2: future frames of their animations (preloadNext).
	// Priority 3 (leftover time): lazy object queue (other rooms).
	// Hard time slice: at most ~12 ms per frame — when nothing needs
	// loading the whole block costs only a few cache lookups.
	uint32 hdPfT0 = g_system->getMillis();
	{
		uint32 pfStart = _system->getMillis();
		// Nur die Restzeit des Bildes benutzen. Ziel sind 33 ms je Bild, also 30 Bilder je
		// Sekunde. Vorher stand hier ein festes Budget von 12 ms, gemessen waren es aber
		// 21 bis 34 ms, weil ein begonnener Ladevorgang nicht mehr abbricht. Unter Last
		// gibt die Vorladung damit nach, in ruhigen Bildern holt sie auf. Fehlende
		// Texturen laedt der Zeichenweg weiterhin selbst nach, es geht also nichts verloren.
		const uint32 hdFrameTargetMs = 33;
		uint32 hdFrameUsed = _system->getMillis() - g_hdFrameStartMs;
		const uint32 pfSliceMs = hdFrameUsed < hdFrameTargetMs ? (hdFrameTargetMs - hdFrameUsed) : 0;
		// Reihenfolge: Vorgabe prueft die Restzeit VOR dem Laden. Vorher stand die Pruefung
		// danach, damit hat jeder sichtbare Akteur auch in einem Bild ohne Restzeit noch ein
		// Cel geladen (Raum 85: 85 ms Nachladung nach 250 ms Komposition, also 335 ms Runde).
		// M4 (Gruppe 3): festes Budget-Verhalten ohne Messschalter. Es gilt
		// nur die Restzeit des Bildes; das alte Fest-Budget (auch ohne
		// Restzeit laden) ist entfernt.
		// Weg (b) aus Aufgabe 11: ein Hintergrund-Worker dekodiert die naechsten Cels,
		// unabhaengig vom Bildtakt. Im kalten Raum ist die Restzeit null, der Vorlauf
		// stand dort bisher still und der Zeichenweg dekodierte jedes Cel selbst.
		// Fest: 32 Cels je Auftrag (das war schon die Vorgabe ohne Schalter).
		const int pfAsync = 32;
		// Fertige Hintergrund-Cels eintragen (nur Cache-Eintraege, kein Dekode). Die Wirkung
		// steht in der Zeile "kostuemzugriffe": Dekodes im Zeichenweg, Raum 84 98 -> 12.
		if (_hdCostumeManager && _hdCostumeManager->isEnabled())
			_hdCostumeManager->pumpAsync();
		bool pfBudget = pfSliceMs > 0;
		if (_hdCostumeManager && _hdCostumeManager->isEnabled()) {
			for (int ai = 0; ai < _numActors; ai++) {
				Actor *a = _actors[ai];
				if (!a || a->_costume == 0 || !a->_visible)
					continue;
				// 1) current cels first — the animation needs them NOW
				Graphics::Surface tmpSurf;
				for (int li = 0; li < a->_hdNumLimbs && li < 16 && pfBudget; li++) {
					int cel = a->_hdLimbCel[li];
					if (cel <= 0)
						continue;
					if (!_hdCostumeManager->isFrameCached(a->_costume, cel)) {
						if (_system->getMillis() - pfStart >= pfSliceMs) {
							pfBudget = false;
							break;
						}
						_hdCostumeManager->loadCostume(a->_costume, cel, tmpSurf, nullptr, nullptr, nullptr, nullptr, "prefetch");
						tmpSurf.free();
						if (_system->getMillis() - pfStart >= pfSliceMs) {
							pfBudget = false;
							break;
						}
					}
				}
				// 2) future frames: im kalten Raum (keine Restzeit) uebernimmt das der
				// Hintergrund-Worker, sonst wie bisher ein Cel je Bild im Takt.
				if (pfAsync > 0 && pfSliceMs == 0) {
					int cel = 0;
					for (int li = 0; li < a->_hdNumLimbs && li < 16; li++)
						if (a->_hdLimbCel[li] > 0) {
							cel = a->_hdLimbCel[li];
							break;
						}
					_hdCostumeManager->requestAsync(a->_costume, cel, pfAsync);
				} else if (pfBudget && _hdCostumeManager->preloadNext(a->_costume)) {
					if (_system->getMillis() - pfStart >= pfSliceMs)
						pfBudget = false;
				}
			}
		}
		// 3) lazy object queue with leftover time
		if (pfBudget && _hdObjectManager && _hdObjectManager->isEnabled()) {
			uint32 budget = 4;
			while (budget > 0 && _system->getMillis() - pfStart < pfSliceMs) {
				if (!_hdObjectManager->loadNextQueued(1))
					break;
				budget--;
			}
		}
	}
	// Eigenanteil der Vorladung an der Bildzeit, damit sie nicht im Composite verschwindet.
	{
		uint32 pfT = g_system->getMillis() - hdPfT0;
		static uint32 hdPfSum = 0, hdPfMax = 0, hdPfN = 0;
		hdPfSum += pfT;
		hdPfN++;
		if (pfT > hdPfMax) hdPfMax = pfT;
		if (hdPfN >= 30) {
			hdPrintf("hdperf: vorladung %u ms im Schnitt, max %u ms (%u Bilder)",
			         hdPfSum / hdPfN, hdPfMax, hdPfN);
			hdPfSum = 0; hdPfMax = 0; hdPfN = 0;
		}
	}
}

void ScummEngine::hdAppendDebugLog(const char *msg, int len) {
	// Append to buffer. Flushed to file at end of each frame in renderHDComposite.
	// No size limit — buffer is cleared every frame so it never grows unbounded.
	_hdDebugLog += Common::String(msg, len);
}

void ScummEngine::hdPrintf(const char* fmt, ...) {
	char buf[512];
	int prefix = snprintf(buf, sizeof(buf), "F=%d ", _hdFrameCount);
	va_list args;
	va_start(args, fmt);
	int n = vsnprintf(buf + prefix, sizeof(buf) - prefix - 1, fmt, args);
	va_end(args);
	if (n > 0) {
		buf[prefix + n] = '\n';
		hdAppendDebugLog(buf, prefix + n + 1);
	}
}

void ScummEngine::hdPerfLogf(const char* fmt, ...) {
	char buf[512];
	va_list args;
	va_start(args, fmt);
	vsnprintf(buf, sizeof(buf), fmt, args);
	va_end(args);
	hdPrintf("%s", buf);
}

void ScummEngine::hdDebugDump() {
	return; // DISABLED: was writing ~60MB per frame — no-op to stop I/O
	Common::DumpFile df;
	char path[256];

	// Write dumps to <project>/logs/ (resolve from hd_path up to project root)
	Common::String dumpDir;
	if (_hdAssetManager->isEnabled()) {
		Common::FSNode hdNode(hdPathFromString(_hdAssetManager->getHDPath()));
		// Use Common::Path for safe string-based directory traversal instead of
		// FSNode::getParent(), which can assert on empty paths at Windows UNC
		// share roots (e.g. \\server\share). On such paths, getParent().getParent()
		// walks past the share root and produces an empty path.
		Common::Path hdNodePath = hdNode.getPath();
		Common::Path parentPath = hdNodePath.getParent();
		Common::Path grandparentPath = parentPath.getParent();
		dumpDir = grandparentPath.toString('/');
		if (dumpDir.empty()) {
			// Cannot resolve project root (UNC path too short); use hd_path directly
			dumpDir = _hdAssetManager->getHDPath();
		}
		while (dumpDir.size() > 0 && (dumpDir.lastChar() == '/' || dumpDir.lastChar() == '\\'))
			dumpDir.deleteLastChar();
		dumpDir += "/logs";
	} else {
		dumpDir = ".";
	}
	// Ensure logs/ directory exists
	Common::FSNode logDir(hdPathFromString(dumpDir));
	if (!logDir.exists())
		logDir.createDirectory();

	// 1. Dump HD composite surface (before cursor)
	Graphics::Surface *screen = _system->lockScreen();
	if (screen) {
		snprintf(path, sizeof(path), "%s/hd_dump_%d_composite.raw", dumpDir.c_str(), _hdFrameCount);
		df.open(Common::Path(path));
		df.write(screen->getPixels(), screen->h * screen->pitch);
		df.close();
		_system->unlockScreen();
		warning("HD DEBUG: composite saved to %s (%dx%d)", path, screen->w, screen->h);
	}
	
	// 2. Dump HD composite surface (our internal 32-bit surface)
	snprintf(path, sizeof(path), "%s/hd_dump_%d_hdcomposite.raw", dumpDir.c_str(), _hdFrameCount);
	if (_hdComposite.getPixels()) {
		df.open(Common::Path(path));
		df.write(_hdComposite.getPixels(), _hdComposite.h * _hdComposite.pitch);
		df.close();
		warning("HD DEBUG: hdcomposite saved to %s (%dx%d)", path, _hdComposite.w, _hdComposite.h);
	}
	
	// 3. Dump clean background + valid mask
	VirtScreen *vs = &_virtscr[kMainVirtScreen];
	snprintf(path, sizeof(path), "%s/hd_dump_%d_clean.raw", dumpDir.c_str(), _hdFrameCount);
	if (_hdCleanBackground.getPixels()) {
		df.open(Common::Path(path));
		df.write(_hdCleanBackground.getPixels(), _hdCleanBackground.h * _hdCleanBackground.pitch);
		df.close();
		warning("HD DEBUG: clean saved to %s (%dx%d)", path, _hdCleanBackground.w, _hdCleanBackground.h);
	}
	
	// 4. Dump cleanValid mask
	snprintf(path, sizeof(path), "%s/hd_dump_%d_valid.raw", dumpDir.c_str(), _hdFrameCount);
	if (_hdCleanValid && _hdCleanValidSize > 0) {
		df.open(Common::Path(path));
		df.write(_hdCleanValid, _hdCleanValidSize);
		df.close();
		warning("HD DEBUG: valid mask saved to %s (%d bytes)", path, _hdCleanValidSize);
	}
	
	// 5. Dump game virtual screen (8-bit)
	snprintf(path, sizeof(path), "%s/hd_dump_%d_virtscr.raw", dumpDir.c_str(), _hdFrameCount);
	df.open(Common::Path(path));
	for (int y = 0; y < vs->h; y++) {
		df.write(vs->getBasePtr(0, y), _screenWidth);
	}
	df.close();
	warning("HD DEBUG: virtscr saved to %s", path);
	
	// 6. Dump palette
	snprintf(path, sizeof(path), "%s/hd_dump_%d_palette.txt", dumpDir.c_str(), _hdFrameCount);
	df.open(Common::Path(path));
	char line[64];
	for (int i = 0; i < 256; i++) {
		snprintf(line, sizeof(line), "%3d %3d %3d %3d\n", i,
			(int)_currentPalette[i*3], (int)_currentPalette[i*3+1], (int)_currentPalette[i*3+2]);
		df.write(line, strlen(line));
	}
	df.close();
	
	// 7. Dump engine state
	snprintf(path, sizeof(path), "%s/hd_dump_%d_state.txt", dumpDir.c_str(), _hdFrameCount);
	df.open(Common::Path(path));
	snprintf(line, sizeof(line), "frame=%d room=%d hdRoom=%d hdScale=%d\n",
		_hdFrameCount, _currentRoom, _hdCurrentRoom, _hdScale);
	df.write(line, strlen(line));
	snprintf(line, sizeof(line), "screen=%dx%d roomW=%d roomH=%d\n",
		_screenWidth, _screenHeight, _roomWidth, _roomHeight);
	df.write(line, strlen(line));
	snprintf(line, sizeof(line), "camera=(%d,%d) xstart=%d screenStartStrip=%d\n",
		camera._cur.x, camera._cur.y, vs->xstart, _screenStartStrip);
	df.write(line, strlen(line));
	snprintf(line, sizeof(line), "mouse=(%d,%d) hdBg=(%dx%d) composite=(%dx%d)\n",
		_mouse.x, _mouse.y,
		_hdBackgroundSurface.w, _hdBackgroundSurface.h,
		_hdComposite.w, _hdComposite.h);
	df.write(line, strlen(line));
	snprintf(line, sizeof(line), "hdBgPixels=%d cleanPixels=%d cleanValid=%d\n",
		_hdBackgroundSurface.getPixels() ? 1 : 0,
		_hdCleanBackground.getPixels() ? 1 : 0,
		_hdCleanValid ? 1 : 0);
	df.write(line, strlen(line));
	snprintf(line, sizeof(line), "actorCount=%d fullRedraw=%d bgNeedsRedraw=%d\n",
		_numActors, _fullRedraw ? 1 : 0, _bgNeedsRedraw ? 1 : 0);
	df.write(line, strlen(line));
	df.close();
	
	// Signal to OGL backend to capture framebuffer after next updateScreen()
	
	warning("HD DEBUG: state saved to %s", path);
}

void ScummEngine::hdDumpSDComposite() {
    // Render the 8-bit VirtScreen as-is (SD only, no HD assets)
    // This is the "SD fallback" — just palette-mapped 8-bit → 32-bit RGBA
    VirtScreen *vs = &_virtscr[kMainVirtScreen];
    int hdW = _hdBackgroundSurface.getPixels() ? _hdBackgroundSurface.w : _screenWidth * _hdScale;
    int hdH = _hdBackgroundSurface.getPixels() ? _hdBackgroundSurface.h : _screenHeight * _hdScale;

    Graphics::PixelFormat rgbaFmt(4, 8, 8, 8, 8, 0, 8, 16, 24);
    Graphics::Surface sdComposite;
    sdComposite.create(hdW, hdH, rgbaFmt);

    int visW = _screenWidth;
    int visH = _screenHeight;

    // Scale 8-bit VirtScreen to HD resolution using current palette
    for (int dy = 0; dy < hdH; dy++) {
        int sy = dy * visH / hdH;
        sy = CLIP(sy, 0, visH - 1);
        uint32 *dstRow = (uint32 *)sdComposite.getBasePtr(0, dy);
        for (int dx = 0; dx < hdW; dx++) {
            int sx = dx * visW / hdW;
            sx = CLIP(sx, 0, visW - 1);
            uint8 p = *(const uint8 *)vs->getBasePtr(0 + sx, sy);
            uint8 r = _currentPalette[p * 3 + 0];
            uint8 g = _currentPalette[p * 3 + 1];
            uint8 b = _currentPalette[p * 3 + 2];
            dstRow[dx] = r | (g << 8) | (b << 16) | (0xFF << 24);
        }
    }

    // Compute pixel diff between HD composite and SD composite
    int diffPixels = 0;
    int totalPixels = hdW * hdH;
    // Also count per-region diffs
    int bgDiffPixels = 0;   // top 75% (background region)
    int fgDiffPixels = 0;   // bottom 25% (foreground/UI region)

    for (int y = 0; y < hdH; y++) {
        uint32 *hdRow = (uint32 *)_hdComposite.getBasePtr(0, y);
        uint32 *sdRow = (uint32 *)sdComposite.getBasePtr(0, y);
        for (int x = 0; x < hdW; x++) {
            uint32 hdPix = hdRow[x];
            uint32 sdPix = sdRow[x];
            // Compare RGB, ignore alpha
            uint8 hdR = hdPix & 0xFF, sdR = sdPix & 0xFF;
            uint8 hdG = (hdPix >> 8) & 0xFF, sdG = (sdPix >> 8) & 0xFF;
            uint8 hdB = (hdPix >> 16) & 0xFF, sdB = (sdPix >> 16) & 0xFF;
            int dr = abs((int)hdR - (int)sdR);
            int dg = abs((int)hdG - (int)sdG);
            int db = abs((int)hdB - (int)sdB);
            if (dr + dg + db > 30) { // threshold: pixels differ significantly
                diffPixels++;
                if (y < hdH * 3 / 4)
                    bgDiffPixels++;
                else
                    fgDiffPixels++;
            }
        }
    }

    // Also generate a diff visualization (red = changed pixels)
    Graphics::Surface diffVis;
    diffVis.create(hdW, hdH, rgbaFmt);
    for (int y = 0; y < hdH; y++) {
        uint32 *hdRow = (uint32 *)_hdComposite.getBasePtr(0, y);
        uint32 *sdRow = (uint32 *)sdComposite.getBasePtr(0, y);
        uint32 *diffRow = (uint32 *)diffVis.getBasePtr(0, y);
        for (int x = 0; x < hdW; x++) {
            uint32 hdPix = hdRow[x];
            uint32 sdPix = sdRow[x];
            uint8 hdR = hdPix & 0xFF, sdR = sdPix & 0xFF;
            uint8 hdG = (hdPix >> 8) & 0xFF, sdG = (sdPix >> 8) & 0xFF;
            uint8 hdB = (hdPix >> 16) & 0xFF, sdB = (sdPix >> 16) & 0xFF;
            int dr = abs((int)hdR - (int)sdR);
            int dg = abs((int)hdG - (int)sdG);
            int db = abs((int)hdB - (int)sdB);
            if (dr + dg + db > 30) {
                // Red pixel where HD differs from SD
                diffRow[x] = 0xFF | (0x00 << 8) | (0x00 << 16) | (0xFF << 24);
            } else {
                // Grayscale of the SD version for context
                uint8 gray = (uint8)((sdR + sdG + sdB) / 3);
                diffRow[x] = gray | (gray << 8) | (gray << 16) | (0xFF << 24);
            }
        }
    }

    // Save dumps
    Common::DumpFile df;
    char path[256];
    Common::String dumpDir;
    if (_hdAssetManager->isEnabled()) {
        Common::FSNode hdNode(hdPathFromString(_hdAssetManager->getHDPath()));
        // Use Common::Path for safe string-based directory traversal instead of
        // FSNode::getParent(), which can assert on empty paths at Windows UNC
        // share roots (e.g. \\server\share). On such paths, getParent().getParent()
        // walks past the share root and produces an empty path.
        Common::Path hdNodePath = hdNode.getPath();
        Common::Path parentPath = hdNodePath.getParent();
        Common::Path grandparentPath = parentPath.getParent();
        dumpDir = grandparentPath.toString('/');
        if (dumpDir.empty()) {
            // Cannot resolve project root (UNC path too short); use hd_path directly
            dumpDir = _hdAssetManager->getHDPath();
        }
        while (dumpDir.size() > 0 && (dumpDir.lastChar() == '/' || dumpDir.lastChar() == '\\'))
            dumpDir.deleteLastChar();
        dumpDir += "/logs";
    } else {
        dumpDir = ".";
    }

    // Save SD composite
    snprintf(path, sizeof(path), "%s/hd_dump_%d_sdcomposite.raw", dumpDir.c_str(), _hdFrameCount);
    df.open(Common::Path(path));
    df.write(sdComposite.getPixels(), sdComposite.h * sdComposite.pitch);
    df.close();

    // Dump each visible actor's costume from the 8-bit virtual screen as PNG
    if (_hdFrameCount == 30) {
        VirtScreen &vs = _virtscr[kMainVirtScreen];
        int visW = vs.w;
        int visH = vs.h;
        // Save palette for Python renderer
        snprintf(path, sizeof(path), "%s/hd_dump_palette.txt", dumpDir.c_str());
        df.open(Common::Path(path));
        for (int i = 0; i < 256; i++) {
            char line[64];
            snprintf(line, sizeof(line), "%3d %3d %3d %3d\n", i,
                _currentPalette[i * 3 + 0], _currentPalette[i * 3 + 1], _currentPalette[i * 3 + 2]);
            df.writeString(line);
        }
        df.close();

        // Save the full 8-bit virtual screen as raw (palette-indexed)
        snprintf(path, sizeof(path), "%s/hd_dump_virtual_screen.raw", dumpDir.c_str());
        df.open(Common::Path(path));
        for (int y = 0; y < visH; y++) {
            df.write(vs.getBasePtr(0, y), visW);
        }
        df.close();
        hdPrintf("actor_dump: virtual screen %dx%d saved, palette saved", visW, visH);
    }

    // Save diff visualization
    snprintf(path, sizeof(path), "%s/hd_dump_%d_diff.raw", dumpDir.c_str(), _hdFrameCount);
    df.open(Common::Path(path));
    df.write(diffVis.getPixels(), diffVis.h * diffVis.pitch);
    df.close();

    hdPrintf("SDvsHD: diff=%d/%d (%.1f%%) bgDiff=%d fgDiff=%d room=%d",
        diffPixels, totalPixels, diffPixels * 100.0 / totalPixels,
        bgDiffPixels, fgDiffPixels, _currentRoom);

    sdComposite.free();
    diffVis.free();
}

void ScummEngine::restoreBackground(Common::Rect rect, byte backColor) {
	VirtScreen *vs;
	byte *screenBuf;

	if (rect.top < 0)
		rect.top = 0;
	if (rect.left >= rect.right || rect.top >= rect.bottom)
		return;

	if ((vs = findVirtScreen(rect.top)) == nullptr)
		return;

	if (rect.left > vs->w)
		return;

	// Indy4 Amiga always uses the room or verb palette map to match colors to
	// the currently setup palette, thus we need to select it over here too.
	// Done like the original interpreter.
	if (_game.platform == Common::kPlatformAmiga && _game.id == GID_INDY4) {
		if (vs->number == kVerbVirtScreen)
			backColor = _verbPalette[backColor];
		else
			backColor = _roomPalette[backColor];
	}

	// MM NES background color is 0x1d
	if (_game.platform == Common::kPlatformNES) {
		backColor = 0x1d;
	}

	// Convert 'rect' to local (virtual screen) coordinates
	rect.top -= vs->topline;
	rect.bottom -= vs->topline;

	rect.clip(vs->w, vs->h);

	const int height = rect.height();
	const int width = rect.width();

#ifndef DISABLE_TOWNS_DUAL_LAYER_MODE
	if (_game.platform == Common::kPlatformFMTowns && _game.id == GID_MONKEY && vs->number == kVerbVirtScreen && rect.bottom <= 154)
		rect.right = 319;
#endif

	markRectAsDirty(vs->number, rect, USAGE_BIT_RESTORED);

	screenBuf = vs->getPixels(rect.left, rect.top);

	if (!height)
		return;

	if (vs->hasTwoBuffers && _currentRoom != 0 && isLightOn()) {
		blit(screenBuf, vs->pitch, vs->getBackPixels(rect.left, rect.top), vs->pitch, width, height, vs->format.bytesPerPixel);
		if (vs->number == kMainVirtScreen && _charset->_hasMask) {
#ifndef DISABLE_TOWNS_DUAL_LAYER_MODE
			if (_game.platform == Common::kPlatformFMTowns) {
				byte *mask = (byte *)_textSurface.getBasePtr(rect.left * _textSurfaceMultiplier, (rect.top + vs->topline) * _textSurfaceMultiplier);
				fill(mask, _textSurface.pitch, 0, width * _textSurfaceMultiplier, height * _textSurfaceMultiplier, _textSurface.format.bytesPerPixel);
			} else
#endif
			{
				byte *mask = (byte *)_textSurface.getBasePtr(rect.left, rect.top - _screenTop);
				fill(mask, _textSurface.pitch, CHARSET_MASK_TRANSPARENCY, width * _textSurfaceMultiplier, height * _textSurfaceMultiplier, _textSurface.format.bytesPerPixel);
			}
		}
	} else {
#ifndef DISABLE_TOWNS_DUAL_LAYER_MODE
		if (_game.platform == Common::kPlatformFMTowns) {
			backColor |= (backColor << 4);
			byte *mask = (byte *)_textSurface.getBasePtr(rect.left * _textSurfaceMultiplier, (rect.top + vs->topline) * _textSurfaceMultiplier);
			fill(mask, _textSurface.pitch, backColor, width * _textSurfaceMultiplier, height * _textSurfaceMultiplier, _textSurface.format.bytesPerPixel);
		}
#endif

		if (_macScreen) {
			byte *mask = (byte *)_textSurface.getBasePtr(rect.left * _textSurfaceMultiplier, (rect.top + vs->topline) * _textSurfaceMultiplier);
			fill(mask, _textSurface.pitch, CHARSET_MASK_TRANSPARENCY, width * _textSurfaceMultiplier, height * _textSurfaceMultiplier, _textSurface.format.bytesPerPixel);
		}

		if (_game.features & GF_16BIT_COLOR)
			fill(screenBuf, vs->pitch, _16BitPalette[backColor], width, height, vs->format.bytesPerPixel);
		else
			fill(screenBuf, vs->pitch, backColor, width, height, vs->format.bytesPerPixel);
	}
}

void ScummEngine::restoreCharsetBg() {
	_nextLeft = _string[0].xpos;
	_nextTop = _string[0].ypos + _screenTop;

	if (_charset->_hasMask || _postGUICharMask) {
		_postGUICharMask = false;
		_charset->_hasMask = false;
		_charset->_str.left = -1;
		_charset->_left = -1;

		if (_macGui && _game.id == GID_INDY3 && _charset->_textScreenID == kTextVirtScreen) {
			mac_undrawIndy3TextBox();
			return;
		}

		// Restore background on the whole text area. This code is based on
		// restoreBackground(), but was changed to only restore those parts which are
		// currently covered by the charset mask.

		VirtScreen *vs = &_virtscr[_charset->_textScreenID];
		if (!vs->h)
			return;

		markRectAsDirty(vs->number, Common::Rect(vs->w, vs->h), USAGE_BIT_RESTORED);

		byte *screenBuf = vs->getPixels(0, 0);

		if (vs->hasTwoBuffers && _currentRoom != 0 && isLightOn()) {
			if (vs->number != kMainVirtScreen) {
				// Restore from back buffer
				const byte *backBuf = vs->getBackPixels(0, 0);
				blit(screenBuf, vs->pitch, backBuf, vs->pitch, vs->w, vs->h, vs->format.bytesPerPixel);
			}
		} else {
			if (!(_game.version < 4 && _messageBannerActive && (getCurrentLights() & LIGHTMODE_flashlight_on))) {
				// Clear area
				if (_game.platform == Common::kPlatformNES)
					memset(screenBuf, 0x1d, vs->h * vs->pitch);
				else
					memset(screenBuf, 0, vs->h * vs->pitch);
			}
		}

		if (vs->hasTwoBuffers || _macScreen) {
			// Clean out the charset mask
			clearTextSurface();
		}
	}
}

void ScummEngine::clearCharsetMask() {
	memset(getResourceAddress(rtBuffer, 9), 0, _gdi->_imgBufOffs[1]);
}

void ScummEngine::clearTextSurface() {
	towns_fillTopLayerRect(0, 0, _textSurface.w, _textSurface.h, 0);
	fill((byte *)_textSurface.getPixels(), _textSurface.pitch,
#ifndef DISABLE_TOWNS_DUAL_LAYER_MODE
		_game.platform == Common::kPlatformFMTowns ? 0 :
#endif
		CHARSET_MASK_TRANSPARENCY,  _textSurface.w, _textSurface.h, _textSurface.format.bytesPerPixel);
}

byte *ScummEngine::getMaskBuffer(int x, int y, int z) {
	return _gdi->getMaskBuffer((x + _virtscr[kMainVirtScreen].xstart) / 8, y, z);
}

byte *Gdi::getMaskBuffer(int x, int y, int z) {
	return _vm->getResourceAddress(rtBuffer, 9)
			+ x + y * _numStrips + _imgBufOffs[z];
}


#pragma mark -
#pragma mark --- Misc ---
#pragma mark -

static void blit(byte *dst, int dstPitch, const byte *src, int srcPitch, int w, int h, uint8 bitDepth) {
	assert(w > 0);
	assert(h > 0);
	assert(src != nullptr);
	assert(dst != nullptr);

	if ((w * bitDepth == srcPitch) && (w * bitDepth == dstPitch)) {
		memcpy(dst, src, w * h * bitDepth);
	} else {
		do {
			memcpy(dst, src, w * bitDepth);
			dst += dstPitch;
			src += srcPitch;
		} while (--h);
	}
}

static void fill(byte *dst, int dstPitch, uint16 color, int w, int h, uint8 bitDepth) {
	assert(h > 0);
	assert(dst != nullptr);

	if (bitDepth == 2) {
		do {
			for (int i = 0; i < w; i++)
				WRITE_UINT16(dst + i * 2, color);
			dst += dstPitch;
		} while (--h);
	} else {
		if (w == dstPitch) {
			memset(dst, color, w * h);
		} else {
			do {
				memset(dst, color, w);
				dst += dstPitch;
			} while (--h);
		}
	}
}

#ifdef USE_ARM_GFX_ASM

#define copy8Col(A,B,C,D,E) asmCopy8Col(A,B,C,D,E)

#else

static void copy8Col(byte *dst, int dstPitch, const byte *src, int height, uint8 bitDepth) {

	do {
#if defined(SCUMM_NEED_ALIGNMENT)
		memcpy(dst, src, 8 * bitDepth);
#else
		((uint32 *)dst)[0] = ((const uint32 *)src)[0];
		((uint32 *)dst)[1] = ((const uint32 *)src)[1];
		if (bitDepth == 2) {
			((uint32 *)dst)[2] = ((const uint32 *)src)[2];
			((uint32 *)dst)[3] = ((const uint32 *)src)[3];
		}
#endif
		dst += dstPitch;
		src += dstPitch;
	} while (--height);
}

#endif /* USE_ARM_GFX_ASM */

static void clear8Col(byte *dst, int dstPitch, int height, uint8 bitDepth) {
	do {
#if defined(SCUMM_NEED_ALIGNMENT)
		if (g_scumm->_game.platform == Common::kPlatformNES)
			memset(dst, 0x1d, 8 * bitDepth);
		else
			memset(dst, 0, 8 * bitDepth);
#else
		if (g_scumm->_game.platform == Common::kPlatformNES) {
			memset(dst, 0x1d, 8 * bitDepth);
		} else {
			((uint32*)dst)[0] = 0;
			((uint32*)dst)[1] = 0;
			if (bitDepth == 2) {
				((uint32*)dst)[2] = 0;
				((uint32*)dst)[3] = 0;
			}
		}
#endif
		dst += dstPitch;
	} while (--height);
}

void ScummEngine::drawBox(int x, int y, int x2, int y2, int color) {
	int width, height;
	VirtScreen *vs;
	byte *backbuff, *bgbuff;

	if ((vs = findVirtScreen(y)) == nullptr)
		return;

	if (_game.version == 8) {
		width = _screenWidth + 8;
		height = _screenHeight;
		int effX2 = x2;
		int effX;
		if (width >= x2) {
			effX = x;
		} else {
			effX2 = width;
			effX = x;
			if (x < 0)
				effX = 0;
		}
		backbuff = vs->getPixels(effX, y + _screenTop);
		fill(backbuff, vs->pitch, color, effX2, y2, vs->format.bytesPerPixel);
		markRectAsDirty(vs->number, effX, effX + effX2, y + _screenTop, y + y2 + _screenTop);
		return;
	}

	// Indy4 Amiga always uses the room or verb palette map to match colors to
	// the currently setup palette, thus we need to select it over here too.
	// Done like the original interpreter.
	if (_game.platform == Common::kPlatformAmiga && _game.id == GID_INDY4) {
		if (vs->number == kVerbVirtScreen)
			color = _verbPalette[color];
		else
			color = _roomPalette[color];
	}

	if (x > x2)
		SWAP(x, x2);

	if (y > y2)
		SWAP(y, y2);

	x2++;
	y2++;

	// Adjust for the topline of the VirtScreen
	y -= vs->topline;
	y2 -= vs->topline;

	// Clip the coordinates
	if (x < 0)
		x = 0;
	else if (x >= vs->w)
		return;

	if (x2 < 0)
		return;
	else if (x2 > vs->w)
		x2 = vs->w;

	if (y < 0)
		y = 0;
	else if (y > vs->h)
		return;

	if (y2 < 0)
		return;
	else if (y2 > vs->h)
		y2 = vs->h;

	width = x2 - x;
	height = y2 - y;

	// This will happen in the Sam & Max intro - see bug #1797 - where
	// it would trigger an assertion in blit().

	if (width <= 0 || height <= 0)
		return;

#ifndef DISABLE_TOWNS_DUAL_LAYER_MODE
	// Some FM-Towns games draw directly on layer 2, without setting the virtscreen dirty, bypassing the normal drawing
	// routines. It can make a difference, e. g. bug no. 15027 ("INDY3 (FMTowns): Map lines are drawn incorrectly, plus
	// more issues when leaving Germany"). Making the virtscreen dirty, would cause some wrong colors, due to the way the
	// scripts handle the shadow palette there.
	if (!_townsScreen || _game.platform != Common::kPlatformFMTowns || _game.version != 3 || vs->number == kTextVirtScreen)
#endif
		markRectAsDirty(vs->number, x, x2, y, y2);

	backbuff = vs->getPixels(x, y);
	bgbuff = vs->getBackPixels(x, y);

	// A check for -1 might be wrong in all cases since o5_drawBox() in its current form
	// is definitely not capable of passing a parameter of -1 (color range is 0 - 255).
	// Just to make sure I don't break anything I restrict the code change to FM-Towns
	// version 5 games where this change is necessary to fix certain long standing bugs.
	if (color == -1
#ifndef DISABLE_TOWNS_DUAL_LAYER_MODE
		|| (color >= 254 && _game.platform == Common::kPlatformFMTowns && (_game.id == GID_MONKEY2 || _game.id == GID_INDY4))
#endif
		) {
#ifndef DISABLE_TOWNS_DUAL_LAYER_MODE
		if (_game.platform == Common::kPlatformFMTowns) {
			if (color == 254)
				towns_setupPalCycleField(x, y, x2, y2);
		} else
#endif
		{
			if (vs->number != kMainVirtScreen)
				error("can only copy bg to main window");

			blit(backbuff, vs->pitch, bgbuff, vs->pitch, width, height, vs->format.bytesPerPixel);
			if (_charset->_hasMask) {
				byte *mask = (byte *)_textSurface.getBasePtr(x * _textSurfaceMultiplier, (y - _screenTop) * _textSurfaceMultiplier);
				fill(mask, _textSurface.pitch, CHARSET_MASK_TRANSPARENCY, width * _textSurfaceMultiplier, height * _textSurfaceMultiplier, _textSurface.format.bytesPerPixel);
			}
		}
	} else if (_game.heversion >= 72) {
		// Flags are used for different methods in HE games
		uint32 colorToBack         = (!(_game.heversion > 99 || _isHE995)) ? 0x8000 : 0x1000000;
		uint32 colorCopyForeToBack = (!(_game.heversion > 99 || _isHE995)) ? 0x4000 : 0x2000000;
		uint32 colorCopyBackToFore = (!(_game.heversion > 99 || _isHE995)) ? 0x2000 : 0x4000000;

		uint32 flags = color;
		if (flags & colorCopyBackToFore) {
			blit(backbuff, vs->pitch, bgbuff, vs->pitch, width, height, vs->format.bytesPerPixel);
		} else if (flags & colorCopyForeToBack) {
			blit(bgbuff, vs->pitch, backbuff, vs->pitch, width, height, vs->format.bytesPerPixel);
		} else if (flags & colorToBack) {
			flags &= (flags & 0x1000000) ? 0xFFFFFF : 0x7FFF;
			fill(backbuff, vs->pitch, flags, width, height, vs->format.bytesPerPixel);
			fill(bgbuff, vs->pitch, flags, width, height, vs->format.bytesPerPixel);
		} else {
			fill(backbuff, vs->pitch, flags, width, height, vs->format.bytesPerPixel);
		}
	} else if (_game.heversion >= 60) {
		// Flags are used for different methods in HE games
		uint16 flags = color;
		if (flags & 0x2000) {
			blit(backbuff, vs->pitch, bgbuff, vs->pitch, width, height, vs->format.bytesPerPixel);
		} else if (flags & 0x4000) {
			blit(bgbuff, vs->pitch, backbuff, vs->pitch, width, height, vs->format.bytesPerPixel);
		} else if (flags & 0x8000) {
			flags &= 0x7FFF;
			fill(backbuff, vs->pitch, flags, width, height, vs->format.bytesPerPixel);
			fill(bgbuff, vs->pitch, flags, width, height, vs->format.bytesPerPixel);
		} else {
			fill(backbuff, vs->pitch, flags, width, height, vs->format.bytesPerPixel);
		}
	} else {
		if (_game.features & GF_16BIT_COLOR) {
			fill(backbuff, vs->pitch, _16BitPalette[color], width, height, vs->format.bytesPerPixel);
		} else {
#ifndef DISABLE_TOWNS_DUAL_LAYER_MODE
			if (_game.platform == Common::kPlatformFMTowns) {
				if (_game.version == 3 && vs->number != kTextVirtScreen) {
					// The original FM-Towns v3 interpreter overdraws both width
					// and height by 1 pixel. I don't know if it is voluntary or
					// not, so I have added safety checks.
					if (x + width < vs->w)
						width++;
					if (y + height < vs->h)
						height++;
				}

				color = ((color & 0x0f) << 4) | (color & 0x0f);
				// Some FM-Towns games draw directly on layer 2, without setting the virtscreeb dirty, bypassing the
				// normal drawing routines. It can make a difference, e. g. bug no. 15027 ("INDY3 (FMTowns): Map lines
				// are drawn incorrectly, plus more issues when leaving Germany"). Making the virtscreen dirty, would
				// cause some wrong colors, due to the way the scripts handle the shadow palette there.
				if (_game.version == 3 && vs->number != kTextVirtScreen) {
					towns_fillTopLayerRect(x * _textSurfaceMultiplier,
						(y - _screenTop + vs->topline) * _textSurfaceMultiplier, width * _textSurfaceMultiplier, height * _textSurfaceMultiplier, color);
					// We still need to continue and make the same changes to the textSurface (the original FM-Towns
					// SCUMM3 interpreters don't have that, everything goes directly onto screen layer 2 there).
				}

				if (vs->number == kBannerVirtScreen) {
					byte *mask = _virtscr[kBannerVirtScreen].getPixels(x, y);
					fill(mask, vs->pitch, color, width * _textSurfaceMultiplier, height * _textSurfaceMultiplier, vs->format.bytesPerPixel);
				} else {
					byte *mask = (byte *)_textSurface.getBasePtr(x * _textSurfaceMultiplier, (y - _screenTop + vs->topline) * _textSurfaceMultiplier);
					fill(mask, _textSurface.pitch, color, width * _textSurfaceMultiplier, height * _textSurfaceMultiplier, _textSurface.format.bytesPerPixel);
				}

				if (_game.id != GID_MONKEY && !(_game.version == 3 && vs->number == kTextVirtScreen))
					return;
			}
#endif

			if (_macScreen) {
				byte *mask = (byte *)_textSurface.getBasePtr(x * _textSurfaceMultiplier, (y - _screenTop + vs->topline) * _textSurfaceMultiplier);
				fill(mask, _textSurface.pitch, CHARSET_MASK_TRANSPARENCY, width * _textSurfaceMultiplier, height * _textSurfaceMultiplier, _textSurface.format.bytesPerPixel);
			}

			fill(backbuff, vs->pitch, color, width, height, vs->format.bytesPerPixel);
		}
	}
}

void ScummEngine::drawLine(int x1, int y1, int x2, int y2, int color) {
	if ((_game.platform == Common::kPlatformFMTowns && _game.version == 5) ||
		(_game.platform == Common::kPlatformMacintosh && _game.version > 3)) {
		drawBox(x1, _screenTop + y1, x2, _screenTop + y2, color);
		return;
	}

	int effColor, black, white;
	int effX1, effY1;
	int width, height, widthAccumulator, heightAccumulator, horizontalStrips, originalHeight;
	int nudgeX, nudgeY;

	bool canDrawPixel, noColorSpecified;

	VirtScreen *vs;

	if ((vs = findVirtScreen(y1)) == nullptr)
		return;

	black = getPaletteColorFromRGB(_currentPalette, 0x00, 0x00, 0x00);
	white = getPaletteColorFromRGB(_currentPalette, 0xFC, 0xFC, 0xFC);

	noColorSpecified = false;
	effColor = color;
	if (color == -1) {
		noColorSpecified = true;
		effColor = white;
	}

	effX1 = x1;
	effY1 = y1;
	width = abs(x2 - x1);
	height = abs(y2 - y1);
	originalHeight = height;

	if (height <= width)
		height = width;

	widthAccumulator = 0;
	heightAccumulator = 0;

	drawPixel(vs, x1, y1, effColor);

	if (height >= 0) {
		horizontalStrips = height + 1;
		do {
			widthAccumulator += width;
			canDrawPixel = false;
			heightAccumulator += originalHeight;
			if (widthAccumulator > height) {
				canDrawPixel = true;
				widthAccumulator -= height;
				nudgeX = 1;
				if (x2 - x1 < 0)
					nudgeX = -1;
				effX1 += nudgeX;
			}

			if (heightAccumulator > height) {
				canDrawPixel = true;
				heightAccumulator -= height;
				nudgeY = 1;
				if (y2 - y1 < 0)
					nudgeY = -1;
				effY1 += nudgeY;
			}

			if (canDrawPixel) {
				drawPixel(vs, effX1, effY1, effColor);
				if (noColorSpecified) {
					if (effColor != white)
						effColor = white;
					else
						effColor = black;
				}
			}

			horizontalStrips--;
		} while (horizontalStrips);
	}
}

void ScummEngine::drawPixel(VirtScreen *vs, int x, int y, int16 color, bool useBackbuffer) {
	int factor = _isIndy4Jap ? 0 : 8;
	int wScale = (vs->number == kBannerVirtScreen && _textSurfaceMultiplier == 2) ? 2 : 1;
	if (x >= 0 && y >= 0 && _screenWidth + factor > x && _screenHeight > y) {
		if (useBackbuffer) {
			*(vs->getBackPixels(x, y + _screenTop - vs->topline)) = color;
		} else {
			// Is it elegant to do the kBannerVirtScreen horizontal scaling here like this? Certainly not,
			// but it is just what the original interpreter does. So it will at least not break anything.
			for (int i = 0; i < wScale; ++i)
				*(vs->getPixels(x * wScale + i, y + _screenTop - vs->topline)) = color;
		}
		markRectAsDirty(vs->number, x * wScale, (x + 1) * wScale, y + _screenTop - vs->topline, y + 1 + _screenTop - vs->topline);
	}
}

/**
 * Moves the screen content by the offset specified via dx/dy.
 * Only the region from x=0 till x=height-1 is affected.
 * @param dx	the horizontal offset.
 * @param dy	the vertical offset.
 * @param height	the number of lines which in which the move will be done.
 */
void ScummEngine::moveScreen(int dx, int dy, int height) {
	// Short circuit check - do we have to do anything anyway?
	if ((dx == 0 && dy == 0) || height <= 0)
		return;

	Graphics::Surface *screen = _system->lockScreen();
	if (!screen)
		return;


	if (_macScreen) {
		screen->move(dx, dy, height + _macScreenDrawOffset * 2);

		// Mask the empty part of the screen
		screen->fillRect(Common::Rect(0, 0, screen->pitch, _macScreenDrawOffset * 2), 0);
		screen->fillRect(Common::Rect(0, screen->h - _macScreenDrawOffset * 2, screen->pitch, screen->h), 0);
	} else {
		screen->move(dx, dy, height);
	}

	_system->unlockScreen();
}

void ScummEngine_v5::clearFlashlight() {
	_flashlight.eraseFlag = false;
	_flashlight.buffer = nullptr;
}

static const byte townsCurveData[] = { 0x01, 0x07, 0x0F, 0x1F, 0x3F, 0x7F, 0x7F, 0xFF };

static const byte v1FwdCurveData[] = {
	0x00, 0x00, 0x00, 0x00,
	0x00, 0x00, 0x00, 0xFF,
	0x00, 0x00, 0xFF, 0xFF,
	0x00, 0x00, 0xFF, 0xFF,
	0x00, 0xFF, 0xFF, 0xFF,
	0x00, 0xFF, 0xFF, 0xFF,
	0x00, 0xFF, 0xFF, 0xFF,
	0xFF, 0xFF, 0xFF, 0xFF
};

static const byte v1BkwdCurveData[] = {
	0xFF, 0x00, 0x00, 0x00,
	0xFF, 0xFF, 0x00, 0x00,
	0xFF, 0xFF, 0x00, 0x00,
	0xFF, 0xFF, 0xFF, 0x00,
	0xFF, 0xFF, 0xFF, 0x00,
	0xFF, 0xFF, 0xFF, 0x00,
	0xFF, 0xFF, 0xFF, 0xFF,
	0xFF, 0xFF, 0xFF, 0xFF
};


static const byte v2FwdCurveData[] = {
	0x00, 0x00, 0x00, 0x00,
	0x00, 0x00, 0x0F, 0xFF,
	0x00, 0x00, 0xFF, 0xFF,
	0x00, 0x0F, 0xFF, 0xFF,
	0x00, 0xFF, 0xFF, 0xFF,
	0x0F, 0xFF, 0xFF, 0xFF,
	0x0F, 0xFF, 0xFF, 0xFF,
	0xFF, 0xFF, 0xFF, 0xFF
};

static const byte v2BkwdCurveData[] = {
	0x00, 0x00, 0x00, 0x00,
	0xFF, 0x00, 0x00, 0x00,
	0xFF, 0xFF, 0x00, 0x00,
	0xFF, 0xFF, 0x00, 0x00,
	0xFF, 0xFF, 0xFF, 0x00,
	0xFF, 0xFF, 0xFF, 0x00,
	0xFF, 0xFF, 0xFF, 0x00,
	0xFF, 0xFF, 0xFF, 0xFF
};

static const byte v4FwdCurveData[] = {
	0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
	0x00, 0x00, 0x00, 0x00, 0x00, 0xFF, 0xFF, 0xFF,
	0x00, 0x00, 0x00, 0x00, 0xFF, 0xFF, 0xFF, 0xFF,
	0x00, 0x00, 0x00, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF,
	0x00, 0x00, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF,
	0x00, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF,
	0x00, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF,
	0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF
};

static const byte v4BkwdCurveData[] = {
	0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
	0xFF, 0xFF, 0xFF, 0x00, 0x00, 0x00, 0x00, 0x00,
	0xFF, 0xFF, 0xFF, 0xFF, 0x00, 0x00, 0x00, 0x00,
	0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0x00, 0x00, 0x00,
	0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0x00, 0x00,
	0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0x00,
	0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0x00,
	0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF
};

void ScummEngine_v5::drawFlashlight() {
	int x, y;
	VirtScreen *vs = &_virtscr[kMainVirtScreen];
	byte blackColor = 0x00;

	// NES uses 0x1d for black
	if (g_scumm->_game.platform == Common::kPlatformNES)
		blackColor = 0x1D;

	// Remove the flash light first if it was previously drawn
	if (_flashlight.eraseFlag) {
		if (_flashlight.buffer) {
			fill(_flashlight.buffer, vs->pitch, blackColor, _flashlight.w, _flashlight.h, vs->format.bytesPerPixel);
		}

		markRectAsDirty(kMainVirtScreen, _flashlight.x, _flashlight.x + _flashlight.w,
				_flashlight.y, _flashlight.y + _flashlight.h, USAGE_BIT_DIRTY);

		_flashlight.eraseFlag = false;
	}

	if (_flashlight.xStrips == 0 || _flashlight.yStrips == 0)
		return;

	// Calculate the position of the flashlight.
	if (_game.id == GID_ZAK || _game.id == GID_MANIAC) {
		x = (_mouse.x + vs->xstart);
		y = (_mouse.y - vs->topline);
	} else {
		Actor *a = derefActor(VAR(VAR_EGO), "drawFlashlight");
		x = a->getPos().x;
		y = a->getPos().y;
	}

	// The original only shows the flashlight in locations whose:
	// - X position is a multiple of 8;
	// - Y position is a multiple of 2.
	//
	// FM-Towns doesn't seem to do so...
	if (_game.platform != Common::kPlatformFMTowns) {
		x &= ~7;
		y &= ~1;
	}

	_flashlight.w = _flashlight.xStrips * 8;
	_flashlight.h = _flashlight.yStrips * 8;
	_flashlight.x = x - _flashlight.w / 2 - _screenStartStrip * 8;
	_flashlight.y = y - _flashlight.h / 2;

	if (_game.id == GID_LOOM && _game.version == 3 && _game.platform != Common::kPlatformFMTowns) {
		_flashlight.x += 4;
		_flashlight.y -= 12;
	}

	// Clip the flashlight at the borders
	if (_flashlight.x < 0)
		_flashlight.x = 0;
	else if (_flashlight.x + _flashlight.w > _gdi->_numStrips * 8)
		_flashlight.x = _gdi->_numStrips * 8 - _flashlight.w;
	if (_flashlight.y < 0)
		_flashlight.y = 0;
	else if (_flashlight.y + _flashlight.h> vs->h)
		_flashlight.y = vs->h - _flashlight.h;

	// Redraw any actors "under" the flashlight
	for (int i = _flashlight.x / 8; i < (_flashlight.x + _flashlight.w) / 8; i++) {
		assert(0 <= i && i < _gdi->_numStrips);
		setGfxUsageBit(_screenStartStrip + i, USAGE_BIT_DIRTY);
		vs->tdirty[i] = 0;
		vs->bdirty[i] = vs->h;
	}

	byte *bgbak;
	_flashlight.buffer = vs->getPixels(_flashlight.x, _flashlight.y);
	bgbak = vs->getBackPixels(_flashlight.x, _flashlight.y);

	blit(_flashlight.buffer, vs->pitch, bgbak, vs->pitch, _flashlight.w, _flashlight.h, vs->format.bytesPerPixel);

	// Apple IIGS, C64 & NES does not round the flashlight
	if (_game.platform != Common::kPlatformApple2GS && _game.platform != Common::kPlatformC64 && _game.platform != Common::kPlatformNES) {
		// Round the corners. Different versions have different rounding parameters.
		if (vs->format.bytesPerPixel == 1) {
			int width, height, heightLoc;
			byte maskValue;
			bool isIndy3VGA = (_game.id == GID_INDY3 && (_game.features & GF_OLD256));

			height = _flashlight.h - 1;

			byte *buffPtr = _flashlight.buffer;

			if (_game.platform == Common::kPlatformFMTowns) {
				for (int i = 0; i < 8; ++i) {
					heightLoc = vs->pitch * height;
					width = _flashlight.w - 1;

					for (byte j = 128, idx = 0; j; j >>= 1, idx++) {
						if ((j & townsCurveData[i]) != 0)
							maskValue = 0xFF; // Pixel ON
						else
							maskValue = 0x00; // Pixel OFF

						buffPtr[idx] &= maskValue;
						buffPtr[idx + heightLoc] &= maskValue;
						buffPtr[idx + width] &= maskValue;
						buffPtr[idx + width + heightLoc] &= maskValue;

						width -= 2;
					}

					buffPtr += vs->pitch;
					height -= 2;
				}
			} else {
				const byte *fwdCurvePtr, *bkwdCurvePtr;

				switch (_game.version) {
				case 1:
					fwdCurvePtr = v1FwdCurveData;
					bkwdCurvePtr = v1BkwdCurveData;
					break;
				case 2:
					fwdCurvePtr = v2FwdCurveData;
					bkwdCurvePtr = v2BkwdCurveData;
					break;
				case 3:
					if (isIndy3VGA) {
						fwdCurvePtr = v4FwdCurveData;
						bkwdCurvePtr = v4BkwdCurveData;
					} else {
						fwdCurvePtr = v2FwdCurveData;
						bkwdCurvePtr = v2BkwdCurveData;
					}

					break;
				default:
					fwdCurvePtr = bkwdCurvePtr = v4FwdCurveData;
				}

				if (_game.version <= 3 && !isIndy3VGA) {
					width = _flashlight.w - 8;

					for (int i = 8, curveHorizLine = 0; i > 0; i--, curveHorizLine += 4) {
						heightLoc = vs->pitch * height;

						// v1 and v2 use a nibble mask on an half resolution buffer! ARGH!
						// We have to double the maskings in order to match the original,
						// without handling an half-res flashlight buffer...
						for (byte j = 0, ptInCurveHorizLine = 0; j < 8; j += 2, ptInCurveHorizLine++) {
							// Top left
							buffPtr[j]     &= (fwdCurvePtr[ptInCurveHorizLine + curveHorizLine] & 0xF0) ? 0xFF : 0x00;
							buffPtr[j + 1] &= (fwdCurvePtr[ptInCurveHorizLine + curveHorizLine] & 0x0F) ? 0xFF : 0x00;

							// Bottom left
							buffPtr[j + heightLoc]     &= (fwdCurvePtr[ptInCurveHorizLine + curveHorizLine] & 0xF0) ? 0xFF : 0x00;
							buffPtr[j + heightLoc + 1] &= (fwdCurvePtr[ptInCurveHorizLine + curveHorizLine] & 0x0F) ? 0xFF : 0x00;

							// Top right
							buffPtr[j + width]     &= (bkwdCurvePtr[ptInCurveHorizLine + curveHorizLine] & 0x0F) ? 0xFF : 0x00;
							buffPtr[j + width + 1] &= (bkwdCurvePtr[ptInCurveHorizLine + curveHorizLine] & 0xF0) ? 0xFF : 0x00;

							// Bottom right
							buffPtr[j + width + heightLoc]     &= (bkwdCurvePtr[ptInCurveHorizLine + curveHorizLine] & 0x0F) ? 0xFF : 0x00;
							buffPtr[j + width + heightLoc + 1] &= (bkwdCurvePtr[ptInCurveHorizLine + curveHorizLine] & 0xF0) ? 0xFF : 0x00;
						}

						height -= 2;
						buffPtr += vs->pitch;
					}
				} else {
					byte maskValueFwd, maskValueBkwd;

					for (int i = 0; i < 8; ++i) {
						heightLoc = vs->pitch * height;

						width = _flashlight.w - 8;

						for (byte j = 8, idx = 0; j; j--, idx++) {
							maskValueFwd = fwdCurvePtr[i * 8 + idx];
							maskValueBkwd = isIndy3VGA ? bkwdCurvePtr[i * 8 + idx] : bkwdCurvePtr[i * 8 + j - 1];

							buffPtr[idx] &= maskValueFwd; // Top left
							buffPtr[idx + heightLoc] &= maskValueFwd; // Bottom left
							buffPtr[idx + width] &= maskValueBkwd; // Top right
							buffPtr[idx + width + heightLoc] &= maskValueBkwd; // Bottom right
						}

						buffPtr += vs->pitch;
						height -= 2;
					}
				}
			}
		} else {
			// The bytesPerPixel == 2 case should only happen for the PC-Engine version of Loom...
			// I'd rather avoid attempting to reverse what happens here in the original and just
			// use the old code...

			static const int corner_data[] = { 8, 6, 4, 3, 2, 2, 1, 1 };
			int minrow = 0;
			int maxcol = (_flashlight.w - 1) * vs->format.bytesPerPixel;
			int maxrow = (_flashlight.h - 1) * vs->pitch;

			for (int i = 0; i < 8; i++, minrow += vs->pitch, maxrow -= vs->pitch) {
				int d = corner_data[i];

				for (int j = 0; j < d; j++) {
					WRITE_UINT16(&_flashlight.buffer[minrow + 2 * j], 0);
					WRITE_UINT16(&_flashlight.buffer[minrow + maxcol - 2 * j], 0);
					WRITE_UINT16(&_flashlight.buffer[maxrow + 2 * j], 0);
					WRITE_UINT16(&_flashlight.buffer[maxrow + maxcol - 2 * j], 0);
				}
			}
		}
	}

	// Not in the original, but this avoids glitches on the borders of the flashlight, since
	// otherwise the next rects refresh would have been on the next drawFlashlight() call...
	markRectAsDirty(kMainVirtScreen, _flashlight.x, _flashlight.x + _flashlight.w,
					_flashlight.y, _flashlight.y + _flashlight.h, USAGE_BIT_DIRTY);

	_flashlight.eraseFlag = true;
}

int ScummEngine_v0::getCurrentLights() const {
	// V0 Maniac doesn't have a ScummVar for VAR_CURRENT_LIGHTS, and just uses
	// an internal variable. Emulate this to prevent overwriting script vars...
	// And V6 games do not use the "lights" at all. There, the whole screen is
	// always visible, and actors are always colored, so we fake the correct
	// light value for it.
	return _currentLights;
}

int ScummEngine::getCurrentLights() const {
	if (_game.version >= 6)
		return LIGHTMODE_room_lights_on | LIGHTMODE_actor_use_colors;
	else
		return VAR(VAR_CURRENT_LIGHTS);
}

bool ScummEngine::isLightOn() const {
	return (getCurrentLights() & LIGHTMODE_room_lights_on) != 0;
}

void ScummEngine::setShake(int mode) {
	if (_shakeEnabled != (mode != 0))
		_fullRedraw = true;

	_shakeEnabled = mode != 0;
	_shakeFrame = 0;
	_system->setShakePos(0, 0);
}

#pragma mark -
#pragma mark --- Image drawing ---
#pragma mark -


void Gdi::prepareDrawBitmap(const byte *ptr, VirtScreen *vs,
					const int x, const int y, const int width, const int height,
	                int stripnr, int numstrip) {
	// Do nothing by default
}

void GdiHE::prepareDrawBitmap(const byte *ptr, VirtScreen *vs,
					const int x, const int y, const int width, const int height,
	                int stripnr, int numstrip) {
	if (_vm->_game.heversion >= 72) {
		_tmskPtr = _vm->findResource(MKTAG('T','M','S','K'), ptr);
	} else
		_tmskPtr = nullptr;
}

void GdiV1::prepareDrawBitmap(const byte *ptr, VirtScreen *vs,
					const int x, const int y, const int width, const int height,
	                int stripnr, int numstrip) {
	if (_objectMode) {
		decodeV1Gfx(ptr, _V1.objectMap, (width / 8) * (height / 8) * 3);
	}
}

void GdiNES::prepareDrawBitmap(const byte *ptr, VirtScreen *vs,
					const int x, const int y, const int width, const int height,
	                int stripnr, int numstrip) {
	if (_objectMode) {
		decodeNESObject(ptr, x - stripnr, y, width, height);
	}
}

#ifdef USE_RGB_COLOR
void GdiPCEngine::prepareDrawBitmap(const byte *ptr, VirtScreen *vs,
					const int x, const int y, const int width, const int height,
	                int stripnr, int numstrip) {
	if (_objectMode) {
		decodePCEngineObject(ptr, x - stripnr, y, width, height);
	}
}
#endif

void GdiV2::prepareDrawBitmap(const byte *ptr, VirtScreen *vs,
					const int x, const int y, const int width, const int height,
	                int stripnr, int numstrip) {
	//
	// Since V3, all graphics data was encoded in strips, which is very efficient
	// for redrawing only parts of the screen. However, V2 is different: here
	// the whole graphics are encoded as one big chunk. That makes it rather
	// difficult to draw only parts of a room/object. We handle the V2 graphics
	// differently from all other (newer) graphic formats for this reason.
	//
	StripTable *table = (_objectMode ? nullptr : _roomStrips);
	const int left = (stripnr * 8);
	const int right = left + (numstrip * 8);
	byte *dst;
	byte *mask_ptr;
	const byte *src;
	byte color, data = 0;
	int run;
	bool dither = false;
	byte dither_table[128];
	byte *ptr_dither_table;
	int theX, theY, maxX;

	memset(dither_table, 0, sizeof(dither_table));

	if (vs->hasTwoBuffers)
		dst = vs->backBuf + y * vs->pitch + x * 8;
	else
		dst = (byte *)vs->getBasePtr(x * 8, y);

	mask_ptr = getMaskBuffer(x, y, 1);


	if (table) {
		run = table->run[stripnr];
		color = table->color[stripnr];
		src = ptr + table->offsets[stripnr];
		theX = left;
		maxX = right;
	} else {
		run = 1;
		color = 0;
		src = ptr;
		theX = 0;
		maxX = width;
	}

	// Decode and draw the image data.
	assert(height <= 128);
	for (; theX < maxX; theX++) {
		ptr_dither_table = dither_table;
		for (theY = 0; theY < height; theY++) {
			if (--run == 0) {
				data = *src++;
				if (data & 0x80) {
					run = data & 0x7f;
					dither = true;
				} else {
					run = data >> 4;
					dither = false;
				}
				color = _roomPalette[data & 0x0f];
				if (run == 0) {
					run = *src++;
				}
			}
			if (!dither) {
				*ptr_dither_table = color;
			}
			if (left <= theX && theX < right) {
				*dst = *ptr_dither_table++;
				dst += vs->pitch;
			}
		}
		if (left <= theX && theX < right) {
			dst -= _vertStripNextInc;
		}
	}


	// Draw mask (zplane) data
	theY = 0;

	if (table) {
		src = ptr + table->zoffsets[stripnr];
		run = table->zrun[stripnr];
		theX = left;
	} else {
		run = *src++;
		theX = 0;
	}
	while (theX < right) {
		const byte runFlag = run & 0x80;
		if (runFlag) {
			run &= 0x7f;
			data = *src++;
		}
		do {
			if (!runFlag)
				data = *src++;

			if (left <= theX) {
				*mask_ptr = data;
				mask_ptr += _numStrips;
			}
			theY++;
			if (theY >= height) {
				if (left <= theX) {
					mask_ptr -= _numStrips * height - 1;
				}
				theY = 0;
				theX += 8;
				if (theX >= right)
					break;
			}
		} while (--run);
		run = *src++;
	}
}

int Gdi::getZPlanes(const byte *ptr, const byte *zplane_list[9], bool bmapImage) const {
	int numzbuf;
	int i;

	if ((_vm->_game.features & GF_SMALL_HEADER) || _vm->_game.version == 8)
		zplane_list[0] = ptr;
	else if (bmapImage)
		zplane_list[0] = _vm->findResource(MKTAG('B','M','A','P'), ptr);
	else
		zplane_list[0] = _vm->findResource(MKTAG('S','M','A','P'), ptr);

	if (_zbufferDisabled)
		numzbuf = 0;
	else if (_numZBuffer <= 1 || (_vm->_game.version <= 2))
		numzbuf = _numZBuffer;
	else {
		numzbuf = _numZBuffer;
		assert(numzbuf <= 9);

		if (_vm->_game.id == GID_LOOM && _vm->_game.platform == Common::kPlatformPCEngine) {
			zplane_list[1] = nullptr;
		} else if (_vm->_game.features & GF_SMALL_HEADER) {
			if (_vm->_game.features & GF_16COLOR)
				zplane_list[1] = ptr + READ_LE_UINT16(ptr);
			else {
				zplane_list[1] = ptr + READ_LE_UINT32(ptr);
				if (_vm->_game.features & GF_OLD256) {
					if (0 == READ_LE_UINT32(zplane_list[1]))
						zplane_list[1] = nullptr;
				}
			}
			for (i = 2; i < numzbuf; i++) {
				zplane_list[i] = zplane_list[i-1] + READ_LE_UINT16(zplane_list[i-1]);
			}
		} else if (_vm->_game.version == 8) {
			// Find the OFFS chunk of the ZPLN chunk
			const byte *zplnOffsChunkStart = ptr + 24 + READ_BE_UINT32(ptr + 12);

			// Each ZPLN contains a WRAP chunk, which has (as always) an OFFS subchunk pointing
			// at ZSTR chunks. These once more contain a WRAP chunk which contains nothing but
			// an OFFS chunk. The content of this OFFS chunk contains the offsets to the
			// Z-planes.
			// We do not directly make use of this, but rather hard code offsets (like we do
			// for all other Scumm-versions, too). Clearly this is a bit hackish, but works
			// well enough, and there is no reason to assume that there are any cases where it
			// might fail. Still, doing this properly would have the advantage of catching
			// invalid/damaged data files, and allow us to exit gracefully instead of segfaulting.
			for (i = 1; i < numzbuf; i++) {
				zplane_list[i] = zplnOffsChunkStart + READ_LE_UINT32(zplnOffsChunkStart + 4 + i*4) + 16;
			}
		} else {
			const uint32 zplane_tags[] = {
				MKTAG('Z','P','0','0'),
				MKTAG('Z','P','0','1'),
				MKTAG('Z','P','0','2'),
				MKTAG('Z','P','0','3'),
				MKTAG('Z','P','0','4')
			};

			for (i = 1; i < numzbuf; i++) {
				zplane_list[i] = _vm->findResource(zplane_tags[i], ptr);
			}
		}
	}

	return numzbuf;
}

/**
 * Draw a bitmap onto a virtual screen. This is main drawing method for room backgrounds
 * and objects, used throughout all SCUMM versions.
 */
void Gdi::drawBitmap(const byte *ptr, VirtScreen *vs, int x, const int y, const int width, const int height,
					int stripnr, int numstrip, byte flag) {
	assert(ptr);
	assert(height > 0);

	byte *dstPtr;
	const byte *smap_ptr;
	const byte *zplane_list[9];
	int numzbuf;
	int sx;
	bool transpStrip = false;

	// Check whether lights are turned on or not
	const bool lightsOn = _vm->isLightOn();

	if ((_vm->_game.features & GF_SMALL_HEADER) || _vm->_game.version == 8) {
		smap_ptr = ptr;
	} else {
		smap_ptr = _vm->findResource(MKTAG('S','M','A','P'), ptr);
		assert(smap_ptr);
	}

	numzbuf = getZPlanes(ptr, zplane_list, false);

	if (y + height > vs->h) {
		warning("Gdi::drawBitmap, strip drawn to %d below window bottom %d", y + height, vs->h);
	}

#ifndef DISABLE_TOWNS_DUAL_LAYER_MODE
	if (_vm->_townsPaletteFlags & 2) {
		int cx = (x - _vm->_screenStartStrip) << 3;
		_vm->_textSurface.fillRect(Common::Rect(cx * _vm->_textSurfaceMultiplier, y * _vm->_textSurfaceMultiplier, (cx  + width - 1) * _vm->_textSurfaceMultiplier, (y + height - 1) * _vm->_textSurfaceMultiplier), 0);
	}
#endif

	_vertStripNextInc = height * vs->pitch - 1 * vs->format.bytesPerPixel;

	_objectMode = (flag & dbObjectMode) == dbObjectMode;
	prepareDrawBitmap(ptr, vs, x, y, width, height, stripnr, numstrip);

	sx = x - vs->xstart / 8;
	if (sx < 0) {
		numstrip -= -sx;
		x += -sx;
		stripnr += -sx;
		sx = 0;
	}

	// Compute the number of strips we have to iterate over.
	// TODO/FIXME: The computation of its initial value looks very fishy.
	// It was added as a kind of hack to fix some corner cases, but it compares
	// the room width to the virtual screen width; but the former should always
	// be bigger than the latter (except for MM NES, maybe)... strange
	int limit = MAX(_vm->_roomWidth, (int)vs->w) / 8 - x;
	if (limit > numstrip)
		limit = numstrip;
	if (limit > _numStrips - sx)
		limit = _numStrips - sx;
	for (int k = 0; k < limit; ++k, ++stripnr, ++sx, ++x) {
		if (y < vs->tdirty[sx])
			vs->tdirty[sx] = y;

		if (y + height > vs->bdirty[sx])
			vs->bdirty[sx] = y + height;

		// In the case of a double buffered virtual screen, we draw to
		// the backbuffer, otherwise to the primary surface memory.
		if (vs->hasTwoBuffers)
			dstPtr = vs->backBuf + y * vs->pitch + (x * 8 * vs->format.bytesPerPixel);
		else
			dstPtr = (byte *)vs->getBasePtr(x * 8, y);

		transpStrip = drawStrip(dstPtr, vs, x, y, width, height, stripnr, smap_ptr);

		// COMI and HE games only uses flag value
		if (_vm->_game.version == 8 || _vm->_game.heversion >= 60)
			transpStrip = true;

		if (vs->hasTwoBuffers) {
			byte *frontBuf = (byte *)vs->getBasePtr(x * 8, y);
			if (lightsOn)
				copy8Col(frontBuf, vs->pitch, dstPtr, height, vs->format.bytesPerPixel);
			else
				clear8Col(frontBuf, vs->pitch, height, vs->format.bytesPerPixel);
		}

		decodeMask(x, y, width, height, stripnr, numzbuf, zplane_list, transpStrip, flag);

#if 0
		// HACK: blit mask(s) onto normal screen. Useful to debug masking
		int bytesPerStrip = (_vm->_game.features & GF_16BIT_COLOR) ? 16 : 8;

		for (int i = 0; i < numzbuf; i++) {

			byte *dst1, *dst2;

			dst1 = dst2 = (byte *)vs->getPixels(0,0) + y * vs->pitch + x * bytesPerStrip;
			if (vs->hasTwoBuffers)
				dst2 = vs->backBuf + y * vs->pitch + x * bytesPerStrip;
			byte *mask_ptr = getMaskBuffer(x, y, i);

			for (int h = 0; h < height; h++) {
				int maskbits = *mask_ptr;
				for (int j = 0; j < 8; j++) {
					if (maskbits & 0x80) {
						if (bytesPerStrip == 16) {
							WRITE_UINT16(dst1 + j * 2, _vm->_16BitPalette[12 + i]);
							WRITE_UINT16(dst2 + j * 2, _vm->_16BitPalette[12 + i]);
						} else
							dst1[j] = dst2[j] = 12 + i;
					}
					maskbits <<= 1;
				}
				dst1 += vs->pitch;
				dst2 += vs->pitch;
				mask_ptr += _numStrips;
			}
		}
#endif
	}
}

bool Gdi::drawStrip(byte *dstPtr, VirtScreen *vs, int x, int y, const int width, const int height,
					int stripnr, const byte *smap_ptr) {
	// Do some input verification and make sure the strip/strip offset
	// are actually valid. Normally, this should never be a problem,
	// but if e.g. a savegame gets corrupted, we can easily get into
	// trouble here. See also bug #1191.
	int offset = -1, smapLen;
	if (_vm->_game.features & GF_16COLOR) {
		smapLen = READ_LE_UINT16(smap_ptr);
		if (stripnr * 2 + 2 < smapLen) {
			offset = READ_LE_UINT16(smap_ptr + stripnr * 2 + 2);
		}
	} else if (_vm->_game.features & GF_SMALL_HEADER) {
		smapLen = READ_LE_UINT32(smap_ptr);
		if (stripnr * 4 + 4 < smapLen)
			offset = READ_LE_UINT32(smap_ptr + stripnr * 4 + 4);
	} else if (_vm->_game.version == 8) {
		smapLen = READ_BE_UINT32(smap_ptr + 4);
		// Skip to the BSTR->WRAP->OFFS chunk
		smap_ptr += 24;
		if (stripnr * 4 + 8 < smapLen)
			offset = READ_LE_UINT32(smap_ptr + stripnr * 4 + 8);
	} else {
		smapLen = READ_BE_UINT32(smap_ptr + 4);
		if (stripnr * 4 + 8 < smapLen)
			offset = READ_LE_UINT32(smap_ptr + stripnr * 4 + 8);
	}
	assertRange(0, offset, smapLen-1, "screen strip");

	// Indy4 Amiga always uses the room or verb palette map to match colors to
	// the currently setup palette, thus we need to select it over here too.
	// Done like the original interpreter.
	if (_vm->_game.platform == Common::kPlatformAmiga && _vm->_game.id == GID_INDY4) {
		if (vs->number == kVerbVirtScreen)
			_roomPalette = _vm->_verbPalette;
		else
			_roomPalette = _vm->_roomPalette;
	}

	// WORKAROUND: 256-color versions of Indy3 feature unusual pink and cyan
	// horizontal lines when Indy meets Elsa in Berlin. This has only been fixed
	// in the official FM-TOWNS release (with a few other subtle adjustments),
	// but a simpler fix here is to override the pink and cyan colors in the local
	// palette so that it matches the way these lines have been redrawn in the
	// FM-TOWNS release.  We take care not to apply this palette change to the
	// text or inventory, as they still require the original colors.
	//
	// Also, the background was redrawn for censorship reasons in the German
	// release, so we have to take care of the different resource size there.
	if (_vm->_game.id == GID_INDY3 && (_vm->_game.features & GF_OLD256) && _vm->_game.platform != Common::kPlatformFMTowns
		&& _vm->_roomResource == 46 && vs->number == kMainVirtScreen
		&& (smapLen == 43159 || (smapLen == 42953 && _vm->_language == Common::DE_DEU))
		&& _vm->enhancementEnabled(kEnhMinorBugFixes)) {
		if (_roomPalette[11] == 11 && _roomPalette[86] == 86)
			_roomPalette[11] = 86;
		if (_roomPalette[13] == 13 && _roomPalette[80] == 80)
			_roomPalette[13] = 80;
	}

	// WORKAROUND: In the French VGA floppy version of MI1, the easter egg
	// poking fun at Sierra has a dark blue background instead of white,
	// which causes legibility issues (similar to the ones with the sign
	// about the dogs "only sleeping", which we already fix elsewhere).
	//
	// The other VGA floppy translations are fine, and the issue was
	// fixed in the French VGA Amiga and CD releases.
	if (_vm->_game.id == GID_MONKEY_VGA &&
			_vm->_language == Common::FR_FRA &&
			_vm->_game.platform != Common::kPlatformAmiga &&
			_vm->_currentRoom == 11 &&
			vs->number == kMainVirtScreen &&
			y == 24 && x >= 28 && x <= 52 && height == 56 &&
			_vm->enhancementEnabled(kEnhVisualChanges)) {
		_roomPalette[1] = 15;

		byte result = decompressBitmap(dstPtr, vs->pitch, smap_ptr + offset, height);

		_roomPalette[1] = 1;
		return result;
	}

	return decompressBitmap(dstPtr, vs->pitch, smap_ptr + offset, height);
}

bool GdiNES::drawStrip(byte *dstPtr, VirtScreen *vs, int x, int y, const int width, const int height,
					int stripnr, const byte *smap_ptr) {
	byte *mask_ptr = getMaskBuffer(x, y, 1);
	drawStripNES(dstPtr, mask_ptr, vs->pitch, stripnr, y, height);

	return false;
}

#ifdef USE_RGB_COLOR
bool GdiPCEngine::drawStrip(byte *dstPtr, VirtScreen *vs, int x, int y, const int width, const int height,
					int stripnr, const byte *smap_ptr) {
	byte *mask_ptr = getMaskBuffer(x, y, 1);
	drawStripPCEngine(dstPtr, mask_ptr, vs->pitch, stripnr, y, height);
	return false;
}
#endif

bool GdiV1::drawStrip(byte *dstPtr, VirtScreen *vs, int x, int y, const int width, const int height,
					int stripnr, const byte *smap_ptr) {
	if (_objectMode)
		drawStripV1Object(dstPtr, vs->pitch, stripnr, width, height);
	else
		drawStripV1Background(dstPtr, vs->pitch, stripnr, height);

	return false;
}

bool GdiV2::drawStrip(byte *dstPtr, VirtScreen *vs, int x, int y, const int width, const int height,
					int stripnr, const byte *smap_ptr) {
	// Do nothing here for V2 games - drawing was already handled.
	return false;
}

void Gdi::decodeMask(int x, int y, const int width, const int height,
	                int stripnr, int numzbuf, const byte *zplane_list[9],
	                bool transpStrip, byte flag) {
	int i;
	byte *mask_ptr;
	const byte *z_plane_ptr;

	if (flag & dbDrawMaskOnAll) {
		// Sam & Max uses dbDrawMaskOnAll for things like the inventory
		// box and the speech icons. While these objects only have one
		// mask, it should be applied to all the Z-planes in the room,
		// i.e. they should mask every actor.
		//
		// This flag used to be called dbDrawMaskOnBoth, and all it
		// would do was to mask Z-plane 0. (Z-plane 1 would also be
		// masked, because what is now the else-clause used to be run
		// always.) While this seems to be the only way there is to
		// mask Z-plane 0, this wasn't good enough since actors in
		// Z-planes >= 2 would not be masked.
		//
		// The flag is also used by The Dig and Full Throttle, but I
		// don't know what for. At the time of writing, these games
		// are still too unstable for me to investigate.

		if (_vm->_game.version == 8)
			z_plane_ptr = zplane_list[1] + READ_LE_UINT32(zplane_list[1] + stripnr * 4 + 8);
		else
			z_plane_ptr = zplane_list[1] + READ_LE_UINT16(zplane_list[1] + stripnr * 2 + 8);
		for (i = 0; i < numzbuf; i++) {
			mask_ptr = getMaskBuffer(x, y, i);
			if (transpStrip && (flag & dbAllowMaskOr))
				decompressMaskImgOr(mask_ptr, z_plane_ptr, height);
			else
				decompressMaskImg(mask_ptr, z_plane_ptr, height);
		}
	} else {
		for (i = 1; i < numzbuf; i++) {
			uint32 offs;

			if (!zplane_list[i])
				continue;

			if (_vm->_game.features & GF_OLD_BUNDLE)
				offs = READ_LE_UINT16(zplane_list[i] + stripnr * 2);
			else if (_vm->_game.features & GF_OLD256)
				offs = READ_LE_UINT16(zplane_list[i] + stripnr * 2 + 4);
			else if (_vm->_game.features & GF_SMALL_HEADER)
				offs = READ_LE_UINT16(zplane_list[i] + stripnr * 2 + 2);
			else if (_vm->_game.version == 8)
				offs = READ_LE_UINT32(zplane_list[i] + stripnr * 4 + 8);
			else
				offs = READ_LE_UINT16(zplane_list[i] + stripnr * 2 + 8);

			mask_ptr = getMaskBuffer(x, y, i);

			if (offs) {
				z_plane_ptr = zplane_list[i] + offs;

				if (transpStrip && (flag & dbAllowMaskOr)) {
					decompressMaskImgOr(mask_ptr, z_plane_ptr, height);
				} else {
					decompressMaskImg(mask_ptr, z_plane_ptr, height);
				}

			} else {
				if (!(transpStrip && (flag & dbAllowMaskOr)))
					for (int h = 0; h < height; h++)
						mask_ptr[h * _numStrips] = 0;
			}
		}
	}
}

void GdiHE::decodeMask(int x, int y, const int width, const int height,
	                int stripnr, int numzbuf, const byte *zplane_list[9],
	                bool transpStrip, byte flag) {
	int i;
	byte *mask_ptr;
	const byte *z_plane_ptr;

	for (i = 1; i < numzbuf; i++) {
		uint32 offs;

		if (!zplane_list[i])
			continue;

		offs = READ_LE_UINT16(zplane_list[i] + stripnr * 2 + 8);

		mask_ptr = getMaskBuffer(x, y, i);

		if (offs) {
			z_plane_ptr = zplane_list[i] + offs;

			if (_tmskPtr) {
				const byte *tmsk = _tmskPtr + READ_LE_UINT16(_tmskPtr + stripnr * 2 + 8);
				decompressTMSK(mask_ptr, tmsk, z_plane_ptr, height);
			} else if (transpStrip && (flag & dbAllowMaskOr)) {
				decompressMaskImgOr(mask_ptr, z_plane_ptr, height);
			} else {
				decompressMaskImg(mask_ptr, z_plane_ptr, height);
			}

		} else {
			if (!(transpStrip && (flag & dbAllowMaskOr)))
				for (int h = 0; h < height; h++)
					mask_ptr[h * _numStrips] = 0;
		}
	}
}

void GdiNES::decodeMask(int x, int y, const int width, const int height,
	                int stripnr, int numzbuf, const byte *zplane_list[9],
	                bool transpStrip, byte flag) {
	byte *mask_ptr = getMaskBuffer(x, y, 1);
	drawStripNESMask(mask_ptr, stripnr, y, height);
}

#ifdef USE_RGB_COLOR
void GdiPCEngine::decodeMask(int x, int y, const int width, const int height,
	                int stripnr, int numzbuf, const byte *zplane_list[9],
	                bool transpStrip, byte flag) {
	byte *mask_ptr = getMaskBuffer(x, y, 1);
	drawStripPCEngineMask(mask_ptr, stripnr, y, height);
}
#endif

void GdiV1::decodeMask(int x, int y, const int width, const int height,
	                int stripnr, int numzbuf, const byte *zplane_list[9],
	                bool transpStrip, byte flag) {
	byte *mask_ptr = getMaskBuffer(x, y, 1);
	drawStripV1Mask(mask_ptr, stripnr, width, height);
}

void GdiV2::decodeMask(int x, int y, const int width, const int height,
	                int stripnr, int numzbuf, const byte *zplane_list[9],
	                bool transpStrip, byte flag) {
	// Do nothing here for V2 games - zplane was already handled.
}

#ifdef ENABLE_HE
static const byte bitMasks[9] = { 0x00, 0x01, 0x03, 0x07, 0x0F, 0x1F, 0x3F, 0x7F, 0xFF };

/**
 * Draw a bitmap onto a virtual screen. This is main drawing method for room backgrounds
 * used throughout HE71+ versions.
 *
 * @note This function essentially is a stripped down & special cased version of
 * the generic Gdi::drawBitmap() method.
 */
void Gdi::drawBMAPBg(const byte *ptr, VirtScreen *vs) {
	const byte *zPlanePtr;
	byte *maskPtr;
	const byte *zPlaneList[9];

	const byte *bmapPtr = _vm->findResourceData(MKTAG('B','M','A','P'), ptr);
	assert(bmapPtr);

	byte code = *bmapPtr++;
	byte *dst = vs->getBackPixels(0, 0);

	switch (code) {
	case BMCOMP_NMAJMIN_H4:
	case BMCOMP_NMAJMIN_H5:
	case BMCOMP_NMAJMIN_H6:
	case BMCOMP_NMAJMIN_H7:
	case BMCOMP_NMAJMIN_H8:
		_decomp_shr = code - BMCOMP_NMAJMIN_H0; // Bits per pixel
		_decomp_mask = bitMasks[_decomp_shr];
		drawStripHE(dst, vs->pitch, bmapPtr, vs->w, vs->h, false);
		break;
	case BMCOMP_NMAJMIN_HT4:
	case BMCOMP_NMAJMIN_HT5:
	case BMCOMP_NMAJMIN_HT6:
	case BMCOMP_NMAJMIN_HT7:
	case BMCOMP_NMAJMIN_HT8:
		_decomp_shr = code - BMCOMP_NMAJMIN_HT0; // Bits per pixel
		_decomp_mask = bitMasks[_decomp_shr];
		drawStripHE(dst, vs->pitch, bmapPtr, vs->w, vs->h, false);
		break;
	case BMCOMP_SOLID_COLOR_FILL:
	{
		WizRawPixel color = (WizRawPixel)(*bmapPtr);
		if (_vm->_game.heversion > 99 && _vm->VAR_COLOR_BLACK != 0xFF && _vm->VAR(_vm->VAR_COLOR_BLACK) == color)
			break;

		if (_vm->_game.heversion > 90)
			color = ((ScummEngine_v71he *)_vm)->_wiz->convert8BppToRawPixel(*bmapPtr, (WizRawPixel *)_vm->getHEPaletteSlot(1));

		WizSimpleBitmap dstBitmap;
		dstBitmap.bufferPtr = WizPxShrdBuffer(dst, false);
		dstBitmap.bitmapWidth = vs->w;
		dstBitmap.bitmapHeight = vs->h;
		Common::Rect fillRect(0, 0, (dstBitmap.bitmapWidth - 1), (dstBitmap.bitmapHeight - 1));

		((ScummEngine_v71he *)_vm)->_wiz->pgDrawSolidRect(&dstBitmap, &fillRect, color);
		break;
	}
	default:
		// Alternative russian freddi3 uses badly formatted bitmaps
		debug(0, "Gdi::drawBMAPBg: default case %d", code);
	}

	((ScummEngine_v71he *)_vm)->backgroundToForegroundBlit(Common::Rect(vs->w, vs->h));

	int numzbuf = getZPlanes(ptr, zPlaneList, true);
	if (numzbuf <= 1)
		return;

	uint32 offs;
	for (int stripnr = 0; stripnr < _numStrips; stripnr++) {
		for (int i = 1; i < numzbuf; i++) {
			if (!zPlaneList[i])
				continue;

			offs = READ_LE_UINT16(zPlaneList[i] + stripnr * 2 + 8);
			maskPtr = getMaskBuffer(stripnr, 0, i);

			if (offs) {
				zPlanePtr = zPlaneList[i] + offs;
				decompressMaskImg(maskPtr, zPlanePtr, vs->h);
			}
		}

#if 0
		// HACK: blit mask(s) onto normal screen. Useful to debug masking
		int bytesPerStrip = (_vm->_game.features & GF_16BIT_COLOR) ? 16 : 8;

		for (int i = 0; i < numzbuf; i++) {
			byte *dst1 = (byte *)vs->getPixels(0, 0) + stripnr * bytesPerStrip;
			byte *dst2 = vs->backBuf + stripnr * bytesPerStrip;

			byte *mask_ptr = getMaskBuffer(stripnr, 0, i);
			for (int h = 0; h < vs->h; h++) {
				int maskbits = *mask_ptr;
				for (int j = 0; j < 8; j++) {
					if (maskbits & 0x80) {
						if (bytesPerStrip == 16) {
							WRITE_UINT16(dst1 + j * 2, _vm->_16BitPalette[12 + i]);
							WRITE_UINT16(dst2 + j * 2, _vm->_16BitPalette[12 + i]);
						} else
							dst1[j] = dst2[j] = 12 + i;
					}
					maskbits <<= 1;
				}
				dst1 += vs->pitch;
				dst2 += vs->pitch;
				mask_ptr += _numStrips;
			}
		}
#endif
	}
}

void Gdi::drawBMAPObject(const byte *ptr, VirtScreen *vs, int obj, int x, int y, int w, int h) {
	const byte *bmapPtr = _vm->findResourceData(MKTAG('B','M','A','P'), ptr);
	assert(bmapPtr);

	byte code = *bmapPtr++;
	int scrX = _vm->_screenStartStrip * 8 * _vm->_bytesPerPixel;
	WizPxShrdBuffer dst(_vm->_virtscr[kMainVirtScreen].backBuf + scrX, false);

	int scrWidth = _vm->_game.heversion > 98 ? _vm->_screenWidth : vs->w;
	int scrHeight = _vm->_game.heversion > 98 ? _vm->_screenHeight : vs->h;

	switch (code) {
	case BMCOMP_RLE8BIT:
	case BMCOMP_TRLE8BIT:
	{
		Common::Rect rScreen(0, 0, scrWidth, scrHeight);
		if (_vm->_game.heversion <= 98) {
			rScreen.right -= 1;
			rScreen.bottom -= 1;
		}

		int xCoord = x + (_vm->_game.heversion > 98 ? scrX : -scrX);

		((ScummEngine_v71he *)_vm)->_wiz->auxDecompTRLEImage(dst(), bmapPtr, scrWidth, scrHeight, xCoord, y, w, h, &rScreen, nullptr);
		break;
	}
	case BMCOMP_SOLID_COLOR_FILL:
	{
		ScummEngine_v71he *tmpVm = ((ScummEngine_v71he *)_vm);
		WizRawPixel color = tmpVm->_wiz->convert8BppToRawPixel(*bmapPtr, (WizRawPixel *)_vm->getHEPaletteSlot(1));

		if ((_vm->_game.heversion < 100) || (tmpVm->VAR_WIZ_TRANSPARENT_COLOR != 0xFF && _vm->VAR(tmpVm->VAR_WIZ_TRANSPARENT_COLOR) == *bmapPtr))
			break;

		WizSimpleBitmap dstBitmap;
		dstBitmap.bufferPtr = dst;
		dstBitmap.bitmapWidth = w;
		dstBitmap.bitmapHeight = h;
		Common::Rect fillRect(x + scrX, y, x + scrX + w - 1, y + h - 1);

		((ScummEngine_v71he *)_vm)->_wiz->pgDrawSolidRect(&dstBitmap, &fillRect, color);
		break;
	}
	default:
		error("Gdi::drawBMAPObject(): Unhandled code %d", code);
	}

	Common::Rect renderArea, clipArea, backgroundCoords;

	if (_vm->_game.heversion > 98) {
		((ScummEngine_v71he *)_vm)->_wiz->makeSizedRectAt(&renderArea, x + scrX, y, w, h);

		((ScummEngine_v71he *)_vm)->_wiz->makeSizedRect(&clipArea, scrWidth, scrHeight);
		((ScummEngine_v71he *)_vm)->_wiz->findRectOverlap(&renderArea, &clipArea);

		// Unless the image was entirely clipped, copy newly decompressed
		// pixels from the background buffer into the foreground buffer...
		if (((ScummEngine_v71he *)_vm)->_wiz->isRectValid(renderArea)) {
			((ScummEngine_v71he *)_vm)->backgroundToForegroundBlit(renderArea);
		}
	} else {
		((ScummEngine_v71he *)_vm)->_wiz->makeSizedRectAt(&renderArea, x, y, w, h);
		((ScummEngine_v71he *)_vm)->_wiz->makeSizedRectAt(&backgroundCoords, scrX, 0, scrWidth, scrHeight);
		((ScummEngine_v71he *)_vm)->_wiz->findRectOverlap(&renderArea, &backgroundCoords);

		if (((ScummEngine_v71he *)_vm)->_wiz->isRectValid(renderArea)) {
			// Convert the coords to buffer relative coords and then copy the
			// background pixels to the foreground buffer as well...
			((ScummEngine_v71he *)_vm)->_wiz->moveRect(&renderArea, -backgroundCoords.left, -backgroundCoords.top);
			((ScummEngine_v71he *)_vm)->backgroundToForegroundBlit(renderArea);
		}
	}

}

void ScummEngine_v70he::backgroundToForegroundBlit(Common::Rect rect, int dirtybit) {
	byte *src, *dst;
	VirtScreen *vs = &_virtscr[kMainVirtScreen];

	if (rect.top > vs->h || rect.bottom < 0)
		return;

	if (rect.left > vs->w || rect.right < 0)
		return;

	rect.left = MAX(0, (int)rect.left);
	rect.left = MIN((int)rect.left, (int)vs->w - 1);

	rect.right = MAX(0, (int)rect.right);
	rect.right = MIN((int)rect.right, (int)vs->w - 1);

	rect.top = MAX(0, (int)rect.top);
	rect.top = MIN((int)rect.top, (int)vs->h - 1);

	rect.bottom = MAX(0, (int)rect.bottom);
	rect.bottom = MIN((int)rect.bottom, (int)vs->h - 1);

	const int rw = rect.width() + 1;
	const int rh = rect.height() + 1;

	if (rw == 0 || rh == 0)
		return;

	src = _virtscr[kMainVirtScreen].getBackPixels(rect.left, rect.top);
	dst = _virtscr[kMainVirtScreen].getPixels(rect.left, rect.top);

	assert(rw <= _screenWidth && rw > 0);
	assert(rh <= _screenHeight && rh > 0);
	blit(dst, _virtscr[kMainVirtScreen].pitch, src, _virtscr[kMainVirtScreen].pitch, rw, rh, vs->format.bytesPerPixel);

	rect.bottom++;
	markRectAsDirty(kMainVirtScreen, rect, dirtybit);
}
#endif

/**
 * Reset the background behind an actor or blast object.
 */
void Gdi::resetBackground(int top, int bottom, int strip) {
	VirtScreen *vs = &_vm->_virtscr[kMainVirtScreen];
	byte *backbuff_ptr, *bgbak_ptr;
	int numLinesToProcess;

	if (top < 0)
		top = 0;

	if (bottom > vs->h)
		bottom = vs->h;

	if (top >= bottom)
		return;

	assert(0 <= strip && strip < _numStrips);

	if (top < vs->tdirty[strip])
		vs->tdirty[strip] = top;

	if (bottom > vs->bdirty[strip])
		vs->bdirty[strip] = bottom;

	bgbak_ptr = (byte *)vs->backBuf + top * vs->pitch + (strip + vs->xstart/8) * 8 * vs->format.bytesPerPixel;
	backbuff_ptr = (byte *)vs->getBasePtr((strip + vs->xstart/8) * 8, top);

	numLinesToProcess = bottom - top;
	if (numLinesToProcess) {
		if (_vm->isLightOn()) {
			copy8Col(backbuff_ptr, vs->pitch, bgbak_ptr, numLinesToProcess, vs->format.bytesPerPixel);
		} else {
			clear8Col(backbuff_ptr, vs->pitch, numLinesToProcess, vs->format.bytesPerPixel);
		}
	}
}

bool Gdi::decompressBitmap(byte *dst, int dstPitch, const byte *src, int numLinesToProcess) {
	assert(numLinesToProcess);

	if (_vm->_game.features & GF_16COLOR) {
		drawStripEGA(dst, dstPitch, src, numLinesToProcess);
		return false;
	}

	if ((_vm->_game.platform == Common::kPlatformAmiga) && (_vm->_game.version >= 4))
		_paletteMod = 16;
	else
		_paletteMod = 0;

	byte code = *src++;
	bool transpStrip = false;
	_decomp_shr = code % 10;
	_decomp_mask = 0xFF >> (8 - _decomp_shr);

	switch (code) {
	case BMCOMP_RAW256:
		drawStripRaw(dst, dstPitch, src, numLinesToProcess, false);
		break;

	case BMCOMP_TOWNS_2:
		unkDecode8(dst, dstPitch, src, numLinesToProcess);       /* Ender - Zak256/Indy256 */
		break;

	case BMCOMP_TOWNS_3:
		unkDecode9(dst, dstPitch, src, numLinesToProcess);       /* Ender - Zak256/Indy256 */
		break;

	case BMCOMP_TOWNS_4:
		unkDecode10(dst, dstPitch, src, numLinesToProcess);      /* Ender - Zak256/Indy256 */
		break;

	case BMCOMP_TOWNS_7:
		unkDecode11(dst, dstPitch, src, numLinesToProcess);      /* Ender - Zak256/Indy256 */
		break;

	case BMCOMP_TRLE8BIT:
		// Used in 3DO versions of HE games
		transpStrip = true;
		drawStrip3DO(dst, dstPitch, src, numLinesToProcess, true);
		break;

	case BMCOMP_RLE8BIT:
		drawStrip3DO(dst, dstPitch, src, numLinesToProcess, false);
		break;

	case BMCOMP_PIX32:
		// Used in Amiga version of Monkey Island 1
		drawStripEGA(dst, dstPitch, src, numLinesToProcess);
		break;

	case BMCOMP_ZIGZAG_V4:
	case BMCOMP_ZIGZAG_V5:
	case BMCOMP_ZIGZAG_V6:
	case BMCOMP_ZIGZAG_V7:
	case BMCOMP_ZIGZAG_V8:
		drawStripBasicV(dst, dstPitch, src, numLinesToProcess, false);
		break;

	case BMCOMP_ZIGZAG_H4:
	case BMCOMP_ZIGZAG_H5:
	case BMCOMP_ZIGZAG_H6:
	case BMCOMP_ZIGZAG_H7:
	case BMCOMP_ZIGZAG_H8:
		drawStripBasicH(dst, dstPitch, src, numLinesToProcess, false);
		break;

	case BMCOMP_ZIGZAG_VT4:
	case BMCOMP_ZIGZAG_VT5:
	case BMCOMP_ZIGZAG_VT6:
	case BMCOMP_ZIGZAG_VT7:
	case BMCOMP_ZIGZAG_VT8:
		transpStrip = true;
		drawStripBasicV(dst, dstPitch, src, numLinesToProcess, true);
		break;

	case BMCOMP_ZIGZAG_HT4:
	case BMCOMP_ZIGZAG_HT5:
	case BMCOMP_ZIGZAG_HT6:
	case BMCOMP_ZIGZAG_HT7:
	case BMCOMP_ZIGZAG_HT8:
		transpStrip = true;
		drawStripBasicH(dst, dstPitch, src, numLinesToProcess, true);
		break;

	case BMCOMP_MAJMIN_H4:
	case BMCOMP_MAJMIN_H5:
	case BMCOMP_MAJMIN_H6:
	case BMCOMP_MAJMIN_H7:
	case BMCOMP_MAJMIN_H8:
	case BMCOMP_RMAJMIN_H4:
	case BMCOMP_RMAJMIN_H5:
	case BMCOMP_RMAJMIN_H6:
	case BMCOMP_RMAJMIN_H7:
	case BMCOMP_RMAJMIN_H8:
		drawStripComplex(dst, dstPitch, src, numLinesToProcess, false);
		break;

	case BMCOMP_MAJMIN_HT4:
	case BMCOMP_MAJMIN_HT5:
	case BMCOMP_MAJMIN_HT6:
	case BMCOMP_MAJMIN_HT7:
	case BMCOMP_MAJMIN_HT8:
	case BMCOMP_RMAJMIN_HT4:
	case BMCOMP_RMAJMIN_HT5:
	case BMCOMP_RMAJMIN_HT6:
	case BMCOMP_RMAJMIN_HT7:
	case BMCOMP_RMAJMIN_HT8:
		transpStrip = true;
		drawStripComplex(dst, dstPitch, src, numLinesToProcess, true);
		break;

	case BMCOMP_NMAJMIN_H4:
	case BMCOMP_NMAJMIN_H5:
	case BMCOMP_NMAJMIN_H6:
	case BMCOMP_NMAJMIN_H7:
	case BMCOMP_NMAJMIN_H8:
		drawStripHE(dst, dstPitch, src, 8, numLinesToProcess, false);
		break;

	case BMCOMP_CUSTOM_RU_TR: // Triggered by Russian water
	case BMCOMP_NMAJMIN_HT4:
	case BMCOMP_NMAJMIN_HT5:
	case BMCOMP_NMAJMIN_HT6:
	case BMCOMP_NMAJMIN_HT7:
	case BMCOMP_NMAJMIN_HT8:
		transpStrip = true;
		drawStripHE(dst, dstPitch, src, 8, numLinesToProcess, true);
		break;

	case BMCOMP_TPIX256:
		drawStripRaw(dst, dstPitch, src, numLinesToProcess, true);
		break;

	default:
		error("Gdi::decompressBitmap: default case %d", code);
	}

	return transpStrip;
}

void Gdi::decompressMaskImg(byte *dst, const byte *src, int height) const {
	byte b, c;

	while (height) {
		b = *src++;

		if (b & 0x80) {
			b &= 0x7F;
			c = *src++;

			do {
				*dst = c;
				dst += _numStrips;
				--height;
			} while (--b && height);
		} else {
			do {
				*dst = *src++;
				dst += _numStrips;
				--height;
			} while (--b && height);
		}
	}
}

void GdiHE::decompressTMSK(byte *dst, const byte *tmsk, const byte *src, int height) const {
	byte srcbits = 0;
	byte srcFlag = 0;
	byte maskFlag = 0;

	byte srcCount = 0;
	byte maskCount = 0;
	byte maskbits = 0;

	while (height) {
		if (srcCount == 0) {
			srcCount = *src++;
			srcFlag = srcCount & 0x80;
			if (srcFlag) {
				srcCount &= 0x7F;
				srcbits = *src++;
			}
		}

		if (srcFlag == 0) {
			srcbits = *src++;
		}

		srcCount--;

		if (maskCount == 0) {
			maskCount = *tmsk++;
			maskFlag = maskCount & 0x80;
			if (maskFlag) {
				maskCount &= 0x7F;
				maskbits = *tmsk++;
			}
		}

		if (maskFlag == 0) {
			maskbits = *tmsk++;
		}

		maskCount--;

		*dst = (*dst & (~maskbits)) | (srcbits & maskbits);

		dst += _numStrips;
		height--;
	}
}

void Gdi::decompressMaskImgOr(byte *dst, const byte *src, int height) const {
	byte b, c;

	while (height) {
		b = *src++;

		if (b & 0x80) {
			b &= 0x7F;
			c = *src++;

			do {
				*dst |= c;
				dst += _numStrips;
				--height;
			} while (--b && height);
		} else {
			do {
				*dst |= *src++;
				dst += _numStrips;
				--height;
			} while (--b && height);
		}
	}
}

static void decodeNESTileData(const byte *src, byte *dest) {
	int len = READ_LE_UINT16(src);	src += 2;
	const byte *end = src + len;
	src++;	// skip number-of-tiles byte, assume it is correct
	while (src < end) {
		byte data = *src++;
		for (int j = 0; j < (data & 0x7F); j++)
			*dest++ = (data & 0x80) ? (*src++) : (*src);
		if (!(data & 0x80))
			src++;
	}
}

void ScummEngine::decodeNESBaseTiles() {
	byte *basetiles = getResourceAddress(rtCostume, 37);
	_NESBaseTiles = basetiles[2];
	decodeNESTileData(basetiles, _NESPatTable[1]);
}

static const int v1MMNEScostTables[2][6] = {
	/* desc lens offs data  gfx  pal */
	{ 25,  27,  29,  31,  33,  35},
	{ 26,  28,  30,  32,  34,  36}
};

void ScummEngine::NES_loadCostumeSet(int n) {
	int i;
	_NESCostumeSet = n;

	_NEScostdesc = getResourceAddress(rtCostume, v1MMNEScostTables[n][0]) + 2;
	_NEScostlens = getResourceAddress(rtCostume, v1MMNEScostTables[n][1]) + 2;
	_NEScostoffs = getResourceAddress(rtCostume, v1MMNEScostTables[n][2]) + 2;
	_NEScostdata = getResourceAddress(rtCostume, v1MMNEScostTables[n][3]) + 2;
	decodeNESTileData(getResourceAddress(rtCostume, v1MMNEScostTables[n][4]), _NESPatTable[0]);
	byte *palette = getResourceAddress(rtCostume, v1MMNEScostTables[n][5]) + 2;
	for (i = 0; i < 16; i++) {
		byte c = *palette++;
		_NESPalette[1][i] = c;
	}

}

void GdiNES::decodeNESGfx(const byte *room) {
	const byte *gdata = room + READ_LE_UINT16(room + 0x0A);
	int tileset = *gdata++;
	int width = READ_LE_UINT16(room + 0x04);
	// int height = READ_LE_UINT16(room + 0x06);
	int i, j, n;

	// We have narrow room. so expand it
	if (width < 32) {
		_vm->_NESStartStrip = (32 - width) >> 1;
	} else {
		_vm->_NESStartStrip = 0;
	}

	decodeNESTileData(_vm->getResourceAddress(rtCostume, 37 + tileset), _vm->_NESPatTable[1] + _vm->_NESBaseTiles * 16);
	for (i = 0; i < 16; i++) {
		byte c = *gdata++;
		_vm->_NESPalette[0][i] = c;
	}
	for (i = 0; i < 16; i++) {
		_NES.nametable[i][0] = _NES.nametable[i][1] = 0;
		n = 0;
		while (n < width) {
			byte data = *gdata++;
			for (j = 0; j < (data & 0x7F); j++)
				_NES.nametable[i][2 + n++] = (data & 0x80) ? (*gdata++) : (*gdata);
			if (!(data & 0x80))
				gdata++;
		}
		_NES.nametable[i][width+2] = _NES.nametable[i][width+3] = 0;
	}
	memcpy(_NES.nametableObj,_NES.nametable, 16*64);

	const byte *adata = room + READ_LE_UINT16(room + 0x0C);
	for (n = 0; n < 64;) {
		byte data = *adata++;
		for (j = 0; j < (data & 0x7F); j++)
			_NES.attributes[n++] = (data & 0x80) ? (*adata++) : (*adata);
		if (!(n & 7) && (width == 0x1C))
			n += 8;
		if (!(data & 0x80))
			adata++;
	}
	memcpy(_NES.attributesObj, _NES.attributes, 64);

	const byte *mdata = room + READ_LE_UINT16(room + 0x0E);
	int mask = *mdata++;
	if (mask == 0) {
		_NES.hasmask = false;
		return;
	}
	_NES.hasmask = true;
	if (mask != 1)
		debug(0,"NES room %i has irregular mask count %i",_vm->_currentRoom,mask);
	int mwidth = *mdata++;
	for (i = 0; i < 16; i++) {
		n = 0;
		while (n < mwidth) {
			byte data = *mdata++;
			for (j = 0; j < (data & 0x7F); j++)
				_NES.masktable[i][n++] = (data & 0x80) ? (*mdata++) : (*mdata);
			if (!(data & 0x80))
				mdata++;
		}
	}
	memcpy(_NES.masktableObj, _NES.masktable, 16*8);
}

void GdiNES::decodeNESObject(const byte *ptr, int xpos, int ypos, int width, int height) {
	int x, y;

	_NES.objX = xpos;

	// decode tile update data
	width /= 8;
	ypos /= 8;
	height /= 8;

	for (y = ypos; y < ypos + height; y++) {
		x = xpos;
		while (x < xpos + width) {
			byte len = *ptr++;
			for (int i = 0; i < (len & 0x7F); i++)
				_NES.nametableObj[y][2 + x++] = (len & 0x80) ? (*ptr++) : (*ptr);
			if (!(len & 0x80))
				ptr++;
		}
	}

	int ax, ay;
	// decode attribute update data
	y = height / 2;
	ay = ypos;
	while (y) {
		ax = xpos + 2;
		x = 0;
		int adata = 0;
		while (x < (width >> 1)) {
			if (!(x & 3))
				adata = *ptr++;
			byte *dest = &_NES.attributesObj[((ay << 2) & 0x30) | ((ax >> 2) & 0xF)];

			int aand = 3;
			int aor = adata & 3;
			if (ay & 0x02) {
				aand <<= 4;
				aor <<= 4;
			}
			if (ax & 0x02) {
				aand <<= 2;
				aor <<= 2;
			}
			*dest = ((~aand) & *dest) | aor;

			adata >>= 2;
			ax += 2;
			x++;
		}
		ay += 2;
		y--;
	}

	// decode mask update data
	if (!_NES.hasmask)
		return;
	int mx, mwidth;
	int lmask, rmask;
	mx = *ptr++;
	mwidth = *ptr++;
	lmask = *ptr++;
	rmask = *ptr++;

	for (y = 0; y < height; ++y) {
		byte *dest = &_NES.masktableObj[y + ypos][mx];
		*dest = (*dest & lmask) | *ptr++;
		dest++;
		for (x = 1; x < mwidth; x++) {
			if (x + 1 == mwidth)
				*dest = (*dest & rmask) | *ptr++;
			else
				*dest = *ptr++;
			dest++;
		}
	}
}

void GdiNES::drawStripNES(byte *dst, byte *mask, int dstPitch, int stripnr, int top, int height) {
	const byte darkPalette[16] = { 0x2d,0x1d,0x3d,0x20, 0x2d,0x1d,0x3d,0x20, 0x2d,0x1d,0x3d,0x20, 0x2d,0x1d,0x3d,0x20 };
	const byte* stripPalette;
	top /= 8;
	height /= 8;
	int x = stripnr + 2;	// NES version has a 2 tile gap on each edge

	// MM NES does not paint the background when lit with a flashlight
	if (_vm->isLightOn())
		stripPalette = _vm->_NESPalette[0];
	else
		stripPalette = darkPalette;

	if (_objectMode)
		x += _NES.objX; // for objects, need to start at the left edge of the object, not the screen
	if (x > 63) {
		debug(0,"NES tried to render invalid strip %i",stripnr);
		return;
	}
	for (int y = top; y < top + height; y++) {
		int palette = ((_objectMode ? _NES.attributesObj : _NES.attributes)[((y << 2) & 0x30) | ((x >> 2) & 0xF)] >> (((y & 2) << 1) | (x & 2))) & 0x3;
		int tile = (_objectMode ? _NES.nametableObj : _NES.nametable)[y][x];

		for (int i = 0; i < 8; i++) {
			byte c0 = _vm->_NESPatTable[1][tile * 16 + i];
			byte c1 = _vm->_NESPatTable[1][tile * 16 + i + 8];
			for (int j = 0; j < 8; j++)
				dst[j] = stripPalette[((c0 >> (7 - j)) & 1) | (((c1 >> (7 - j)) & 1) << 1) | (palette << 2)];
			dst += dstPitch;
			*mask = c0 | c1;
			mask += _numStrips;
		}
	}
}

void GdiNES::drawStripNESMask(byte *dst, int stripnr, int top, int height) const {
	top /= 8;
	height /= 8;
	int x = stripnr;	// masks, unlike room graphics, should NOT be adjusted

	if (_objectMode)
		x += _NES.objX; // for objects, need to start at the left edge of the object, not the screen
	if (x > 63) {
		debug(0,"NES tried to mask invalid strip %i",stripnr);
		return;
	}
	for (int y = top; y < top + height; y++) {
		byte c;
		if (_NES.hasmask)
			c = (((_objectMode ? _NES.masktableObj : _NES.masktable)[y][x >> 3] >> (x & 7)) & 1) ? 0xFF : 0x00;
		else
			c = 0;

		for (int i = 0; i < 8; i++) {
			*dst &= c;
			dst += _numStrips;
		}
	}
}

#ifdef USE_RGB_COLOR
void readOffsetTable(const byte *ptr, uint16 **table, int *count) {
	int pos = 0;
	*count = READ_LE_UINT16(ptr) / 2 + 1;
	*table = (uint16 *)malloc(*count * sizeof(uint16));
	for (int i = 0; i < *count; i++) {
		(*table)[i] = READ_LE_UINT16(ptr + pos) + pos + 2;
		pos += 2;
	}
}

void decodeTileColor(byte cmd, byte *colors, int *rowIndex, int numRows) {
	colors[(*rowIndex)++] = ((cmd) >> 4) & 0xF;
	if (*rowIndex < numRows)
		colors[(*rowIndex)++] = (cmd) & 0xF;
}

void GdiPCEngine::decodeStrip(const byte *ptr, uint16 *tiles, byte *colors, uint16 *masks, int numRows, bool isObject) {
	int loopCnt;
	uint16 lastTileData;

	/*
	 * read tiles indices
	 */

	int rowIndex = 0;
	if (isObject) {
		loopCnt = numRows;
	} else {
		tiles[rowIndex++] = 0;
		tiles[numRows - 1] = 0;
		loopCnt = numRows - 1;
	}

	while (true) {
		uint16 cmd = READ_LE_UINT16(ptr);
		ptr += 2;
		if (cmd & 0x8000) {
			tiles[rowIndex - 1] = cmd  & 0x0FFF;
		} else if (cmd & 0x4000) {
			tiles[numRows - 1] = cmd & 0x0FFF;
		} else {
			tiles[rowIndex++] = cmd;
			lastTileData = cmd;
			break;
		}
	}

	while (rowIndex < loopCnt) {
		byte cmd = *ptr++;
		int cnt = cmd & 0x1F;

		if (cmd & 0x80) {
			for (int i = 0; i < cnt; ++i) {
				tiles[rowIndex++] = lastTileData;
			}
		} else if (cmd & 0x40) {
			for (int i = 0; i < cnt; ++i) {
				++lastTileData;
				tiles[rowIndex++] = lastTileData;
			}
		} else {
			for (int i = 0; i < cnt; ++i) {
				lastTileData = READ_LE_UINT16(ptr);
				ptr += 2;
				tiles[rowIndex++] = lastTileData;
			}
		}
	}

	/*
	 * read palette data
	 */

	rowIndex = 0;
	byte cmd = *ptr++;
	if (cmd == 0xFE) {
		while (rowIndex < numRows) {
			decodeTileColor(*ptr++, colors, &rowIndex, numRows);
		}
	} else {
		byte lastCmd = cmd;
		decodeTileColor(cmd, colors, &rowIndex, numRows);
		while (rowIndex < numRows) {
			cmd = *ptr++;
			int cnt = cmd & 0x1F;
			if (cmd & 0x80) {
				for (int j = 0; j < cnt; ++j) {
					decodeTileColor(lastCmd, colors, &rowIndex, numRows);
				}
			} else {
				for (int j = 0; j < cnt; ++j) {
					cmd = *ptr++;
					decodeTileColor(cmd, colors, &rowIndex, numRows);
				}
				lastCmd = cmd;
			}
		}
	}

	/*
	 * read mask indices
	 */

	if (_distaff || _PCE.maskIDSize == 0 || numRows > 18) {
		return;
	}

	rowIndex = 0;
	while (rowIndex < numRows) {
		cmd = *ptr++;
		int cnt = cmd & 0x1F;
		if (cmd & 0x80) {
			uint16 value;
			if (cmd & 0x60) {
				value = (cmd & 0x40) ? 0 : 0xFF;
			} else if (_PCE.maskIDSize == 1) {
				value = *ptr++;
			} else {
				value = READ_LE_UINT16(ptr);
				ptr += 2;
			}
			for (int i = 0; i < cnt; ++i) {
				masks[rowIndex++] = value;
			}
		} else {
			for (int i = 0; i < cnt; ++i) {
				if (_PCE.maskIDSize == 1) {
					masks[rowIndex++] = *ptr++;
				} else {
					masks[rowIndex++] = READ_LE_UINT16(ptr);
					ptr += 2;
				}
			}
		}
	}
}

void GdiPCEngine::decodePCEngineGfx(const byte *room) {
	uint16* stripOffsets;

	decodePCEngineTileData(_vm->findResourceData(MKTAG('T','I','L','E'), room));
	decodePCEngineMaskData(_vm->findResourceData(MKTAG('Z','P','0','0'), room));

	const byte* smap_ptr = _vm->findResourceData(MKTAG('I','M','0','0'), room);
	smap_ptr++; // roomID
	int numStrips = *smap_ptr++;
	int numRows = *smap_ptr++;
	_PCE.maskIDSize = *smap_ptr++;
	smap_ptr++; // unknown

	memset(_PCE.nametable, 0, sizeof(_PCE.nametable));
	memset(_PCE.colortable, 0, sizeof(_PCE.colortable));
	readOffsetTable(smap_ptr, &stripOffsets, &numStrips);
	for (int i = 0; i < numStrips; ++i) {
		const byte *tilePtr = smap_ptr + stripOffsets[i];
		decodeStrip(tilePtr,
			&_PCE.nametable[i * numRows],
			&_PCE.colortable[i * numRows],
			&_PCE.masktable[i * numRows],
			numRows,
			false);
	}
	free(stripOffsets);
}

void GdiPCEngine::decodePCEngineObject(const byte *ptr, int xpos, int ypos, int width, int height) {
	uint16 *stripOffsets;
	int numStrips;
	int numRows = height / 8;

	memset(_PCE.nametableObj, 0, sizeof(_PCE.nametableObj));
	memset(_PCE.colortableObj, 0, sizeof(_PCE.colortableObj));
	readOffsetTable(ptr, &stripOffsets, &numStrips);
	for (int i = 0; i < numStrips; ++i) {
		const byte *tilePtr = ptr + stripOffsets[i];
		decodeStrip(tilePtr,
			&_PCE.nametableObj[i * numRows],
			&_PCE.colortableObj[i * numRows],
			&_PCE.masktableObj[i * numRows],
			numRows,
			true);
	}
	free(stripOffsets);
}

void GdiPCEngine::setTileData(byte *tile, int index, byte byte0, byte byte1) {
	int row = index % 8;
	int plane = (index / 8) * 2;
	int plane02Bit, plane13Bit;
	for (int col = 0; col < 8; ++col) {
		plane02Bit = (byte0 >> (7-col)) & 0x1; // plane=0: bit0, plane=2: bit2
		plane13Bit = (byte1 >> (7-col)) & 0x1; // plane=0: bit1, plane=2: bit3
		tile[row * 8 + col] |= plane02Bit << (plane + 0);
		tile[row * 8 + col] |= plane13Bit << (plane + 1);
	}
}

void GdiPCEngine::decodePCEngineTileData(const byte *ptr) {
	const byte *tilePtr;
	byte* tile;
	uint16* tileOffsets;
	byte byte0, byte1;

	readOffsetTable(ptr, &tileOffsets, &_PCE.numTiles);

	if (_distaff) {
		free(_PCE.staffTiles);
		_PCE.staffTiles = (byte *)calloc(_PCE.numTiles * 8 * 8, sizeof(byte));
	} else {
		free(_PCE.roomTiles);
		_PCE.roomTiles = (byte *)calloc(_PCE.numTiles * 8 * 8, sizeof(byte));
	}

	for (int i = 0; i < _PCE.numTiles; ++i) {
		tile = (_distaff) ? &_PCE.staffTiles[i * 64] : &_PCE.roomTiles[i * 64];
		tilePtr = ptr + tileOffsets[i];

		int index = 0;
		while (index < 16) {
			byte cmd = *tilePtr++;
			byte cnt = (cmd & 0x0F) + 1;
			if (cmd & 0x80) {
				byte0 = (cmd & 0x10) ? 0 : *tilePtr++;
				byte1 = (cmd & 0x40) ? 0 : *tilePtr++;
				while (cnt--) {
					setTileData(tile, index++, byte0, byte1);
				}
			} else {
				while (cnt--) {
					byte0 = (cmd & 0x10) ? 0 : *tilePtr++;
					byte1 = (cmd & 0x40) ? 0 : *tilePtr++;
					setTileData(tile, index++, byte0, byte1);
				}
			}
		}
	}

	free(tileOffsets);
}

void GdiPCEngine::decodePCEngineMaskData(const byte *ptr) {
	const byte *maskPtr;
	byte* mask;
	uint16* maskOffsets;

	if (!ptr) {
		_PCE.numMasks = 0;
		return;
	}

	readOffsetTable(ptr, &maskOffsets, &_PCE.numMasks);

	free(_PCE.masks);
	_PCE.masks = (byte *)malloc(_PCE.numMasks * 8 * sizeof(byte));

	for (int i = 0; i < _PCE.numMasks; ++i) {
		mask = &_PCE.masks[i * 8];
		maskPtr = ptr + maskOffsets[i];

		int index = 0;
		while (index < 8) {
			byte cmd = *maskPtr++;
			int cnt = cmd & 0x1F;
			if (cmd & 0x80) {
				byte value;
				if (cmd & 0x60)
					value = (cmd & 0x40) ? 0x00 : 0xFF;
				else
					value = *maskPtr++;
				for (int j = 0; j < cnt; ++j)
					mask[index++] = ~value;
			} else {
				for (int j = 0; j < cnt; ++j)
					mask[index++] = ~*maskPtr++;
			}
		}
	}

	free(maskOffsets);
}

void GdiPCEngine::drawStripPCEngine(byte *dst, byte *mask, int dstPitch, int stripnr, int top, int height) {
	uint16 tileIdx;
	byte *tile;
	int paletteIdx, paletteOffset, paletteEntry;
	height /= 8;

	for (int y = 0; y < height; y++) {
		tileIdx = (_objectMode ? _PCE.nametableObj : _PCE.nametable)[stripnr * height + y];
		tile = (_distaff) ? &_PCE.staffTiles[tileIdx * 64] : &_PCE.roomTiles[tileIdx * 64];
		paletteIdx = (_objectMode ? _PCE.colortableObj : _PCE.colortable)[stripnr * height + y];
		paletteOffset = paletteIdx * 16;
		for (int row = 0; row < 8; row++) {
			for (int col = 0; col < 8; col++) {
				paletteEntry = tile[row * 8 + col];
				WRITE_UINT16(dst + col * 2, _vm->_16BitPalette[paletteOffset + paletteEntry]);
			}
			dst += dstPitch;
		}
	}
}

void GdiPCEngine::drawStripPCEngineMask(byte *dst, int stripnr, int top, int height) const {
	uint16 maskIdx;
	height /= 8;

	for (int y = 0; y < height; y++) {
		maskIdx = (_objectMode ? _PCE.masktableObj : _PCE.masktable)[stripnr * height + y];
		for (int row = 0; row < 8; row++) {
			if (_PCE.numMasks > 0)
				*dst = _PCE.masks[maskIdx * 8 + row];
			else
				*dst = 0;
			dst += _numStrips;
		}
	}
}
#endif

void GdiV1::drawStripV1Background(byte *dst, int dstPitch, int stripnr, int height) {
	int charIdx;
	height /= 8;
	for (int y = 0; y < height; y++) {
		_V1.colors[3] = (_V1.colorMap[y + stripnr * height] & 7);
		// Check for room color change in V1 zak
		if (_roomPalette[0] == 255) {
			_V1.colors[2] = _roomPalette[2];
			_V1.colors[1] = _roomPalette[1];
		}

		charIdx = _V1.picMap[y + stripnr * height] * 8;
		for (int i = 0; i < 8; i++) {
			byte c = _V1.charMap[charIdx + i];
			dst[0] = dst[1] = _colorMap[_V1.colors[(c >> 6) & 3]];
			dst[2] = dst[3] = _colorMap[_V1.colors[(c >> 4) & 3]];
			dst[4] = dst[5] = _colorMap[_V1.colors[(c >> 2) & 3]];
			dst[6] = dst[7] = _colorMap[_V1.colors[(c >> 0) & 3]];
			dst += dstPitch;
		}
	}
}

void GdiV1::drawStripV1Object(byte *dst, int dstPitch, int stripnr, int width, int height) {
	int charIdx;
	height /= 8;
	width /= 8;
	for (int y = 0; y < height; y++) {
		_V1.colors[3] = (_V1.objectMap[(y + height) * width + stripnr] & 7);
		charIdx = _V1.objectMap[y * width + stripnr] * 8;
		for (int i = 0; i < 8; i++) {
			byte c = _V1.charMap[charIdx + i];
			dst[0] = dst[1] = _colorMap[_V1.colors[(c >> 6) & 3]];
			dst[2] = dst[3] = _colorMap[_V1.colors[(c >> 4) & 3]];
			dst[4] = dst[5] = _colorMap[_V1.colors[(c >> 2) & 3]];
			dst[6] = dst[7] = _colorMap[_V1.colors[(c >> 0) & 3]];
			dst += dstPitch;
		}
	}
}

void GdiV1::drawStripV1Mask(byte *dst, int stripnr, int width, int height) const {
	int maskIdx;
	height /= 8;
	width /= 8;
	for (int y = 0; y < height; y++) {
		if (_objectMode)
			maskIdx = _V1.objectMap[(y + 2 * height) * width + stripnr] * 8;
		else
			maskIdx = _V1.maskMap[y + stripnr * height] * 8;
		for (int i = 0; i < 8; i++) {
			byte c = _V1.maskChar[maskIdx + i];

			// V1/V0 masks are inverted compared to what ScummVM expects
			*dst = c ^ 0xFF;
			dst += _numStrips;
		}
	}
}

void GdiV1::decodeV1Gfx(const byte *src, byte *dst, int size) const {
	int x, z;
	byte color, run, common[4];

	for (z = 0; z < 4; z++) {
		common[z] = *src++;
	}

	x = 0;
	while (x < size) {
		run = *src++;
		if (run & 0x80) {
			color = common[(run >> 5) & 3];
			run &= 0x1F;
			for (z = 0; z <= run; z++) {
				dst[x++] = color;
			}
		} else if (run & 0x40) {
			run &= 0x3F;
			color = *src++;
			for (z = 0; z <= run; z++) {
				dst[x++] = color;
			}
		} else {
			for (z = 0; z <= run; z++) {
				dst[x++] = *src++;
			}
		}
	}
}

/**
 * Create and fill a table with offsets to the graphic and mask strips in the
 * given V2 EGA bitmap.
 * @param src		the V2 EGA bitmap
 * @param width		the width of the bitmap
 * @param height	the height of the bitmap
 * @param table		the strip table to fill
 * @return filled strip table
 */
StripTable *GdiV2::generateStripTable(const byte *src, int width, int height, StripTable *table) const {

	// If no strip table was given to use, allocate a new one
	if (table == nullptr)
		table = (StripTable *)calloc(1, sizeof(StripTable));

	const byte *bitmapStart = src;
	byte color = 0, data = 0;
	int x, y, length = 0;
	byte run = 1;

	// Decode the graphics strips, and memorize the run/color values
	// as well as the byte offset.
	for (x = 0; x < width; x++) {

		if ((x % 8) == 0) {
			assert(x / 8 < 160);
			table->run[x / 8] = run;
			table->color[x / 8] = color;
			table->offsets[x / 8] = src - bitmapStart;
		}

		for (y = 0; y < height; y++) {
			if (--run == 0) {
				data = *src++;
				if (data & 0x80) {
					run = data & 0x7f;
				} else {
					run = data >> 4;
				}
				if (run == 0) {
					run = *src++;
				}
				color = data & 0x0f;
			}
		}
	}

	// The mask data follows immediately after the graphics.
	x = 0;
	y = height;
	width /= 8;

	for (;;) {
		length = *src++;
		const byte runFlag = length & 0x80;
		if (runFlag) {
			length &= 0x7f;
			data = *src++;
		}
		do {
			if (!runFlag)
				data = *src++;
			if (y == height) {
				assert(x < 120);
				table->zoffsets[x] = src - bitmapStart - 1;
				table->zrun[x] = length | runFlag;
			}
			if (--y == 0) {
				if (--width == 0)
					return table;
				x++;
				y = height;
			}
		} while (--length);
	}

	return table;
}

void Gdi::drawStripEGA(byte *dst, int dstPitch, const byte *src, int height) const {
	byte color = 0;
	int run = 0, x = 0, y = 0, z;

	while (x < 8) {
		color = *src++;

		if (color & 0x80) {
			run = color & 0x3f;

			if (color & 0x40) {
				color = *src++;

				if (run == 0) {
					run = *src++;
				}
				for (z = 0; z < run; z++) {
					*(dst + y * dstPitch + x) = (z & 1) ? _roomPalette[(color & 0xf) + _paletteMod] : _roomPalette[(color >> 4) + _paletteMod];

					y++;
					if (y >= height) {
						y = 0;
						x++;
					}
				}
			} else {
				if (run == 0) {
					run = *src++;
				}

				for (z = 0; z < run; z++) {
					*(dst + y * dstPitch + x) = *(dst + y * dstPitch + x - 1);

					y++;
					if (y >= height) {
						y = 0;
						x++;
					}
				}
			}
		} else {
			run = color >> 4;
			if (run == 0) {
				run = *src++;
			}

			for (z = 0; z < run; z++) {
				*(dst + y * dstPitch + x) = _roomPalette[(color & 0xf) + _paletteMod];

				y++;
				if (y >= height) {
					y = 0;
					x++;
				}
			}
		}
	}
}

#define READ_BIT (shift--, dataBit = data & 1, data >>= 1, dataBit)
#define FILL_BITS(n) do {            \
		if (shift < n) {             \
			data |= *src++ << shift; \
			shift += 8;              \
		}                            \
	} while (0)

// NOTE: drawStripHE is actually very similar to drawStripComplex
void Gdi::drawStripHE(byte *dst, int dstPitch, const byte *src, int width, int height, const bool transpCheck) const {
	static const int delta_color[] = { -4, -3, -2, -1, 1, 2, 3, 4 };
	uint32 dataBit, data;
	byte color;
	int shift;

	color = *src++;
	data = READ_LE_UINT24(src);
	src += 3;
	shift = 24;

	int x = width;
	while (1) {
		if (!transpCheck || color != _transparentColor)
			writeRoomColor(dst, color);
		dst += _vm->_bytesPerPixel;
		--x;
		if (x == 0) {
			x = width;
			dst += dstPitch - width * _vm->_bytesPerPixel;
			--height;
			if (height == 0)
				return;
		}
		FILL_BITS(1);
		if (READ_BIT) {
			FILL_BITS(1);
			if (READ_BIT) {
				FILL_BITS(3);
				color += delta_color[data & 7];
				shift -= 3;
				data >>= 3;
			} else {
				FILL_BITS(_decomp_shr);
				color = data & _decomp_mask;
				shift -= _decomp_shr;
				data >>= _decomp_shr;
			}
		}
	}
}

#undef READ_BIT
#undef FILL_BITS


void Gdi::drawStrip3DO(byte *dst, int dstPitch, const byte *src, int height, const bool transpCheck) const {
	if (height == 0)
		return;

	int decSize = height * 8;
	int curSize = 0;

	do {
		uint8 data = *src++;
		uint8 rle = data & 1;
		int len = (data >> 1) + 1;

		len = MIN(decSize, len);
		decSize -= len;

		if (!rle) {
			for (; len > 0; len--, src++, dst++) {
				if (!transpCheck || *src != _transparentColor)
					*dst = _roomPalette[*src];
				curSize++;
				if (!(curSize & 7))
					dst += dstPitch - 8; // Next row
			}
		} else {
			byte color = *src++;
			for (; len > 0; len--, dst++) {
				if (!transpCheck || color != _transparentColor)
					*dst = _roomPalette[color];
				curSize++;
				if (!(curSize & 7))
					dst += dstPitch - 8; // Next row
			}
		}
	} while (decSize > 0);
}


#define READ_BIT (cl--, bit = bits & 1, bits >>= 1, bit)
#define FILL_BITS do {              \
		if (cl <= 8) {              \
			bits |= (*src++ << cl); \
			cl += 8;                \
		}                           \
	} while (0)

void Gdi::drawStripComplex(byte *dst, int dstPitch, const byte *src, int height, const bool transpCheck) const {
	byte color;
	MajMinCodec majMin;

	majMin.setupBitReader(_decomp_shr, src);

	byte lineBuffer[8];
	memset(lineBuffer, 0, 8);

	while (height--) {
		majMin.decodeLine(lineBuffer, 8, 1);
		for (byte i = 0; i < 8; i ++) {
			color = lineBuffer[i];
			if (!transpCheck || color != _transparentColor)
				writeRoomColor(dst, color);
			dst += _vm->_bytesPerPixel;
		}
		dst += dstPitch - 8 * _vm->_bytesPerPixel;
	}
}

void Gdi::drawStripBasicH(byte *dst, int dstPitch, const byte *src, int height, const bool transpCheck) const {
	byte color = *src++;
	uint bits = *src++;
	byte cl = 8;
	byte bit;
	int8 inc = -1;

	do {
		int x = 8;
		do {
			FILL_BITS;
			if (!transpCheck || color != _transparentColor)
				writeRoomColor(dst, color);
			dst += _vm->_bytesPerPixel;
			if (!READ_BIT) {
			} else if (!READ_BIT) {
				FILL_BITS;
				color = bits & _decomp_mask;
				bits >>= _decomp_shr;
				cl -= _decomp_shr;
				inc = -1;
			} else if (!READ_BIT) {
				color += inc;
			} else {
				inc = -inc;
				color += inc;
			}
		} while (--x);
		dst += dstPitch - 8 * _vm->_bytesPerPixel;
	} while (--height);
}

void Gdi::drawStripBasicV(byte *dst, int dstPitch, const byte *src, int height, const bool transpCheck) const {
	byte color = *src++;
	uint bits = *src++;
	byte cl = 8;
	byte bit;
	int8 inc = -1;

	int x = 8;
	do {
		int h = height;
		do {
			FILL_BITS;
			if (!transpCheck || color != _transparentColor)
				writeRoomColor(dst, color);
			dst += dstPitch;
			if (!READ_BIT) {
			} else if (!READ_BIT) {
				FILL_BITS;
				color = bits & _decomp_mask;
				bits >>= _decomp_shr;
				cl -= _decomp_shr;
				inc = -1;
			} else if (!READ_BIT) {
				color += inc;
			} else {
				inc = -inc;
				color += inc;
			}
		} while (--h);
		dst -= _vertStripNextInc;
	} while (--x);
}

#undef READ_BIT
#undef FILL_BITS

/* Ender - Zak256/Indy256 decoders */
#define READ_BIT_256                       \
		do {                               \
			if ((mask <<= 1) == 256) {     \
				buffer = *src++;           \
				mask = 1;                  \
			}                              \
			bits = ((buffer & mask) != 0); \
		} while (0)

#define READ_N_BITS(n, c)                  \
		do {                               \
			c = 0;                         \
			for (int b = 0; b < n; b++) {  \
				READ_BIT_256;              \
				c += (bits << b);          \
			}                              \
		} while (0)

#define NEXT_ROW                           \
		do {                               \
			dst += dstPitch;               \
			if (--h == 0) {                \
				if (!--x)                  \
					return;                \
				dst -= _vertStripNextInc;  \
				h = height;                \
			}                              \
		} while (0)

void Gdi::drawStripRaw(byte *dst, int dstPitch, const byte *src, int height, const bool transpCheck) const {
	int x;

	if (_vm->_game.features & GF_OLD256) {
		uint h = height;
		x = 8;
		for (;;) {
			*dst = _roomPalette[*src++];
			NEXT_ROW;
		}
	} else {
		do {
			for (x = 0; x < 8; x ++) {
				byte color = *src++;
				if (!transpCheck || color != _transparentColor)
					writeRoomColor(dst + x * _vm->_bytesPerPixel, color);
			}
			dst += dstPitch;
		} while (--height);
	}
}

void Gdi::unkDecode8(byte *dst, int dstPitch, const byte *src, int height) const {
	uint h = height;

	int x = 8;
	for (;;) {
		uint run = (*src++) + 1;
		byte color = *src++;

		do {
			*dst = _roomPalette[color];
			NEXT_ROW;
		} while (--run);
	}
}

void Gdi::unkDecode9(byte *dst, int dstPitch, const byte *src, int height) const {
	byte c, bits, color, run;
	int i;
	uint buffer = 0, mask = 128;
	int h = height;
	run = 0;

	int x = 8;
	for (;;) {
		READ_N_BITS(4, c);

		switch (c >> 2) {
		case 0:
			READ_N_BITS(4, color);
			for (i = 0; i < ((c & 3) + 2); i++) {
				*dst = _roomPalette[run * 16 + color];
				NEXT_ROW;
			}
			break;

		case 1:
			for (i = 0; i < ((c & 3) + 1); i++) {
				READ_N_BITS(4, color);
				*dst = _roomPalette[run * 16 + color];
				NEXT_ROW;
			}
			break;

		case 2:
			READ_N_BITS(4, run);
			break;

		default:
			break;
		}
	}
}

void Gdi::unkDecode10(byte *dst, int dstPitch, const byte *src, int height) const {
	int i;
	byte local_palette[256], numcolors = *src++;
	uint h = height;

	for (i = 0; i < numcolors; i++)
		local_palette[i] = *src++;

	int x = 8;

	for (;;) {
		byte color = *src++;
		if (color < numcolors) {
			*dst = _roomPalette[local_palette[color]];
			NEXT_ROW;
		} else {
			uint run = color - numcolors + 1;
			color = *src++;
			do {
				*dst = _roomPalette[color];
				NEXT_ROW;
			} while (--run);
		}
	}
}


void Gdi::unkDecode11(byte *dst, int dstPitch, const byte *src, int height) const {
	int bits, i;
	uint buffer = 0, mask = 128;
	byte inc = 1, color = *src++;

	int x = 8;
	do {
		int h = height;
		do {
			*dst = _roomPalette[color];
			dst += dstPitch;
			for (i = 0; i < 3; i++) {
				READ_BIT_256;
				if (!bits)
					break;
			}
			switch (i) {
			case 1:
				inc = -inc;
				color -= inc;
				break;

			case 2:
				color -= inc;
				break;

			case 3:
				inc = 1;
				READ_N_BITS(8, color);
				break;

			default:
				break;
			}
		} while (--h);
		dst -= _vertStripNextInc;
	} while (--x);
}

#undef NEXT_ROW
#undef READ_BIT_256

#ifdef USE_RGB_COLOR
void GdiHE16bit::writeRoomColor(byte *dst, byte color) const {
	WRITE_UINT16(dst, READ_LE_UINT16(_vm->_hePalettes + 2048 + color * 2));
}
#endif

void Gdi::writeRoomColor(byte *dst, byte color) const {
	// As described in bug #2204 "FOA/Amiga: Palette problem (Regression)"
	// the original AMIGA version of Indy4: The Fate of Atlantis allowed
	// overflowing of the palette index. To have the same result in our code,
	// we need to do an logical AND 0xFF here to keep the result in [0, 255].
	*dst = _roomPalette[(color + _paletteMod) & 0xFF];
}


#pragma mark -
#pragma mark --- Transition effects ---
#pragma mark -

#define HD_TRACE_EFFECT(what, a, b, c, d) do { \
	if (hdDbg(kHdDbgTraceEffekt)) { \
		int hdSlot = _currentScript; \
		int hdScript = (hdSlot != 0xFF) ? vm.slot[hdSlot].number : -1; \
		long hdOff = (hdSlot != 0xFF) ? (long)(_scriptPointer - _scriptOrgPointer) : -1; \
		hdPrintf("EFFEKT %s script=%d off=%ld room=%d frame=%d a=%d b=%d c=%d d=%d", \
		         what, hdScript, hdOff, _currentRoom, _hdFrameCount, a, b, c, d); \
	} \
} while (0)

void ScummEngine::fadeIn(int effect) {
	HD_TRACE_EFFECT("fadeIn", effect, 0, 0, 0);
	if (_disableFadeInEffect || (_game.id == GID_MANIAC && _game.platform == Common::kPlatformAmiga)) {
		// fadeIn() calls can be disabled in TheDig after a SMUSH movie
		// has been played. Like the original interpreter, we introduce
		// an extra flag to handle this.

		// Screen fades are also disabled in the Amiga version of
		// Maniac Mansion, verified on WinUAE
		_disableFadeInEffect = false;
		_doEffect = false;
		_screenEffectFlag = true;
		return;
	}
	towns_waitForScroll(0);
	updatePalette();

	switch (effect) {
	case 0:
		// seems to do nothing
		break;
	case 1:
	case 2:
	case 3:
	case 4:
	case 5:
	case 6:
		// Some of the transition effects won't work properly unless
		// the screen is marked as clean first. At first I thought I
		// could safely do this every time fadeIn() was called, but
		// that broke the FOA intro. Probably other things as well.
		//
		// Hopefully it's safe to do it at this point, at least.
		_virtscr[kMainVirtScreen].setDirtyRange(0, 0);
		transitionEffect(effect - 1);
		break;
	case 128:
		dissolveEffectSelector();
		break;
	case 129:
		break;
	case 130:
	case 131:
	case 132:
	case 133:
		scrollEffect(133 - effect);
		break;
	case 134:
		dissolveEffect(1, 1);
		break;
	case 135:
		dissolveEffect(1, _virtscr[kMainVirtScreen].h);
		break;
	default:
		error("Unknown screen effect, %d", effect);
	}
	_screenEffectFlag = true;
}

void ScummEngine::fadeOut(int effect) {
	HD_TRACE_EFFECT("fadeOut", effect, 0, 0, 0);
	// Screen fades are disabled in the Amiga version of
	// Maniac Mansion, verified on WinUAE
	if (_game.id == GID_MANIAC && _game.platform == Common::kPlatformAmiga) {
		_doEffect = false;
		_screenEffectFlag = false;
		return;
	}

	towns_waitForScroll(0);

	VirtScreen *vs = &_virtscr[kMainVirtScreen];
	vs->setDirtyRange(0, 0);
	if (_game.version < 7)
		camera._last.x = camera._cur.x;

#ifndef DISABLE_TOWNS_DUAL_LAYER_MODE
	if (_game.version == 3 && _game.platform == Common::kPlatformFMTowns)
		_textSurface.fillRect(Common::Rect(0, vs->topline * _textSurfaceMultiplier, _textSurface.pitch, (vs->topline + vs->h) * _textSurfaceMultiplier), 0);
#endif

	// V0 wipes the text area before fading out
	if (_game.version == 0) {
		updateDirtyScreen(kTextVirtScreen);
	}

	// TheDig can disable fadeIn(), and may call fadeOut() several times
	// successively. Disabling the _screenEffectFlag check forces the screen
	// to get cleared. This fixes glitches, at least, in the first cutscenes
	// when bypassed of FT and TheDig.
	if ((_game.version == 7 || _screenEffectFlag) && effect != 0) {
		// Fill screen 0 with black
		if (_game.platform == Common::kPlatformNES)
			memset(vs->getPixels(0, 0), 0x1d, vs->pitch * vs->h);
		else
			memset(vs->getPixels(0, 0), 0, vs->pitch * vs->h);

		// Fade to black with the specified effect, if any.
		switch (effect) {
		case 1:
		case 2:
		case 3:
		case 4:
		case 5:
		case 6:
			transitionEffect(effect - 1);
			break;
		case 128:
			dissolveEffectSelector();
			break;
		case 129:
			// Just blit screen 0 to the display (i.e. display will be black)
			vs->setDirtyRange(0, vs->h);
			updateDirtyScreen(kMainVirtScreen);
			towns_updateGfx();
			break;
		case 134:
			dissolveEffect(1, 1);
			break;
		case 135:
			dissolveEffect(1, _virtscr[kMainVirtScreen].h);
			break;
		default:
			error("fadeOut: default case %d", effect);
		}
	}

	_screenEffectFlag = false;
}

/**
 * Perform a transition effect. There are four different effects possible:
 * 0: Iris effect
 * 1: Box wipe (a black box expands from the upper-left corner to the lower-right corner)
 * 2: Box wipe (a black box expands from the lower-right corner to the upper-left corner)
 * 3: Inverse box wipe
 * All effects operate on 8x8 blocks of the screen. These blocks are updated
 * in a certain order; the exact order determines how the effect appears to the user.
 * @param a		the transition effect to perform
 */
void ScummEngine::transitionEffect(int a) {
	HD_TRACE_EFFECT("transitionEffect", a, 0, 0, 0);
	int delta[16]; // Offset applied during each iteration
	int tab_2[16];
	int i, j;
	int bottom;
	int l, t, r, b;
	int delay, numOfIterations;
	const int height = MIN((int)_virtscr[kMainVirtScreen].h, _screenHeight);

	if (VAR_FADE_DELAY == 0xFF) {
		if (_game.platform == Common::kPlatformC64) {
			delay = kC64Delay;
		} else if (_game.version >= 2) {
			delay = kPictureDelay;
		} else {
			delay = kNoDelay;
		}
	} else {
		delay = VAR(VAR_FADE_DELAY);
	}

	// Older Amiga games handle transition timing a whole frame
	// at a time instead of using quarter frames; the following
	// code gives my best approximation of that behavior
	// and the resulting timing.
	if (_game.platform == Common::kPlatformAmiga) {
		if (_game.id == GID_ZAK) {
			delay = kPictureDelay;
		} else {
			int amigaRest = (delay % 4);
			delay = (delay / 4);
			if (amigaRest > 0) {
				delay += 1;
			}
			delay *= 10;
		}
	}

	// V3+ games have the number of iterations hardcoded; we also
	// have that number hardcoded for MM NES, so let's target that too:
	if (_game.version >= 3 || _game.platform == Common::kPlatformNES) {
		numOfIterations = transitionEffects[a].numOfIterations;
	} else {
		numOfIterations = (a == 0 || a == 4) ? ceil((double)height / 16.0) : height / 8;
	}

	for (i = 0; i < 16; i++) {
		delta[i] = transitionEffects[a].deltaTable[i];
		j = transitionEffects[a].stripTable[i];
		if (j == 24)
			j = height / 8 - 1;
		tab_2[i] = j;
	}

	bottom = height / 8;
	for (j = 0; j < numOfIterations; j++) {
		for (i = 0; i < 4; i++) {
			l = tab_2[i * 4];
			t = tab_2[i * 4 + 1];
			r = tab_2[i * 4 + 2];
			b = tab_2[i * 4 + 3];

			if (t == b) {
				while (l <= r) {
					if (l >= 0 && l < _gdi->_numStrips && t < bottom) {
						_virtscr[kMainVirtScreen].tdirty[l] = _screenTop + t * 8;
						_virtscr[kMainVirtScreen].bdirty[l] = _screenTop + (b + 1) * 8;
					}
					l++;
				}
			} else {
				if (l < 0 || l >= _gdi->_numStrips || b <= t)
					continue;
				if (b > bottom)
					b = bottom;
				if (t < 0)
					t = 0;
				_virtscr[kMainVirtScreen].tdirty[l] = _screenTop + t * 8;
				_virtscr[kMainVirtScreen].bdirty[l] = _screenTop + (b + 1) * 8;
			}
			updateDirtyScreen(kMainVirtScreen);
		}

		for (i = 0; i < 16; i++)
			tab_2[i] += delta[i];

		// Draw the current state to the screen and wait
		// for the appropriate number of quarter frames
		if (!_fastMode) {
			waitForTimer(delay, true);
		}
	}
}

/**
 * Update width*height areas of the screen, in random order, until the whole
 * screen has been updated. For instance:
 *
 * dissolveEffect(1, 1) produces a pixel-by-pixel dissolve
 * dissolveEffect(8, 8) produces a square-by-square dissolve
 * dissolveEffect(virtsrc[0].width, 1) produces a line-by-line dissolve
 */
void ScummEngine::dissolveEffect(int width, int height) {
	HD_TRACE_EFFECT("dissolveEffect", width, height, 0, 0);
	// Apparently Mac versions discarded this effect
	if (_macScreen)
		return;

	VirtScreen *vs = &_virtscr[kMainVirtScreen];
	int *offsets;
	int blitsBeforeRefresh, blits, blitsToFreeze;
	int x, y;
	int w, h;
	int i;
	bool canHalt = false;
	bool is1x1Pattern = (width == 1 && height == 1);
	// There's probably some less memory-hungry way of doing this. But
	// since we're only dealing with relatively small images, it shouldn't
	// be too bad.

	w = vs->w / width;
	h = vs->h / height;

	// When used correctly, vs->width % width and vs->height % height
	// should both be zero, but just to be safe...

	if (vs->w % width)
		w++;

	if (vs->h % height)
		h++;

	offsets = (int *) malloc(w * h * sizeof(int));
	if (offsets == nullptr)
		error("dissolveEffect: out of memory");

	// Create a permutation of offsets into the frame buffer

	if (width == 1 && height == 1) {
		// Optimized case for pixel-by-pixel dissolve

		for (i = 0; i < vs->w * vs->h; i++)
			offsets[i] = i;

		for (i = 1; i < w * h; i++) {
			int j;

			j = _rnd.getRandomNumber(i - 1);
			offsets[i] = offsets[j];
			offsets[j] = i;
		}
	} else {
		int *offsets2;

		for (i = 0, x = 0; x < vs->w; x += width)
			for (y = 0; y < vs->h; y += height)
				offsets[i++] = y * vs->pitch + x;

		offsets2 = (int *) malloc(w * h * sizeof(int));
		if (offsets2 == nullptr)
			error("dissolveEffect: out of memory");

		memcpy(offsets2, offsets, w * h * sizeof(int));

		for (i = 1; i < w * h; i++) {
			int j;

			j = _rnd.getRandomNumber(i - 1);
			offsets[i] = offsets[j];
			offsets[j] = offsets2[i];
		}

		free(offsets2);
	}

	// The whole effect has a variable duration, depending on
	// the host machine speed. We want to be accurate, but we
	// also want to actually *see* the effect, given that in modern
	// machines this code would run at lightspeed, so let's declare
	// a blitsBeforeRefresh variable, which serves as a threshold
	// value allowing us to pause rendering every N blits.
	//
	// Pattern 1x1:
	//   The original construct the image piece by piece but blits it
	//   every 8 iterations of a loop with duration h. We try to imitate
	//   this behavior by using blitsBeforeRefresh and by assigning it a value
	//   which is a factor of blitsToFreeze.
	//
	// Pattern NxM:
	//   The original construct the image piece by piece but blits it
	//   every time it finds an offset smaller than the height of the virtual
	//   screen. This is trivial to do in our code, so we just sleep for a
	//   quarter frame every time the condition above is met.
	//
	// If we ever get a blitsToFreeze == 0, we will use 18 in its place
	// since it's the most typical value got out of the calculations.

	blits = 0;
	blitsToFreeze = (h / 8); // The number of blits between which we delay rendering for pattern 1x1
	blitsBeforeRefresh = (w * h) / (blitsToFreeze == 0 ? 18 : blitsToFreeze);

	for (i = 0; i < w * h; i++) {
		x = offsets[i] % vs->pitch;
		y = offsets[i] / vs->pitch;

#ifndef DISABLE_TOWNS_DUAL_LAYER_MODE
		if (_game.platform == Common::kPlatformFMTowns)
			towns_drawStripToScreen(vs, x, y + vs->topline, x, y, width, height);
		else
#endif
		if (IS_ALIGNED(width, 4))
			drawStripToScreen(vs, x, width, y, y + height);
		else {
			const byte *src = vs->getPixels(x, y);
			int pitch = vs->pitch;
			y += vs->topline;
			int wd = width;
			int ht = height;

			if (_enableEGADithering) {
				if (is1x1Pattern) {
					*_compositeBuf = *src;
				} else {
					for (int ii = 0; ii < height; ++ii) {
						memcpy(_compositeBuf + width * ii, src, width);
						src += pitch;
					}
				}
				pitch = width;
				src = ditherVGAtoEGA(pitch, x, y, wd, ht);
			}

			_system->copyRectToScreen(src, pitch, x, y, wd, ht);
		}

		// Test for 1x1 pattern...
		canHalt |= is1x1Pattern && ++blits >= blitsBeforeRefresh;

		// If that is true, then reset the blits var...
		if (canHalt) {
			blits = 0;
		}

		// Test for NxM pattern...
		canHalt |= !is1x1Pattern && (offsets[i] < vs->h);

		// Halt rendering for a quarter frame (or a whole frame in case of Amiga)...
		if (canHalt) {
			canHalt = false;
			if (_game.platform == Common::kPlatformAmiga) {
				waitForTimer(4, true);
			} else {
				waitForTimer(1, true);
			}
		}
	}

	free(offsets);
}

void ScummEngine::scrollEffect(int dir) {
	HD_TRACE_EFFECT("scrollEffect", dir, 0, 0, 0);
#ifndef DISABLE_TOWNS_DUAL_LAYER_MODE
	// The FM-Towns versions use smooth scrolling here, but only for left and right.
	if (_enableSmoothScrolling && dir > 1) {
		towns_scriptScrollEffect((dir & 1) * 2 - 1);
		return;
	}
#endif
	VirtScreen *vs = &_virtscr[kMainVirtScreen];

	int x, y;
	const int step = 8;

	// Keep in mind: this effect is only present in v5 and v6, so VAR_FADE_DELAY is
	// never uninitialized. The following check is here for good measure only.
	int delay = (VAR_FADE_DELAY != 0xFF) ? VAR(VAR_FADE_DELAY) : (int)kPictureDelay;

	// Amiga handles timing a whole frame at a time
	// instead of using quarter frames; the following
	// code gives my best approximation of that behavior
	// and the resulting timing
	if (_game.platform == Common::kPlatformAmiga) {
		int amigaRest = (delay % 4);
		delay = (delay / 4);
		if (amigaRest > 0) {
			delay += 1;
		}
		delay *= 10;
	}

	byte *src;
	int m = _textSurfaceMultiplier;

	if (m == 1 && _game.platform == Common::kPlatformMacintosh && _macScreen)
		m = 2;

	int vsPitch = vs->pitch;

	switch (dir) {
	case 0:
		//up
		y = 1 + step;
		while (y < vs->h) {
			moveScreen(0, -step * m, vs->h * m);
#ifndef DISABLE_TOWNS_DUAL_LAYER_MODE
			if (_townsScreen) {
				towns_drawStripToScreen(vs, 0, vs->topline + vs->h - step, 0, y - step, vs->w, step);
			} else
#endif
			{
				src = vs->getPixels(0, y - step);
				if (_macScreen) {
					mac_drawBufferToScreen(src, vsPitch, 0, (vs->h - step), vs->w, step, false);
				} else {
					_system->copyRectToScreen(src,
											  vsPitch * m,
											  0, (vs->h - step) * m,
											  vs->w * m, step * m);
				}
			}

			waitForTimer(delay, true);
			y += step;
		}
		break;
	case 1:
		// down
		y = 1 + step;
		while (y < vs->h) {
			moveScreen(0, step * m, vs->h * m);
#ifndef DISABLE_TOWNS_DUAL_LAYER_MODE
			if (_townsScreen) {
				towns_drawStripToScreen(vs, 0, vs->topline, 0, vs->h - y, vs->w, step);
			} else
#endif
			{
				src = vs->getPixels(0, vs->h - y);

				if (_macScreen) {
					mac_drawBufferToScreen(src, vsPitch, 0, 0, vs->w, step, false);
				} else {
					_system->copyRectToScreen(src,
											  vsPitch * m,
											  0, 0,
											  vs->w * m, step * m);
				}
			}

			waitForTimer(delay, true);
			y += step;
		}
		break;
	case 2:
		// left
		x = 1 + step;
		while (x < vs->w) {
			moveScreen(-step * m, 0, vs->h * m);
#ifndef DISABLE_TOWNS_DUAL_LAYER_MODE
			if (_townsScreen) {
				towns_drawStripToScreen(vs, vs->w - step, vs->topline, x - step, vs->topline, step, vs->h);
			} else
#endif
			{
				src = vs->getPixels(x - step, 0);
				if (_macScreen) {
					mac_drawBufferToScreen(src, vsPitch, (vs->w - step), 0, step, vs->h, false);
				} else {
					_system->copyRectToScreen(src, vsPitch * m, (vs->w - step) * m, 0, step * m, vs->h * m);
				}
			}
			waitForTimer(delay, true);
			x += step;
		}
		break;
	case 3:
		// right
		x = 1 + step;
		while (x < vs->w) {
			moveScreen(step * m, 0, vs->h * m);
#ifndef DISABLE_TOWNS_DUAL_LAYER_MODE
			if (_townsScreen) {
				towns_drawStripToScreen(vs, 0, vs->topline, vs->w - x, vs->topline, step, vs->h);
			} else
#endif
			{
				src = vs->getPixels(vs->w - x, 0);
				if (_macScreen) {
					mac_drawBufferToScreen(src, vsPitch, 0, 0, step, vs->h, false);
				} else {
					_system->copyRectToScreen(src, vsPitch * m, 0, 0, step * m, vs->h * m);
				}
			}

			waitForTimer(delay, true);
			x += step;
		}
		break;
	default:
		break;
	}
}

void ScummEngine::dissolveEffectSelector() {
	// CD Loom (but not EGA Loom!) uses a more fine-grained dissolve
	if (_game.id == GID_LOOM && _game.version == 4) {
		dissolveEffect(1, 1);
	} else if (_game.id == GID_LOOM && _game.platform == Common::kPlatformPCEngine) {
		dissolveEffect(8, 8);
	} else if (_game.platform == Common::kPlatformMacintosh) {
		if (_game.version == 3) {
			transitionEffect(0);
		} else {
			return;
		}
	} else {
		dissolveEffect(8, 4);
	}
}

void ScummEngine::updateScreenShakeEffect() {
	if (!_shakeEnabled) {
		if (_shakeFrame) {
			_shakeFrame = 0;
			_system->setShakePos(0, 0);
		}
		_shakeNextTick = _shakeTickCounter = 0;
		return;
	}

	uint32 now = _system->getMillis();
	if (!_shakeNextTick)
		_shakeNextTick = now;

	while (now >= _shakeNextTick) {
		_shakeFrame = (_shakeFrame + 1) % NUM_SHAKE_POSITIONS;
		_system->setShakePos(0, -shake_positions[_shakeFrame] * _textSurfaceMultiplier);
		// In DOTT (and probably all other imuse games) this runs on the imuse timer which is a PIT 0 Timer at 291.304 Hz.
		// Apparently it is the same timer setting for all sound drivers although it is set up not in the main executable
		// but inside each respective ims driver during the driver load/init process. The screen shakes update every 8 ticks.
		// LOOM uses either 236.696 Hz at 8 ticks delay or 473.297 Hz at 16 ticks delay, depending on the sound card selection.
		// The outcome is the same...
		_shakeTickCounter += ((1000000 / _shakeTimerRate) * 8);
		_shakeNextTick += (_shakeTickCounter / 1000);
		_shakeTickCounter %= 1000;
	}
}

void MajMinCodec::setupBitReader(byte shift, const byte *src) {
	_majMinData.repeatMode = false;
	_majMinData.numBits = 16;
	_majMinData.shift = shift;
	_majMinData.color = *src;
	_majMinData.bits = (*(src + 1) | *(src + 2) << 8);
	_majMinData.dataPtr = src + 3;
}

#define MAJMIN_FILL_BITS()                                        \
		if (_majMinData.numBits <= 8) {                                \
		  _majMinData.bits |= (*_majMinData.dataPtr++) << _majMinData.numBits;   \
		  _majMinData.numBits += 8;                                    \
		}

#define MAJMIN_EAT_BITS(n)                                        \
		_majMinData.numBits -= (n);                                    \
		_majMinData.bits >>= (n);

byte MajMinCodec::readBits(byte n) {
	MAJMIN_FILL_BITS();
	byte _value = _majMinData.bits & ((1 << n) - 1);
	MAJMIN_EAT_BITS(n);
	return _value;
}

void MajMinCodec::skipData(int32 numbytes) {
	decodeLine(nullptr, numbytes, 0);
}

void MajMinCodec::decodeLine(byte *buf, int32 numbytes, int32 dir) {
	byte diff;

	while (numbytes != 0) {
		if (buf) {
			*buf = _majMinData.color;
			buf += dir;
		}

		if (!_majMinData.repeatMode) {
			if (readBits(1)) {
				if (readBits(1)) {
					diff = readBits(3) - 4;
					if (diff) {
						// A color change
						_majMinData.color += diff;
					} else {
						// Color does not change, but rather identical pixels get repeated
						_majMinData.repeatMode = true;
						_majMinData.repeatCount = readBits(8) - 1;
					}
				} else {
					_majMinData.color = readBits(_majMinData.shift);
				}
			}
		} else {
			if (--_majMinData.repeatCount == 0) {
				_majMinData.repeatMode = false;
			}
		}
		numbytes--;
	}
}

} // End of namespace Scumm
