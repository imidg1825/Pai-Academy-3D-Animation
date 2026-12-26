"""Technical QA for a finished MP4. Requires ffmpeg and ffprobe on PATH."""
import argparse
import json
import subprocess
from pathlib import Path


def run(*args):
    return subprocess.run(args, check=True, text=True, capture_output=True).stdout


def probe(path):
    return json.loads(run("ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)))


def validate(data, expected_duration=None, expected_frames=None):
    errors = []
    video = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), None)
    audio = next((s for s in data.get("streams", []) if s.get("codec_type") == "audio"), None)
    if not video:
        errors.append("Missing video stream")
    if not audio:
        errors.append("Missing audio stream")
    duration = float(data.get("format", {}).get("duration", 0))
    if expected_duration is not None and abs(duration - expected_duration) > 0.1:
        errors.append(f"Duration {duration} != {expected_duration}")
    if expected_frames is not None and (not video or str(video.get("nb_frames")) != str(expected_frames)):
        errors.append(f"Frame count != {expected_frames}")
    if video and audio:
        try:
            if abs(float(video["duration"]) - float(audio["duration"])) > 0.1:
                errors.append("Video and audio durations differ")
        except (KeyError, ValueError):
            errors.append("Stream durations unavailable")
    return errors


def video_hash(path):
    return run("ffmpeg", "-v", "error", "-i", str(path), "-map", "0:v:0", "-c", "copy", "-f", "hash", "-hash", "sha256", "-").strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path)
    parser.add_argument("--expected-duration", type=float)
    parser.add_argument("--expected-frames", type=int)
    parser.add_argument("--reference", type=Path)
    args = parser.parse_args()
    try:
        data = probe(args.video)
        errors = validate(data, args.expected_duration, args.expected_frames)
        run("ffmpeg", "-v", "error", "-xerror", "-i", str(args.video), "-f", "null", "-")
        digest = video_hash(args.video)
        if args.reference and digest != video_hash(args.reference):
            errors.append("Encoded video differs from reference")
        print(json.dumps({"duration": data.get("format", {}).get("duration"), "streams": [{k:s.get(k) for k in ("codec_type", "codec_name", "width", "height", "r_frame_rate", "nb_frames", "sample_rate", "channels", "duration") if k in s} for s in data["streams"]], "video_hash": digest, "errors": errors}, ensure_ascii=False, indent=2))
        return 1 if errors else 0
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        print(f"Verification failed: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
