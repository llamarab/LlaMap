# Prettier(2026-12-02)

**コードの「見た目」(書式)を自動で整える道具(フォーマッター)**。中身のチェックは ESLint、見た目は Prettier と役割を分ける。

---

## 何をしてくれるか

決めた設定どおりに、インデント・改行・クォート・セミコロン・1行の長さなどを書き換える。

```tsx
// 整える前(人によってばらばら)
const user = {name:'taro',age:20}
if(user){console.log( user.name )}

// 整えたあと
const user = { name: "taro", age: 20 };
if (user) {
  console.log(user.name);
}
```

## ESLint との違い

| | ESLint(Linter) | Prettier(Formatter) |
|---|---|---|
| 見るもの | 中身(バグになりそうな書き方、使っていない変数、禁止した import) | 見た目(インデント、改行、クォート、セミコロン、行の長さ) |
| 直し方 | 警告・エラーを出す(一部は自動で直せる) | 全部自動で書き換える |

- 2つのルールがぶつからないよう、`eslint-config-prettier` で ESLint の書式のルールを切る
- ESLint の設定の **最後** に置く(後に書いたものが優先される)

---

## 発火条件(いつ動くか)

Prettier は勝手には動かない。きっかけを用意する。

| きっかけ | 何をする |
|---|---|
| エディタで保存(VS Code の `formatOnSave` + Prettier 拡張機能) | そのファイルを整える |
| `npm run format`(`prettier --write .`) | 全ファイルを整える |
| CI(`prettier --check .`) | **確かめるだけ**。そろっていなければ ❌。書き換えない |
| (任意)コミット直前(husky + lint-staged) | コミットするファイルだけ整える |

## 入れるときのコツ

- **設定は今のコードに合わせる**: 書き換わるファイルが少ない設定を選ぶと差分が小さい
- **触らせないものは `.prettierignore` に書く**: 生成されたファイル、Markdown、`package-lock.json` など。`.gitignore` のものは自動で外れる
- **コミットを分ける**: 「設定」と「全ファイルの整形(中身の変更なし)」を別のコミットにする
- **`.git-blame-ignore-revs`**: 整形のコミットを書いておくと、`git blame` がそれを飛ばして、本当に書いたコミットを表示する(GitHub は自動で読む。手元は `git config blame.ignoreRevsFile .git-blame-ignore-revs`)

---

## Noname では？

**2026-12-02 に入れた**(フロントエンドの非機能要件 (12))。

| 設定 | 値 | 理由 |
|---|---|---|
| `semi` / `singleQuote` / `tabWidth` / `trailingComma` | `true` / `false` / `2` / `"all"` | 今のコードと同じ |
| `printWidth` | `100` | 80・100・120 で試し、書き換わるファイルが一番少なかった(50ファイル) |
| `prettier-plugin-tailwindcss` | 入れた | `className` や `cn()` の中のクラスを決まった順に並べる |

- 除外: `components/ui/`(shadcn が生成したまま)、`*.md`(学習メモの表を崩さない)、`package-lock.json`、Prisma のマイグレーション
- 発火条件: VS Code の保存(`.vscode/settings.json`)、`npm run format`、CI の `format:check`。**コミット時の自動整形(husky)は入れないことにした**
- コミット: `c5267af`(設定)→ `c2f1c5d`(全ファイル整形)→ `03dc8ea`(`.git-blame-ignore-revs`)
