"""描画した mp4 から、サイズが小さく、先頭から読むだけで再生を始められる公開用の mp4 を作る。

使い方: uv run python finalize.py <元の mp4> <公開用の mp4>
"""

import sys
from pathlib import Path

import av

# CRF は値が小さいほど画質が高い。g はキーフレームの最大の間隔で、30fps の 10 秒に当たる。
X264_OPTIONS = {"crf": "20", "preset": "slow", "tune": "animation", "g": "300"}


def write_final(source: Path, dest: Path) -> None:
    """source の映像をエンコードし直し、音声はそのままコピーして dest に書く。dest があれば置き換える。

    映像は通すたびに劣化するので、source には描画した mp4 を渡す。途中で失敗すると、dest は変わらない。
    """
    if source.resolve() == dest.resolve():
        raise ValueError("元の mp4 と公開用の mp4 には、別のパスを指定してください")
    temp = dest.with_name(f"{dest.stem}_temp{dest.suffix}")
    try:
        with av.open(str(source)) as src, av.open(str(temp), "w", options={"movflags": "+faststart"}) as out:
            video, audio = src.streams.video[0], src.streams.audio[0]
            encoder = out.add_stream("libx264", rate=video.average_rate, options=X264_OPTIONS)
            context = encoder.codec_context
            context.width, context.height = video.codec_context.width, video.codec_context.height
            context.pix_fmt, context.time_base = video.codec_context.pix_fmt, video.time_base
            # 既定のスライス分割は、1 枚を分けて圧縮するのでサイズが増える。
            context.thread_type = "FRAME"
            audio_out = out.add_stream_from_template(audio)

            packets = []
            for packet in src.demux(video, audio):
                if packet.stream is video:
                    for frame in packet.decode():
                        # Manim はアニメーションごとにキーフレームを入れる。種類を引き継がず、エンコーダーに選ばせる。
                        frame.pict_type = 0
                        packets += encoder.encode(frame)
                elif packet.dts is not None:
                    packet.stream = audio_out
                    packets.append(packet)
            packets += encoder.encode(None)
            # 映像と音声を時刻順に書かないと、先頭の音声がファイルの後ろに残り、再生が始まるまでの読み込みが増える。
            for packet in sorted(packets, key=lambda p: p.dts * p.time_base):
                out.mux(packet)
        temp.replace(dest)
    finally:
        temp.unlink(missing_ok=True)


if __name__ == "__main__":
    write_final(Path(sys.argv[1]), Path(sys.argv[2]))
