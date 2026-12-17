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

#include "scumm/hd_settings.h"
#include "scumm/hd_path.h"

#include "common/config-manager.h"
#include "common/formats/json.h"
#include "common/fs.h"
#include "common/memstream.h"
#include "common/stream.h"
#include "common/util.h"

namespace Scumm {

static bool readConfigBool(const Common::ConfigManager &conf, const Common::String &key, const Common::String &domain, bool fallback) {
	if (!conf.hasKey(key, domain))
		return fallback;
	bool value = fallback;
	if (!Common::parseBool(conf.get(key, domain), value))
		return fallback;
	return value;
}

static Common::String siblingHdPath(const Common::String &gameDir) {
	Common::Path parent = Common::Path(gameDir).getParent();
	if (parent.empty())
		parent = Common::Path(".");
	return parent.appendComponent("hd").toString('/');
}

HdResolvedConfig resolveHdConfig(const HdConfigValues &values) {
	HdResolvedConfig result;

	const bool enabled = (values.hdEnabled == kHdUnset) ? true : (values.hdEnabled == kHdTrue);
	result.enabled = enabled;
	result.hqMusic = (values.hqMusic == kHdUnset) ? true : (values.hqMusic == kHdTrue);

	if (!enabled) {
		result.hdPath.clear();
		result.source = "disabled";
		return result;
	}

	if (!values.activeDomain.empty() && !values.hdPathActive.empty()) {
		result.hdPath = hdPathString(values.hdPathActive);
		result.source = "domain:" + values.activeDomain;
		return result;
	}
	if (!values.hdPathComi.empty()) {
		result.hdPath = hdPathString(values.hdPathComi);
		result.source = "domain:comi";
		return result;
	}
	if (!values.hdPathComiDe.empty()) {
		result.hdPath = hdPathString(values.hdPathComiDe);
		result.source = "domain:comi-de";
		return result;
	}

	result.hdPath = siblingHdPath(values.gameDir);
	result.source = "sibling";
	return result;
}

Common::String hdExpectedHint(const Common::String &resolvedPath, const Common::String &source) {
	const Common::String path = hdPathString(resolvedPath);
	const Common::String origin = source.empty() ? Common::String("automatic") : source;
	if (path.empty())
		return "HD packs are expected in the automatically detected folder (source: " + origin + "); empty path uses automatic detection.";
	return "HD packs are expected in " + path + " (source: " + origin + "); empty path uses automatic detection.";
}

bool isComiHdDomain(const Common::String &engineId, const Common::String &gameId) {
	return engineId.equalsIgnoreCase("scumm") && (gameId.equalsIgnoreCase("comi") || gameId.equalsIgnoreCase("comi-de"));
}

HdSettingsValues loadHdSettings(const Common::String &domain, const Common::ConfigManager &conf) {
	HdSettingsValues values;
	values.hdEnabled = readConfigBool(conf, "hd_enabled", domain, true);
	values.hqMusic = readConfigBool(conf, "hq_music", domain, true);
	if (!domain.empty() && conf.hasKey("hd_path", domain))
		values.hdPath = conf.get("hd_path", domain);
	return values;
}

void saveHdSettings(const Common::String &domain, Common::ConfigManager &conf, const HdSettingsValues &values) {
	if (domain.empty())
		return;
	conf.setBool("hd_enabled", values.hdEnabled, domain);
	conf.setBool("hq_music", values.hqMusic, domain);
	if (values.hdPath.empty())
		conf.removeKey("hd_path", domain);
	else
		conf.set("hd_path", values.hdPath, domain);
}

HdResolvedConfig resolveHdConfig(const Common::String &domain, const Common::ConfigManager &conf, const Common::String &gameDir) {
	HdConfigValues values;
	values.activeDomain = domain;
	if (!domain.empty() && conf.hasKey("hd_path", domain))
		values.hdPathActive = conf.get("hd_path", domain);
	if (conf.hasKey("hd_path", "comi"))
		values.hdPathComi = conf.get("hd_path", "comi");
	if (conf.hasKey("hd_path", "comi-de"))
		values.hdPathComiDe = conf.get("hd_path", "comi-de");
	values.gameDir = gameDir;

	values.hdEnabled = readConfigBool(conf, "hd_enabled", domain, true) ? kHdTrue : kHdFalse;
	values.hqMusic = readConfigBool(conf, "hq_music", domain, true) ? kHdTrue : kHdFalse;

	return resolveHdConfig(values);
}

static int jsonInt(Common::JSONValue *value) {
	if (!value)
		return 0;
	if (value->isIntegerNumber())
		return (int)value->asIntegerNumber();
	if (value->isNumber())
		return (int)value->asNumber();
	return 0;
}

static Common::String jsonString(Common::JSONValue *value) {
	if (value && value->isString())
		return value->asString();
	return Common::String();
}

static bool checkSubdir(const Common::Path &base, const char *name, const char *extension, bool &exists, int &count) {
	Common::Path dirPath = base.join(Common::Path(name));
	Common::FSNode dir(dirPath);
	if (!dir.exists() || !dir.isDirectory()) {
		exists = false;
		count = 0;
		return false;
	}
	exists = true;

	Common::FSList files;
	if (!dir.getChildren(files, Common::FSNode::kListFilesOnly)) {
		count = 0;
		return true;
	}

	count = 0;
	for (Common::FSList::const_iterator it = files.begin(); it != files.end(); ++it) {
		if (it->getName().hasSuffixIgnoreCase(extension))
			count++;
	}
	return true;
}

static Common::String readManifestFile(const Common::FSNode &node) {
	Common::SeekableReadStream *stream = node.createReadStream();
	if (!stream)
		return Common::String();

	Common::MemoryWriteStreamDynamic memStream(DisposeAfterUse::NO);
	byte buf[4096];
	while (!stream->eos()) {
		int32 n = stream->read(buf, sizeof(buf));
		if (n > 0)
			memStream.write(buf, n);
		if (n <= 0)
			break;
	}
	delete stream;

	char *jsonStr = Common::JSON::zeroTerminateContents(memStream);
	Common::String data(jsonStr);
	delete[] jsonStr;
	return data;
}

HdPackStatus checkHdPack(const Common::String &hdDirPath) {
	HdPackStatus status;
	status.path = hdPathString(hdDirPath);

	if (hdDirPath.empty()) {
		status.message = "No HD path given";
		return status;
	}

	Common::Path base = hdPathFromString(hdDirPath);
	Common::FSNode dir(base);
	status.dirExists = dir.exists() && dir.isDirectory();

	checkSubdir(base, "backgrounds", ".png", status.backgroundsDir, status.backgrounds);
	checkSubdir(base, "objects", ".png", status.objectsDir, status.objects);
	checkSubdir(base, "costumes", ".png", status.costumesDir, status.costumes);
	checkSubdir(base, "fonts", ".png", status.fontsDir, status.fonts);
	checkSubdir(base, "videos", ".mp4", status.videosDir, status.videos);

	if (!status.dirExists) {
		status.message = "HD directory not found: " + status.path;
		return status;
	}

	Common::Path manifestPath = base.join(Common::Path("hd.json"));
	Common::FSNode manifestNode(manifestPath);
	if (!manifestNode.exists() || manifestNode.isDirectory()) {
		status.message = "hd.json not found in " + status.path;
		return status;
	}
	status.manifestFound = true;

	Common::String data = readManifestFile(manifestNode);
	if (data.empty()) {
		status.message = "hd.json is empty or could not be read: " + manifestPath.toString('/');
		return status;
	}

	Common::JSONValue *root = Common::JSON::parse(data);
	if (!root || !root->isObject()) {
		delete root;
		status.message = "hd.json is not valid JSON: " + manifestPath.toString('/');
		return status;
	}

	const Common::JSONObject &obj = root->asObject();
	status.schema = jsonInt(root->child("schema"));
	status.name = jsonString(root->child("name"));
	status.version = jsonString(root->child("version"));
	status.found = true;

	if (obj.contains("rooms") && status.backgrounds == 0)
		status.backgrounds = jsonInt(root->child("rooms"));
	if (obj.contains("objects") && status.objects == 0)
		status.objects = jsonInt(root->child("objects"));

	delete root;

	if (!status.backgroundsDir || !status.objectsDir) {
		status.valid = false;
		if (!status.backgroundsDir && !status.objectsDir)
			status.message = "HD pack found, but base folders backgrounds/ and objects/ are missing";
		else if (!status.backgroundsDir)
			status.message = "HD pack found, but base folder backgrounds/ is missing";
		else
			status.message = "HD pack found, but base folder objects/ is missing";
		return status;
	}

	status.valid = true;
	status.message = "HD pack OK: " + (status.name.empty() ? status.path : status.name) + " " + status.version;
	return status;
}

} // End of namespace Scumm
