# SSR と CSR(2026-12-02)

**HTML をサーバーで組み立てて送るのが SSR、ブラウザで JavaScript が組み立てるのが CSR**。1つのアプリ(1つのページ)の中で混ぜて使い分ける。

---

## 流れの違い

```
SSR:  ブラウザ → サーバー(データを取って HTML を組み立てる)→ 完成した HTML が届く → すぐ見える
CSR:  ブラウザ → 空っぽの HTML + JS が届く → ブラウザで JS が動いてデータを取る → やっと見える
```

## 比較

| | SSR(Server Side Rendering) | CSR(Client Side Rendering) |
|---|---|---|
| HTML を作る場所 | サーバー | ブラウザ |
| 最初の表示 | 速い。中身が最初から入っている | 遅め。JS が動くまで空か Skeleton |
| SEO(検索エンジン) | 強い。検索エンジンが中身を読める | 弱め |
| データを取る場所 | サーバー(API や DB が近く、秘密の情報も扱える) | ブラウザ(中継口や公開 API が必要) |
| 画面の一部だけ更新 | 苦手。ページを作り直す | 得意 |
| サーバーの負担 | アクセスのたびに組み立てるので重め | 軽い |
| 向いているページ | LP、記事ページ、最初から中身が必要なページ | ログイン後の操作画面、開いたときだけ出る部分 |

→ **SSR で最初から中身を出せない部分(CSR)を、Skeleton([skeleton.md](skeleton.md))で待ちやすくする**、という組み合わせになる。

---

## Next.js(App Router)での SSR

`getServerSideProps` は **古い書き方(Pages Router)**。今は **Server Components が標準で SSR**。

```tsx
// "use client" が付いていない = Server Component(サーバーで動く)
export default async function GroupDetailPage() {
  const group = await getGroup(groupId); // サーバーで API からデータを取る
  return <h1>{group.name}</h1>;          // 中身入りの HTML になって届く
}
```

- `"use client"` が **ない** → サーバーで動く(SSR)
- `"use client"` が **ある** → ブラウザでも動く(クリックや `useState` が使える)

## 注意: 「"use client" = CSR」ではない

- `"use client"` は「ブラウザでも動く(操作に反応できる)」という意味
- `"use client"` のコンポーネントも、**最初の HTML はサーバーで作られる**
- データをサーバーから props で受け取っているなら、データの取り方は SSR のまま
- この意味での CSR は、**データをブラウザで取りに行く**(React Query など)ところだけ

---

## Noname では？

**ほとんど SSR で、CSR はメンバー一覧のダイアログだけ**(2026-12-02 に React Query を入れた。[react-query.md](../2026-11-29/react-query.md))。

| 場所 | 方式 |
|---|---|
| グループページ・投稿一覧・記事ページ・`/home`・サイドバー | SSR(`page.tsx` などでサーバーから取る) |
| メンバー一覧のダイアログ | CSR(開いたときにブラウザが `/api/groups/:id` を取る。[bff.md](bff.md)) |

1つのページの中で混ざっている。

```
グループページ(SSR)
├─ グループ名・説明 …… サーバーで組み立て済み
├─ 投稿一覧 ………………… サーバーで組み立て済み
└─ ランチャー → メンバー一覧 …… 開いたらブラウザで取る(CSR)
```

- **使い分けの基準**は「いつ必要になるか」と「どこだけ更新したいか」。最初から読みたいもの(投稿・記事)は SSR、あとから開く・その部分だけ更新したいものは CSR
- **SEO**: noname はログインしないと見られないので、今は SEO の出番がない。サービス紹介の LP を作るなら、そこを SSR にして検索に引っかかるようにする
- フロントエンドの非機能要件 (14)「SSR / CSR の使い分け」の説明にそのまま使える
