#!/bin/bash
# Copies the two vehicles into X-Plane. Touches only its own two folders.
: "${XP:?set XP to your X-Plane 12 folder}"; D="$XP/Aircraft/IAD Mobile Lounges"; mkdir -p "$D"
for n in "IAD Plane-Mate" "IAD Mobile Lounge"; do robocopy "$(cygpath -w "dist/xplane/$n")" "$(cygpath -w "$D/$n")" //MIR //NFL //NDL //NJH //NP | grep -E "Files|Bytes"; done; true
