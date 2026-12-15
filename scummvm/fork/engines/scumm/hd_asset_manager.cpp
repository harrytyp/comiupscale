#define FORBIDDEN_SYMBOL_ALLOW_ALL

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

#include "scumm/hd_asset_manager.h"
#include "scumm/hd_path.h"
#include "scumm/scumm.h"
#include "common/config-manager.h"
#include "common/debug.h"
#include "common/fs.h"
#include "image/png.h"

#include <chrono>

namespace Scumm {

// Issue #14: Messung des Ladevorgangs. Die Managerschicht kennt den Bildtakt nicht,
// deshalb steht die Frame-Nummer im Praefix von hdPrintf.
static inline uint64 hdAmUsNow() {
	return (uint64)std::chrono::duration_cast<std::chrono::microseconds>(
	       std::chrono::steady_clock::now().time_since_epoch()).count();
}

// ── Tracing helper ────────────────────────────────────
#define HD_TRACE(path, exists) \
	do { \
		if (ConfMan.getBool("hd_trace", "comi")) \
			debug(0, "hd_trace: %s %s", (exists) ? "OK" : "MISS", (path).c_str()); \
	} while (0)

HDAssetManager::HDAssetManager(ScummEngine *vm)
	: _vm(vm), _scale(4) {
}

HDAssetManager::~HDAssetManager() {
	_bgFiles.clear();
}

void HDAssetManager::setHDPath(const Common::String &path) {
	// Store the path in canonical form (only '/') so every later join keeps
	// a single separator, regardless of what the user put in the config.
	_hdPath = hdPathString(path);

	debug(1, "HDAssetManager: HD path set to %s", _hdPath.c_str());

	// Check if HD directory exists
	Common::FSNode dir(hdPathFromString(_hdPath));
	if (!dir.exists() || !dir.isDirectory()) {
		debug(1, "HDAssetManager: HD directory not found, HD mode disabled");
		_hdPath.clear();
		return;
	}
	// Scan backgrounds directory for room→filename mapping
	scanBackgrounds();
	if (_bgFiles.empty()) {
		debug(1, "HDAssetManager: HD directory has no backgrounds, HD mode disabled");
		_hdPath.clear();
		return;
	}
	warning("HDAssetManager: HD mode ENABLED at %s", _hdPath.c_str());
}

void HDAssetManager::scanBackgrounds() {
	_bgFiles.clear();

	Common::Path bgDirPath = hdPathFromString(_hdPath).join("backgrounds");
	Common::FSNode bgDir(bgDirPath);
	if (!bgDir.exists() || !bgDir.isDirectory()) {
		debug(1, "HDAssetManager: No backgrounds/ subdirectory at %s", bgDirPath.toString('/').c_str());
		return;
	}

	Common::FSList files;
	if (!bgDir.getChildren(files, Common::FSNode::kListFilesOnly)) {
		debug(1, "HDAssetManager: Failed to list backgrounds directory");
		return;
	}

	// Ein Raum kann zwei Dateien haben: "<raum>_<name>.png" aus dem
	// Extraktionslauf und "bg_<raum>.png" aus dem Rohpaket. Vorher gewann
	// schlicht die zuletzt gelistete Datei, was vom Dateisystem abhing. In
	// Raum 25 stand dadurch "0025_banjo.png" (versehentlich der Hotel-Hof aus
	// Raum 60) vor der richtigen "bg_0025.png"; im Bild erschien die Figur
	// dadurch ein zweites Mal klein oben rechts (#31). "bg_<raum>.png" ist die
	// kanonische Raumbild-Fassung und gewinnt deshalb immer. Unterscheiden sich
	// beide Dateien in Groesse oder Inhalt, wird das gemeldet, damit ein
	// kuenftiger Konflikt nicht still wieder zu einem falschen Hintergrund fuehrt.
	// Gleiche Groesse allein genuegt nicht: eine neu gepackte Fassung kann
	// dieselbe Kompression und damit dieselbe Dateigroesse haben.
	Common::HashMap<int, Common::String> namedFiles;
	Common::HashMap<int, Common::String> bgPrefixedFiles;
	for (Common::FSList::iterator it = files.begin(); it != files.end(); ++it) {
		Common::String name = it->getName();
		if (!name.hasSuffixIgnoreCase(".png"))
			continue;

		int room = 0;
		if (sscanf(name.c_str(), "bg_%d", &room) == 1) {
			bgPrefixedFiles[room] = bgDirPath.join(name).toString('/');
		} else if (sscanf(name.c_str(), "%d", &room) == 1) {
			namedFiles[room] = bgDirPath.join(name).toString('/');
		}
	}

	for (Common::HashMap<int, Common::String>::iterator it = namedFiles.begin();
	     it != namedFiles.end(); ++it) {
		_bgFiles[it->_key] = it->_value;
	}
	for (Common::HashMap<int, Common::String>::iterator it = bgPrefixedFiles.begin();
	     it != bgPrefixedFiles.end(); ++it) {
		if (namedFiles.contains(it->_key)) {
			// Zwei Zeilen statt Inline-Konstruktion: clang parst "FSNode a(Path(x))"
			// als Funktionsdeklaration (most vexing parse) und bricht dann bei a.exists().
			const Common::Path pfadA(namedFiles[it->_key]);
			const Common::Path pfadB(it->_value);
			Common::FSNode a(pfadA);
			Common::FSNode b(pfadB);
			Common::SeekableReadStream *sa = a.exists() ? a.createReadStream() : nullptr;
			Common::SeekableReadStream *sb = b.exists() ? b.createReadStream() : nullptr;
			bool differ = false;
			if (sa && sb) {
				if (sa->size() != sb->size()) {
					differ = true;
				} else {
					// Gleiche Groesse heisst nicht gleiches Bild: Byte fuer Byte
					// vergleichen, blockweise, damit grosse Hintergruende nicht
					// einzeln durch das Lesen laufen.
					static const uint32 kBufSize = 65536;
					byte bufA[kBufSize];
					byte bufB[kBufSize];
					int64 remaining = sa->size();
					while (remaining > 0 && !differ) {
						const uint32 chunk = remaining > (int64)kBufSize ? kBufSize : (uint32)remaining;
						if (sa->read(bufA, chunk) != chunk || sb->read(bufB, chunk) != chunk) {
							differ = true;
							break;
						}
						for (uint32 i = 0; i < chunk; ++i) {
							if (bufA[i] != bufB[i]) {
								differ = true;
								break;
							}
						}
						remaining -= chunk;
					}
				}
			}
			delete sa;
			delete sb;
			if (differ)
				warning("HDAssetManager: room %d has two different backgrounds (%s, %s); using %s",
				        it->_key, namedFiles[it->_key].c_str(), it->_value.c_str(), it->_value.c_str());
		}
		_bgFiles[it->_key] = it->_value;
	}

	debug(1, "HDAssetManager: Scanned %d backgrounds from %s", (int)_bgFiles.size(), bgDirPath.toString('/').c_str());
}

bool HDAssetManager::hasBackground(int room) const {
	if (_hdPath.empty())
		return false;

	return _bgFiles.contains(room);
}

bool HDAssetManager::loadBackground(int room, Graphics::Surface &surf) {
	const uint64 hdAmT0 = hdAmUsNow();
	if (_hdPath.empty())
		return false;

	if (!_bgFiles.contains(room)) {
		HD_TRACE(Common::String::format("bg room %d", room), false);
		return false;
	}

	Common::String bgPath = _bgFiles[room];
	Common::FSNode fileNode(hdPathFromString(bgPath));
	if (!fileNode.exists()) {
		HD_TRACE(bgPath, false);
		return false;
	}
	HD_TRACE(bgPath, true);

	Common::SeekableReadStream *stream = fileNode.createReadStream();
	if (!stream) {
		warning("HDAssetManager: Failed to open %s", bgPath.c_str());
		return false;
	}

	Image::PNGDecoder png;
	if (!png.loadStream(*stream)) {
		warning("HDAssetManager: Failed to decode PNG: %s", bgPath.c_str());
		delete stream;
		return false;
	}
	delete stream;

	const Graphics::Surface *pngSurf = png.getSurface();
	if (!pngSurf) {
		warning("HDAssetManager: No surface from PNG decoder");
		return false;
	}

		// Convert 24-bit RGB PNGs (3 bytes/pixel) to 32-bit RGBA
		// because ScummVM's fillRect etc. don't support 3 bytes/pixel.
		if (pngSurf->format.bytesPerPixel == 3) {
				warning("HDAssetManager: Converting 24-bit PNG to 32-bit RGBA");
			// Die Bytes werden unten als R,G,B,A geschrieben. Der deklarierte PixelFormat
			// muss dazu passen (endian-aware RGBA32); vorher stand hier (r=24 a=0), also
			// ABGR-Metadaten auf RGBA-Bytes - genau die Kanalverschiebung aus Issue #38.
			Graphics::PixelFormat dstFmt = Graphics::PixelFormat::createFormatRGBA32();
			surf.create(pngSurf->w, pngSurf->h, dstFmt);
			// Manual pixel conversion: RGB24 → RGBA32 (alpha = 255)
			for (int y = 0; y < pngSurf->h; ++y) {
				const byte *src = (const byte *)pngSurf->getBasePtr(0, y);
				byte *dst = (byte *)surf.getBasePtr(0, y);
				for (int x = 0; x < pngSurf->w; ++x) {
					dst[0] = src[0]; // R
					dst[1] = src[1]; // G
					dst[2] = src[2]; // B
					dst[3] = 255;    // A
					src += 3;
					dst += 4;
				}
			}
		} else {
			surf.copyFrom(*pngSurf);
		}
		png.destroy();
		if (_vm)
			_vm->hdPerfLogf("hdperf: lade hintergrund room=%d ms=%llu w=%d h=%d cache=kalt",
			              room, (unsigned long long)((hdAmUsNow() - hdAmT0) / 1000), surf.w, surf.h);
		return true;
	}

} // End of namespace Scumm
