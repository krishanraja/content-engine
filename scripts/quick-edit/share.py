#!/usr/bin/env python3
"""Make a share copy of a finished video that fits under a size cap.

Chat uploads stop at 30 MiB, and a 2.5 minute 1080p master runs 40 to 75 MB.
This re-encodes with two-pass x264 at the bitrate the cap allows, so the copy
lands just under it. Every platform re-compresses on upload, so a share copy
at 1.5 Mbps loses nothing a viewer would see on a talking-head Short.

    python3 share.py in.mp4 out.mp4 [--cap-mib 29] [--audio-kbps 128]
"""
import argparse, json, os, subprocess, sys, tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'covers'))
import bill_cards  # noqa: E402


def probe_seconds(path):
    out = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                          '-of', 'json', path], capture_output=True, text=True, check=True).stdout
    return float(json.loads(out)['format']['duration'])

def share_copy(src, dst, cap_mib=29.0, audio_kbps=128):
    """Two-pass x264 at the bitrate the cap allows. Returns what it wrote."""
    src, dst = str(src), str(dst)
    held = bill_cards.refusal([(os.path.basename(src), src)])
    if held:
        raise SystemExit(held)
    os.makedirs(os.path.dirname(os.path.abspath(dst)), exist_ok=True)
    secs = probe_seconds(src)
    budget_kbps = cap_mib * 1024 * 1024 * 8 / 1000 / secs * 0.96  # 4% for container and rate wobble
    v_kbps = int(budget_kbps - audio_kbps)
    # A copy that lands over the cap (rate wobble on a busy picture) is made again at a lower target, twice at most.
    for attempt in range(3):
        if v_kbps < 400:
            raise SystemExit(f'cap too small: {v_kbps} kbps left for video over {secs:.1f}s')
        _encode(src, dst, v_kbps, audio_kbps)
        size = os.path.getsize(dst) / 1024 / 1024
        if size < cap_mib:
            break
        v_kbps = int(v_kbps * cap_mib / size * 0.95)
    if size >= cap_mib:
        raise SystemExit(f'{dst} is {size:.1f} MiB, over the {cap_mib} MiB cap')
    bill_cards.carry_from(dst, src)
    return {'file': dst, 'seconds': round(secs, 2), 'video_kbps': v_kbps, 'mib': round(size, 2), 'cap_mib': cap_mib,
            'attempts': attempt + 1}


def _encode(src, dst, v_kbps, audio_kbps):
    with tempfile.TemporaryDirectory() as tmp:
        log = os.path.join(tmp, 'pass')
        common = ['-c:v', 'libx264', '-preset', 'medium', '-b:v', f'{v_kbps}k',
                  '-maxrate', f'{int(v_kbps * 2)}k', '-bufsize', f'{int(v_kbps * 4)}k',
                  '-profile:v', 'high', '-pix_fmt', 'yuv420p', '-passlogfile', log]
        subprocess.run(['ffmpeg', '-y', '-hide_banner', '-loglevel', 'error', '-i', src, *common,
                        '-pass', '1', '-an', '-f', 'mp4', os.devnull], check=True)
        subprocess.run(['ffmpeg', '-y', '-hide_banner', '-loglevel', 'error', '-i', src, *common,
                        '-pass', '2', '-c:a', 'aac', '-b:a', f'{audio_kbps}k', '-ar', '48000',
                        '-movflags', '+faststart', dst], check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('src'); ap.add_argument('dst')
    ap.add_argument('--cap-mib', type=float, default=29.0)
    ap.add_argument('--audio-kbps', type=int, default=128)
    a = ap.parse_args()
    print(json.dumps(share_copy(a.src, a.dst, a.cap_mib, a.audio_kbps)))


if __name__ == '__main__':
    main()
