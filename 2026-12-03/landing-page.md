# LP と SEO(2026-12-03)

**LP(ランディングページ)は、初めて来た人に「どんなサービスか」を伝えて、登録へ案内する入口のページ**。検索エンジンに読んでもらうため、サーバーで HTML を作る(SSR)。

---

## LP に載せるもの

よくある並びは、上から次のとおり。

- **一番上(ヒーロー)**: ひとことの説明と、一番押してほしいボタン(新規登録)
- **特徴**: できることを3つくらい。カードで横に並べる
- **使い方**: 始めるまでのステップを3つくらい
- **最後にもう一度ボタン**: 読み終わった所で押せるように

---

## なぜ SSR なのか

検索エンジンのロボットは、届いた HTML を読んで、そのページに何が書いてあるかを判断する([ssr-csr.md](../2026-12-02/ssr-csr.md))。

| | SSR | CSR |
|---|---|---|
| 最初に届く HTML | 文が全部入っている | ほぼ空っぽ(JS が動いてから文が入る) |
| 検索エンジン | そのまま読める | JS を動かさないと読めない(読まれないこともある) |

→ **LP のように「検索で見つけてほしいページ」は SSR**。ログインしないと見られないページは、そもそも検索に出さない。

---

## Next.js でのやり方

### metadata(タブの文字・検索結果の説明)

```ts
// layout.tsx: サイト全体の既定
export const metadata: Metadata = {
  title: { default: "招待制グループブログ", template: "%s | 招待制グループブログ" },
  description: "招待した人だけがグループに入れる、クローズドなブログです。…",
  openGraph: { siteName: "…", title: "…", description: "…", type: "website" }, // SNS でリンクを貼ったときの表示
};

// login/page.tsx: ページごとに title だけ決める → 「ログイン | 招待制グループブログ」
export const metadata: Metadata = { title: "ログイン" };

// page.tsx(LP): template を使わず、そのままの title にする
export const metadata: Metadata = { title: { absolute: "招待制グループブログ - …" } };
```

- `title.template` の `%s` に、各ページの `title` が入る
- `description` は、検索結果でタイトルの下に出る説明文

### robots.ts(検索エンジンへの案内)

`app/robots.ts` を置くと、`/robots.txt` が作られる。

```ts
export default function robots(): MetadataRoute.Robots {
  return {
    rules: { userAgent: "*", allow: ["/$", "/login", "/signup"], disallow: "/" },
  };
}
```

- `disallow: "/"`: 基本は全部、検索エンジンに見せない
- `allow`: その中で、見せてよいページだけを許す。**`/$` は「`/` だけ」**(`/` と書くと、`/` で始まる全部のページになる)
- robots.txt は「お願い」なので、守らないロボットもいる。見せたくないページは、ログインで守るのが本筋

---

## Noname では？

**2026-12-03 に作った**(フロントエンドの非機能要件 (14))。

| | 変更前 | 変更後 |
|---|---|---|
| ログインしていない人が `/` を開く | `/login` に移る | **LP を表示** |
| ログイン中の人が `/` を開く | `/home` に移る | `/home` に移る(同じ) |

- `app/page.tsx`: LP。ログイン中なら `redirect("/home")`
- `proxy.ts`: `/` と `/robots.txt` を、ログインしなくても開けるページ(`PUBLIC_PATHS`)に入れた。入れないと、robots.txt までログイン画面に飛ばされる
- `lib/site.ts`: サイト名と説明を1か所にまとめた(タブ・検索結果・LP で使う)。今までのタブの文字は「Create Next App」のままだった
- LP の文はたたき台。ドメインを取ったら `metadataBase`(OGP 画像などの URL の元)と `sitemap.ts` も検討する
- E2E テスト: LP が出る/ログイン中は `/home` へ/robots.txt の中身([playwright.md](playwright.md))
