"""「びん」に反応してビンゴ画像を貼り、さらにオーナーだけが使える PC 遠隔操作
コマンドを備えた Discord Bot.

- ビンゴ機能: 誰でも。メッセージに「びん」が含まれると 5x5 カードを貼る。
- 遠隔操作: OWNER_IDS に登録した自分だけ。`!pc ...` コマンドで、この Bot を
  動かしている PC のマウス / キーボード / 画面を Discord から操作する。

トークンは環境変数 DISCORD_TOKEN か .env で、操作を許すユーザーは OWNER_IDS で
渡す。詳しくは README.md を参照。
"""

from __future__ import annotations

import asyncio
import io
import os

import discord

import remote
from bingo import render_card

# --- ビンゴ設定 ---------------------------------------------------------------
TRIGGERS = ("びん",)          # 反応させるトリガー語(部分一致)
COOLDOWN = 10.0               # 同一チャンネルでの連投防止(秒)

# --- 遠隔操作設定 -------------------------------------------------------------
PREFIX = "!pc"                # 遠隔操作コマンドの接頭辞
LIVE_MIN_INTERVAL = 1.0       # ライブ画面の最短更新間隔(秒)

intents = discord.Intents.default()
intents.message_content = True  # ※開発者ポータルで Message Content Intent を ON にすること

client = discord.Client(intents=intents)
_last_fire: dict[int, float] = {}
# チャンネルごとに動いているライブ画面タスク
_live_tasks: dict[int, asyncio.Task] = {}


def _load_token() -> str:
    token = os.environ.get("DISCORD_TOKEN")
    if token:
        return token
    val = _read_env("DISCORD_TOKEN")
    if val:
        return val
    raise SystemExit(
        "DISCORD_TOKEN が見つからん。環境変数か .env に設定してくれ。")


def _read_env(key: str) -> str | None:
    """python-dotenv が無くても .env から 1 行読むだけの簡易パーサ。"""
    try:
        with open(".env", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line.startswith(f"{key}="):
                    return line.split("=", 1)[1].strip().strip('"').strip("'")
    except FileNotFoundError:
        pass
    return None


def _load_owner_ids() -> frozenset[int]:
    """遠隔操作を許可する Discord ユーザー ID の集合。"""
    raw = os.environ.get("OWNER_IDS") or _read_env("OWNER_IDS") or ""
    ids: set[int] = set()
    for part in raw.replace(",", " ").split():
        try:
            ids.add(int(part))
        except ValueError:
            continue
    return frozenset(ids)


OWNER_IDS = _load_owner_ids()

_HELP = (
    "**PC 遠隔操作コマンド**(オーナー専用)\n"
    "```\n"
    "!pc shot            画面を撮って貼る(座標目盛り付き)\n"
    "!pc size            画面の解像度を表示\n"
    "!pc move X Y        マウスを (X,Y) へ移動\n"
    "!pc click X Y [b]   (X,Y) をクリック  b=left/right/double\n"
    "!pc drag X1 Y1 X2 Y2  ドラッグ\n"
    "!pc scroll N        スクロール(正=上 / 負=下)\n"
    "!pc type ...文字...  今フォーカスがある所へ入力\n"
    "!pc key ctrl+c      キー / ショートカット送信(例 enter, win+d)\n"
    "!pc live [秒]       画面を一定間隔で更新表示(既定2秒)\n"
    "!pc stop            ライブ表示を止める\n"
    "!pc whoami          自分の Discord ユーザー ID を表示(設定用)\n"
    "!pc help            このヘルプ\n"
    "```\n"
    "座標は画像の赤い目盛り(100px ごと)を読んで指定する。"
)


@client.event
async def on_ready() -> None:
    owners = ", ".join(map(str, sorted(OWNER_IDS))) or "(未設定)"
    print(f"ログイン完了: {client.user} / 監視ワード={TRIGGERS} / オーナー={owners}")


@client.event
async def on_message(message: discord.Message) -> None:
    if message.author.bot:
        return  # Bot 自身や他 Bot は無視

    # --- 遠隔操作コマンド ---
    if message.content.strip().startswith(PREFIX):
        await _handle_remote(message)
        return

    # --- ビンゴ ---
    if not any(t in message.content for t in TRIGGERS):
        return

    now = message.created_at.timestamp()
    last = _last_fire.get(message.channel.id, 0.0)
    if now - last < COOLDOWN:
        return
    _last_fire[message.channel.id] = now

    png = render_card()
    file = discord.File(io.BytesIO(png), filename="bingo.png")
    await message.channel.send(
        content="🎲 スマブラSP チームビンゴ生成したで！", file=file)


# --- 遠隔操作の実装 -----------------------------------------------------------

async def _handle_remote(message: discord.Message) -> None:
    # whoami はオーナー認証の前に処理する。OWNER_IDS を設定するには自分の
    # ユーザー ID が必要で、それを Bot 自身から知れるようにするため
    # (PC 操作は一切しないので未登録でも安全に許可する)。
    parts0 = message.content.strip().split()
    if len(parts0) > 1 and parts0[1].lower() in ("whoami", "id"):
        await _send_whoami(message)
        return

    # オーナー認証: 登録された自分以外は一切実行させない
    if not OWNER_IDS:
        await message.channel.send(
            "OWNER_IDS が未設定やから遠隔操作は無効。README を見て自分の"
            "ユーザー ID を設定してくれ。")
        return
    if message.author.id not in OWNER_IDS:
        await message.channel.send("⛔ 遠隔操作はオーナー専用や。")
        return

    parts = message.content.strip().split()
    args = parts[1:]  # PREFIX を除いた残り
    cmd = args[0].lower() if args else "help"

    try:
        if cmd == "help":
            await message.channel.send(_HELP)
        elif cmd == "size":
            w, h = remote.screen_size()
            await message.channel.send(f"🖥️ 解像度: {w} x {h}")
        elif cmd == "shot":
            await _send_shot(message.channel)
        elif cmd == "move":
            x, y = _xy(args, 1)
            remote.move(x, y)
            await _send_shot(message.channel, note=f"➡️ move ({x},{y})")
        elif cmd == "click":
            x, y = _xy(args, 1)
            button, clicks = _click_mode(args[3] if len(args) > 3 else "left")
            remote.click(x, y, button=button, clicks=clicks)
            await _send_shot(message.channel, note=f"🖱️ click ({x},{y})")
        elif cmd == "drag":
            x1, y1 = _xy(args, 1)
            x2, y2 = _xy(args, 3)
            remote.drag(x1, y1, x2, y2)
            await _send_shot(message.channel,
                             note=f"↔️ drag ({x1},{y1})→({x2},{y2})")
        elif cmd == "scroll":
            n = _int(args, 1, "スクロール量")
            remote.scroll(n)
            await _send_shot(message.channel, note=f"🖱️ scroll {n}")
        elif cmd == "type":
            text = message.content.split(None, 2)[2] if len(parts) > 2 else ""
            if not text:
                raise remote.RemoteError("入力する文字が無い。例: !pc type hello")
            remote.type_text(text)
            await _send_shot(message.channel, note="⌨️ typed")
        elif cmd == "key":
            if len(args) < 2:
                raise remote.RemoteError("キー指定が無い。例: !pc key ctrl+c")
            remote.hotkey(args[1])
            await _send_shot(message.channel, note=f"⌨️ key {args[1]}")
        elif cmd == "live":
            interval = float(args[1]) if len(args) > 1 else 2.0
            await _start_live(message.channel, interval)
        elif cmd == "stop":
            await _stop_live(message.channel)
        else:
            await message.channel.send(
                f"知らんコマンド: `{cmd}`\n{_HELP}")
    except remote.RemoteError as exc:
        await message.channel.send(f"⚠️ {exc}")
    except (ValueError, IndexError) as exc:
        await message.channel.send(f"⚠️ 引数がおかしい: {exc}\n`!pc help` 参照")


async def _send_whoami(message: discord.Message) -> None:
    """呼び出した本人の Discord ユーザー ID を返す。OWNER_IDS 設定の補助。"""
    uid = message.author.id
    if uid in OWNER_IDS:
        state = "✅ 既にオーナー登録済み。そのまま `!pc` が使える。"
    elif not OWNER_IDS:
        state = ("まだ OWNER_IDS は未設定。`.env` に "
                 f"`OWNER_IDS={uid}` を書いて Bot を再起動すれば有効化できる。")
    else:
        state = ("この ID はオーナー未登録。自分の PC で使うなら `.env` の "
                 f"`OWNER_IDS` にこの ID を足して Bot を再起動する。")
    await message.channel.send(
        f"🪪 あなたの Discord ユーザー ID: `{uid}`\n{state}")


def _xy(args: list[str], i: int) -> tuple[int, int]:
    return int(args[i]), int(args[i + 1])


def _int(args: list[str], i: int, name: str) -> int:
    try:
        return int(args[i])
    except (IndexError, ValueError):
        raise ValueError(f"{name}を整数で指定してくれ") from None


def _click_mode(token: str) -> tuple[str, int]:
    token = token.lower()
    if token in ("double", "dbl", "2"):
        return "left", 2
    if token in ("right", "r"):
        return "right", 1
    if token in ("middle", "m"):
        return "middle", 1
    return "left", 1


async def _send_shot(channel: discord.abc.Messageable, note: str = "") -> None:
    """スクショを撮って貼る。撮影自体は別スレッドで(GUI 処理はブロッキング)。"""
    png = await asyncio.to_thread(remote.capture, True)
    file = discord.File(io.BytesIO(png), filename="screen.png")
    await channel.send(content=note or None, file=file)


async def _start_live(channel: discord.abc.Messageable, interval: float) -> None:
    interval = max(LIVE_MIN_INTERVAL, interval)
    cid = getattr(channel, "id", 0)
    await _stop_live(channel, quiet=True)

    png = await asyncio.to_thread(remote.capture, True)
    msg = await channel.send(
        content=f"🔴 ライブ画面(約{interval:g}秒ごと更新) / 止めるなら `!pc stop`",
        file=discord.File(io.BytesIO(png), filename="live.png"))

    async def _loop() -> None:
        try:
            while True:
                await asyncio.sleep(interval)
                png = await asyncio.to_thread(remote.capture, True)
                await msg.edit(attachments=[
                    discord.File(io.BytesIO(png), filename="live.png")])
        except asyncio.CancelledError:
            raise
        except Exception as exc:  # 画面取得失敗などで暴走させない
            await channel.send(f"⚠️ ライブ画面を停止した: {exc}")

    _live_tasks[cid] = asyncio.create_task(_loop())


async def _stop_live(channel: discord.abc.Messageable, quiet: bool = False) -> None:
    cid = getattr(channel, "id", 0)
    task = _live_tasks.pop(cid, None)
    if task:
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass
        if not quiet:
            await channel.send("⏹️ ライブ画面を止めた。")
    elif not quiet:
        await channel.send("ライブ画面は動いてないで。")


if __name__ == "__main__":
    client.run(_load_token())
