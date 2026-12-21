# Drawing rules of the HD layer

Status 03.12.2026. Only rules that are proven in the code are listed here, with file and line and
with the issue they come from. Everything else in `docs/HD-LUECKEN.md` is investigation,
not a rule.

## Rule 1: Objects outside the room are not drawn

An object the player has picked up stays in the game's object table,
but is no longer in the room. If it is drawn anyway, its image remains at the old spot,
once as 8-bit graphics, once as an HD texture.

Evidence in the code: `scummvm/fork/engines/scumm/gfx.cpp:2214` (mask) and `:2877` (HD texture),
each `mod.fl_object_index == 0 && whereIsObject(mod.obj_nr) != WIO_ROOM`.
Issue: #16.

## Rule 2: A shadow is a darkening of the HD background

A shadow is a separate actor with the shadow mode set. It must not paint its own opaque
surface but darkens the HD background. If the costume palette is used instead,
a brown surface appears under the figure.

Evidence in the code: `scummvm/fork/engines/scumm/gfx.cpp:3682` ff., detection via `_shadowMode == 1`
from `:3695`. Introduced with `d6f3039b` (#29).
Status: open, see #8. The bug came back on 03.12.

## Not adopted as a rule

`docs/HD-LUECKEN.md` proposes to treat full-screen objects like backgrounds and to
never draw the 8-bit version on top. There is no evidence in the code for this and no case
that needs it. The proposal remains an investigation note.
