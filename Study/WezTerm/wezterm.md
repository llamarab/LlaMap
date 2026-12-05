# WezTerm(2026-12-05)

**Lua で設定を書くターミナル**。見た目もキーも細かく変えられ、保存するとすぐ反映される。

---

## 設定ファイル

設定は2つのファイルに分けてある。

| ファイル | 中身 |
|---|---|
| `~/.config/wezterm/wezterm.lua` | 見た目(フォント・背景・タブ)。最後に `keybinds.lua` を読み込む |
| `~/.config/wezterm/keybinds.lua` | 自分で作ったキーバインド |

- `config.automatically_reload_config = true` なので、保存すると自動で反映される
- 反映されないときは `Cmd + R` で読み込み直す
- キーを足すときは `keybinds.lua` の `M.keys` に書く

---

## 自分で作ったキー

| キー | 動き |
|---|---|
| `Cmd + Ctrl + M` | 最大化する / もう一度押すと元のサイズに戻る |
| `Cmd + Ctrl + ←` | 画面の左半分に寄せる |
| `Cmd + Ctrl + →` | 画面の右半分に寄せる |
| `Cmd + Option + H` | 左のタブへ移る(端では反対側の端へ。Vim と同じく H が左) |
| `Cmd + Option + L` | 右のタブへ移る |

---

## もともとあるキー(よく使うもの)

| キー | 動き |
|---|---|
| `Cmd + T` | 新しいタブ |
| `Cmd + W` | タブを閉じる |
| `Cmd + 1〜9` | その番号のタブへ |
| `Cmd + R` | 設定を読み込み直す |
| `Cmd + ドラッグ` | ウィンドウを動かす(タイトルバーがないので) |
| ウィンドウの端をドラッグ | 大きさを変える |

---

## 見た目の設定

| 項目 | 今の設定 | 書き方 |
|---|---|---|
| フォント | HackGen Console NF(Nerd Font 版。アイコンも出る) | `config.font = wezterm.font_with_fallback({...})` |
| 文字の大きさ | 12 | `config.font_size = 12.0` |
| 行の高さ | 1.1(1.0 が元の高さ) | `config.line_height = 1.1` |
| 背景 | 黒、透明度 0.85、ぼかし 20 | `window_background_opacity` / `macos_window_background_blur` |
| タイトルバー | なし(端をドラッグで大きさは変えられる) | `config.window_decorations = "RESIZE"` |
| タブバー | タブ1つのときは隠す。背景は透明 | `hide_tab_bar_if_only_one_tab = true` |
| タブ | 文字だけ。今いるタブは金色、ほかは薄いグレー。「1 noname」のように番号とフォルダ名 | `wezterm.on("format-tab-title", ...)` |

- フォントは `brew install --cask font-hackgen-nerd` で入れた
- 行の間をもっと広げたいときは、HackGen35 Console NF(一緒に入っている)に変える手もある

---

## 便利なコマンド

```sh
# 登録されているキーの一覧(設定のエラーもここで分かる)
/Applications/WezTerm.app/Contents/MacOS/wezterm show-keys

# 使っているフォントの確認
/Applications/WezTerm.app/Contents/MacOS/wezterm ls-fonts

# 開いているタブ・ペインの一覧と、画面の文字の読み取り
/Applications/WezTerm.app/Contents/MacOS/wezterm cli list
/Applications/WezTerm.app/Contents/MacOS/wezterm cli get-text --pane-id 13
```

- `wezterm` コマンドはパスが通っていないので、アプリの中のものをフルパスで呼ぶ

---

## Noname では？

- noname の開発はいつも WezTerm で行う。タブを分けて、dev サーバー・Claude Code・Neovim を並べて使う
- タブ名にフォルダ名が出るので、どのタブがどのリポジトリか分かる
- エディターは [Neovim](../Neovim/neovim.md)、Git は [lazygit](../lazygit/lazygit.md)
