# localStorage(2026-12-03)

**ブラウザの中(そのパソコンのそのブラウザ)に値を保存しておく仕組み**。サーバーには送られず、消すまで残る。

---

## 使い方

```ts
localStorage.setItem("noname:post-draft:3", JSON.stringify({ title: "今日の日記", body: "..." })); // 保存
JSON.parse(localStorage.getItem("noname:post-draft:3") ?? "null"); // 読む(無ければ null)
localStorage.removeItem("noname:post-draft:3"); // 消す
```

## 特徴

| | 内容 |
|---|---|
| 保存される場所 | そのブラウザの中だけ。サーバーにも DB にも送られない |
| 残る期間 | 消すまでずっと。タブやブラウザを閉じても、再起動しても残る |
| 見られる範囲 | 同じサイト(同じドメイン)の JavaScript だけ |
| 入れられるもの | 文字列だけ。オブジェクトは `JSON.stringify` で文字列にする |
| 大きさ | 5MB くらいまで |

## できないこと

- **ほかの端末には出てこない**(Mac で書いたものは、Windows やスマホでは見られない)
- **ブラウザのデータを消すと、一緒に消える**
- **サーバーからは読めない**。JavaScript が動いたあと(ブラウザ側)でしか使えない

## Cookie との違い

| | localStorage | Cookie |
|---|---|---|
| サーバーに送られるか | 送られない | リクエストのたびに自動で送られる |
| 読める場所 | ブラウザの JavaScript だけ | サーバーでも読める(httpOnly ならサーバーだけ) |
| 向いているもの | ブラウザだけで使えばいいもの(下書き、表示の好み) | サーバーが知る必要があるもの(ログインのセッション) |

→ [cookie.md](../2026-11-30/cookie.md)

---

## React で使うときの注意: サーバーで描くときは無い

Next.js はまず **サーバーで HTML を作る**(SSR、[ssr-csr.md](../2026-12-02/ssr-csr.md))。サーバーには localStorage が無いので、そのまま読むとエラーになるか、サーバーとブラウザで中身が違って「hydration エラー」になる。

**`useSyncExternalStore`** を使うと React が面倒を見てくれる。

```ts
const raw = useSyncExternalStore(
  subscribe,                              // 変わったら知らせてもらう(storage イベントなど)
  () => localStorage.getItem(key),        // ブラウザでの値
  () => null,                             // サーバーで描くときの値
);
```

- 最初はサーバーと同じ値(`null` → 初期値)で描き、ブラウザに来てから保存してある値で描き直す
- `storage` イベントは **別のタブ** で書き換えたときだけ届く。同じタブの中で知らせるには、自分で仕組みを作る

## カスタムフックにする

`useState` と同じ感覚で使えるようにまとめておくと、どこでも使い回せる。

```ts
const [draft, setDraft, removeDraft] = useLocalStorage("key", { title: "", body: "" });
```

---

## Noname では？

**2026-12-03 に、`/home` の書きかけの投稿を保存するのに使った**(フロントエンドの非機能要件 (3))。

| ファイル | 役割 |
|---|---|
| `hooks/useLocalStorage.ts` | 汎用のフック `useLocalStorage(key, 初期値)` と、ブラウザで描いているかを返す `useIsClient()` |
| `components/HomePostForm.tsx` | 入力が止まって 0.5 秒後に保存([debounce.md](debounce.md))、開いたら戻してトースト「下書きを復元しました」([toast.md](../2026-12-02/toast.md))、投稿するときに消す(失敗したら保存し直す) |

- キーは `noname:post-draft:<ユーザーID>`。同じブラウザで別のアカウントにログインしても混ざらない
- 保存するのはタイトルと本文だけ(投稿先のグループは毎回選び直す)
- 入力欄は `defaultValue`(非制御)のまま。ブラウザに来たとき(`useIsClient()` が true になったとき)にフォームの `key` を1回変えて、下書きを入れ直している
- 確かめ方: Chrome の DevTools →「Application」→「Local Storage」
- 検討事項の「自分しか見ない記事をローカルに保存できないか」も、この仕組みで作れる
