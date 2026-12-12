#!/usr/bin/env bash
# assemble.sh — 이미지 1장 + 오디오 → 1080x1920 음악감상 쇼츠(mp4)
# 사용: bash assemble.sh --audio A --image I --out O [--start 0] [--duration 60]
#        [--hook "문구"] [--title "곡 제목 — 아티스트"] [--font path.ttf]
set -euo pipefail

readonly WIDTH=1080
readonly HEIGHT=1920
readonly FPS=30
readonly FADE_IN_SEC=0.5
readonly FADE_OUT_SEC=2
readonly TARGET_LUFS=-14
readonly ZOOM_MAX=1.08

audio="" image="" out="" start=0 duration=60 hook="" title="" font=""

die() { echo "ERROR: $*" >&2; exit 1; }

while [[ $# -gt 0 ]]; do
  case "$1" in
    --audio) audio="$2"; shift 2 ;;
    --image) image="$2"; shift 2 ;;
    --out) out="$2"; shift 2 ;;
    --start) start="$2"; shift 2 ;;
    --duration) duration="$2"; shift 2 ;;
    --hook) hook="$2"; shift 2 ;;
    --title) title="$2"; shift 2 ;;
    --font) font="$2"; shift 2 ;;
    *) die "알 수 없는 옵션: $1" ;;
  esac
done

command -v ffmpeg >/dev/null || die "ffmpeg가 없습니다"
[[ -f "$audio" ]] || die "--audio 파일 없음: $audio"
[[ -f "$image" ]] || die "--image 파일 없음: $image"
[[ -n "$out" ]] || die "--out 필요"
[[ "$start" =~ ^[0-9]+(\.[0-9]+)?$ ]] || die "--start는 0 이상의 숫자"
[[ "$duration" =~ ^[0-9]+(\.[0-9]+)?$ ]] || die "--duration은 양수"
awk -v d="$duration" 'BEGIN{exit !(d>2 && d<=180)}' || die "--duration은 2초 초과 180초 이하"

audio_len=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$audio")
awk -v s="$start" -v d="$duration" -v l="$audio_len" 'BEGIN{exit !(s+d<=l+0.01)}' \
  || die "곡 길이(${audio_len}s)가 start+duration(${start}+${duration})보다 짧음"

if [[ -z "$font" && ( -n "$hook" || -n "$title" ) ]]; then
  font=$(fc-list :lang=ko file 2>/dev/null | sed 's/: *$//' | grep -iE 'nanum(gothic|square)?.*(bold|b)\.ttf|notosanscjk.*bold' | head -1 || true)
  [[ -z "$font" ]] && font=$(fc-list :lang=ko file 2>/dev/null | sed 's/: *$//' | head -1 || true)
  [[ -n "$font" ]] || die "한글 폰트 없음. apt-get install -y fonts-nanum 후 재시도하거나 --font 지정"
fi

tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
frames=$(awk -v d="$duration" -v f="$FPS" 'BEGIN{printf "%d", d*f}')
fade_out_start=$(awk -v d="$duration" -v f="$FADE_OUT_SEC" 'BEGIN{print d-f}')

# 이미지: 9:16 중앙 크롭(2배 해상도로 만든 뒤 줌 → 계단 현상 감소), 느린 줌인
vf="[0:v]scale=${WIDTH}*2:${HEIGHT}*2:force_original_aspect_ratio=increase,crop=${WIDTH}*2:${HEIGHT}*2,"
vf+="zoompan=z='1+(${ZOOM_MAX}-1)*on/${frames}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=${frames}:s=${WIDTH}x${HEIGHT}:fps=${FPS}"

if [[ -n "$hook" ]]; then
  printf '%s' "$hook" > "$tmp/hook.txt"
  vf+=",drawtext=fontfile='${font}':textfile='${tmp}/hook.txt':expansion=none:fontsize=64:fontcolor=white:borderw=3:bordercolor=black@0.6:x=(w-text_w)/2:y=h*0.18"
fi
if [[ -n "$title" ]]; then
  printf '%s' "$title" > "$tmp/title.txt"
  vf+=",drawtext=fontfile='${font}':textfile='${tmp}/title.txt':expansion=none:fontsize=40:fontcolor=white@0.9:borderw=2:bordercolor=black@0.5:x=(w-text_w)/2:y=h*0.80"
fi
vf+=",fade=t=out:st=${fade_out_start}:d=${FADE_OUT_SEC},format=yuv420p[v]"

af="[1:a]afade=t=in:st=0:d=${FADE_IN_SEC},afade=t=out:st=${fade_out_start}:d=${FADE_OUT_SEC},loudnorm=I=${TARGET_LUFS}:TP=-1.5:LRA=11[a]"

mkdir -p "$(dirname "$out")"
ffmpeg -y -v error -loop 1 -framerate "$FPS" -i "$image" \
  -ss "$start" -t "$duration" -i "$audio" \
  -filter_complex "${vf};${af}" -map "[v]" -map "[a]" \
  -t "$duration" -r "$FPS" -c:v libx264 -preset medium -crf 20 \
  -c:a aac -b:a 192k -ar 48000 -movflags +faststart "$out"

echo "OK: $out"
ffprobe -v error -show_entries format=duration:stream=width,height,codec_name -of compact=p=0 "$out"
