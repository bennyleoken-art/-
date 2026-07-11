"""PC 遠隔操作モジュール(マウス / キーボード / 画面キャプチャ).

Discord Bot から呼ばれて、Bot を動かしている「そのPC」を操作する。
実際の入力・画面取得は pyautogui に委譲する。GUI の無い環境(CI やこの開発
コンテナ等)でも import だけは通るよう、pyautogui は使う直前に遅延 import する。

想定用途は「自分が所有・管理する自分のPCを、自分だけが遠隔操作する」こと。
呼び出し側(bot.py)でオーナー認証を必ず通すこと。
"""

from __future__ import annotations

import io
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFont

# pyautogui のフェイルセーフ(左上へマウス移動で例外中断)。
# 遠隔操作では意図的に画面端へ動かすことがあり誤発火するので無効化する。
_FAILSAFE = False


class RemoteError(RuntimeError):
    """遠隔操作が実行できない場合に投げる(GUI 無し・ライブラリ未導入など)。"""


@lru_cache(maxsize=1)
def _gui():
    """pyautogui を遅延 import して返す。失敗したら RemoteError。"""
    try:
        import pyautogui  # noqa: PLC0415 (遅延 import は意図的)
    except Exception as exc:  # ImportError / 実行環境にディスプレイ無し等
        raise RemoteError(
            "PC 操作ライブラリ(pyautogui)が使えん。"
            "`pip install -r requirements.txt` 済みか、GUI のある環境で動かして"
            "いるか確認してくれ。"
        ) from exc
    pyautogui.FAILSAFE = _FAILSAFE
    # 各操作の後の待ち時間。0 だと取りこぼす環境があるので少しだけ入れる。
    pyautogui.PAUSE = 0.02
    return pyautogui


def screen_size() -> tuple[int, int]:
    """メインディスプレイの (幅, 高さ) を px で返す。"""
    size = _gui().size()
    return int(size.width), int(size.height)


# --- 画面キャプチャ -----------------------------------------------------------

_GRID_STEP = 100          # 目盛りの間隔(px)
_GRID_LINE = (255, 80, 80, 90)
_GRID_LABEL = (255, 255, 0, 220)
_MAX_SIDE = 1600          # Discord 向けに長辺をこのサイズまで縮小


@lru_cache(maxsize=1)
def _grid_font() -> ImageFont.ImageFont:
    for path in (
        r"C:\Windows\Fonts\consola.ttf",
        r"C:\Windows\Fonts\arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ):
        try:
            return ImageFont.truetype(path, 16)
        except OSError:
            continue
    return ImageFont.load_default()


def capture(grid: bool = True) -> bytes:
    """画面を撮って PNG バイト列を返す。

    grid=True のとき、100px ごとに座標目盛りを重ねる。Discord 上の画像を見て
    「どこを click すればいいか」を人が読み取れるようにするための補助。
    目盛りは *実解像度基準* の座標(縮小前の値)で振るので、そのまま move/click
    に渡せる。
    """
    shot = _gui().screenshot()            # PIL.Image (実解像度)
    img = shot.convert("RGB")
    full_w, full_h = img.size

    if grid:
        img = _draw_grid(img)

    # Discord 送信のため長辺を縮小(座標目盛りが乗っているので値は読み取れる)
    scale = min(1.0, _MAX_SIDE / max(full_w, full_h))
    if scale < 1.0:
        img = img.resize(
            (max(1, int(full_w * scale)), max(1, int(full_h * scale))),
            Image.LANCZOS,
        )

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _draw_grid(img: Image.Image) -> Image.Image:
    w, h = img.size
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    font = _grid_font()

    for x in range(_GRID_STEP, w, _GRID_STEP):
        d.line([(x, 0), (x, h)], fill=_GRID_LINE, width=1)
        d.text((x + 2, 2), str(x), fill=_GRID_LABEL, font=font)
    for y in range(_GRID_STEP, h, _GRID_STEP):
        d.line([(0, y), (w, y)], fill=_GRID_LINE, width=1)
        d.text((2, y + 2), str(y), fill=_GRID_LABEL, font=font)

    return Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")


# --- 入力操作 -----------------------------------------------------------------

def _clamp(x: int, y: int) -> tuple[int, int]:
    w, h = screen_size()
    return max(0, min(x, w - 1)), max(0, min(y, h - 1))


def move(x: int, y: int) -> None:
    x, y = _clamp(x, y)
    _gui().moveTo(x, y)


def click(x: int, y: int, button: str = "left", clicks: int = 1) -> None:
    if button not in ("left", "right", "middle"):
        raise RemoteError(f"ボタン指定が変: {button!r} (left/right/middle)")
    x, y = _clamp(x, y)
    _gui().click(x=x, y=y, button=button, clicks=clicks)


def drag(x1: int, y1: int, x2: int, y2: int, button: str = "left") -> None:
    g = _gui()
    x1, y1 = _clamp(x1, y1)
    x2, y2 = _clamp(x2, y2)
    g.moveTo(x1, y1)
    g.dragTo(x2, y2, duration=0.25, button=button)


def scroll(amount: int) -> None:
    """正で上スクロール、負で下スクロール。"""
    _gui().scroll(amount)


def type_text(text: str) -> None:
    """文字列を今フォーカスがある場所へタイプする。"""
    _gui().write(text, interval=0.01)


# よく使うキー別名(Discord からの入力を pyautogui のキー名へ寄せる)
_KEY_ALIAS = {
    "win": "winleft", "windows": "winleft", "cmd": "winleft",
    "esc": "escape", "return": "enter", "del": "delete",
    "ctrl": "ctrl", "control": "ctrl", "opt": "alt", "option": "alt",
    "pgup": "pageup", "pgdn": "pagedown", "ins": "insert",
    "space": "space", "spc": "space",
}


def _norm_key(name: str) -> str:
    return _KEY_ALIAS.get(name.lower(), name.lower())


def hotkey(combo: str) -> None:
    """"ctrl+c" や "win+d" のような組み合わせを押す。単キーもここで可。"""
    keys = [_norm_key(k) for k in combo.replace(" ", "").split("+") if k]
    if not keys:
        raise RemoteError("キーが空。例: ctrl+c / enter / win+d")
    valid = set(_gui().KEYBOARD_KEYS)
    bad = [k for k in keys if k not in valid]
    if bad:
        raise RemoteError(f"知らんキー: {', '.join(bad)}")
    if len(keys) == 1:
        _gui().press(keys[0])
    else:
        _gui().hotkey(*keys)
