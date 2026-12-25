"""台本の全セリフを VOICEVOX で合成し、voice/<id>.wav と voice/timeline.json を書き出す。

timeline.json には、セリフごとに長さ（duration）、口を開けている区間（mouth）、印 `|` を言う時刻（marks）を秒で入れる。

使い方:
  uv run python voice.py          合成する。入力（話者・読み・印・パラメータ）が前回と同じセリフは合成し直さない
  uv run python voice.py --kana   合成せずに、全セリフを VOICEVOX がどう読むかをカナで出す
VOICEVOX エンジン（既定 http://127.0.0.1:50021、環境変数 VOICEVOX_URL で変更）が起動している必要がある。
"""

import hashlib
import json
import os
import re
import sys
import urllib.parse
import urllib.request
import wave
from pathlib import Path

from dialog import LINES, MARK, SPEAKERS, Line

ENGINE = os.environ.get("VOICEVOX_URL", "http://127.0.0.1:50021")
OUT_DIR = Path(__file__).parent / "voice"
QUERY_OVERRIDES = {"speedScale": 1.1, "prePhonemeLength": 0.05, "postPhonemeLength": 0.1}
# VOICEVOX が誤読する語の読み。全セリフ（yomi があれば yomi）に当てる。動画ごとに誤読が見つかったら足す
READINGS = [
    (re.compile(r"値"), "あたい"),
    (re.compile(r"(?<![A-Za-z])i(?![A-Za-z])"), "アイ"),
    (re.compile(r"(?<![A-Za-z])j(?![A-Za-z])"), "ジェイ"),
    # 字幕のための空白と鉤括弧は、VOICEVOX が読点と同じ間を入れて発話が途切れる
    (re.compile(r"[ 「」]"), ""),
    (re.compile(re.escape(MARK)), ""),
]


def tts_text(text: str) -> str:
    for pattern, reading in READINGS:
        text = pattern.sub(reading, text)
    return text


def input_key(line: Line) -> str:
    payload = json.dumps(
        [SPEAKERS[line.speaker]["style_id"], line.speech_text, tts_text(line.speech_text), QUERY_OVERRIDES],
        ensure_ascii=False,
    )
    return hashlib.sha256(payload.encode()).hexdigest()[:16]


def wav_duration(path: Path) -> float:
    with wave.open(str(path)) as w:
        return w.getnframes() / w.getframerate()


def post(path: str, params: dict, body: bytes | None = None) -> bytes:
    url = f"{ENGINE}{path}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, data=body or b"", method="POST")
    req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req) as res:
        return res.read()


def audio_query(text: str, style_id: int) -> dict:
    return json.loads(post("/audio_query", {"text": tts_text(text), "speaker": style_id}))


def count_moras(query: dict) -> int:
    """ポーズを除いたモーラの数。"""
    return sum(len(phrase["moras"]) for phrase in query["accent_phrases"])


def synthesize(line: Line) -> tuple[bytes, dict, list[int]]:
    """合成した wav、合成に使った audio_query、各印より前にあるモーラの数を返す。"""
    style_id = SPEAKERS[line.speaker]["style_id"]
    query = audio_query(line.speech_text, style_id)
    query.update(QUERY_OVERRIDES)
    parts = line.speech_text.split(MARK)
    mark_moras = [count_moras(audio_query("".join(parts[:k]), style_id)) for k in range(1, len(parts))]
    audio = post("/synthesis", {"speaker": style_id}, json.dumps(query).encode())
    return audio, query, mark_moras


def mora_spans(query: dict) -> tuple[list[dict], float]:
    """audio_query の各モーラの区間と、全体の長さを返す。

    各モーラは start（子音の始まり）、vowel_start、end、is_open（口を開けるか）、is_pause を持つ。
    時刻は speedScale を当てる前の秒。母音（無声化した母音・促音・撥音を除く）の間だけ口を開ける。
    """
    spans, t = [], query["prePhonemeLength"]
    for phrase in query["accent_phrases"]:
        moras = [(m, False) for m in phrase["moras"]]
        if phrase.get("pause_mora"):
            moras.append((phrase["pause_mora"], True))
        for mora, is_pause in moras:
            start = t
            t += mora["consonant_length"] or 0
            vowel_start = t
            t += mora["vowel_length"]
            spans.append({
                "start": start,
                "vowel_start": vowel_start,
                "end": t,
                "is_open": not is_pause and mora["vowel"] in "aiueo",
                "is_pause": is_pause,
            })
    return spans, t + query["postPhonemeLength"]


def mouth_intervals(query: dict, duration: float, min_gap: float = 0.06) -> list[list[float]]:
    """口を開けている区間 [開始, 終了] の秒（wav の先頭が 0）の一覧。

    音素の長さの合計を wav の実際の長さ duration に合わせて伸縮する。
    min_gap 秒より短い閉じは、口がちらつくのでつなげる。
    """
    spans, total = mora_spans(query)
    scale = duration / total
    merged: list[list[float]] = []
    for span in spans:
        if not span["is_open"]:
            continue
        start, end = span["vowel_start"] * scale, span["end"] * scale
        if merged and start - merged[-1][1] < min_gap:
            merged[-1][1] = end
        else:
            merged.append([start, end])
    return [[round(a, 3), round(b, 3)] for a, b in merged]


def mark_times(query: dict, mark_moras: list[int], duration: float) -> list[float]:
    """各印の直後のモーラを言い始める秒（wav の先頭が 0）。

    mark_moras[k] は k 番目の印より前のモーラの数。印より前だけを読ませた数なので、
    全文の読みと食い違うと 1〜2 モーラずれることがある。
    """
    spans, total = mora_spans(query)
    scale = duration / total
    moras = [span for span in spans if not span["is_pause"]]
    return [round(moras[min(n, len(moras) - 1)]["start"] * scale, 3) for n in mark_moras]


def write_voice_files() -> None:
    OUT_DIR.mkdir(exist_ok=True)
    keys_path = OUT_DIR / "keys.json"
    old_keys = json.loads(keys_path.read_text()) if keys_path.exists() else {}
    keys, timeline = {}, {}
    for line in LINES:
        wav = OUT_DIR / f"{line.id}.wav"
        query_path = OUT_DIR / f"{line.id}.query.json"
        marks_path = OUT_DIR / f"{line.id}.marks.json"
        key = input_key(line)
        outputs = (wav, query_path, marks_path)
        if old_keys.get(line.id) != key or not all(p.exists() for p in outputs):
            audio, query, mark_moras = synthesize(line)
            # 一時ファイルに書いてから置き換え、途中で失敗しても壊れた wav を残さない。
            # keys.json は最後に書くので、途中で止まったセリフは次の実行で合成し直す
            tmp = wav.with_suffix(".wav.tmp")
            tmp.write_bytes(audio)
            tmp.replace(wav)
            query_path.write_text(json.dumps(query, ensure_ascii=False))
            marks_path.write_text(json.dumps(mark_moras))
            print(f"synthesized {line.id}")
        keys[line.id] = key
        duration = wav_duration(wav)
        query = json.loads(query_path.read_text())
        timeline[line.id] = {
            "duration": round(duration, 3),
            "mouth": mouth_intervals(query, duration),
            "marks": mark_times(query, json.loads(marks_path.read_text()), duration),
        }
    (OUT_DIR / "timeline.json").write_text(json.dumps(timeline))
    keys_path.write_text(json.dumps(keys, indent=1))
    total = sum(entry["duration"] for entry in timeline.values())
    print(f"{len(LINES)} lines, total {total:.1f}s of speech")


def print_kana() -> None:
    for line in LINES:
        query = audio_query(line.speech_text, SPEAKERS[line.speaker]["style_id"])
        print(f"{line.id:20} {query['kana']}")


if __name__ == "__main__":
    if "--kana" in sys.argv[1:]:
        print_kana()
    else:
        write_voice_files()
