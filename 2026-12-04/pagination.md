# ページネーション(2026-12-04)

**一覧を全件まとめて返さず、少しずつ(ページ単位で)返す設計**。件数が増えても、1回に読む量・送る量・描く量が増えない。実務ではほぼ必須。

---

## 2つのやり方

| | オフセット方式 | カーソル方式 |
|---|---|---|
| API の形 | `?page=2&limit=20` | `?cursor=最後の記事の ID&limit=20` |
| 意味 | 「**何件飛ばすか**」(2ページ目なら20件飛ばす) | 「**どの記事の続きか**」 |
| SQL | `LIMIT 20 OFFSET 20` | `WHERE 作った日時 < 最後の記事の日時 LIMIT 20` |
| 途中で新しい記事が増えると | 1件ずつずれて、**同じ記事が2回出る**(消えたら抜ける) | ずれない |
| 「5ページ目に飛ぶ」 | できる | できない(順に読むだけ) |
| ページが深いとき | 飛ばす分も DB が読むので遅くなる | 速いまま |
| 向いている画面 | ページ番号(‹ 1 2 3 ›)・検索結果・管理画面 | 「もっと見る」・無限スクロール・タイムライン |

---

## 画面の形

| | ページ番号 | もっと見る(ボタン) | 無限スクロール |
|---|---|---|---|
| 見た目 | ‹ 前へ 1 2 3 次へ › | 押すと続きが **下に足される** | 下までスクロールすると自動で足される |
| よく見る所 | 検索結果・管理画面 | ブログ・ニュースの一覧、GitHub | X・Instagram などの SNS |
| 良いところ | 「〇ページ目」を URL で共有できる | 自分のペースで読める。ページの一番下にも行ける | 操作が要らない |
| 気になるところ | ページを移るたびに読み直し | 押す手間 | 終わりが見えない。ページの一番下に行けない |

- 「もっと見る」と無限スクロールは、**続きを読む仕組みは同じ**。違うのは「いつ取りに行くか」(押したとき/下に来たとき)だけ

---

## カーソル方式の作り方(API)

### 1件多く取って「続きがあるか」を知る

```ts
const rows = await prisma.post.findMany({
  where: { AND: [where, afterCursor] },
  orderBy: [{ createdAt: "desc" }, { id: "desc" }],
  take: limit + 1, // ← 21件取る
});
const hasMore = rows.length > limit; // 21件目があれば続きあり
const posts = rows.slice(0, limit); // 返すのは20件
return { posts, nextCursor: hasMore ? posts[posts.length - 1].uuid : null };
```

- 全部の件数を数える(COUNT)より軽い

### 並び順は「必ず1通りに決まる」ようにする

```ts
// cursor の記事より後ろ(古い方)
afterCursor = {
  OR: [
    { createdAt: { lt: last.createdAt } },
    { createdAt: last.createdAt, id: { lt: last.id } }, // 同じ日時なら id で決める
  ],
};
```

- 日時だけで並べると、**同じ日時の記事** の順番が決まらず、ページの境目で抜けたり2回出たりする
- → 「日時 → 同じなら id」のように、重ならない値を最後に足して、順番を1通りにする

### limit はチェックして上限を付ける

- `?limit=100000` で全件取られないように、zod で 1〜50 に制限(無ければ20)

---

## nextCursor の2つの役目

API は記事と一緒に `nextCursor` を返す。この1つの値で、2つのことが分かる。

| `nextCursor` の値 | 意味 | 画面では |
|---|---|---|
| `null` | まだ表示していない記事は **もう無い** | 「もっと見る」を出さない |
| `"abc…"`(記事の uuid) | まだ表示していない記事が **ある**。続きは **この記事の次から** | 「もっと見る」を出す。押したら `?cursor=abc…` で続きを取る |

- **続きがあるか** → `null` かどうか
- **どこから続きを読むか** → 中の値(今表示している最後の記事)

API がそれを知る方法は、上の「1件多く取る」:

```
21件取れた → 続きがある → 20件だけ返し、nextCursor に20件目の uuid
20件以下  → 続きは無い → 全部返し、nextCursor は null
```

---

## フロントエンドと API の役割分担

| | API(Hono) | フロントエンド(Next.js) |
|---|---|---|
| 役目 | **何件ずつ・どこから** を決めて渡す | **いつ続きを取りに行って、どう見せるか** を決める |
| 変えたこと | 全件 → 20件ずつ。`?cursor=`・`?limit=` を受け取り、`nextCursor` を返す | 最初の20件は今までどおりサーバーで並べ、`nextCursor` があれば「もっと見る」。押したら続きを取って下に足す |
| ファイル | `postList.ts`、`routes/posts.ts`・`groups.ts` | `lib/postDates.ts`、`PostList.tsx`、`PostItems.tsx`(新規) |

```
① ページを開く(SSR)
   web サーバー ──GET /posts?author=me──→ API
   web サーバー ←── 20件 + nextCursor ── API   → HTML にしてブラウザへ

②「もっと見る」を押す(CSR)
   ブラウザ ──/api/posts?author=me&cursor=…──→ web の中継口 ──→ API
   ブラウザ ←──────── 次の20件 + nextCursor ─────────────── API   → 一覧の下に足す
```

→ 役割が分かれているので、無限スクロールに変えたくなっても **API はそのまま**、フロントエンドだけ直せばよい

---

## 画面の作り方(SSR + CSR)

- **最初の20件はサーバーで作る(SSR)**: 今までどおり速く出る
- **続きはブラウザから取る(CSR)**: React Query の `useInfiniteQuery`

```tsx
const query = useInfiniteQuery({
  queryKey: ["posts", apiPath, nextCursor],
  queryFn: ({ pageParam }) => apiGet(`${apiPath}?cursor=${pageParam}`),
  initialPageParam: nextCursor, // 1回目は、サーバーから受け取った続きの目印から
  getNextPageParam: (lastPage) => lastPage.nextCursor ?? undefined, // undefined なら「続きなし」
  enabled: started, // 「もっと見る」を押すまでは取りに行かない
});

query.data?.pages;     // 読んだページの配列 → flatMap で1つの一覧にする
query.fetchNextPage(); // 次のページを読む
query.hasNextPage;     // 続きがあるか(ボタンを出すか)
query.isFetching;      // 読み込み中か(「読み込み中...」)
```

- `useInfiniteQuery` は、**何ページ目まで読んだか・読み込み中・エラー** を全部持ってくれる
- 期間や検索が変わったら、`key` を変えてコンポーネントを作り直し、読んだ続きを捨てる

### つまずいたこと: サーバーコンポーネントから関数は渡せない

```tsx
// ✘ サーバーコンポーネント → クライアントコンポーネントに関数を渡すとエラー
<PostItems postHref={(uuid) => `/posts/${uuid}?from=...`} />
// ○ 文字列などのデータで渡し、関数はクライアント側で作る
<PostItems from="/posts?date=2026-12-04" />
```

- サーバーからブラウザに送れるのは、JSON のように **データにできるもの** だけ(文字列・数字・配列・Date など)。関数は送れない

---

## テスト用のデータを作るスクリプト

100件の記事を手で作るのは大変なので、スクリプトで作った(seed)。

- 普段のデータに混ざらないよう、**テスト用のユーザーとグループを作り、その中だけ** に作る
- **消すためのスクリプトも一緒に作る**(`--clean`)。テスト用ユーザーに関わるものだけを消す
- いきなり本番に近い DB(Pi)で動かさず、**先にテスト用の DB で、作る・消すの両方を試す**

---

## Noname では？

**2026-12-04 に入れた**(API の非機能要件 (4))。カーソル方式 + 「もっと見る」ボタン。

| 場所 | 内容 |
|---|---|
| `packages/shared` | `postPageSchema`(`?cursor=` は記事の uuid、`?limit=` は1〜50で無ければ20) |
| `apps/api/src/postList.ts` | 21件取って `nextCursor` を返す。並び順は「作った日時 → id」の新しい順 |
| `GET /posts`・`GET /groups/:id/posts` | `?cursor=`・`?limit=` を受け取る |
| `apps/web/src/components/PostItems.tsx` | 一覧の中身と「もっと見る」(`useInfiniteQuery`)。続きは中継口(`/api/...`)経由 |
| `e2e/post-pagination.spec.ts` | 21件作り、最初は20件/押すと21件目が足されてボタンが消える |
| `scripts/seed-test-posts.mts` | `npm run db:seed:test` でテスト用の100件、`npm run db:seed:test:clean` で消す |

- ボタンにしたのは、日記や記事を **ゆっくり読む** 一覧だから。あとで無限スクロールにしたくなっても、きっかけ(押したとき → 下に来たとき)を差し替えるだけで済む
- 関連: [react-query.md](../2026-11-29/react-query.md)、[ssr-csr.md](../2026-12-02/ssr-csr.md)、[playwright.md](../2026-12-03/playwright.md)
