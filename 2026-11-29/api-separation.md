# API とフロントエンドの分離(2026-11-29)

**1つのアプリの中にある「画面」と「データの処理」を、別々の2つのアプリ(サーバー)に分けること**。フロントは DB に直接触らず、API に HTTP で頼む。

---

## 今と分けたあと

```
【今】1つの Next.js
┌───────────────────────────────────────┐
│ ページ(page.tsx) ── prisma で直接 DB を読む │
│ フォーム ── Server Actions(actions.ts)   │ ──▶ DB
│              ├ バリデーション             │
│              ├ 権限チェック               │
│              └ prisma で書き込む           │
└───────────────────────────────────────┘

【分けたあと】2つのアプリ
┌──────────────────┐  HTTP(JSON)  ┌────────────────────┐
│ フロント(Next.js) │ ───────────▶ │ API(Hono など)      │
│ ・画面とフォームだけ │ ◀─────────── │ ・認証、セッション      │ ──▶ DB
│ ・DB には触らない   │              │ ・バリデーション(zod)  │
└──────────────────┘              │ ・権限チェック         │
                                  │ ・prisma で読み書き    │
                                  └────────────────────┘
```

一番大きな変化: **フロントから `prisma` が完全になくなる**。DB に触れるのは API だけ。

「Web サーバーに API が入る」というより、**今の Web サーバーから API の部分を抜き出して、独立したサーバーにする** イメージ([web-server.md](web-server.md) を参照)。

## 通信の流れ

### 投稿するとき

1. ブラウザで投稿フォームを送信する
2. リクエストが API サーバーに届く(`POST /posts`)
3. API が入力チェック → 権限確認 → DB に保存
4. API が結果(JSON)を返し、ブラウザ側で画面を更新する

### ページを開くとき

1. ブラウザが `/posts/abc` を開く
2. Next.js が API に「この投稿のデータちょうだい」と頼む(`GET /posts/abc`)
3. 受け取ったデータで HTML を作って、ブラウザに返す

## なぜサーバーが2つになるのか

| フロントの作り方 | 構成 | サーバーの数 |
|---|---|---|
| Next.js(サーバー側で HTML を作る) | ブラウザ ⇄ Next.js ⇄ API ⇄ DB | 2つ |
| Vite + React などの SPA(静的ファイルだけ) | ブラウザ ⇄ API ⇄ DB | 1つ(API だけ) |

Next.js は Server Components でサーバー側で HTML を作るので、フロント用のサーバーも残る。

---

## 決めること

| ポイント | 案 | 理由 |
|---|---|---|
| API を何で作るか | **Hono** | TypeScript で書けて軽い。zod と組み合わせる公式の仕組み(`@hono/zod-validator`)がある |
| リポジトリの構成 | **モノレポ**(1つのリポジトリに2つのアプリ) | zod のスキーマや型を両方で使い回せる |
| ログイン(Cookie) | Next.js の **rewrites** で `/api/*` を API に転送 | ブラウザから見て同じサイトになり、CORS や Cookie の設定がほぼいらない |
| フロントからの呼び出し | 表示は Server Component で `fetch`、送信は `fetch` か React Query | — |

```
noname/
├─ apps/web/        ← 今の Next.js(フロント)
├─ apps/api/        ← 新しい API(Hono + Prisma)
└─ packages/shared/ ← 両方で使う zod スキーマや型
```

注意: ページ(Server Component)の中で API を呼ぶときは、ブラウザから来た Cookie を **自分で API に転送する** 必要がある。

## 例: 投稿の作成

```ts
// 【今】Server Action
"use server";
export async function createPost(prev, formData) {
  const title = String(formData.get("title") ?? "").trim();
  if (!title) return fail("タイトルと本文を入力してください");
  // 権限チェック → prisma.post.create(...)
}
```

```ts
// 【API 側】
app.post("/posts", requireLogin, zValidator("json", createPostSchema), async (c) => {
  const { title, body, groupIds } = c.req.valid("json"); // zod でチェック済み
  // 権限チェック → prisma.post.create(...)
  return c.json(post, 201);
});

// 【フロント側】API を呼ぶだけ
await fetch("/api/posts", { method: "POST", body: JSON.stringify({ title, body, groupIds }) });
```

## メリットと負担

| メリット | 負担 |
|---|---|
| 役割がはっきりする | 動かすアプリが2つ(開発中もデプロイも) |
| API だけをテストできる → CI が書きやすい | 今は数行の Server Action が「API を書く」+「フロントから呼ぶ」の2か所になる |
| スマホアプリなどでも同じ API を使い回せる | Cookie の受け渡しなど、考えることが増える |

---

## Noname では？

必須非機能要件(②)として、これから取り組む。デプロイ(①)より先にやる(分ける前にデプロイすると、構成を作り直すことになるため)。

### 今の Server Actions → API の対応(案)

| 今の関数 | API |
|---|---|
| `registerUser` / `loginUser` / `logoutAction` | `POST /auth/signup` / `POST /auth/login` / `POST /auth/logout` |
| (ログイン中のユーザー) | `GET /me` |
| `setPostListView`、`disablePrivatePostConfirm` | `PATCH /me/settings` |
| `createPost` / `updatePost` / `deletePost` | `POST /posts` / `PATCH /posts/:uuid` / `DELETE /posts/:uuid` |
| `updateVisibility` | `PUT /posts/:uuid/groups` |
| `removePostFromAdminGroups` | `DELETE /posts/:uuid/groups` |
| `createGroup` / `updateGroup` / `deleteGroup` | `POST /groups` / `PATCH /groups/:id` / `DELETE /groups/:id` |
| `leaveGroup` / `removeMember` / `setAdminRole` | `DELETE /groups/:id/members/me` / `DELETE /groups/:id/members/:userId` / `PATCH /groups/:id/members/:userId` |
| `getOrCreateInviteCode` / `joinGroup` | `POST /groups/:id/invite-code` / `POST /invites/:code/join` |
| (各ページの読み取り) | `GET /posts?date=...`、`GET /posts/:uuid`、`GET /groups/:id` など |

### 進め方(少しずつ移せる)

1. モノレポにして、`apps/api` に Hono の土台を作る
2. **認証** を最初に移す(ほかの全部が認証に依存するため)
3. 投稿 → グループ → 招待 → 設定の順に、1機能ずつ移す
4. 最後にフロントから `prisma` を消す
