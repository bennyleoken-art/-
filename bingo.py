"""スマブラSP チームビンゴ生成モジュール.

5x5 のキャラ表(ビンゴカード)を PNG 画像として生成する。
"""

from __future__ import annotations

import io
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

# スマブラSP ファイター一覧(番号スキン違いは除く / Echo・DLC込み)
FIGHTERS: list[str] = [
    "マリオ", "ドンキーコング", "リンク", "サムス", "ダークサムス",
    "ヨッシー", "カービィ", "フォックス", "ピカチュウ", "ルイージ",
    "ネス", "キャプテン・ファルコン", "プリン", "ピーチ", "デイジー",
    "クッパ", "アイスクライマー", "シーク", "ゼルダ", "ドクターマリオ",
    "ピチュー", "ファルコ", "マルス", "ルキナ", "こどもリンク",
    "ガノンドロフ", "ミュウツー", "ロイ", "クロム", "Mr.ゲーム&ウォッチ",
    "メタナイト", "ピット", "ブラックピット", "ゼロスーツサムス", "ワリオ",
    "スネーク", "アイク", "ポケモントレーナー", "ディディーコング", "リュカ",
    "ソニック", "デデデ", "ピクミン&オリマー", "ルカリオ", "ロボット",
    "トゥーンリンク", "ウルフ", "むらびと", "ロックマン", "WiiFitトレーナー",
    "ロゼッタ&チコ", "リトル・マック", "ゲッコウガ", "パルテナ", "パックマン",
    "ルフレ", "シュルク", "クッパJr.", "ダックハント", "リュウ",
    "ケン", "クラウド", "カムイ", "ベヨネッタ", "インクリング",
    "リドリー", "シモン", "リヒター", "キングクルール", "しずえ",
    "ガオガエン", "パックンフラワー", "ジョーカー", "勇者", "バンジョー&カズーイ",
    "テリー", "ベレト/ベレス", "ミェンミェン", "スティーブ", "セフィロス",
    "ホムラ/ヒカリ", "カズヤ", "ソラ", "格闘Mii", "剣術Mii", "射撃Mii",
]

# --- レイアウト定数 -----------------------------------------------------------
GRID = 5
CELL = 200          # 1マスの一辺(px)
PAD = 24            # 外周余白
HEADER = 96         # タイトル帯の高さ
GAP = 6             # マス同士の隙間
BG = (24, 26, 32)
CELL_BG = (44, 48, 58)
FREE_BG = (120, 70, 60)
LINE = (90, 96, 110)
TEXT = (235, 238, 245)
TITLE = (255, 214, 92)

# Windows / Mac / Linux で見つかりそうな日本語フォントを順に探す
_FONT_CANDIDATES = [
    r"C:\Windows\Fonts\meiryo.ttc",
    r"C:\Windows\Fonts\YuGothM.ttc",
    r"C:\Windows\Fonts\msgothic.ttc",
    "/System/Library/Fonts/ヒラギノ角ゴシック W6.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/fonts-japanese-gothic.ttf",
]


def _load_font(size: int) -> ImageFont.FreeTypeFont:
    for path in _FONT_CANDIDATES:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    # 最後の手段(日本語は豆腐になる可能性あり)
    return ImageFont.load_default()


def _fit_text(draw: ImageDraw.ImageDraw, text: str, max_w: int,
              base_size: int) -> ImageFont.FreeTypeFont:
    """マス幅に収まるまでフォントサイズを段階的に下げる。"""
    size = base_size
    while size > 12:
        font = _load_font(size)
        if draw.textlength(text, font=font) <= max_w:
            return font
        size -= 2
    return _load_font(12)


def _wrap(text: str, draw: ImageDraw.ImageDraw,
          font: ImageFont.FreeTypeFont, max_w: int) -> list[str]:
    """長い名前を max_w に収まるよう折り返す。"""
    lines: list[str] = []
    cur = ""
    for ch in text:
        if draw.textlength(cur + ch, font=font) <= max_w:
            cur += ch
        else:
            lines.append(cur)
            cur = ch
    if cur:
        lines.append(cur)
    return lines[:3]  # 最大3行


def pick_fighters(free_center: bool = True) -> list[str]:
    """ビンゴ用に25(またはFREE込みで24)体を抽選する。"""
    need = 24 if free_center else 25
    return random.sample(FIGHTERS, need)


def render_card(title: str = "スマブラSP チームビンゴ",
                free_center: bool = True) -> bytes:
    """5x5 ビンゴカードを描画して PNG バイト列を返す。"""
    picks = pick_fighters(free_center)

    width = PAD * 2 + GRID * CELL + (GRID - 1) * GAP
    height = PAD * 2 + HEADER + GRID * CELL + (GRID - 1) * GAP

    img = Image.new("RGB", (width, height), BG)
    draw = ImageDraw.Draw(img)

    # タイトル帯
    title_font = _fit_text(draw, title, width - PAD * 2, 48)
    tw = draw.textlength(title, font=title_font)
    draw.text(((width - tw) / 2, PAD + 12), title, font=title_font, fill=TITLE)

    idx = 0
    for row in range(GRID):
        for col in range(GRID):
            x0 = PAD + col * (CELL + GAP)
            y0 = PAD + HEADER + row * (CELL + GAP)
            x1, y1 = x0 + CELL, y0 + CELL

            is_free = free_center and row == 2 and col == 2
            draw.rounded_rectangle(
                [x0, y0, x1, y1], radius=14,
                fill=FREE_BG if is_free else CELL_BG, outline=LINE, width=2)

            name = "FREE" if is_free else picks[idx]
            if not is_free:
                idx += 1

            font = _fit_text(draw, name, CELL - 20, 34)
            lines = _wrap(name, draw, font, CELL - 20)
            line_h = (font.getbbox("あ")[3] - font.getbbox("あ")[1]) + 6
            total_h = line_h * len(lines)
            ty = y0 + (CELL - total_h) / 2
            for line in lines:
                lw = draw.textlength(line, font=font)
                draw.text((x0 + (CELL - lw) / 2, ty), line, font=font, fill=TEXT)
                ty += line_h

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


if __name__ == "__main__":
    # 単体テスト: card.png を吐く
    data = render_card()
    Path("card.png").write_bytes(data)
    print("wrote card.png", len(data), "bytes")
