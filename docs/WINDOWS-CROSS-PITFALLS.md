# Windows Cross-Build - the Pitfalls and Why They Are Closed

Every error here looks the same: `Checking for SDL... no`, `Error 1` or `expected int or
identifier, got -`. The cause is different every time. This file is the order in which
one works through them, so nobody has to search anew.

## 1. First keep the log

`configure` and `make` write their full output to
`scummvm/fork/build-windows/configure.log` and `build-windows/make.log`. A `| tail -5` in the script
swallows exactly the line that names the reason - that was the case with five different errors.

The actual reason is almost always in **`config.log`**, not in `configure.log`. There the
test compile with compiler invocation and error output is logged; `configure.log` only says "no".

## 2. Check which compiler runs

If `config.log` contains a `g++` without `x86_64-w64-mingw32-` prefix, it was the host compiler.
Symptom: `unrecognized command-line option '-mwindows'`. `configure` does not select the cross compiler
reliably by itself, which is why `_build-scummvm-windows.sh` sets `CC` and `CXX` explicitly.

## 3. SDL2 is NOT in the mingw prefix

It builds to `build/install/sdl2-mingw`. All four places must be right:

- `PKG_CONFIG_PATH` (otherwise "Checking for SDL... no")
- `CPPFLAGS` with `-I.../include/SDL2` (otherwise the test compile fails)
- `LDFLAGS` with `-L.../lib` (otherwise the test link fails)
- `--with-sdl-prefix` in the configure arguments

## 4. pkg-config for cross builds

`configure` renames the tool: when host differs from build host it searches
`x86_64-w64-mingw32-pkg-config` (line ~3973). That does not exist, result: `pkg-config... no` and
then `SDL... no`. Solution: a wrapper in the shim directory

```sh
#!/bin/sh
exec pkg-config "$@"
```

plus `PKG_CONFIG_LIBDIR` to the two prefixes, so pkg-config does not reach into the host libraries.

## 5. Line endings

`Makefile.common` and `dists/scummvm.rc` had CRLF. GNU make under Linux forgives that, macOS and
MSYS2 do not:

- `Makefile.common`: the continuation `\` + CR breaks the `sed` line
  (`unterminated 's' command`)
- `dists/scummvm.rc`: `llvm-rc` reports `expected int or identifier, got -`

`.gitattributes` keeps `.rc`, `.rh`, `.manifest`, `.sh` on LF and `.bat` on CRLF.

## 6. Do not defuse `sed` rules with `-`

`-$(QUIET)sed ...` calls a program named `-sed` on some hosts (Error 127), because the
error-ignore dash stands before the variable expansion. Viable is `{ ... ; } || :`.

The separator `:` in `s:...:...:` also collides with the colon in `[[:space:]]`. `|` as
separator works everywhere.

## 7. Non-ASCII in the VERSIONINFO block

`llvm-rc` refuses `\xA9` in a non-Unicode string:

```
Non-ASCII 8-bit codepoint (169) can't occur in a non-Unicode string
```

Therefore it says `Copyright (C)` instead of `Copyright ©`.

## 8. macOS: wrong preprocessor for resources

`llvm-windres` uses Apple's `/usr/bin/clang` on macOS, which preprocesses for Darwin. `llvm-rc`
cannot read the output (`expected int or identifier, got -`). The preprocessor must therefore
point explicitly to the MinGW clang:

```sh
make WINDRES="$LLVM_TOOLCHAIN/x86_64-w64-mingw32-windres \
  --preprocessor=$LLVM_TOOLCHAIN/x86_64-w64-mingw32-gcc --preprocessor-arg=-E"
```

As a **make variable**, not as an environment variable: `config.mk` writes
`WINDRES := x86_64-w64-mingw32-windres` and overrides an exported variable.

## 9. The path via the finished state

`config.log` and `make.log` are in the clone after a run. If you see a new error: first
read `config.log` for the last test compile, then `make.log` for the line before `Error 1`.
Everything else is guessing.
