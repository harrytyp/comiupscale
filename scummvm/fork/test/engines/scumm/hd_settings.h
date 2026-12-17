#include "scumm/hd_settings.h"

#include "common/config-manager.h"
#include "common/str.h"

#include "../system/null_osystem.h"

#include <cxxtest/TestSuite.h>

#ifdef mkdir
#undef mkdir
#endif
#ifdef FILE
#undef FILE
#endif
#ifdef fopen
#undef fopen
#endif
#ifdef fclose
#undef fclose
#endif
#ifdef fputs
#undef fputs
#endif
#ifdef chdir
#undef chdir
#endif
#ifdef getcwd
#undef getcwd
#endif
#ifdef getwd
#undef getwd
#endif
#ifdef unlink
#undef unlink
#endif

#ifdef WIN32
#include <direct.h>
#else
#include <sys/stat.h>
#include <unistd.h>
#endif
#include <cstdio>
#include <cerrno>

static bool makeDir(const Common::String &path) {
#ifdef WIN32
	return _mkdir(path.c_str()) == 0 || errno == EEXIST;
#else
	return mkdir(path.c_str(), 0755) == 0 || errno == EEXIST;
#endif
}

static bool writeTextFile(const Common::String &path, const char *text) {
	FILE *f = fopen(path.c_str(), "wb");
	if (!f)
		return false;
	fputs(text, f);
	fclose(f);
	return true;
}

static void removeFile(const Common::String &path) {
	remove(path.c_str());
}

static void removeDir(const Common::String &path) {
#ifdef WIN32
	_rmdir(path.c_str());
#else
	rmdir(path.c_str());
#endif
}

class HdSettingsTestSuite : public CxxTest::TestSuite {
public:
	void setUp() {
		Common::install_null_g_system();
	}

	void tearDown() {
		Common::uninstall_null_g_system();
	}

	void test_defaults() {
		Scumm::HdConfigValues values;
		values.activeDomain = "comi";
		values.gameDir = "/games/comi";

		Scumm::HdResolvedConfig result = Scumm::resolveHdConfig(values);
		TS_ASSERT_EQUALS(result.enabled, true);
		TS_ASSERT_EQUALS(result.hqMusic, true);
		TS_ASSERT_EQUALS(result.hdPath, Common::String("/games/hd"));
		TS_ASSERT_EQUALS(result.source, Common::String("sibling"));
	}

	void test_disabled_has_no_hd_path() {
		Scumm::HdConfigValues values;
		values.activeDomain = "comi";
		values.hdPathActive = "/cfg/hd";
		values.hdPathComi = "/comi/hd";
		values.gameDir = "/games/comi";
		values.hdEnabled = Scumm::kHdFalse;

		Scumm::HdResolvedConfig result = Scumm::resolveHdConfig(values);
		TS_ASSERT_EQUALS(result.enabled, false);
		TS_ASSERT_EQUALS(result.hdPath, Common::String(""));
		TS_ASSERT_EQUALS(result.source, Common::String("disabled"));
	}

	void test_path_order() {
		Scumm::HdConfigValues values;
		values.activeDomain = "comi-fr";
		values.hdPathActive = "/cfg/active/";
		values.hdPathComi = "/cfg/comi/";
		values.hdPathComiDe = "/cfg/comi-de/";
		values.gameDir = "/games/comi";

		Scumm::HdResolvedConfig result = Scumm::resolveHdConfig(values);
		TS_ASSERT_EQUALS(result.hdPath, Common::String("/cfg/active"));
		TS_ASSERT_EQUALS(result.source, Common::String("domain:comi-fr"));

		values.hdPathActive.clear();
		result = Scumm::resolveHdConfig(values);
		TS_ASSERT_EQUALS(result.hdPath, Common::String("/cfg/comi"));
		TS_ASSERT_EQUALS(result.source, Common::String("domain:comi"));

		values.hdPathComi.clear();
		result = Scumm::resolveHdConfig(values);
		TS_ASSERT_EQUALS(result.hdPath, Common::String("/cfg/comi-de"));
		TS_ASSERT_EQUALS(result.source, Common::String("domain:comi-de"));

		values.hdPathComiDe.clear();
		result = Scumm::resolveHdConfig(values);
		TS_ASSERT_EQUALS(result.hdPath, Common::String("/games/hd"));
		TS_ASSERT_EQUALS(result.source, Common::String("sibling"));
	}

	void test_hq_music_false_from_values() {
		Scumm::HdConfigValues values;
		values.gameDir = "/games/comi";
		values.hqMusic = Scumm::kHdFalse;

		Scumm::HdResolvedConfig result = Scumm::resolveHdConfig(values);
		TS_ASSERT_EQUALS(result.hqMusic, false);
		TS_ASSERT_EQUALS(result.enabled, true);
	}

	void test_config_manager_reads_values() {
		const Common::String domain("hd_settings_test_domain");
		ConfMan.addGameDomain(domain);
		ConfMan.setBool("hd_enabled", true, domain);
		ConfMan.setBool("hq_music", false, domain);
		ConfMan.set("hd_path", "/from/config/hd", domain);

		Scumm::HdResolvedConfig result = Scumm::resolveHdConfig(domain, ConfMan, "/games/comi");
		TS_ASSERT_EQUALS(result.enabled, true);
		TS_ASSERT_EQUALS(result.hqMusic, false);
		TS_ASSERT_EQUALS(result.hdPath, Common::String("/from/config/hd"));
		TS_ASSERT_EQUALS(result.source, Common::String("domain:hd_settings_test_domain"));

		ConfMan.setBool("hd_enabled", false, domain);
		result = Scumm::resolveHdConfig(domain, ConfMan, "/games/comi");
		TS_ASSERT_EQUALS(result.enabled, false);
		TS_ASSERT_EQUALS(result.hdPath, Common::String(""));

		ConfMan.removeGameDomain(domain);
	}

	void test_config_manager_defaults() {
		const Common::String domain("hd_settings_test_defaults");
		ConfMan.addGameDomain(domain);

		Scumm::HdResolvedConfig result = Scumm::resolveHdConfig(domain, ConfMan, "/games/comi");
		TS_ASSERT_EQUALS(result.enabled, true);
		TS_ASSERT_EQUALS(result.hqMusic, true);
		TS_ASSERT_EQUALS(result.hdPath, Common::String("/games/hd"));

		ConfMan.removeGameDomain(domain);
	}

	void test_hint_domain_path_and_source() {
		const Common::String domain("hd_settings_test_hint_domain");
		ConfMan.addGameDomain(domain);
		ConfMan.set("hd_path", "/from/config/hd", domain);

		Scumm::HdResolvedConfig resolved = Scumm::resolveHdConfig(domain, ConfMan, "/games/comi");
		TS_ASSERT_EQUALS(resolved.hdPath, Common::String("/from/config/hd"));
		TS_ASSERT_EQUALS(resolved.source, Common::String("domain:hd_settings_test_hint_domain"));

		Common::String hint = Scumm::hdExpectedHint(resolved.hdPath, resolved.source);
		TS_ASSERT(hint.contains("/from/config/hd"));
		TS_ASSERT(hint.contains("source: domain:hd_settings_test_hint_domain"));
		TS_ASSERT(hint.contains("empty path uses automatic detection"));

		ConfMan.removeGameDomain(domain);
	}

	void test_hint_sibling_path_and_source() {
		Scumm::HdConfigValues values;
		values.activeDomain = "comi";
		values.gameDir = "/games/comi";

		Scumm::HdResolvedConfig resolved = Scumm::resolveHdConfig(values);
		TS_ASSERT_EQUALS(resolved.hdPath, Common::String("/games/hd"));
		TS_ASSERT_EQUALS(resolved.source, Common::String("sibling"));

		Common::String hint = Scumm::hdExpectedHint(resolved.hdPath, resolved.source);
		TS_ASSERT(hint.contains("/games/hd"));
		TS_ASSERT(hint.contains("source: sibling"));

		Common::String emptyHint = Scumm::hdExpectedHint("", "sibling");
		TS_ASSERT(!emptyHint.empty());
		TS_ASSERT(!emptyHint.contains("in  ("));
		TS_ASSERT(emptyHint.contains("source: sibling"));
	}

	void test_domain_detection() {
		TS_ASSERT(Scumm::isComiHdDomain("scumm", "comi"));
		TS_ASSERT(Scumm::isComiHdDomain("scumm", "comi-de"));
		TS_ASSERT(Scumm::isComiHdDomain("scumm", "COMI-DE"));
		TS_ASSERT(!Scumm::isComiHdDomain("scumm", "monkey"));
		TS_ASSERT(!Scumm::isComiHdDomain("scumm", "comi2"));
		TS_ASSERT(!Scumm::isComiHdDomain("agos", "comi"));
		TS_ASSERT(!Scumm::isComiHdDomain("agos", "comi-de"));
	}

	void test_load_settings_defaults() {
		const Common::String domain("hd_ui_settings_defaults");
		ConfMan.addGameDomain(domain);

		Scumm::HdSettingsValues values = Scumm::loadHdSettings(domain, ConfMan);
		TS_ASSERT_EQUALS(values.hdEnabled, true);
		TS_ASSERT_EQUALS(values.hqMusic, true);
		TS_ASSERT_EQUALS(values.hdPath, Common::String(""));

		ConfMan.setBool("hd_enabled", false, domain);
		ConfMan.setBool("hq_music", false, domain);
		ConfMan.set("hd_path", "/from/config/hd", domain);

		values = Scumm::loadHdSettings(domain, ConfMan);
		TS_ASSERT_EQUALS(values.hdEnabled, false);
		TS_ASSERT_EQUALS(values.hqMusic, false);
		TS_ASSERT_EQUALS(values.hdPath, Common::String("/from/config/hd"));

		ConfMan.removeGameDomain(domain);
	}

	void test_save_settings_writes_domain() {
		const Common::String domain("hd_ui_settings_save");
		const Common::String other("hd_ui_settings_other");
		ConfMan.addGameDomain(domain);
		ConfMan.addGameDomain(other);

		Scumm::HdSettingsValues values;
		values.hdEnabled = false;
		values.hqMusic = false;
		values.hdPath = "/saved/hd";
		Scumm::saveHdSettings(domain, ConfMan, values);

		TS_ASSERT(ConfMan.hasKey("hd_enabled", domain));
		TS_ASSERT(ConfMan.hasKey("hq_music", domain));
		TS_ASSERT(ConfMan.hasKey("hd_path", domain));
		TS_ASSERT_EQUALS(ConfMan.getBool("hd_enabled", domain), false);
		TS_ASSERT_EQUALS(ConfMan.getBool("hq_music", domain), false);
		TS_ASSERT_EQUALS(ConfMan.get("hd_path", domain), Common::String("/saved/hd"));
		TS_ASSERT(!ConfMan.hasKey("hd_path", other));

		values.hdEnabled = true;
		values.hdPath.clear();
		Scumm::saveHdSettings(domain, ConfMan, values);
		TS_ASSERT(!ConfMan.hasKey("hd_path", domain));
		TS_ASSERT(ConfMan.hasKey("hd_enabled", domain));
		TS_ASSERT(ConfMan.hasKey("hq_music", domain));

		Scumm::HdResolvedConfig resolved = Scumm::resolveHdConfig(domain, ConfMan, "/games/comi");
		TS_ASSERT_EQUALS(resolved.hdPath, Common::String("/games/hd"));
		TS_ASSERT_EQUALS(resolved.source, Common::String("sibling"));

		ConfMan.removeGameDomain(domain);
		ConfMan.removeGameDomain(other);
	}

	void test_ui_status_message_temp_folder() {
		const Common::String root = tempRoot("ui");
		TS_ASSERT(makeDir(root));
		TS_ASSERT(makeDir(root + "/backgrounds"));
		TS_ASSERT(makeDir(root + "/objects"));
		TS_ASSERT(writeTextFile(root + "/backgrounds/bg_0000.png", "x"));
		TS_ASSERT(writeTextFile(root + "/objects/obj_0000.png", "x"));
		TS_ASSERT(writeTextFile(root + "/hd.json",
			"{\"schema\":1,\"name\":\"ui-pack\",\"version\":\"3.0.0\"}"));

		Scumm::HdPackStatus status = Scumm::checkHdPack(root);
		TS_ASSERT(status.valid);
		TS_ASSERT(status.message.contains("HD pack OK"));
		TS_ASSERT(status.message.contains("3.0.0"));

		Scumm::HdPackStatus missing = Scumm::checkHdPack(root + "/missing");
		TS_ASSERT(!missing.valid);
		TS_ASSERT(!missing.message.empty());

		cleanupPack(root, true);
	}

	void test_status_valid_pack() {
		const Common::String root = tempRoot("valid");
		TS_ASSERT(makeDir(root));
		TS_ASSERT(makeDir(root + "/backgrounds"));
		TS_ASSERT(makeDir(root + "/objects"));
		TS_ASSERT(makeDir(root + "/costumes"));
		TS_ASSERT(writeTextFile(root + "/backgrounds/bg_0000.png", "x"));
		TS_ASSERT(writeTextFile(root + "/backgrounds/bg_0001.png", "x"));
		TS_ASSERT(writeTextFile(root + "/objects/obj_0000.png", "x"));
		TS_ASSERT(writeTextFile(root + "/costumes/cost_0000.png", "x"));
		TS_ASSERT(writeTextFile(root + "/hd.json",
			"{\"schema\":1,\"name\":\"test-pack\",\"version\":\"1.2.3\",\"rooms\":2,\"objects\":1}"));
		TS_ASSERT(writeTextFile(root + "/unrelated.txt", "x"));

		Scumm::HdPackStatus status = Scumm::checkHdPack(root);
		TS_ASSERT_EQUALS(status.dirExists, true);
		TS_ASSERT_EQUALS(status.manifestFound, true);
		TS_ASSERT_EQUALS(status.found, true);
		TS_ASSERT_EQUALS(status.valid, true);
		TS_ASSERT_EQUALS(status.version, Common::String("1.2.3"));
		TS_ASSERT_EQUALS(status.name, Common::String("test-pack"));
		TS_ASSERT_EQUALS(status.schema, 1);
		TS_ASSERT_EQUALS(status.backgrounds, 2);
		TS_ASSERT_EQUALS(status.objects, 1);
		TS_ASSERT_EQUALS(status.costumes, 1);
		TS_ASSERT_EQUALS(status.backgroundsDir, true);
		TS_ASSERT_EQUALS(status.objectsDir, true);
		TS_ASSERT_EQUALS(status.costumesDir, true);
		TS_ASSERT(!status.message.empty());

		cleanupPack(root, true);
	}

	void test_status_missing_manifest() {
		const Common::String root = tempRoot("nomanifest");
		TS_ASSERT(makeDir(root));
		TS_ASSERT(makeDir(root + "/backgrounds"));

		Scumm::HdPackStatus status = Scumm::checkHdPack(root);
		TS_ASSERT_EQUALS(status.dirExists, true);
		TS_ASSERT_EQUALS(status.manifestFound, false);
		TS_ASSERT_EQUALS(status.found, false);
		TS_ASSERT_EQUALS(status.valid, false);
		TS_ASSERT(status.message.contains("hd.json"));

		cleanupPack(root, false);
	}

	void test_status_broken_json() {
		const Common::String root = tempRoot("broken");
		TS_ASSERT(makeDir(root));
		TS_ASSERT(makeDir(root + "/backgrounds"));
		TS_ASSERT(writeTextFile(root + "/hd.json", "{ this is not json"));

		Scumm::HdPackStatus status = Scumm::checkHdPack(root);
		TS_ASSERT_EQUALS(status.dirExists, true);
		TS_ASSERT_EQUALS(status.manifestFound, true);
		TS_ASSERT_EQUALS(status.found, false);
		TS_ASSERT_EQUALS(status.valid, false);
		TS_ASSERT(!status.message.empty());

		cleanupPack(root, true);
	}

	void test_status_missing_folders() {
		const Common::String root = tempRoot("nofolders");
		TS_ASSERT(makeDir(root));
		TS_ASSERT(writeTextFile(root + "/hd.json",
			"{\"schema\":1,\"name\":\"test-pack\",\"version\":\"2.0.0\"}"));

		Scumm::HdPackStatus status = Scumm::checkHdPack(root);
		TS_ASSERT_EQUALS(status.dirExists, true);
		TS_ASSERT_EQUALS(status.manifestFound, true);
		TS_ASSERT_EQUALS(status.found, true);
		TS_ASSERT_EQUALS(status.valid, false);
		TS_ASSERT_EQUALS(status.version, Common::String("2.0.0"));
		TS_ASSERT_EQUALS(status.backgroundsDir, false);
		TS_ASSERT_EQUALS(status.objectsDir, false);
		TS_ASSERT(status.message.contains("missing"));

		cleanupPack(root, true);
	}

	void test_status_missing_directory_and_empty_path() {
		const Common::String root = tempRoot("does-not-exist");
		Scumm::HdPackStatus status = Scumm::checkHdPack(root);
		TS_ASSERT_EQUALS(status.dirExists, false);
		TS_ASSERT_EQUALS(status.found, false);
		TS_ASSERT_EQUALS(status.valid, false);
		TS_ASSERT(!status.message.empty());

		Scumm::HdPackStatus emptyStatus = Scumm::checkHdPack("");
		TS_ASSERT_EQUALS(emptyStatus.found, false);
		TS_ASSERT_EQUALS(emptyStatus.valid, false);
		TS_ASSERT(!emptyStatus.message.empty());
	}

private:
	Common::String tempRoot(const char *tag) {
		return Common::String::format("test-hd-settings-%s", tag);
	}

	void cleanupPack(const Common::String &root, bool hasManifest) {
		removeFile(root + "/backgrounds/bg_0000.png");
		removeFile(root + "/backgrounds/bg_0001.png");
		removeFile(root + "/objects/obj_0000.png");
		removeFile(root + "/costumes/cost_0000.png");
		removeFile(root + "/unrelated.txt");
		if (hasManifest)
			removeFile(root + "/hd.json");
		removeDir(root + "/backgrounds");
		removeDir(root + "/objects");
		removeDir(root + "/costumes");
		removeDir(root);
	}
};
