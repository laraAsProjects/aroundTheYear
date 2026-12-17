#!/bin/sh
# Gets photos ready for the web: shrinks them to max 2000 px and removes all metadata
# (incl. the GPS location phones store in the photo).
#
#   sh scripts/prepare-photos.sh <folder-with-your-photos> <output-folder>
#
# The FILE NAME is the date (photos from WhatsApp carry the wrong capture date):
#   YYYY-MM-DD.jpg      the photo of that day
#   YYYY-MM-DD-2.jpg    a second photo of the same day, then -3, -4 ...
#   .jpg .jpeg .png .heic are read (any case); the output is always .jpg.
# Files with another name are listed and skipped: rename them and run it again.
#
# Safe to run again: a photo that is already in the output folder is skipped (to replace
# it, delete it from the output folder first). Your photos in the input folder are never
# changed, moved or deleted.
#
# Needs ImageMagick:  Mac: brew install imagemagick   Linux: sudo apt install imagemagick
set -eu

stop() { echo "STOP: $1"; exit 1; }
[ $# -eq 2 ] || stop "usage: sh scripts/prepare-photos.sh <folder-with-your-photos> <output-folder>"
IN=$1; OUT=$2
[ -d "$IN" ] || stop "the folder $IN does not exist."
IM=""
if command -v magick >/dev/null 2>&1; then IM=magick; ID="magick identify"
elif command -v convert >/dev/null 2>&1; then IM=convert; ID=identify
else stop "ImageMagick is missing. Mac: brew install imagemagick   Linux: sudo apt install imagemagick"
fi
INR=$(cd "$IN" && pwd -P)
mkdir -p "$OUT"
OUTR=$(cd "$OUT" && pwd -P)
[ "$INR" != "$OUTR" ] || stop "input and output folder must be different (the originals stay untouched)."

valid_date() {  # $1 = YYYY-MM-DD; real calendar date?
  y=${1%%-*}; rest=${1#*-}; m=${rest%%-*}; d=${rest#*-}
  y=$(expr "$y" + 0); m=$(expr "$m" + 0); d=$(expr "$d" + 0)
  [ "$m" -ge 1 ] && [ "$m" -le 12 ] && [ "$d" -ge 1 ] || return 1
  case $m in
    1|3|5|7|8|10|12) max=31 ;;
    4|6|9|11) max=30 ;;
    2) if [ $((y % 4)) -eq 0 ] && { [ $((y % 100)) -ne 0 ] || [ $((y % 400)) -eq 0 ]; }; then max=29; else max=28; fi ;;
  esac
  [ "$d" -le "$max" ]
}

done_n=0; skip_n=0; bad_n=0; BAD=""; NEWLIST=""
for f in "$IN"/*; do
  [ -f "$f" ] || continue
  name=$(basename "$f")
  case $name in .*) continue ;; esac
  stem=${name%.*}; ext=$(echo "${name##*.}" | tr 'A-Z' 'a-z')
  [ "$stem" != "$name" ] || ext=""
  reason=""
  case $ext in jpg|jpeg|png|heic) ;; *) reason="not a photo type this script reads (.jpg .jpeg .png .heic)" ;; esac
  if [ -z "$reason" ]; then
    if echo "$stem" | grep -Eq '^[0-9]{4}-[0-9]{2}-[0-9]{2}(-([2-9]|[1-9][0-9]))?$'; then
      valid_date "$(echo "$stem" | cut -c1-10)" || reason="$(echo "$stem" | cut -c1-10) is not a real date"
    else
      reason="the name must be YYYY-MM-DD (or YYYY-MM-DD-2, -3 ... for more photos of one day)"
    fi
  fi
  if [ -n "$reason" ]; then
    bad_n=$((bad_n + 1)); BAD="$BAD
  $name: $reason"
    continue
  fi
  target="$OUT/$stem.jpg"
  # two originals for the same photo name (e.g. 2025-11-17.jpg and 2025-11-17.heic)?
  case "$NEWLIST" in *"|$stem|"*)
    bad_n=$((bad_n + 1)); BAD="$BAD
  $name: there is another photo named $stem in the folder; give one of them -2"
    continue ;;
  esac
  NEWLIST="$NEWLIST|$stem|"
  if [ -e "$target" ]; then
    skip_n=$((skip_n + 1)); echo "already there: $stem.jpg"
    continue
  fi
  tmp="$OUT/.tmp-$stem.jpg"
  # -auto-orient: turn the picture upright before the orientation tag is removed
  # +profile '!icc,*': remove EXIF (date, camera, GPS location), XMP, IPTC; keep only the colour
  # profile (iPhone photos are Display P3: without it the colours would look dull). +comment too.
  if "$IM" "$f[0]" -auto-orient -resize '2000x2000>' +profile '!icc,*' +comment -quality 82 "$tmp"; then
    mv "$tmp" "$target"
    done_n=$((done_n + 1)); echo "ready:         $stem.jpg"
  else
    rm -f "$tmp"
    bad_n=$((bad_n + 1)); BAD="$BAD
  $name: ImageMagick could not read it (for .heic on Linux: sudo apt install libheif-examples, or save it as .jpg)"
  fi
done

# check: no GPS (or any EXIF) left in the new files
LEFT=""
for g in "$OUT"/*.jpg; do
  [ -f "$g" ] || continue
  if [ -n "$($ID -format '%[EXIF:*]%[IPTC:*]' "$g" 2>/dev/null)" ] || $ID -verbose "$g" 2>/dev/null | grep -Eqi '^ *Profile-(exif|xmp|iptc|8bim)'; then LEFT="$LEFT $(basename "$g")"; fi
done

echo
echo "DONE: $done_n new, $skip_n already there, in $OUT"
if [ "$bad_n" -gt 0 ]; then
  echo "SKIPPED $bad_n file(s), please rename them and run this again:$BAD"
fi
if [ -n "$LEFT" ]; then echo "WARNING: these files still contain metadata, do not upload them:$LEFT"; exit 1; fi
echo "Checked: no metadata (no GPS location) in the photos in $OUT"
