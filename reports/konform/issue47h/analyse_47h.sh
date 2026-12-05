#!/usr/bin/env bash
# Issue #47h: belegt INITACTOR/SETCOSTUME/DRAW8 fuer die fuenf Akteure.
# Liest nur die Logs aus runA/runB, aendert nichts.
set -u
DIR=$(cd "$(dirname "$0")" && pwd)
A=$DIR/runA/hd_state.log
B=$DIR/runB/hd_state.log

echo "== ROOM CHANGE runA =="
grep -an 'ROOM CHANGE' "$A"
echo "== ROOM CHANGE runB =="
grep -an 'ROOM CHANGE' "$B"

echo
echo "== runB INITACTOR mode=-1 (Allokation resetScumm) =="
grep -an '^INITACTOR .* mode=-1' "$B" | grep -E ' i=(21|26|27|29|30) '

echo
echo "== runB INITACTOR mode=0 + SETCOSTUME bei Rueckkehr (F=91) =="
grep -an '^INITACTOR .* mode=0\|^SETCOSTUME ' "$B" | grep -E ' i=(21|26|27|29|30) '

echo
for i in 21 26 27 29 30; do
  echo "== Akteur $i =="
  printf 'INITACTOR total=%s (mode=-1 %s, mode=0 %s)\n' \
    "$(grep -c "^INITACTOR i=$i " "$B")" \
    "$(grep -c "^INITACTOR i=$i mode=-1" "$B")" \
    "$(grep -c "^INITACTOR i=$i mode=0" "$B")"
  printf 'SETCOSTUME total=%s\n' "$(grep -c "^SETCOSTUME i=$i " "$B")"
  echo 'erster DRAW8 ueberhaupt:'
  grep -an "^DRAW8 .* i=$i " "$B" | head -1
  echo 'erste 2 DRAW8 nach Rueckkehr (f>=91):'
  awk -v i=$i '$1=="DRAW8"{split($2,f,"=");if(f[2]>=91 && $3=="i="i){print NR": "$0; c++; if(c>=2) exit}}' "$B"
done

echo
echo "== gezeichnete Mengen (skip=-) runB =="
for p in DRAW8 DRAWHC; do
  printf '%s F=14..40:  ' "$p"
  awk -v p=$p '$1==p{split($2,f,"=");if(f[2]>=14&&f[2]<=40 && $7=="skip=-"){split($3,i,"=");print i[2]}}' "$B" | sort -n -u | tr '\n' ' '; echo
  printf '%s F=95..359: ' "$p"
  awk -v p=$p '$1==p{split($2,f,"=");if(f[2]>=95&&f[2]<=359 && $7=="skip=-"){split($3,i,"=");print i[2]}}' "$B" | sort -n -u | tr '\n' ' '; echo
done

echo
echo "== runA: keine mode=0/SETCOSTUME fuer die fuenf =="
for i in 21 26 27 29 30; do
  printf 'i=%s mode0=%s setcostume=%s\n' "$i" \
    "$(grep -c "^INITACTOR i=$i mode=0" "$A")" \
    "$(grep -c "^SETCOSTUME i=$i " "$A")"
done
