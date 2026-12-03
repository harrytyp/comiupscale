/*
 * Issue #39: proof that a HD path built with '/' must not be handed to
 * Common::Path together with the Windows native separator '\'.
 *
 * Build (run from the repository root):
 *   g++ -std=c++11 -DPOSIX -DUSE_SDL2 -DSDL_BACKEND \
 *       -Iscummvm/fork/engines -Iscummvm/fork \
 *       -I/opt/data/tmp/sdl-x11/include/SDL2 \
 *       -I/opt/data/local/comi-hd-repo/build/install/native-prefix/include \
 *       reports/konform/issue39/path_collision_test.cpp \
 *       scummvm/fork/build-x11/common/libcommon.a \
 *       scummvm/fork/build-x11/common/formats/po_parser.o \
 *       -lpthread -o /tmp/issue39_path_test
 *
 * Run as separate processes so Common::Path's one-shot warning flag does
 * not hide a second collision:
 *   /tmp/issue39_path_test before
 *   /tmp/issue39_path_test after
 *
 * "before" emulates the old call sites: a path string with '/' is passed
 * together with the Windows separator '\'.  "after" uses the new
 * Scumm::hdPathFromString() helper that rebuilds the path from components.
 */

#define FORBIDDEN_SYMBOL_ALLOW_ALL

#include "common/path.h"
#include "common/log.h"
#include "scumm/hd_path.h"

#include <stdio.h>
#include <string.h>

static int g_collisions = 0;

static void watchLog(LogMessageType::Type type, int level, uint32 debugChannel, const char *message) {
	(void)type;
	(void)level;
	(void)debugChannel;
	printf("  log: %s\n", message);
	if (strstr(message, "Collision in path"))
		g_collisions++;
}

static void check(const char *mode, const char *input) {
	Common::Path path;
	if (strcmp(mode, "before") == 0) {
		// Old HD call sites: string uses '/', separator is the native '\'.
		path = Common::Path(input, '\\');
	} else {
		// New helper: split at '/' and '\', rebuild from Path components.
		path = Scumm::hdPathFromString(input);
	}

	Common::String out = path.toString('\\');
	printf("  %-16s -> %s\n", input, out.c_str());
}

int main(int argc, char **argv) {
	if (argc != 2 || (strcmp(argv[1], "before") != 0 && strcmp(argv[1], "after") != 0)) {
		fprintf(stderr, "usage: %s before|after\n", argv[0]);
		return 2;
	}

	Common::setLogWatcher(watchLog);

	printf("mode: %s\n", argv[1]);
	printf("inputs:\n");
	check(argv[1], "C:/Games/COMI/hd");
	check(argv[1], "C:\\Games\\COMI\\hd");
	check(argv[1], "C:/Games\\COMI/hd");

	printf("collision warnings: %d\n", g_collisions);
	return g_collisions ? 1 : 0;
}
