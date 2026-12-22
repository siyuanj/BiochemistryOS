#!/bin/bash
# Run from the private iw/ work folder. Use a reduced-resolution smoke test first.
set -eo pipefail
module load python/3.11 ffmpeg/n6.1
set -u
export PYTHONPATH="$PWD/../env"
ff=$(python3 -c 'import imageio_ffmpeg as v;print(v.get_ffmpeg_exe())')
src=../dist/video/BiochemistryOS-promo-silent.mp4
bgm=../sound/public/bgm.wav
dir=$1
mode=${2:-final}
cut=${3:-cinema}
first=44
last=359
stills=(84 102 154 187 259 273 293 320 342 346)
intro_filter=''
bridge_filter=''
bridge=12
full_time=69.6
finale_time=16.8
clip_time=12
audio_fade=11.66
if [ "$cut" = armor ] || [ "$cut" = closeup ]; then
    first=36
    last=287
    stills=(76 90 124 144 161 185 216 239 259 270 274)
    bgm=../sound-armor/public/bgm.wav
    # Compress the 44-frame icon animation to 36 frames and its 12-frame dissolve to 10.
    # The 1584-frame demonstration and the entire 144-frame credit card run at native speed.
    keep="not(eq(mod(n,11),3)+eq(mod(n,11),8))"
    intro_filter="select='if(lt(n,1584),1,$keep)',"
    bridge_filter="select='$keep',"
    bridge=10
    full_time=67.2
    finale_time=14.4
    clip_time=9.6
    audio_fade=9.26
fi
white="fade=t=out:s=$((last-first-12)):n=12:c=white"
if [ "$cut" = closeup ]; then
    bgm=../sound-closeup/public/bgm.wav
    # Hold the burst in the close-up a little longer before the picture goes white.
    white="fade=t=out:s=$((last-first-9)):n=9:c=white"
fi
count=$((last-first+1))
stage="$dir/$mode-$SLURM_JOB_ID"
mkdir -p "$stage/inspect"
printf '%s\n' "$stage"
if [ "$mode" = final ]; then
    frames="$dir/final"
    for i in $(seq "$first" "$last"); do
        test -s "$frames/$(printf '%04d' "$i").png"
    done
    width=1920
    preset=medium
    crf=16
else
    frames="$stage/standins"
    mkdir -p "$frames"
    for i in $(seq "$first" "$last"); do
        # Leave the final frames untouched. Use staged links only for mux tests.
        k=$first
        for j in "${stills[@]}"; do
            if (( i >= j )); then k=$j; fi
        done
        ln -s "$PWD/$dir/check/$(printf '%04d' "$k").png" "$frames/$(printf '%04d' "$i").png"
    done
    width=640
    preset=ultrafast
    crf=18
fi
threads=$SLURM_CPUS_PER_TASK
base=("$ff" -nostdin -v warning -xerror -filter_complex_threads 4 -filter_threads 4 -y)
enc=(-c:v libx264 -threads "$threads" -preset "$preset" -crf "$crf" -pix_fmt yuv420p -color_primaries bt709 -color_trc bt709 -colorspace bt709)
mux=(-c:a aac -b:a 224k -ar 44100 -movflags +faststart -metadata "comment=Animation based on the supplied Thanos IW rig by realcgi12. BiochemistryOS course presentation.")
promo="$stage/BiochemistryOS-Thanos.mp4"
short="$stage/BiochemistryOS-Finale.mp4"
clip="$stage/Thanos-Snap.mp4"
destination=delivery
if [ "$cut" = school ]; then
    promo="$stage/BiochemistryOS-School.mp4"
    short="$stage/BiochemistryOS-School-Finale.mp4"
    clip="$stage/Thanos-School.mp4"
    destination=school-delivery
elif [ "$cut" = armor ]; then
    promo="$stage/BiochemistryOS-Armor.mp4"
    short="$stage/BiochemistryOS-Armor-Finale.mp4"
    clip="$stage/Thanos-Armor.mp4"
    destination=armor-delivery
elif [ "$cut" = closeup ]; then
    promo="$stage/BiochemistryOS-Closeup.mp4"
    short="$stage/BiochemistryOS-Closeup-Finale.mp4"
    clip="$stage/Thanos-Closeup.mp4"
    destination=closeup-delivery
fi
fit="scale=$width:-2:out_color_matrix=bt709:flags=lanczos,setsar=1,format=yuv420p,settb=1/30,setpts=N"
# Cut exactly at the end of the app morph and before the old glove rises.
"${base[@]}" -threads 3 -i "$src" -threads 3 -framerate 30 -start_number "$first" -i "$frames/%04d.png" -i "$bgm" \
    -filter_complex "[0:v]split=3[a][b][c];
    [a]trim=end_frame=1628,${intro_filter}$fit[intro];
    [b]trim=start_frame=1628:end_frame=1640,${bridge_filter}$fit[old];
    [c]trim=start_frame=1800:end_frame=1944,$fit[credits];
    [1:v]trim=end_frame=$count,$fit,$white[glove];
    [glove][old]blend=all_expr='A*min(1,N/$bridge)+B*(1-min(1,N/$bridge))':enable='lt(n,$bridge)'[new];
    [intro][new][credits]concat=n=3:v=1:a=0,fps=30[v];
    [2:a]atrim=end=$full_time,asetpts=PTS-STARTPTS[music]" \
    -map '[v]' -map '[music]' "${enc[@]}" -force_key_frames 52.8 "${mux[@]}" "$promo"
# A keyframe at 52.8 s permits lossless extraction of the revised finale.
"${base[@]}" -ss 52.8 -i "$promo" -ss 52.8 -i "$bgm" -map 0:v:0 -map 1:a:0 \
    -c:v copy -af "atrim=end=$finale_time,afade=t=in:d=0.24" "${mux[@]}" "$short"
if [ "$cut" != cinema ]; then
    # Keep the app-to-gem animation and the entire camera move, ending on white.
    "${base[@]}" -threads 3 -i "$short" -ss 52.8 -i "$bgm" -map 0:v -map 1:a \
        -vf "trim=end_frame=$((last+1)),setpts=PTS-STARTPTS" -af "atrim=end=$clip_time,afade=t=in:d=0.2,afade=t=out:st=$audio_fade:d=0.33" \
        -r 30 -fps_mode cfr "${enc[@]}" "${mux[@]}" "$clip"
else
# The standalone clip holds the last flash briefly and resolves to black.
"${base[@]}" -threads 3 -framerate 30 -start_number 44 -i "$frames/%04d.png" -i "$bgm" \
    -filter_complex "[0:v]trim=end_frame=316,$fit,tpad=stop_mode=clone:stop=14,fade=t=in:s=0:n=6,fade=t=out:s=307:n=20,settb=1/30,setpts=N[v];
    [1:a]atrim=start_sample=2393160:end_sample=2878260,asetpts=PTS-STARTPTS,afade=t=in:d=0.24,afade=t=out:st=10.25:d=0.74[a]" \
    -map '[v]' -map '[a]' -r 30 -fps_mode cfr "${enc[@]}" "${mux[@]}" "$clip"
fi
for movie in "$promo" "$short" "$clip"; do
    ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate,nb_frames,duration,start_time -of compact "$movie"
done
python3 ../video/iw/check.py "$stage" "$ff" "$width"
if [ "$mode" = final ]; then
    mkdir -p "$destination"
    cp "$promo" "$short" "$clip" "$destination/"
    (cd "$destination" && sha256sum *.mp4 > SHA256SUMS)
fi
