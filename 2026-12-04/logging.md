# ログ(2026-12-04)

**サーバーで起きたこと(リクエスト・エラー・処理の結果)を、あとから調べられるように書き出しておくこと**。障害が起きたときに、何が・どこで・誰のリクエストで起きたかを探すのに使う。

---

## 何を出すか

| 種類 | いつ | 中身 |
|---|---|---|
| リクエストのログ | リクエストが終わるたび | メソッド・パス・結果(200 / 400 など)・かかった時間・ユーザー ID・リクエスト ID |
| エラーのログ | 想定していないエラー(500)のとき | エラーの文・**スタックトレース**(どこで起きたか)・リクエストの情報 |
| 出来事のログ | 大事な出来事のとき | 新規登録・ログイン・ログインの失敗・ログアウト |

**エラーのログが一番大事**。画面には「サーバーでエラーが発生しました」としか出さない(中身を見せると攻撃のヒントになる)ので、原因はログでしか分からない。

### 出してはいけないもの

ログは多くの人が見るし、長く残る。**個人情報や秘密は書かない**。

- パスワード、Cookie(セッション)、トークン
- リクエストの本文(記事の中身など)
- メールアドレス
- クエリ文字列(`?q=` の検索の言葉など)→ パスだけを出す

---

## ログのレベル

ログには「重さ」を付けて、大事なものだけを見たり、通知したりできるようにする。

| レベル | 意味 | noname での使い方 |
|---|---|---|
| `error` | 直さないといけない | 500(想定していないエラー) |
| `warn` | 注意(すぐ直すものではない) | 400 台(入力の間違い・ログインしていない・権限がない)、ログインの失敗 |
| `info` | ふつうの記録 | 成功したリクエスト、新規登録・ログインなど |
| `debug` | 開発中だけ見たい細かい情報 | (今は使っていない) |

`LOG_LEVEL=warn` のように設定すると、それより軽いレベル(info・debug)は出なくなる。

---

## リクエスト ID

**リクエスト1回ごとに振る「受付番号」**。中身は毎回ちがうランダムな文字列(UUID)。

ログは、たくさんの人のリクエストが混ざって時間順に流れてくる。同じ ID を付けておくと、**その ID で検索するだけで、1回のリクエストのログがまとめて見つかる**。

```
13:10:30 info GET /posts 200 12ms userId=3 requestId=aaa…
13:10:30 warn login failed requestId=bbb…
13:10:30 info GET /groups/5 200 8ms userId=7 requestId=ccc…
13:10:30 warn POST /auth/login 401 60ms requestId=bbb…   ← 2行目と同じリクエスト
```

### エラーの調査で役に立つ

```
使う人: 「エラーになりました」
  ↓ レスポンスの X-Request-Id を見る(例: ccc…)
開発者: ログを ccc… で検索
  ↓
13:10:31 error Cannot read properties of undefined requestId=ccc…
    at listPosts (postList.ts:42)   ← どこで起きたかまで分かる
```

→ お店のレシートの「取引番号」と同じ。番号を伝えれば、その取引の記録がすぐ見つかる。

---

## 開発中と本番で形を変える

| | 開発中 | 本番 |
|---|---|---|
| 形 | 人が読みやすい1行(色付き) | **1行1つの JSON** |
| 理由 | ターミナルで目で追う | ログを集める道具で検索・集計しやすい |
| 書き出し先 | 標準出力(ターミナル) | 標準出力(Docker が保存し、`docker compose logs` で見る) |

```
開発中: 13:10:30 warn POST /auth/login 401 60ms requestId=6510…
本番:   {"level":"warn","message":"POST /auth/login 401 68ms","status":401,"ms":68,"requestId":"a99f…","timestamp":"…"}
```

- Docker では、ファイルではなく標準出力に出すのが普通(コンテナを作り直すとファイルは消えるため)

---

## winston(Node.js のログのライブラリ)

```ts
import winston from "winston";

export const logger = winston.createLogger({
  level: process.env.LOG_LEVEL ?? "info",
  silent: !!process.env.VITEST, // テストのときは出さない
  format: isProduction
    ? winston.format.combine(winston.format.timestamp(), winston.format.json())
    : winston.format.combine(winston.format.timestamp({ format: "HH:mm:ss" }), winston.format.colorize(), devFormat),
  transports: [new winston.transports.Console()], // 書き出し先(ここでは標準出力)
});

logger.info("login", { userId: "3", requestId });   // 文と、一緒に残したい項目
logger.log("warn", "GET /me 401 0ms", { status: 401 }); // レベルを変数で決めるとき
```

| 用語 | 意味 |
|---|---|
| `format` | ログの形(1行・JSON・色・時刻) |
| `transports` | 書き出し先(標準出力・ファイルなど。複数でもよい) |
| `level` | これより軽いレベルは出さない |

似たライブラリに **pino**(速さ重視)もある。

---

## Hono でのやり方

```ts
app.use(requestId()); // Hono に入っているミドルウェア。c.get("requestId") と X-Request-Id ヘッダー
app.use(requestLog);  // 自作のミドルウェア

export const requestLog = createMiddleware(async (c, next) => {
  const start = performance.now();
  await next(); // ← ここでルートの処理が動く
  const ms = Math.round(performance.now() - start);
  const status = c.res.status;
  const level = status >= 500 ? "error" : status >= 400 ? "warn" : "info";
  logger.log(level, `${c.req.method} ${c.req.path} ${status} ${ms}ms`, { requestId: c.get("requestId") });
});
```

- `await next()` の **前** が「リクエストが来たとき」、**後** が「レスポンスを返す直前」。後ろで時間と結果を記録する
- `c.req.path` はクエリ文字列を含まない(`/posts?q=…` なら `/posts`)
- 500 のエラーは `app.onError` でスタック付きでログに出す

### テストの仕方

テストのときはログを出さないので、`vi.spyOn(logger, "log")` で **logger の関数を見張って**、何が渡されたかを確かめる。

---

## Noname では？

**2026-12-04 に API(Hono)に入れた**(API の非機能要件 (3))。web(Next.js)には入れていない。

| ファイル | 内容 |
|---|---|
| `apps/api/src/logger.ts` | winston の設定。開発中は1行、本番は JSON、テストでは出さない |
| `apps/api/src/requestLog.ts` | リクエストのログのミドルウェアと、500 のときの `handleError` |
| `apps/api/src/app.ts` | `requestId()` と `requestLog` を入れた。前は `onError` で `console.error` していただけ |
| `apps/api/src/routes/auth.ts` | `signup`・`login`・`login failed`・`logout` |

- `npm run dev` のターミナルの `[api]` の行に出る。ファイルには保存しない
- 開発中の形では、`GET /posts 200 12ms` の後ろに同じ項目(`method=GET path=/posts…`)が並んで読みにくかったので、message に入っている項目は並べないようにした
- 動作確認で、テスト用の API が 4000 番(いつもの開発サーバー)で起動しようとして失敗した。環境変数(`API_PORT`)がちゃんと渡っているかを確かめてから起動する
- 関連: [layered-architecture.md](../2026-11-29/layered-architecture.md)(API の非機能要件の (2))
