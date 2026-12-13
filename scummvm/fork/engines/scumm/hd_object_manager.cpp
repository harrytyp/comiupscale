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

#define FORBIDDEN_SYMBOL_ALLOW_ALL

#include "scumm/hd_batch_decode.h"
#include "scumm/hd_path.h"
#include "scumm/hd_object_manager.h"
#include "scumm/hd_fringe.h"
#include "scumm/hd_costume_manager.h"
#include "scumm/scumm.h"
#include "common/config-manager.h"
#include "common/debug.h"
#include "common/formats/json.h"
#include "common/fs.h"
#include "common/memstream.h"
#include "image/png.h"

#include <chrono>

namespace Scumm {

// Issue #14: Dauer eines einzelnen Ladevorgangs (PNG-Dekode + Nacharbeit + Cache).
static inline uint64 hdOmUsNow() {
	return (uint64)std::chrono::duration_cast<std::chrono::microseconds>(
	       std::chrono::steady_clock::now().time_since_epoch()).count();
}

// ── Tracing helper ────────────────────────────────────
#define HD_TRACE(path, exists) \
	do { \
		if (ConfMan.getBool("hd_trace", "comi")) \
			debug(0, "hd_trace: %s %s", (exists) ? "OK" : "MISS", (path).c_str()); \
	} while (0)

HdObjectManager::HdObjectManager(ScummEngine *vm)
	: _vm(vm), _enabled(false), _lruCounter(0) {
}

HdObjectManager::~HdObjectManager() {
	// Free all cached surfaces
	for (Common::HashMap<Common::String, TextureCacheEntry>::iterator it = _textureCache.begin();
		 it != _textureCache.end(); ++it) {
		it->_value.surface.free();
	}
	_textureCache.clear();
}

Common::String HdObjectManager::buildObjectPath(int room, const Common::String &name, int state) const {
	Common::String filename = Common::String::format("%04d_%s_%04d.png", room, name.c_str(), state);
	return hdPathFromString(_hdPath).join("objects").appendComponent(filename).toString('/');
}

Common::String HdObjectManager::buildLayerPath(int room, const Common::String &name, int state) const {
	Common::String filename = Common::String::format("%04d_%s_%04d.png", room, name.c_str(), state);
	return hdPathFromString(_hdPath).join("objects_layers").appendComponent(filename).toString('/');
}

bool HdObjectManager::loadPNG(const Common::String &path, Graphics::Surface &surf) {
	Common::FSNode fileNode(hdPathFromString(path));
	if (!fileNode.exists()) {
		HD_TRACE(path, false);
		return false;
	}
	HD_TRACE(path, true);

	Common::SeekableReadStream *stream = fileNode.createReadStream();
	if (!stream) {
		debug(2, "HdObjectManager: Failed to open %s", path.c_str());
		return false;
	}

	Image::PNGDecoder png;
	if (!png.loadStream(*stream)) {
		debug(2, "HdObjectManager: Failed to decode PNG: %s", path.c_str());
		delete stream;
		return false;
	}
	delete stream;

	const Graphics::Surface *pngSurf = png.getSurface();
	if (!pngSurf) {
		debug(2, "HdObjectManager: No surface from PNG decoder");
		return false;
	}

	surf.copyFrom(*pngSurf);

	// Convert 24-bit RGB to 32-bit RGBA if needed
	if (surf.format.bytesPerPixel == 3) {
		Graphics::Surface *conv = new Graphics::Surface();
		conv->create(surf.w, surf.h, Graphics::PixelFormat(4, 8, 8, 8, 8, 0, 8, 16, 24));
		const byte *src = (const byte *)surf.getPixels();
		byte *dst = (byte *)conv->getPixels();
		for (int i = 0; i < surf.w * surf.h; i++) {
			dst[i * 4 + 0] = src[i * 3 + 0];
			dst[i * 4 + 1] = src[i * 3 + 1];
			dst[i * 4 + 2] = src[i * 3 + 2];
			dst[i * 4 + 3] = 0xFF;
		}
		surf.free();
		surf.copyFrom(*conv);
		conv->free();
		delete conv;
	}

	// Remove white fringe halos from AI upscaling (alpha-edge artifacts).
	removeWhiteFringe(surf);
	// Loecher in der Deckkraft schliessen. Segel und andere grosse Flaechen sind
	// Raumobjekte, nicht Kostueme: dort sassen die Loecher, die im Spiel auffielen.
	hdFillAlphaHoles(surf, 3);

	png.destroy();
	return true;
}

bool HdObjectManager::init(const Common::String &hdPath) {
	_hdPath = hdPathString(hdPath);

	// Build path to mapping file
	Common::Path mapPath = hdPathFromString(_hdPath).appendComponent("object_map.json");
	Common::FSNode mapNode(mapPath);
	if (!mapNode.exists()) {
		HD_TRACE(mapPath.toString('/'), false);
		warning("HdObjectManager: object_map.json not found at %s — HD objects disabled", mapPath.toString('/').c_str());
		_enabled = false;
		return false;
	}
	HD_TRACE(mapPath.toString('/'), true);

	// Read the mapping file
	Common::SeekableReadStream *stream = mapNode.createReadStream();
	if (!stream) {
		warning("HdObjectManager: Failed to open %s", mapPath.toString('/').c_str());
		_enabled = false;
		return false;
	}

	// Read entire file into a memory stream
	Common::MemoryWriteStreamDynamic memStream(DisposeAfterUse::NO);
	byte buf[4096];
	while (!stream->eos()) {
		int32 n = stream->read(buf, sizeof(buf));
		if (n > 0)
			memStream.write(buf, n);
	}
	delete stream;

	// Zero-terminate for JSON parser
	char *jsonStr = Common::JSON::zeroTerminateContents(memStream);
	Common::String jsonData(jsonStr);
	delete[] jsonStr;

	// Parse JSON
	Common::JSONValue *root = Common::JSON::parse(jsonData);
	if (!root || !root->isObject()) {
		warning("HdObjectManager: Failed to parse object_map.json");
		delete root;
		_enabled = false;
		return false;
	}

	// Iterate over all object entries
	const Common::JSONObject &objMap = root->asObject();
	for (Common::JSONObject::const_iterator it = objMap.begin(); it != objMap.end(); ++it) {
		int objId = atol(it->_key.c_str());
		Common::JSONValue *entryVal = it->_value;
		if (!entryVal->isObject()) continue;

		const Common::JSONObject &entry = entryVal->asObject();

		Common::JSONValue *nameVal = entryVal->child("name");
		if (!nameVal || !nameVal->isString()) continue;
		Common::String name = nameVal->asString();

		ObjectInfo info;
		info.name = name;

		// M4: optionale additive Felder je Objekt (Default: zeichnen, keine
		// eigene Schwelle). Bestehende Felder werden nicht umgedeutet.
		if (Common::JSONValue *supVal = entryVal->child("suppress")) {
			if (supVal->isBool())
				info.suppress = supVal->asBool();
			else if (supVal->isIntegerNumber())
				info.suppress = supVal->asIntegerNumber() != 0;
		}
		if (Common::JSONValue *tmVal = entryVal->child("treffer_min")) {
			if (tmVal->isIntegerNumber())
				info.trefferMin = (int)tmVal->asIntegerNumber();
			else if (tmVal->isNumber())
				info.trefferMin = (int)tmVal->asNumber();
		}

		Common::JSONValue *roomsVal = entryVal->child("rooms");
		if (roomsVal && roomsVal->isObject()) {
			const Common::JSONObject &rooms = roomsVal->asObject();
			for (Common::JSONObject::const_iterator rit = rooms.begin(); rit != rooms.end(); ++rit) {
				int roomId = atol(rit->_key.c_str());
				Common::JSONValue *roomVal = rit->_value;
				if (!roomVal->isObject()) continue;

				Common::JSONValue *statesVal = roomVal->child("states");
				if (statesVal && statesVal->isArray()) {
					const Common::JSONArray &states = statesVal->asArray();
					for (uint i = 0; i < states.size(); i++) {
						info.roomStates[roomId].push_back(states[i]->asIntegerNumber());
					}
				}
			}
		}

		_objectMap[objId] = info;
		_nameToId[name] = objId;
	}

	delete root;
	_enabled = true;
	debug(1, "HdObjectManager: Loaded %d object mappings from %s", _objectMap.size(), mapPath.toString('/').c_str());
	return true;
}

bool HdObjectManager::isSuppressed(int obj_nr) const {
	const Common::HashMap<int, ObjectInfo>::const_iterator it = _objectMap.find(obj_nr);
	return it != _objectMap.end() && it->_value.suppress;
}

int HdObjectManager::objectTrefferMin(int obj_nr) const {
	const Common::HashMap<int, ObjectInfo>::const_iterator it = _objectMap.find(obj_nr);
	return it == _objectMap.end() ? -1 : it->_value.trefferMin;
}

bool HdObjectManager::hasObject(int obj_nr, int room, int state) const {
	if (!_enabled)
		return false;

	// Check if obj_nr exists in map
	const Common::HashMap<int, ObjectInfo>::const_iterator it = _objectMap.find(obj_nr);
	if (it == _objectMap.end())
		return false;

	// Check if this room has the object
	const Common::HashMap<int, Common::List<int>>::const_iterator rit = it->_value.roomStates.find(room);
	if (rit == it->_value.roomStates.end())
		return false;

	// Check if the state exists
	for (Common::List<int>::const_iterator sit = rit->_value.begin(); sit != rit->_value.end(); ++sit) {
		if (*sit == state)
			return true;
	}

	return false;
}

bool HdObjectManager::loadObject(int obj_nr, int room, int state, Graphics::Surface &dest) {
	static const bool hdSpy = getenv("HD_SPY") != nullptr;
	const uint64 hdOmT0 = hdOmUsNow();
	if (!_enabled)
		return false;

	Common::HashMap<int, ObjectInfo>::iterator it = _objectMap.find(obj_nr);
	if (it == _objectMap.end()) {
		// Objekt ist gar nicht im Verzeichnis der HD-Assets: es wurde nie extrahiert.
		// Das ist die Klasse "HD-Textur fehlt" — belegt im Code, mit Nummer und Raum.
		if (hdSpy) {
			FILE *mf = fopen("/opt/data/projects/comi-hd/work/dumps/hd_missing.log", "a");
			if (mf) {
				fprintf(mf, "NOMAP room=%d obj=%d state=%d\n", room, obj_nr, state);
				fclose(mf);
			}
		}
		return false;
	}

	const ObjectInfo &info = it->_value;

	// Try to load standalone object file first, then fall back to layer files.
	// Layer files are pre-composited on the full background (2560x1920) and
	// NOT suitable for runtime compositing — they would overwrite the whole screen.
	Common::String objPath = buildObjectPath(room, info.name, state);
	Common::String cacheKey;

	// Check cache
	Common::HashMap<Common::String, TextureCacheEntry>::iterator cacheIt = _textureCache.find(objPath);
	if (cacheIt != _textureCache.end()) {
		cacheIt->_value.lastUsed = ++_lruCounter;
		dest.copyFrom(cacheIt->_value.surface);
		return true;
	}

	// Not in cache — load from disk
	Graphics::Surface surf;
	bool geladen = loadPNG(objPath, surf);
	if (!geladen) {
		// Viele Objekte haben in ihrem Raum nur einen Kopf und kein Bild; sie leihen es sich
		// aus einem anderen Raum. Dann unter den bekannten Raumschluesseln desselben Objekts
		// weitersuchen, statt auf 8 Bit zurueckzufallen.
		// Das Spiel verwendet fuer viele Objekte geteilte "Icon"-Bilder aus anderen Raeumen
		// (Beispiel: Objekt 1339 soggy-paper-cone in Raum 86 liegt als
		// 0003_soggy-paper-cone-icon_0000.png in Raum 3). Deshalb auch die Icon-Variante
		// suchen, zuerst im aktuellen Raum, dann in den bekannten anderen.
		Common::String iconName = info.name + "-icon";
		{
			Common::String direkt = buildObjectPath(room, iconName, state);
			geladen = loadPNG(direkt, surf);
			if (geladen)
				objPath = direkt;
		}
		for (Common::HashMap<int, Common::List<int>>::const_iterator ri = info.roomStates.begin();
		     ri != info.roomStates.end() && !geladen; ++ri) {
			if (!ri->_value.empty() && ri->_value.front() == state) {
				if (ri->_key != room) {
					Common::String alt = buildObjectPath(ri->_key, info.name, state);
					geladen = loadPNG(alt, surf);
					if (geladen)
						objPath = alt;
				}
				if (!geladen) {
					Common::String alt = buildObjectPath(ri->_key, iconName, state);
					geladen = loadPNG(alt, surf);
					if (geladen)
						objPath = alt;
				}
			}
		}
	}
	bool spiegeln = false;
	if (!geladen) {
		// Zustand 1 ist in COMI die gespiegelte Fassung von Zustand 0. Fehlt das Bild fuer den
		// gezeichneten Zustand (Beispiel: Objekt 1335 pepper-mill, Raum 86, Zustand 1, HD-Bild
		// nur als *_0000.png), dann das Bild des Basis-Zustands nehmen und spiegeln, statt auf
		// 8 Bit zurueckzufallen.
		const int basis = state & ~1;
		if (basis != state) {
			Common::String bp = buildObjectPath(room, info.name, basis);
			if (loadPNG(bp, surf)) {
				geladen = true;
				spiegeln = true;
				objPath = bp;
			}
		}
	}
	if (geladen && spiegeln) {
		// Waagerecht spiegeln: Zeilenweise tauschen.
		const int w = surf.w, h = surf.h, bpp = surf.format.bytesPerPixel;
		for (int y = 0; y < h; ++y) {
			byte *zeile = (byte *)surf.getBasePtr(0, y);
			for (int x = 0; x < w / 2; ++x) {
				byte *a = zeile + x * bpp, *b = zeile + (w - 1 - x) * bpp;
				for (int i = 0; i < bpp; ++i) {
					byte t = a[i]; a[i] = b[i]; b[i] = t;
				}
			}
		}
	}
	if (geladen) {
		cacheKey = objPath;
	} else {
		// HD_SPY=1: fehlende Objekt-Textur mit Pfad mitschreiben. Damit ist die Klasse
		// "HD-Textur fehlt" im Code belegt und nicht im Bild gesucht.
		if (hdSpy) {
			FILE *mf = fopen("/opt/data/projects/comi-hd/work/dumps/hd_missing.log", "a");
			if (mf) {
				fprintf(mf, "MISSING room=%d name=%s state=%d pfad=%s\n",
				        room, info.name.c_str(), state, objPath.c_str());
				fclose(mf);
			}
		}
		return false;
	}

	// Add to cache
	pruneCache();
	TextureCacheEntry entry;
	entry.surface.copyFrom(surf);
	entry.lastUsed = ++_lruCounter;
	_textureCache[objPath] = entry;

		dest.copyFrom(surf);
		surf.free();
		if (_vm)
			_vm->hdPerfLogf("hdperf: lade objekt obj=%d room=%d state=%d ms=%llu w=%d h=%d call=loadObject cache=kalt",
			              obj_nr, room, state, (unsigned long long)((hdOmUsNow() - hdOmT0) / 1000), dest.w, dest.h);
		return true;
	}

	const Graphics::Surface *HdObjectManager::getObjectSurface(int obj_nr, int room, int state, const char *caller) {
		const uint64 hdOmT0 = hdOmUsNow();
		if (!_enabled)
			return nullptr;

		Common::HashMap<int, ObjectInfo>::iterator it = _objectMap.find(obj_nr);
		if (it == _objectMap.end())
			return nullptr;

		const ObjectInfo &info = it->_value;
		Common::String objPath = buildObjectPath(room, info.name, state);

		// Check cache
		Common::HashMap<Common::String, TextureCacheEntry>::iterator cacheIt = _textureCache.find(objPath);
		if (cacheIt != _textureCache.end()) {
			cacheIt->_value.lastUsed = ++_lruCounter;
			return &cacheIt->_value.surface;
		}

		// Not in cache — load from disk and add to cache
		Graphics::Surface surf;
		bool spiegeln = false;
		if (!loadPNG(objPath, surf)) {
			// Zustand 1 ist in COMI die gespiegelte Fassung von Zustand 0. Fehlt das Bild fuer
			// den gezeichneten Zustand (Beispiel: 1335 pepper-mill, Raum 86, Zustand 1, HD-Bild
			// nur als *_0000.png), dann das Basis-Bild laden und spiegeln.
			const int basis = state & ~1;
			if (basis == state)
				return nullptr;
			Common::String bp = buildObjectPath(room, info.name, basis);
			if (!loadPNG(bp, surf))
				return nullptr;
			spiegeln = true;
		}
		if (spiegeln) {
			const int w = surf.w, h = surf.h, bpp = surf.format.bytesPerPixel;
			for (int y = 0; y < h; ++y) {
				byte *zeile = (byte *)surf.getBasePtr(0, y);
				for (int x = 0; x < w / 2; ++x) {
					byte *a = zeile + x * bpp, *b = zeile + (w - 1 - x) * bpp;
					for (int i = 0; i < bpp; ++i) {
						byte t = a[i]; a[i] = b[i]; b[i] = t;
					}
				}
			}
		}

		pruneCache();
		TextureCacheEntry entry;
		entry.surface.copyFrom(surf);
		entry.lastUsed = ++_lruCounter;
		_textureCache[objPath] = entry;

		if (_vm) {
			const Graphics::Surface &s = _textureCache[objPath].surface;
			_vm->hdPerfLogf("hdperf: lade objekt obj=%d room=%d state=%d ms=%llu w=%d h=%d call=%s cache=kalt",
			              obj_nr, room, state, (unsigned long long)((hdOmUsNow() - hdOmT0) / 1000), s.w, s.h,
			              caller ? caller : "intern");
		}
		return &_textureCache[objPath].surface;
	}

	Common::String HdObjectManager::getObjectName(int obj_nr) const {
	const Common::HashMap<int, ObjectInfo>::const_iterator it = _objectMap.find(obj_nr);
	if (it != _objectMap.end())
		return it->_value.name;
	return Common::String();
}

int HdObjectManager::findObjectRoom(int obj_nr) const {
	const Common::HashMap<int, ObjectInfo>::const_iterator it = _objectMap.find(obj_nr);
	if (it == _objectMap.end())
		return -1;
	const Common::HashMap<int, Common::List<int>> &rooms = it->_value.roomStates;
	if (rooms.empty())
		return -1;
	return rooms.begin()->_key;
}

int HdObjectManager::preloadRoom(int room) {
	if (!_enabled)
		return 0;

	Common::Array<Common::String> paths;
	for (Common::HashMap<int, ObjectInfo>::iterator it = _objectMap.begin(); it != _objectMap.end(); ++it) {
		const ObjectInfo &info = it->_value;
		Common::HashMap<int, Common::List<int>>::const_iterator rs = info.roomStates.find(room);
		if (rs == info.roomStates.end())
			continue;
		for (Common::List<int>::const_iterator st = rs->_value.begin(); st != rs->_value.end(); ++st) {
			Common::String path = buildObjectPath(room, info.name, *st);
			if (_textureCache.contains(path))
				continue;
			paths.push_back(path);
		}
	}
	if (paths.empty())
		return 0;

	// Parallel decode (Issue #14 — PNG decode is the dominant load cost)
	Common::Array<HdDecodeJob> jobs;
	jobs.resize(paths.size());
	for (uint i = 0; i < paths.size(); i++) {
		jobs[i].path = paths[i];
		jobs[i].ok = false;
	}
	hdDecodeBatch(jobs, 4);

	int loaded = 0;
	for (uint i = 0; i < jobs.size(); i++) {
		if (jobs[i].ok) {
			// Wie in loadPNG: weissen Upscale-Saum entfernen und Loecher in der
			// Deckkraft schliessen. Der Batch-Decoder liefert nur das rohe PNG.
			removeWhiteFringe(jobs[i].surface);
			hdFillAlphaHoles(jobs[i].surface, 3);
			TextureCacheEntry entry;
			entry.surface.copyFrom(jobs[i].surface);
			entry.lastUsed = ++_lruCounter;
			_textureCache[paths[i]] = entry;
			loaded++;
		}
		jobs[i].surface.free();
	}
	if (loaded)
		pruneCache();
	return loaded;
}

void HdObjectManager::queueAllObjects() {
	_pendingObjects.clear();
	_pendingIdx = 0;
	for (Common::HashMap<int, ObjectInfo>::iterator it = _objectMap.begin(); it != _objectMap.end(); ++it) {
		const ObjectInfo &info = it->_value;
		for (Common::HashMap<int, Common::List<int>>::const_iterator rs = info.roomStates.begin();
		     rs != info.roomStates.end(); ++rs) {
			for (Common::List<int>::const_iterator st = rs->_value.begin(); st != rs->_value.end(); ++st)
				_pendingObjects.push_back(buildObjectPath(rs->_key, info.name, *st));
		}
	}
	warning("OBJQUEUE: %d object textures queued for lazy loading", _pendingObjects.size());
}

int HdObjectManager::loadNextQueued(int budget) {
	if (!_enabled || budget <= 0)
		return 0;
	int loaded = 0;
	while (budget > 0 && _pendingIdx < (int)_pendingObjects.size()) {
		Common::String path = _pendingObjects[_pendingIdx++];
		if (_textureCache.contains(path))
			continue;
		Graphics::Surface surf;
		if (loadPNG(path, surf)) {
			pruneCache();
			TextureCacheEntry entry;
			entry.surface.copyFrom(surf);
			entry.lastUsed = ++_lruCounter;
			_textureCache[path] = entry;
			surf.free();
			loaded++;
			budget--;
		}
	}
	return loaded;
}

void HdObjectManager::pruneCache() {
	// Byte-budget LRU: evict oldest entries only while the total cache
	// size exceeds the budget. With 1.5 GB, all 600 object textures
	// (~300 MB) stay cached permanently — no re-loading on room switches.
	while (true) {
		uint32 total = 0;
		for (Common::HashMap<Common::String, TextureCacheEntry>::const_iterator it = _textureCache.begin();
		     it != _textureCache.end(); ++it)
			total += it->_value.surface.w * it->_value.surface.h * 4;
		if (total <= _cacheBudgetBytes)
			break;
		Common::HashMap<Common::String, TextureCacheEntry>::iterator oldest = _textureCache.begin();
		for (Common::HashMap<Common::String, TextureCacheEntry>::iterator it = _textureCache.begin();
		     it != _textureCache.end(); ++it) {
			if (it->_value.lastUsed < oldest->_value.lastUsed)
				oldest = it;
		}
		oldest->_value.surface.free();
		_textureCache.erase(oldest);
	}
}

} // End of namespace Scumm
