# スマブラSP チームビンゴ Bot

Discord のチャンネルで **「びん」** という単語が出たら、スマブラSP のキャラを
ランダムに並べた **5x5 のチームビンゴ画像** を自動で貼る Bot。

![サンプル](docs/sample.png)

---

## 必要なもの

- Python 3.10 以上(お前のPCに入れる)
- Discord の Bot トークン(無料で作れる)

---

## セットアップ手順(Windows)

### 1. このリポジトリを取得

すでに `D:\Claude` 等に clone 済みなら最新を pull するだけ。

```powershell
cd D:\Claude
git pull
```

### 2. Python を入れる(入ってなければ)

https://www.python.org/downloads/ からインストール。
インストール時に **「Add Python to PATH」にチェック**を入れること。

### 3. 必要ライブラリをインストール

```powershell
pip install -r requirements.txt
```

### 4. Discord Bot を作ってトークンを取得

1. https://discord.com/developers/applications を開く
2. **New Application** → 名前つけて作成
3. 左メニュー **Bot** → **Add Bot**
4. **Privileged Gateway Intents** の中の **MESSAGE CONTENT INTENT** を **ON**
   （※これを ON にせんとメッセージを読めず反応せん。最重要）
5. **Reset Token** を押してトークンをコピー

### 5. Bot をサーバーに招待

1. 左メニュー **OAuth2 → URL Generator**
2. SCOPES で **bot** にチェック
3. BOT PERMISSIONS で **Send Messages** と **Attach Files** にチェック
4. 下に出た URL をブラウザで開き、自分のサーバーを選んで招待

### 6. トークンを設定

`.env.example` をコピーして `.env` を作り、トークンを貼る。

```powershell
copy .env.example .env
notepad .env
```

`.env` の中身:

```
DISCORD_TOKEN=ここにコピーしたトークン
```

### 7. 起動

```powershell
python bot.py
```

`ログイン完了: ...` と表示されたら成功。あとはサーバーで誰かが
**「びん」**を含むメッセージを送ると、ビンゴ画像が自動で貼られる。

> Bot はこのウィンドウを閉じると止まる。動かし続けたいなら開けっぱなしにしておく。

---

## カスタマイズ

| やりたいこと | いじる場所 |
| --- | --- |
| 反応する単語を変える/増やす | `bot.py` の `TRIGGERS` |
| 連投防止の秒数を変える | `bot.py` の `COOLDOWN` |
| 中央の FREE マスを無くす | `bot.py` で `render_card(free_center=False)` |
| タイトル文言を変える | `bot.py` で `render_card(title="...")` |
| キャラ一覧をいじる | `bingo.py` の `FIGHTERS` |
| 色・マスサイズ | `bingo.py` のレイアウト定数 |

## 画像だけ単体で試す

```powershell
python bingo.py
```

`card.png` が生成される。Bot を立てる前の動作確認に使える。

---

## トラブルシュート

- **反応しない** → 開発者ポータルで MESSAGE CONTENT INTENT が ON か確認
- **文字が□になる** → 日本語フォントが見つからない。`bingo.py` の
  `_FONT_CANDIDATES` に自分の環境のフォントパスを追加する
- **`DISCORD_TOKEN が見つからん`** → `.env` を作ったか、トークンを貼ったか確認
