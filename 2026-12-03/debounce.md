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

## Noname では？

**2026-12-03 に、`/home` の下書きの自動保存で使った**(`hooks/useDebouncedCallback.ts`、0.5 秒。[local-storage.md](local-storage.md))。

- 投稿するときは `cancel()` してから下書きを消す(待っていた保存が、あとで下書きを書き戻さないように)
- コンポーネントが消えるときと、タブを閉じるとき(`pagehide`)は `flush()` して、最後に打った文字も保存する
- フロントエンドの非機能要件 (13) の本来の例は「入力のたびに fetch する所(検索など)」。検索機能を作るときに、同じフックを使える([react-query.md](../2026-11-29/react-query.md) の「今後の候補」)
