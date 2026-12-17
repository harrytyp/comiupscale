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

#ifndef SCUMM_HD_SETTINGS_H
#define SCUMM_HD_SETTINGS_H

#include "common/str.h"

namespace Common {
class ConfigManager;
}

namespace Scumm {

enum HdTriState {
	kHdUnset = -1,
	kHdFalse = 0,
	kHdTrue = 1
};

/**
 * Eingabewerte fuer resolveHdConfig(). Sie sind bewusst von der Engine
 * entkoppelt, damit die Aufloesung ohne ScummEngine-Initialisierung testbar ist.
 */
struct HdConfigValues {
	Common::String activeDomain;
	Common::String hdPathActive;
	Common::String hdPathComi;
	Common::String hdPathComiDe;
	Common::String gameDir;
	int hdEnabled = kHdUnset;
	int hqMusic = kHdUnset;
};

struct HdResolvedConfig {
	bool enabled = true;
	bool hqMusic = true;
	Common::String hdPath;
	Common::String source;
};

struct HdSettingsValues {
	bool hdEnabled = true;
	bool hqMusic = true;
	Common::String hdPath;
};

/**
 * Liefert true fuer die COMI-HD-Domains (Engine scumm, Spiel comi).
 */
bool isComiHdDomain(const Common::String &engineId, const Common::String &gameId);

/**
 * Liest die Rohwerte fuer den GUI-Tab aus der Domain (Defaults: true/true/leer).
 */
HdSettingsValues loadHdSettings(const Common::String &domain, const Common::ConfigManager &conf);

/**
 * Schreibt die Rohwerte in die Domain. Ein leerer hdPath entfernt den Schluessel,
 * damit die bisherige Pfadaufloesung greift.
 */
void saveHdSettings(const Common::String &domain, Common::ConfigManager &conf, const HdSettingsValues &values);

/**
 * Loest hd_enabled (Default true), hq_music (Default true) und hd_path
 * (Reihenfolge: aktive Domain, comi, comi-de, Geschwisterordner hd) auf.
 * Bei hd_enabled=false bleibt hdPath leer.
 */
HdResolvedConfig resolveHdConfig(const HdConfigValues &values);

/**
 * Liest die Werte aus einem ConfigManager und loest sie auf.
 * @p gameDir ist der Spielordner (fuer den Geschwisterordner hd).
 */
HdResolvedConfig resolveHdConfig(const Common::String &domain, const Common::ConfigManager &conf, const Common::String &gameDir);

/**
 * Baut den Klartext-Hinweis fuer den HD-Tab aus dem aufgeloesten Pfad und
 * seiner Quelle (z.B. "domain:comi", "sibling"). Bei leerem Pfad wird kein
 * leerer Pfad in den Satz eingesetzt.
 */
Common::String hdExpectedHint(const Common::String &resolvedPath, const Common::String &source);

struct HdPackStatus {
	bool dirExists = false;
	bool manifestFound = false;
	bool found = false;
	bool valid = false;
	Common::String path;
	Common::String name;
	Common::String version;
	int schema = 0;
	int backgrounds = 0;
	int objects = 0;
	int costumes = 0;
	int fonts = 0;
	int videos = 0;
	bool backgroundsDir = false;
	bool objectsDir = false;
	bool costumesDir = false;
	bool fontsDir = false;
	bool videosDir = false;
	Common::String message;
};

/**
 * Prueft ein HD-Verzeichnis lokal (ohne Netzwerk): liest hd.json und zaehlt
 * die Basisordner. Wirft keine Exception; Fehler stehen in message.
 */
HdPackStatus checkHdPack(const Common::String &hdDirPath);

} // End of namespace Scumm

#endif // SCUMM_HD_SETTINGS_H
