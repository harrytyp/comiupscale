#!/bin/sh
# Erzeugt die Rohdaten in reports/konform/issue47t/ (Lane comi-b, Issue 47t).
set -e
D=reports/konform/issue47t
U=$D/upstream/engines/scumm
F=scummvm/fork/engines/scumm
git -C $D/upstream describe --tags
git -C $D/upstream rev-parse HEAD
for f in scumm actor room script_v8 akos object; do
	diff -u "$U/$f.cpp" "$F/$f.cpp" > "$D/diff_$f.patch"
done
SRC="scumm.cpp actor.cpp room.cpp script_v8.cpp akos.cpp object.cpp scumm.h actor.h akos.h object.h"
for f in $SRC; do grep -n 'HD_' "$F/$f" | sed "s|^|$F/$f:|"; done
for f in $SRC; do grep -n 'HD_' "$U/$f" | sed "s|^|$U/$f:|"; done || true
