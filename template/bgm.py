"""動画の長さに合わせた BGM の音声を作る。"""

import wave
from pathlib import Path

import av
import numpy as np

# VOICEVOX の声は話している間の RMS が約 -24 dBFS なので、BGM はそれより 14 dB 小さくする
LEVEL_DBFS = -38.0
FADE_IN_SECONDS = 1.0
FADE_OUT_SECONDS = 3.0
# 曲が動画より短いときに、曲の終わりと次の頭を重ねる長さ。長く重ねると、拍の合わない 2 か所が同時に鳴る
LOOP_CROSSFADE_SECONDS = 0.1
# 曲の前後にある、この音量より小さい部分は無音とみなして削る。残すと、繰り返すたびに曲が途切れる
SILENCE_DBFS = -60.0


def decode(path):
    """音声ファイルを、(サンプル数, チャンネル数) の float32 の配列とサンプリング周波数にする。"""
    with av.open(str(path)) as container:
        stream = container.streams.audio[0]
        resampler = av.AudioResampler(format="flt", layout="stereo", rate=stream.rate)
        chunks = [
            out.to_ndarray().reshape(-1, 2)
            for frame in container.decode(stream)
            for out in resampler.resample(frame)
        ]
        return np.concatenate(chunks), stream.rate


def trim_silence(samples):
    """前後の無音を削った配列。全体が無音なら空の配列。"""
    loud = np.flatnonzero(np.abs(samples).max(axis=1) > 10 ** (SILENCE_DBFS / 20))
    if len(loud) == 0:
        return samples[:0]
    return samples[loud[0] : loud[-1] + 1]


def fit_to_duration(samples, rate, duration):
    """曲を duration 秒にした配列。短ければ重ねながら繰り返し、音量をそろえて頭と終わりをフェードする。"""
    length = round(duration * rate)
    overlap = round(LOOP_CROSSFADE_SECONDS * rate)
    track = samples
    while len(track) < length:
        ramp = np.linspace(0, 1, overlap, dtype=np.float32)[:, None]
        joint = track[-overlap:] * (1 - ramp) + samples[:overlap] * ramp
        track = np.concatenate([track[:-overlap], joint, samples[overlap:]])
    track = track[:length]

    rms = np.sqrt(np.mean(track**2))
    track = track * (10 ** (LEVEL_DBFS / 20) / rms)

    fade_in = min(round(FADE_IN_SECONDS * rate), length)
    fade_out = min(round(FADE_OUT_SECONDS * rate), length)
    envelope = np.ones(length, dtype=np.float32)
    envelope[:fade_in] = np.linspace(0, 1, fade_in)
    envelope[length - fade_out :] = np.linspace(1, 0, fade_out)
    return track * envelope[:, None]


def write_bgm(source, duration, out):
    """source の曲を duration 秒に合わせ、16 bit の wav として out に書き出す。"""
    samples, rate = decode(source)
    track = fit_to_duration(trim_silence(samples), rate, duration)
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes((np.clip(track, -1, 1) * 32767).astype(np.int16).tobytes())
    return out
