# スマブラSP チームビンゴ Bot ＋ PC 遠隔操作

Discord のチャンネルで **「びん」** という単語が出たら、スマブラSP のキャラを
ランダムに並べた **5x5 のチームビンゴ画像** を自動で貼る Bot。

さらに、**自分（オーナー）だけ**が使える **PC 遠隔操作コマンド** を搭載。
Bot を動かしている自分の Windows PC を、Discord からマウス・キーボード・画面
キャプチャで操作できる（`!pc` コマンド）。

![サンプル](docs/sample.png)

> ⚠️ **遠隔操作は自分が所有・管理する自分の PC を、自分だけが操作する用途で
> 使うこと。** `OWNER_IDS` に登録した Discord ユーザーだけがコマンドを実行でき、
> 未設定なら遠隔操作は無効。他人の PC を勝手に操作する目的で使ってはいけない。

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
OWNER_IDS=あなたのDiscordユーザーID
```

`OWNER_IDS` は **PC 遠隔操作を許可する自分の Discord ユーザー ID**。
空のままだと遠隔操作は完全に無効（ビンゴ機能だけ動く）。

ユーザー ID の調べ方:

**かんたん（Bot から聞く）**: 先に `OWNER_IDS` 空のまま Bot を起動しておき、
サーバーで `!pc whoami` を送ると Bot が自分の ID を返してくれる。その数字を
`OWNER_IDS` に貼って Bot を再起動すれば有効化完了。`whoami` は PC 操作を一切
しないので、オーナー未設定でも安全に使える。

**手動（Discord から調べる）**:

1. Discord の **設定 → 詳細設定 → 開発者モード** を ON
2. 自分のアイコンを右クリック → **「ユーザーID をコピー」**
3. その数字を `OWNER_IDS` に貼る（複数人ならカンマ区切り: `111,222`）

遠隔操作を使うなら、Bot を招待するときに **OAuth2 の BOT PERMISSIONS で
`Read Message History` も付けておく**と安定する。

### 7. 起動

```powershell
python bot.py
```

`ログイン完了: ...` と表示されたら成功。あとはサーバーで誰かが
**「びん」**を含むメッセージを送ると、ビンゴ画像が自動で貼られる。

> Bot はこのウィンドウを閉じると止まる。動かし続けたいなら開けっぱなしにしておく。

---

## PC 遠隔操作（`!pc` コマンド）

`OWNER_IDS` に登録した本人が、Discord のメッセージで次のコマンドを送ると、
Bot を動かしている PC を操作できる。座標は画面画像に重なる**赤い目盛り
（100px ごと）**を読んで指定する。

| コマンド | 動作 |
| --- | --- |
| `!pc help` | コマンド一覧を表示 |
| `!pc shot` | 画面を撮って貼る（座標目盛り付き） |
| `!pc size` | 画面の解像度を表示 |
| `!pc move X Y` | マウスを (X,Y) へ移動 |
| `!pc click X Y [b]` | (X,Y) をクリック。`b` は `left`/`right`/`double` |
| `!pc drag X1 Y1 X2 Y2` | (X1,Y1) から (X2,Y2) へドラッグ |
| `!pc scroll N` | スクロール（正=上 / 負=下） |
| `!pc type ...文字...` | 今フォーカスがある所へ文字入力 |
| `!pc key ctrl+c` | キー / ショートカット送信（例 `enter`、`win+d`） |
| `!pc live [秒]` | 画面を一定間隔で更新表示（既定2秒、最短1秒） |
| `!pc stop` | ライブ表示を止める |
| `!pc whoami` | 自分の Discord ユーザー ID を表示（`OWNER_IDS` 設定用） |

操作のたびに実行後のスクショが返るので、結果を見ながら次の操作を送れる。
`!pc live` は 1 枚のメッセージを編集し続けて“ライブ画面”のように見せる
（Discord の仕様上コマ送り程度）。

**セキュリティ上の注意**

- `OWNER_IDS` が未設定なら `!pc` は一切動かない。必ず自分の ID を設定すること。
- 遠隔操作コマンドは**登録した自分以外は実行できない**。他人が `!pc` を送っても
  拒否される。
- `.env`（トークンと OWNER_IDS）は絶対に他人に見せない・コミットしない
  （`.gitignore` で除外済み）。
- 公開サーバーではなく、**自分だけの非公開サーバー / DM で使う**ことを推奨。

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
| 遠隔操作の接頭辞を変える | `bot.py` の `PREFIX` |
| ライブ画面の最短間隔 | `bot.py` の `LIVE_MIN_INTERVAL` |
| スクショの目盛り間隔・縮小サイズ | `remote.py` の `_GRID_STEP` / `_MAX_SIDE` |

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
- **`!pc` に「オーナー専用」と言われる / 反応しない** → `.env` の `OWNER_IDS` に
  自分のユーザー ID を入れたか、Bot を再起動したか確認
- **`PC 操作ライブラリ(pyautogui)が使えん`** → `pip install -r requirements.txt`
  を実行したか確認。遠隔操作は GUI のある実機（自分の Windows PC）で動かすこと。
  サーバー / SSH 越しの画面無し環境では動かない
- **クリック位置がずれる** → 画面のスケーリング（拡大率）や複数モニタ環境だと
  座標が変わる。`!pc size` で解像度を確認し、目盛りを見て指定し直す
