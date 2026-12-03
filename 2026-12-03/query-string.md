# クエリ文字列(2026-12-03)

**URL の `?` より後ろに付ける「名前=値」の組**。クエリパラメータとも呼ぶ。同じページに、表示の条件や戻り先などの情報を渡すのに使う。

---

## 形

```
https://example.com/groups/3?date=2026-12-01&view=card
                    ───┬───  ──────────┬──────────────
                     パス         クエリ文字列
```

- `?` から始まり、組は `&` でつなぐ
- `/` や `?` など URL で特別な意味を持つ文字は、`encodeURIComponent` でエンコードする(`/` → `%2F`、`?` → `%3F`)

```ts
`/posts/abc?from=${encodeURIComponent("/groups/3?date=2026-12-01")}`
// → /posts/abc?from=%2Fgroups%2F3%3Fdate%3D2026-12-01
```

## よく使う場面

| 場面 | 例 |
|---|---|
| 表示の条件(絞り込み・並び順・ページ番号) | `?date=2026-12-01`、`?page=2`、`?q=検索語` |
| 戻り先 | `/login?next=/groups/3`(ログインしたら元のページへ) |
| 状態の合図 | `?loginRequired=true` |

- URL に入っているので、**リロードしても、リンクを共有しても同じ表示になる**(state やlocalStorage との違い)
- 見られても困らない情報だけを入れる(パスワードやトークンは入れない。履歴やログに残る)

## Next.js(App Router)での読み方

```tsx
// Server Component(page.tsx): props の searchParams
export default async function Page({
  searchParams,
}: {
  searchParams: Promise<{ [key: string]: string | string[] | undefined }>;
}) {
  const { date } = await searchParams; // 同じ名前が2回あると配列になるので、型は string | string[] | undefined
}

// Client Component: useSearchParams()
const searchParams = useSearchParams();
searchParams.get("date");
```

---

## 戻り先に使うときの注意: オープンリダイレクト

**`?next=` や `?from=` の値をそのまま `redirect()` すると、外のサイトへ飛ばされる罠のリンクを作られてしまう**。

```
https://noname.example/login?next=https://evil.example   ← ログインしたら偽サイトへ
```

対策は「サイトの中のパスだけを通す」こと。

| 値 | 通す? | 理由 |
|---|---|---|
| `/groups/3` | ○ | サイト内のパス |
| `https://evil.example` | × | `/` で始まらない |
| `//evil.example` | × | ブラウザは `https://evil.example` として扱う |
| `/\evil.example` | × | ブラウザによっては `\` を `/` に読み替えて `//evil.example` になる |
| 改行などの制御文字 | × | ヘッダーの細工に使われることがある |

さらに、**行き先の種類を絞る** と安全(「一覧のページだけ」など)。

---

## Noname では？

クエリ文字列をいくつかの場所で使っている(フロントエンドの非機能要件 (5))。

| 使っている所 | クエリ | 役割 |
|---|---|---|
| グループページ・投稿一覧 | `?date=2026-12-01` / `?month=2026-11` / `?date=all` | 日付ごと・月ごと・すべての切り替え |
| ログインページ | `?next=/groups/3` | ログインしたら元のページへ戻す(`proxy.ts` が付ける) |
| 記事ページ | `?from=/groups/3?date=2026-12-01` | 記事を削除したあと、開いた一覧へ戻す(2026-12-03) |

### 削除のあとの戻り先(2026-12-03)

```
/groups/3?date=2026-12-01 → 記事を開く(/posts/abc?from=…) → 削除 → /groups/3?date=2026-12-01 に戻る
```

- `PostList.tsx` が記事へのリンクに `?from=<今の一覧の URL>` を付ける(`postDates.ts` の `periodHref()`)
- 記事ページ → 「…」メニュー → 削除の確認ダイアログの hidden input → `deletePost` と受け渡す
- `from` は `nextPath.ts` の `getSafePostListPath()` で確かめる。`getSafeNextPath()`(オープンリダイレクト対策)に加えて、`/posts` と `/groups/数字` だけに絞っている
- `from` が無い・おかしいときは `/posts`(自分の投稿一覧)へ。URL を直接開いたときや、編集から戻ってきたとき
- 戻ると、トースト「投稿を削除しました」が出る([toast.md](../2026-12-02/toast.md))

関連: [local-storage.md](local-storage.md)(URL に入れるか、ブラウザに保存するか)
