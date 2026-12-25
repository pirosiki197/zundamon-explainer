"""描画した動画から、セリフごとに開始直後・中間・終了直前のフレームを横に並べた確認用の画像を作る。

使い方: uv run python check_frames.py <シーン名> <mp4 のパス>
frames/<シーン名>_lines.json（NarratedScene が描画の最後に書き出す）が必要。
frames/<シーン名>_check_NN.png に、1 行 1 セリフで ROWS 行ずつ書き出す。
"""

import json
import sys
from pathlib import Path

import av
from PIL import Image, ImageDraw

HERE = Path(__file__).parent
ROWS = 6
SCALE = 1 / 3


def sample_times(starts: dict[str, float], video_end: float) -> list[tuple[str, list[float]]]:
    """各セリフについて、次のセリフが始まるまでの区間から 3 つの時刻を選ぶ。"""
    ordered = sorted(starts.items(), key=lambda item: item[1])
    rows = []
    for k, (line_id, start) in enumerate(ordered):
        end = ordered[k + 1][1] if k + 1 < len(ordered) else video_end
        rows.append((line_id, [start + 0.3, (start + end) / 2, max(start, end - 0.15)]))
    return rows


def grab_frames(video: Path, times: list[float]) -> dict[float, Image.Image]:
    wanted = sorted(set(times))
    frames, k = {}, 0
    with av.open(str(video)) as container:
        for frame in container.decode(container.streams.video[0]):
            while k < len(wanted) and frame.time >= wanted[k] - 1e-6:
                frames[wanted[k]] = frame.to_image()
                k += 1
            if k == len(wanted):
                break
    return frames


def video_duration(video: Path) -> float:
    with av.open(str(video)) as container:
        stream = container.streams.video[0]
        return float(stream.duration * stream.time_base)


def write_sheets(scene: str, video: Path) -> None:
    starts = json.loads((HERE / "frames" / f"{scene}_lines.json").read_text())
    rows = sample_times(starts, video_duration(video))
    frames = grab_frames(video, [t for _, ts in rows for t in ts])
    sample = next(iter(frames.values()))
    w, h = int(sample.width * SCALE), int(sample.height * SCALE)
    for n in range(0, len(rows), ROWS):
        chunk = rows[n : n + ROWS]
        sheet = Image.new("RGB", (w * 3, h * len(chunk)))
        for r, (line_id, ts) in enumerate(chunk):
            for c, t in enumerate(ts):
                image = frames.get(t, Image.new("RGB", (w, h))).resize((w, h))
                ImageDraw.Draw(image).text((4, 4), f"{line_id} {t:.1f}s", fill="yellow")
                sheet.paste(image, (c * w, r * h))
        out = HERE / "frames" / f"{scene}_check_{n // ROWS:02d}.png"
        sheet.save(out)
        print(out)


if __name__ == "__main__":
    write_sheets(sys.argv[1], Path(sys.argv[2]))
