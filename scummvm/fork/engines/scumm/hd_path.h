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

#ifndef SCUMM_HD_PATH_H
#define SCUMM_HD_PATH_H

#include "common/path.h"
#include "common/str.h"

namespace Scumm {

/**
 * True if @p c is a directory separator on either supported platform.
 */
static inline bool hdIsSeparator(char c) {
	return c == '/' || c == '\\';
}

/**
 * Build a canonical Common::Path from a string that may use '/' and/or '\'
 * as directory separators.
 *
 * The string is split at both separator characters and rebuilt from the
 * individual components with Common::Path::appendComponent(). The resulting
 * path only ever contains the canonical '/' separator, so a separator can
 * never end up as a literal character inside a path component. This is what
 * keeps Common::Path from warning about a separator collision on Windows
 * (Issue #39) without patching foreign path strings with replaceAll().
 *
 * Absolute POSIX paths and Windows UNC roots are preserved.
 */
static inline Common::Path hdPathFromString(const Common::String &input) {
	if (input.empty())
		return Common::Path();

	const char *p = input.c_str();
	const char *end = p + input.size();

	Common::Path path;

	if (end - p >= 2 && hdIsSeparator(p[0]) && hdIsSeparator(p[1])) {
		// UNC root: //server/share/...
		path = Common::Path("//", '/');
		p += 2;
	} else if (hdIsSeparator(p[0])) {
		// Absolute POSIX path (or drive-rooted path).
		path = Common::Path("/", '/');
		p++;
	}

	while (p < end) {
		while (p < end && hdIsSeparator(*p))
			p++;

		const char *start = p;
		while (p < end && !hdIsSeparator(*p))
			p++;

		if (start < p)
			path = path.appendComponent(Common::String(start, p));
	}

	return path;
}

/** Canonical string form of an HD path; always uses '/' as separator. */
static inline Common::String hdPathString(const Common::String &input) {
	return hdPathFromString(input).toString('/');
}

/** Join a relative HD path onto an HD base path. */
static inline Common::Path hdPathJoin(const Common::Path &base, const Common::String &relative) {
	return base.join(hdPathFromString(relative));
}

} // End of namespace Scumm

#endif // SCUMM_HD_PATH_H
