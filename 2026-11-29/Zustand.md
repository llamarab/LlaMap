# Zustand(2026-11-29)

状態管理ライブラリ Zustand と、状態管理まわりの用語のメモ。

---

## Zustand(ズースタンド)

React の **状態管理ライブラリ**。小さくてシンプル。ドイツ語で「状態」という意味。

- **何をするもの？**
  離れたコンポーネント同士で、同じ状態(値)を読み書きできるようにする。
  「共有の入れ物(ストア)」を作り、どこからでも直接使える。
- **ブラウザ側の状態**を持つためのもの。
  - ページを読み直すと消える(残したいときは `persist` で localStorage に保存)
  - 記事やグループなど **データベースのデータは入れない**(Server Components で取る)

```ts
import { create } from "zustand";

const useCounter = create<{ count: number; inc: () => void }>((set) => ({
  count: 0,
  inc: () => set((s) => ({ count: s.count + 1 })),
}));

// どのコンポーネントからでも使える
const count = useCounter((s) => s.count);
```

### useState との違い

- 1つのコンポーネントの中だけなら、書き方はほぼ同じ → **useState で十分**
- 差が出るのは **複数のコンポーネントで共有するとき**
  - useState: 共通の親に置いて、props や Context で配る必要がある
  - Zustand: ストアを作れば、親も Provider も要らない

### どこに状態を置くか

| 状態の種類 | 例 | 置き場所 |
|---|---|---|
| サーバーのデータ | 記事、グループ | データベース(Server Components) |
| 1つの部品の中だけ | ポップアップの開閉 | `useState` |
| 複数の部品で共有 | 下書き、タイマー | Zustand |

---

## 用語

| 用語 | 意味 |
|---|---|
| グローバルステート | アプリのどこからでも使える状態(Zustand が作るもの) |
| ローカルステート | 1つのコンポーネントの中だけの状態(`useState`) |
| 状態管理(ステートマネジメント) | 状態をどこに置き、どう共有するかの考え方 |
| ストア | 共有する状態を入れておく場所 |
| props のバケツリレー(prop drilling) | 使わない途中のコンポーネントにも props を通して下へ渡していくこと |
| 状態のリフトアップ(lifting state up) | state を共通の親に持ち上げて、子に配ること |

---

## 追記(2026-12-02): 確認ダイアログを1つにまとめる

**「本当に〜しますか?」のダイアログを最上位に1つだけ置き、中身と開閉をグローバルステートで管理する**。実務でよくある使い方。

### 今までと変更後

```
今まで: ボタン A ─ ダイアログ A      ボタン B ─ ダイアログ B   …(ボタンの数だけある)

変更後: ボタン A ─┐
        ボタン B ─┼→ confirm({ 題名, 説明, 実行する処理 }) → ストア → ダイアログ(layout に1つ)
        ボタン C ─┘
```

### 保持する値は1つ

確認ダイアログは **同時に2つ開くことがない** ので、「今、何を確認しているか」を1つ持てば足りる。

```ts
const useConfirmStore = create<{
  request: ConfirmRequest | null;               // 保持する値はこれ1つ
  openConfirm: (request: ConfirmRequest) => void;
  closeConfirm: () => void;
}>((set) => ({
  request: null,
  openConfirm: (request) => set({ request }),
  closeConfirm: () => set({ request: null }),
}));
```

- `request` が `null` → 閉じている。中身がある → その中身で開く(`isOpen` を別に持たない)
- ボタンの側は `openConfirm(...)` で書き換えるだけ、ダイアログの側は `request` を見て表示するだけ

```tsx
// ボタンの側
const confirm = useConfirm();
<Button onClick={() => confirm({ title: "削除しますか?", confirmLabel: "削除する", action: deletePost,
  children: <input type="hidden" name="uuid" value={uuid} /> })}>削除</Button>
```

### 気をつけること

| 注意点 | 理由と対策 |
|---|---|
| ページを移動しても残る | 最上位に置いたので、ページと一緒に消えない。`usePathname` が変わったら閉じる |
| `children` は開いたときの写し | ストアに入れた時点の中身のまま。親の state で変わる入力欄(制御された入力)は入れない。中身をフォーム自身が持つ入力欄なら問題ない |
| ダイアログが重なる | 別のダイアログ(メンバー一覧など)の上から開くと、2つが別々の場所に並ぶ。Radix は対応しているが、実際に押せるか確かめる |

### メリット

- ダイアログの見た目・動き(処理が終わってから閉じる、エラーを出す)を1か所で直せる
- ボタンの側が短くなる。開閉の `useState` やダイアログの置き場所を考えなくていい
- メニューの中から開いても、メニューと一緒に消えない(メニューの外=最上位にあるため)

---

## Noname では？

**2026-12-02 に、確認ダイアログを1つにまとめるのに使った**(フロントエンドの非機能要件 (16))。

| ファイル | 役割 |
|---|---|
| `stores/confirmStore.ts` | ストア(`request` / `openConfirm` / `closeConfirm`)と、ボタンの側で使う `useConfirm()` |
| `components/ConfirmDialogHost.tsx` | `layout.tsx` に1つだけ置くダイアログ。処理が終わってから閉じる、`{ error }` が返ったら閉じずに出す、処理中は押せない、ページが変わったら閉じる |
| 除名・管理者の切り替え・グループを抜ける・グループ削除・記事の削除/グループから外す | `confirm({...})` を呼ぶ形に変えた。前の `ConfirmDialog.tsx` は削除 |

- `/home` の「非公開で投稿しますか？」は、ローカルの AlertDialog のまま(「次から表示しない」の状態を持ち、外側の投稿フォームを送り直す別の動きのため)
- 前の判断(2026-11-29): 「今は要らない。ブラウザ側の状態は1つの部品の中で完結している」。下書きやタイマーのように、ページをまたいで共有したいものが出てきたら、また使える
- 関連: [react-query.md](react-query.md)(サーバーのデータは React Query、ブラウザだけの状態は Zustand)、[toast.md](../2026-12-02/toast.md)
