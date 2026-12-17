#!/bin/sh
# Gets photos ready for the web: shrinks them to max 2000 px and removes all metadata
# (incl. the GPS location phones store in the photo).
#
#   sh scripts/prepare-photos.sh <folder-with-your-photos> <ready-folder>
#
# One subfolder per view (the spot the photo is taken from), named like the views on the page:
#   <folder-with-your-photos>/Treppe/2025-11-17.jpg
#   <folder-with-your-photos>/Fenster/2025-11-17.jpg ...
# The ready folder gets the same subfolders: <ready-folder>/Treppe/2025-11-17.jpg
#
# The FILE NAME is the date (photos from WhatsApp carry the wrong capture date):
#   YYYY-MM-DD.jpg      the photo of that day
#   YYYY-MM-DD-2.jpg    a second photo of the same day and view, then -3, -4 ...
#   YYYY-MM-DDb.jpg     the same with one letter: b, c ... (also -b, _b, _2; upper or lower case)
#   The name is kept as it is; only the ending becomes .jpg.
#   .jpg .jpeg .png .heic are read (any case); the output is always .jpg.
# Everything else (other names, files outside a view folder, other file types) is listed
# and skipped: rename or move it and run this again. Nothing is guessed.
#
# Safe to run again: a photo that is already in the ready folder is skipped (to replace
# it, delete it there first). Your photos in the input folder are never changed, moved or deleted.
#
# Needs ImageMagick:  Mac: brew install imagemagick   Linux: sudo apt install imagemagick
set -eu

stop() { echo "STOP: $1"; exit 1; }
[ $# -eq 2 ] || stop "usage: sh scripts/prepare-photos.sh <folder-with-your-photos> <ready-folder>"
IN=$1; OUT=$2
[ -d "$IN" ] || stop "the folder $IN does not exist."
if command -v magick >/dev/null 2>&1; then IM=magick; ID="magick identify"
elif command -v convert >/dev/null 2>&1; then IM=convert; ID=identify
else stop "ImageMagick is missing. Mac: brew install imagemagick   Linux: sudo apt install imagemagick"
fi
INR=$(cd "$IN" && pwd -P)
mkdir -p "$OUT"
OUTR=$(cd "$OUT" && pwd -P)
[ "$INR" != "$OUTR" ] || stop "input and ready folder must be different (the originals stay untouched)."
case "$OUTR/" in "$INR/"*) stop "the ready folder must not be inside the input folder." ;; esac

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

done_n=0; skip_n=0; bad_n=0; views_n=0; BAD=""; NEWLIST=""
bad() { bad_n=$((bad_n + 1)); BAD="$BAD
  $1: $2"; }

# $1 = file, $2 = view folder name
prepare() {
  f=$1; v=$2; name=$(basename "$f")
  stem=${name%.*}; ext=$(echo "${name##*.}" | tr 'A-Z' 'a-z')
  [ "$stem" != "$name" ] || ext=""
  case $ext in jpg|jpeg|png|heic) ;; *) bad "$v/$name" "not a photo type this script reads (.jpg .jpeg .png .heic)"; return ;; esac
  if echo "$stem" | grep -Eq '^[0-9]{4}-[0-9]{2}-[0-9]{2}([-_]?[A-Za-z]|[-_]([2-9]|[1-9][0-9]))?$'; then
    valid_date "$(echo "$stem" | cut -c1-10)" || { bad "$v/$name" "$(echo "$stem" | cut -c1-10) is not a real date"; return; }
  else
    bad "$v/$name" "the name must be YYYY-MM-DD; a second photo of a day: YYYY-MM-DD-2 or YYYY-MM-DDb (one letter or a number 2-99)"; return
  fi
  # two originals for the same photo (e.g. 2025-11-17.jpg and 2025-11-17.heic, or 2025-11-17b and 2025-11-17-B)?
  key="$(echo "$stem" | cut -c1-10)$(echo "$stem" | cut -c11- | tr 'A-Z' 'a-z' | sed 's/^[-_]//')"
  case "$NEWLIST" in *"|$v/$key|"*) bad "$v/$name" "there is another photo for the same day and number in $v/ ($key); give one of them another letter or number"; return ;; esac
  NEWLIST="$NEWLIST|$v/$key|"
  target="$OUT/$v/$stem.jpg"
  if [ -e "$target" ]; then skip_n=$((skip_n + 1)); echo "already there: $v/$stem.jpg"; return; fi
  mkdir -p "$OUT/$v"
  tmp="$OUT/$v/.tmp-$stem.jpg"
  # -auto-orient: turn the picture upright before the orientation tag is removed
  # +profile '!icc,*': remove EXIF (date, camera, GPS location), XMP, IPTC; keep only the colour
  # profile (iPhone photos are Display P3: without it the colours would look dull). +comment too.
  if "$IM" "$f[0]" -auto-orient -resize '2000x2000>' +profile '!icc,*' +comment -quality 82 "$tmp"; then
    mv "$tmp" "$target"
    done_n=$((done_n + 1)); echo "ready:         $v/$stem.jpg"
  else
    rm -f "$tmp"
    bad "$v/$name" "ImageMagick could not read it (for .heic on Linux: sudo apt install libheif-examples, or save it as .jpg)"
  fi
}

for top in "$IN"/*; do
  [ -e "$top" ] || continue
  tname=$(basename "$top")
  case $tname in .*) continue ;; esac
  if [ ! -d "$top" ]; then
    bad "$tname" "not in a view folder: put it into a view folder like Treppe/"; continue
  fi
  # view names: letters (also ä ö ü), digits, - and _ (the same rule as on the server)
  case $tname in
    [-_]*|*[[:space:].,:\;/\\\'\"\`\$\&\(\)\[\]\{\}\*\?\!\#\%\+\=\<\>\|\~\^@]*)
      bad "$tname/" "a view folder name may only have letters, digits, - and _ (skipped with everything in it)"; continue ;;
  esac
  views_n=$((views_n + 1))
  for f in "$top"/*; do
    [ -e "$f" ] || continue
    name=$(basename "$f")
    case $name in .*) continue ;; esac
    if [ -d "$f" ]; then bad "$tname/$name/" "a folder inside a view folder is not read"; continue; fi
    prepare "$f" "$tname"
  done
done

# check: no GPS (or any other metadata) left in the ready photos
LEFT=""
for g in "$OUT"/*/*.jpg; do
  [ -f "$g" ] || continue
  if [ -n "$($ID -format '%[EXIF:*]%[IPTC:*]' "$g" 2>/dev/null)" ] || $ID -verbose "$g" 2>/dev/null | grep -Eqi '^ *Profile-(exif|xmp|iptc|8bim)'; then
    LEFT="$LEFT $(basename "$(dirname "$g")")/$(basename "$g")"
  fi
done

echo
echo "DONE: $done_n new, $skip_n already there, from $views_n view folder(s), in $OUT"
if [ "$views_n" -eq 0 ]; then echo "No view folders found: make one folder per view (like Treppe/) and put the photos in it."; fi
if [ "$bad_n" -gt 0 ]; then
  echo "SKIPPED $bad_n file(s)/folder(s), please rename or move them and run this again:$BAD"
fi
if [ -n "$LEFT" ]; then echo "WARNING: these files still contain metadata, do not upload them:$LEFT"; exit 1; fi
echo "Checked: no metadata (no GPS location) in the photos in $OUT"
