"""立ち絵の PSD から、口（開・閉）と目（開・閉）の組み合わせの PNG を portraits/ に書き出す。

使い方: uv run python portraits.py
PSD は EXPLAINER_VIDEO_ASSETS（既定 ~/.local/share/explainer-video/assets）の下に、zip を展開したままの形で置く。
素材は再配布できないので、作業ディレクトリや git リポジトリには置かない。
"""

import os
from itertools import product
from pathlib import Path

from PIL import Image
from psd_tools import PSDImage

ASSETS = Path(os.environ.get("EXPLAINER_VIDEO_ASSETS", Path.home() / ".local/share/explainer-video/assets"))
OUT_DIR = Path(__file__).parent / "portraits"

# 各キャラクターの PSD と、`!` グループごとに表示する子レイヤーの名前。
# パスはグループ名を "/" でつないだもの。
CHARACTERS = {
    "zunda": {
        "psd": "ずんだもん立ち絵素材2.3/ずんだもん立ち絵素材2.3.psd",
        "base": {"!眉": "*普通眉"},
        "mirror": True,  # 元の絵は左を向いている。画面左に置いて中央を向かせる
        "mouth": {"open": {"!口": "*ほあ"}, "closed": {"!口": "*むふ"}},
        "eyes": {"open": {"!目": "*目セット"}, "closed": {"!目": "*UU"}},
    },
    "metan": {
        "psd": "四国めたん立ち絵素材2.1/四国めたん立ち絵素材2.1.psd",
        "base": {"*白ロリ服/!左腕": "*普通"},
        "mouth": {"open": {"!口": "*わあー"}, "closed": {"!口": "*ほほえみ"}},
        "eyes": {"open": {"!目": "*目セット"}, "closed": {"!目": "*目閉じ"}},
    },
}


def find_group(psd, path):
    node = psd
    for name in path.split("/"):
        node = next(child for child in node if child.name == name)
    return node


def select(psd, choices):
    """`!` グループ path の子のうち、choices[path] だけを表示にする。psd を書き換える。"""
    for path, child_name in choices.items():
        group = find_group(psd, path)
        names = [child.name for child in group]
        if child_name not in names:
            raise KeyError(f"{path} has no {child_name}: {names}")
        for child in group:
            child.visible = child.name == child_name


def write_portraits():
    OUT_DIR.mkdir(exist_ok=True)
    for key, spec in CHARACTERS.items():
        psd = PSDImage.open(ASSETS / spec["psd"])
        select(psd, spec["base"])
        for (mouth, m_choice), (eyes, e_choice) in product(spec["mouth"].items(), spec["eyes"].items()):
            select(psd, m_choice | e_choice)
            image = psd.composite(force=True)
            if spec.get("mirror"):
                image = image.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
            image.save(OUT_DIR / f"{key}_{mouth}_{eyes}.png")
            print(f"wrote {key}_{mouth}_{eyes}.png")


if __name__ == "__main__":
    write_portraits()
