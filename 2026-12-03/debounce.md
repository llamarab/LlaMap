# Debounce(2026-12-03)

**呼ばれるたびにすぐ実行せず、「呼ばれなくなってから少したったら」1回だけ実行する仕組み**。入力のたびに保存・検索するような所で、回数を減らすのに使う。

---

## 動き

```
入力:  た  ち  つ  て  と ………(0.5秒止まる)
実行:                         ↑ ここで1回だけ(「たちつてと」)
```

- 呼ばれるたびに、前の予約を取り消して **予約し直す**
- 呼ばれ続けている間は実行されず、止まってから決めた時間がたつと1回だけ実行される

## Throttle との違い

| | Debounce | Throttle |
|---|---|---|
| 実行されるタイミング | 止まってから1回 | 決めた間隔ごとに1回(呼ばれ続けていても) |
| 向いている場面 | 検索の入力、自動保存 | スクロール、画面サイズの変更 |

## よく使う場面

- **検索**: 1文字打つたびに fetch すると、通信が増えて結果の表示もちらつく。打ち終わってから1回だけ取りに行く
- **自動保存**: 入力のたびに保存せず、止まってから保存する

---

## 書き方(カスタムフック)

```ts
const save = useDebouncedCallback((text: string) => localStorage.setItem("k", text), 500);

<input onChange={(e) => save.run(e.target.value)} />  // 打ち終わって 0.5 秒後に1回だけ
save.cancel();  // 待っている分を取り消す(送信したあとに保存し直されないように)
save.flush();   // 待っている分を今すぐ実行する(画面を離れるときに、最後の文字を失わないように)
```

中身は `setTimeout` と `clearTimeout`。

```ts
const run = (...args) => {
  pendingRef.current = args;
  if (timerRef.current) clearTimeout(timerRef.current);   // 前の予約を取り消す
  timerRef.current = setTimeout(flush, delay);            // 予約し直す
};
```

### React Compiler の lint で引っかかったこと

- **`Object.assign(run, { cancel, flush })`** → 「ref を関数に渡すと、描画中に読むかもしれない」でエラー
- **`useMemo` の中の `let timer` を書き換える** → 「描画のあとに変数を書き換えている」でエラー
- → タイマーと引数は **ref** に持ち、関数は **`{ run, cancel, flush }` のオブジェクト** で返す形にした(ref は関数の中=イベントのときにだけ読み書きする)

---

## 追記(2026-12-03): 検索で使う

入力のたびに検索すると、「あ」「あさ」「あさの」…と1文字ごとにサーバーへ問い合わせてしまう。**入力が止まってから1回だけ検索する** のが、Debounce の一番よくある使いどころ。

```tsx
const search = useDebouncedCallback(
  (value: string) => {
    const q = value.trim();
    // URL の ?q= を変える → ページがサーバーで読み直され、一致する投稿だけが並ぶ
    router.replace(q ? `/posts?q=${encodeURIComponent(q)}` : "/posts", { scroll: false });
  },
  300,
  { onLeave: "cancel" }, // 画面を離れるときは、待っている検索を取り消す
);

<Input type="search" value={text} onChange={(e) => { setText(e.target.value); search.run(e.target.value); }} />
```

- **`router.replace`**(`push` ではない): 1文字ごとに履歴が増えて、「戻る」を何回も押すことにならないように
- **URL(クエリ文字列)に入れる**: 再読み込み・「戻る」・リンクの共有をしても、検索した状態が残る([query-string.md](query-string.md))

### 離れるときは「実行」か「取り消し」か

| 使い道 | 画面を離れるときに待っている分を | 理由 |
|---|---|---|
| 下書きの保存 | **実行する**(flush) | 最後に打った文字を消さないため |
| 検索 | **取り消す**(cancel) | 別のページに移ったあとで、検索ページに戻されないため |

→ 同じフックに `{ onLeave: "flush" | "cancel" }` のオプションを足して、使う側で選べるようにした

### 入力欄と URL のずれを直す

日付の切り替えや「戻る」で URL の `?q=` が変わったら、入力欄もそれに合わせたい。**描画中に、前の値と比べて state を直す**(React のおすすめの書き方。useEffect を使わない)。

```tsx
const [text, setText] = useState(query);
const [prevQuery, setPrevQuery] = useState(query);
if (query !== prevQuery) {
  setPrevQuery(query);
  if (query !== text.trim()) setText(query); // 自分で打った結果なら、そのままにする
}
```

### つまずいたこと: `%` で検索すると全部出た

MySQL の `LIKE` では、`%`(何文字でも)と `_`(1文字)が **何にでも一致する記号** になる。Prisma の `contains` は、検索の言葉をそのまま `LIKE '%…%'` に入れるので、`%` で検索すると全部の記事に一致した。

```ts
// 前に \ を付けて、ただの文字として探す(\ 自体も \\ にする)
export function escapeLikePattern(text: string) {
  return text.replace(/[\\%_]/g, "\\$&");
}
```

- 「Prisma がやってくれるはず」と思い込まずに、DB に直接問い合わせて確かめた(`%` で 8件中8件 → 直したあとは1件)
- E2E テストにも「`%` で検索したら一致しない」を入れた([playwright.md](playwright.md))

---

## Noname では？

**2026-12-03 に、`/home` の下書きの自動保存で使った**(`hooks/useDebouncedCallback.ts`、0.5 秒。[local-storage.md](local-storage.md))。

- 投稿するときは `cancel()` してから下書きを消す(待っていた保存が、あとで下書きを書き戻さないように)
- コンポーネントが消えるときと、タブを閉じるとき(`pagehide`)は `flush()` して、最後に打った文字も保存する
- **同じ日に、投稿一覧(`/posts`)のキーワード検索でも使った**(0.3 秒、`components/PostSearchBox.tsx`)。タイトルか本文に含まれる記事だけを並べる。これでフロントエンドの非機能要件 (13) が ✔️
