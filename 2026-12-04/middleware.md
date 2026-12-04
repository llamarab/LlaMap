# ミドルウェア(2026-12-04)

**どのリクエストにも共通してやる処理を、ルートの処理の「前と後ろ」に割り込ませる仕組み**。ログ・ログインの確認・受付番号(リクエスト ID)などに使う。サーバーの上で動く。

---

## ルートの処理との違い

| | ルートの処理(ハンドラー) | ミドルウェア |
|---|---|---|
| 動くとき | 決まったパスに来たときだけ(例: `GET /posts`) | **全部のリクエスト**(または、あるパスの下の全部) |
| やること | そのページ・その操作だけの仕事(記事を取り出す等) | どの API にも共通の仕事(ログ・ログインの確認等) |
| 書き方 | `app.get("/posts", (c) => ...)` | `app.use(ミドルウェア)` で1回登録する |

- ログを全部のルートに書くと、同じコードが並び、書き忘れも出る → ミドルウェアなら `app.use(requestLog)` の1行で全部に効く

---

## 「前と後ろ」に割り込める

`await next()` が「ここで次の処理(ルートの処理)に進む」という意味。

```ts
export const requestLog = createMiddleware(async (c, next) => {
  const start = performance.now();          // ① 前: 時計をスタート
  await next();                             // ② ルートの処理が動く
  const ms = performance.now() - start;     // ③ 後ろ: かかった時間と結果を記録
  logger.log(level, `${c.req.method} ${c.req.path} ${c.res.status} ${ms}ms`);
});
```

- 「かかった時間」と「結果(200 / 401)」は、ルートの処理が終わってからでないと分からない → 包むようにして測れるのがミドルウェアの強み
- `next()` を呼ばずに返すと、そこで止められる(例: `requireLogin` はログインしていなければ 401 を返し、ルートの処理に進ませない)

### 玉ねぎのように重なる

登録した順に、外側から重なる。

```
リクエスト →
  requestId(受付番号を振る)
    requestLog(時計スタート)
      requireLogin(ログインの確認。user を入れる)
        ルートの処理(GET /posts)
      ← requireLogin
    ← requestLog(時間と結果を記録。user もここで読める)
  ← requestId
← レスポンス
```

---

## 見分け方

ファイル名では分からないので、**コードの形** で見る(Hono の場合)。

| 目印 | 例 |
|---|---|
| `createMiddleware` で作っている | `export const requestLog = createMiddleware(async (c, next) => ...)` |
| 引数に **`next`** がある | `(c, next) => { ...; await next(); ... }`。ルートの処理は `(c) => c.json(...)` |
| **`.use()`** で登録されている | `app.use(requestLog)`、`posts.use("*", requireLogin)`。`.get()`・`.post()` はルートの処理 |

- 例外: **Next.js の `proxy.ts`** は、ファイル名と置き場所(`src/proxy.ts`)で決まるミドルウェア。`.use()` では登録しない(Next.js 15 までは `middleware.ts` という名前だった)
- 見分けやすくするなら `middleware/` フォルダにまとめる方法もある

---

## どこで動くのか

**サーバーの上で動く。ブラウザでは動かない**。だから使う人に書き換えられず、「必ずやりたいこと」(ログインの確認・ログ)を置ける。

```
ブラウザ
  │ ページを開く・フォームを送る
  ▼
web サーバー(Next.js)
  ├ proxy.ts ← ここで動く(ログインしていなければ /login へ)
  │ 必要なデータを API に頼む(Cookie を付けて)
  ▼
API サーバー(Hono)
  ├ requestId・requestLog・requireLogin ← ここで動く
  ├ ルートの処理
  ▼
DB
```

| ミドルウェア | 動く場所 | 受け取るもの |
|---|---|---|
| `proxy.ts` | web サーバー(Next.js) | ブラウザからのリクエスト |
| `requestId`・`requestLog`・`requireLogin` | API サーバー(Hono) | **web サーバーからの** リクエスト |

- noname ではブラウザは API と直接話さない(BFF。API は外からつなげない)
- なので API のログの1行は「web サーバーが API に頼んだ1回」。ページを1回開くと、API のログが数行出ることもある

---

## Noname では？

| ミドルウェア | ファイル | 共通の仕事 |
|---|---|---|
| `requestId()` | `apps/api/src/app.ts`(Hono に入っているもの) | 全部のリクエストに受付番号を振る([logging.md](logging.md)) |
| `requestLog` | `apps/api/src/requestLog.ts` | 全部のリクエストのログを出す |
| `requireLogin` | `apps/api/src/auth.ts` | ログインが必要な API で、ログインを確認する |
| `proxy` | `apps/web/src/proxy.ts` | ログインしていなければ、ログイン画面へ移す |

- 今の API は、ミドルウェアとそれ以外が `src/` の直下に混ざっている。フォルダの分け方は、API の非機能要件 (2) レイヤードアーキテクチャのときに一緒に決める([layered-architecture.md](../2026-11-29/layered-architecture.md))
