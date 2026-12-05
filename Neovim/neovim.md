# Neovim(2026-12-05)

**ターミナルで動くエディター。LazyVim という設定一式を入れて、VS Code の代わりに使う**。モードを切り替えて、キーだけで操作する。

---

## 入れたもの

```sh
brew install neovim            # 本体
brew install fd ripgrep        # ファイル・文字の検索(ないと検索できない)
brew install lazygit           # Space g g で開く Git の画面
# brew install tree-sitter-cli # 色分けの部品を入れるのに使う(まだ入れていない)
```

- 設定は `~/.config/nvim`(LazyVim の starter を置いたもの)
- 足りないものは Neovim の中で `:checkhealth lazyvim` を打つと一覧で出る

| ファイル | 中身 |
|---|---|
| `~/.config/nvim/lua/config/keymaps.lua` | 自分で足したキー |
| `~/.config/nvim/lua/config/options.lua` | 自分で変えた設定 |
| `~/.config/nvim/lazyvim.json` | 入れた extras の一覧(`:LazyExtras` で選ぶと書き込まれる) |

---

## まず覚えること

**Neovim はモードを切り替えて使う**。迷ったら `Esc` で元のモード(NORMAL)に戻る。

| やりたいこと | キー |
|---|---|
| 文字を打ち始める | `i`(入力モードになる) |
| 打ち終わる | `Esc` |
| 保存する | `:w` → `Enter` |
| 取り消す | `u` |
| 困ったとき | `Space` を押して少し待つ(使えるキーの一覧が出る) |
| 練習する | `:Tutor`(30分くらいの公式チュートリアル) |

- **操作するときは英字入力にする**(`英数` キー)。日本語入力のままだと `Space` が移動になったり、文字が勝手に入ってファイルが壊れたりする
- `:` で始まるものは下のコマンド欄に打つ「コマンド」(最後に `Enter`)。それ以外は押すだけ

---

## プロジェクトを開く

| やり方 | 操作 |
|---|---|
| ターミナルから | `cd ~/git/noname && nvim .` |
| 起動画面から | `nvim` で起動して `p`(プロジェクト一覧)/ `r`(最近のファイル)/ `s`(前回の状態に戻す) |
| 開いている途中で | `Space f p`(プロジェクトを切り替える) |

- プロジェクト一覧には、一度開いたことがある Git のフォルダが出る

---

## ファイルを探す・開く

| キー | 動き |
|---|---|
| `Space Space` / `Space f f` | ファイルを名前で探して開く(あいまい検索) |
| `Space /` | プロジェクトの中の文字を探す |
| `Space f r` | 最近開いたファイル |
| `Space m` | リポジトリの一番上の `memo.md` を開く(自分で作ったキー) |

探す画面の中で使うキー:

| キー | 動き |
|---|---|
| `Option + H` | 隠しファイル(`.env` など)も出す / 戻す |
| `Option + I` | Git で無視しているファイル(`memo.md`、`node_modules` など)も出す / 戻す |

- **`memo.md` が検索に出ないのは `.gitignore` に入っているから**。`Option + I` か `Space m` で開く

---

## ファイル一覧(Explorer)

`Space e` で開く / 閉じる。開くといつもプロジェクトの一番上から表示される。

| キー | 動き |
|---|---|
| `j` / `k` | 下 / 上へ |
| `l` / `Enter` | フォルダを開く / ファイルを開く |
| `h` | フォルダを閉じる |
| `Backspace` | 1つ上のフォルダを一番上にする(表示が広がる) |
| `.` | カーソルのフォルダを一番上にする(表示が狭まる) |
| `Z` | フォルダを全部閉じる |
| `/` | 上の欄で名前を絞り込む(右上の `19/19` は「絞り込んだ数 / 全部の数」) |
| `a` | 新しいファイル(最後に `/` でフォルダ) |
| `r` / `d` | 名前を変える / 消す |
| `H` / `I` | 隠しファイル / Git で無視しているファイルを出す |

- `Backspace` で表示が増えすぎたら、`Space e` を2回押せば元に戻る

---

## 枠(ウィンドウ)とファイル(バッファ)

**「ファイルを閉じる」と「枠を閉じる」は別**。開いたファイルは上にタブのように並ぶ(バッファ)。

| やりたいこと | キー |
|---|---|
| 上下左右の枠へ移る | `Ctrl + H / J / K / L`(ファイル一覧は左なので `Ctrl + H`) |
| 上に並んだファイルを切り替える | `Shift + H` / `Shift + L` |
| ファイルを閉じる | `Space b d` |
| 今のファイル以外を閉じる | `Space b o` |
| 枠を閉じる | `Space w d`(最後の1枠なら閉じないので安全) |
| 枠の大きさをそろえる | `Ctrl + W` → `=` |
| Neovim を終わる | `Space q q` |
| 全部保存して終わる / 捨てて終わる | `:wqa` / `:qa!` |

- **`:q` は「枠を閉じる」で、最後の枠なら Neovim ごと終わる**。ファイルを閉じたいときは `Space b d`
- 最後のファイルを閉じると空のファイル(`[No Name]`)が残る。Neovim は枠が必ず1つある作りなので普通の動き
- ファイル一覧などで `Ctrl + S` を押すと、上下に分けて開いてしまう

---

## コードを書くとき(TypeScript など)

| キー | 動き |
|---|---|
| `g d` | 定義へ飛ぶ |
| `g r` | 使われている場所の一覧 |
| `K` | 型や説明を表示 |
| `Space c a` | 修正の候補(import を足すなど) |
| `Space c r` | 名前をまとめて変える |
| `] d` / `[ d` | 次 / 前のエラーへ |
| `Space x x` | エラーの一覧 |
| `Space u f` | 保存したときの自動整形をオン / オフ |
| `Space g g` | [lazygit](../lazygit/lazygit.md) を開く |

- TypeScript などの対応は `:LazyExtras` で入れる(`lang.typescript`、`lang.tailwind`、`linting.eslint`、`formatting.prettier`、`lang.prisma` など)
- LazyVim は**保存すると自動で Prettier の整形がかかる**

---

## 困ったとき

| 起きたこと | 原因 | 直し方 |
|---|---|---|
| `Space` で移動してしまう・文字が勝手に入る | 日本語入力がオン | `英数` キーで英字入力にする |
| 下に1行だけの細い枠がある | 上下に分けて開いている | その枠で `Space w d` |
| 下に大きな空白がある | コマンド欄が広がった | `:set cmdheight=0` |
| 検索で `No supported finder found` | `fd` / `ripgrep` がない | `brew install fd ripgrep` |
| `Space g g` が開かない | `lazygit` がない | `brew install lazygit` |
| ファイルを壊してしまった | 保存前なら | `:e!`(保存していない変更を捨てる) |
| 保存してしまった | Git で管理しているなら | `git restore ファイル名` → Neovim で `:e!` |

---

## 全部消すとき

```sh
brew uninstall neovim
rm -rf ~/.config/nvim ~/.local/share/nvim ~/.local/state/nvim ~/.cache/nvim
```

---

## Noname では？

- `cd ~/git/noname && nvim .` で開いて、VS Code の代わりに使い始めたところ
- TypeScript・ESLint・Tailwind・Prettier・Prisma が動く(extras で入れる)
- `memo.md`(開発の TODO)は `.gitignore` に入っているので、`Space m` で開く
- コミットは [lazygit](../lazygit/lazygit.md) で main に直接する
- ターミナルは [WezTerm](../WezTerm/wezterm.md)
