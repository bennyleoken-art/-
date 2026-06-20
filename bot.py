"""「びん」に反応してスマブラSPチームビンゴ画像を貼る Discord Bot.

使い方は README.md を参照。トークンは環境変数 DISCORD_TOKEN か .env で渡す。
"""

from __future__ import annotations

import io
import os

import discord

from bingo import render_card

# 反応させるトリガー語(部分一致)。必要なら増やす。
TRIGGERS = ("びん",)

# 連投防止: 同一チャンネルで COOLDOWN 秒は再生成しない
COOLDOWN = 10.0

intents = discord.Intents.default()
intents.message_content = True  # ※開発者ポータルで Message Content Intent を ON にすること

client = discord.Client(intents=intents)
_last_fire: dict[int, float] = {}


def _load_token() -> str:
    token = os.environ.get("DISCORD_TOKEN")
    if token:
        return token
    # .env を簡易パース(python-dotenv が無くても動くように)
    try:
        with open(".env", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line.startswith("DISCORD_TOKEN="):
                    return line.split("=", 1)[1].strip().strip('"').strip("'")
    except FileNotFoundError:
        pass
    raise SystemExit(
        "DISCORD_TOKEN が見つからん。環境変数か .env に設定してくれ。")


@client.event
async def on_ready() -> None:
    print(f"ログイン完了: {client.user} / 監視ワード={TRIGGERS}")


@client.event
async def on_message(message: discord.Message) -> None:
    if message.author.bot:
        return  # Bot 自身や他 Bot は無視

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


if __name__ == "__main__":
    client.run(_load_token())
