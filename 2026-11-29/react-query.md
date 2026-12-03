# React Query / TanStack Query(2026-11-29)

**サーバーから取ってきたデータを、ブラウザ側で上手に扱うためのライブラリ**。今の正式名は TanStack Query。

---

## 送受信はしない。結果を管理する係

通信そのものは `fetch`(や axios)がやる。React Query は **いつ取りに行くか・結果をどう取っておくか** を決める。

| 担当 | やること |
|---|---|
| `fetch` | サーバーにデータを送る・受け取る(**配達員**) |
| React Query | いつ取りに行くか、キャッシュ、古くなったら取り直す、読み込み中・エラーの管理(**受付**) |

名前の「Query」は **問い合わせ(データを読む)** の意味(SQL の SELECT を「クエリ」と呼ぶのと同じ)。

- **Query**(`useQuery`): データを **読む**
- **Mutation**(`useMutation`): データを **変える**(作成・更新・削除)

## 書き方の比較(記事一覧 + 投稿したら更新)

### useEffect

```tsx
const [posts, setPosts] = useState<Post[]>([]);
const [isLoading, setIsLoading] = useState(true);
const [error, setError] = useState<Error | null>(null);

useEffect(() => {
  let ignore = false;
  fetch("/api/posts")
    .then((r) => r.json())
    .then((data) => { if (!ignore) setPosts(data); })
    .catch((e) => { if (!ignore) setError(e); })
    .finally(() => { if (!ignore) setIsLoading(false); });
  return () => { ignore = true; };
}, []);
// + 投稿後に取り直す関数、投稿中の状態… を自分で作る
```

### React Query

```tsx
const queryClient = useQueryClient();

const { data: posts, isPending, error } = useQuery({
  queryKey: ["posts"],   // このデータの名前(キャッシュの鍵)
  queryFn: fetchPosts,   // 実際の通信は自分で書く
});

const createPost = useMutation({
  mutationFn: (title: string) => fetch("/api/posts", { method: "POST", body: JSON.stringify({ title }) }),
  // 投稿できたら "posts" を古いことにする → 自動で取り直す
  onSuccess: () => queryClient.invalidateQueries({ queryKey: ["posts"] }),
});
```

※ アプリ全体を `QueryClientProvider` で一度だけ包む準備が必要。

| | useEffect | React Query |
|---|---|---|
| 状態(データ・読み込み中・エラー・投稿中) | `useState` を自分で管理 | 自動で用意される |
| 遅れて届いた古い返事 | `ignore` で自分で対策 | 自動 |
| 投稿後の更新 | 取り直す関数を自分で呼ぶ | `invalidateQueries` の1行 |
| 別の画面で同じデータ | もう一度取りに行く | キャッシュを使い回す |
| 別タブから戻ったら新しくする | 自分で作る | 最初から入っている |

→ **書き忘れると不具合になるところ** を引き受けてくれるのが大きい。

---

## ignore: 遅れて届いた古い返事を捨てる目印

### 困る場面

```
0.0秒  グループAを開く → Aの記事を取りに行く(遅い…)
0.3秒  グループBに切り替え → Bの記事を取りに行く
0.5秒  Bの記事が届く → 表示 ✅
1.2秒  遅れてAの記事が届く → 画面がAで上書きされる ❌
```

通信は届く順番が保証されない。

### ignore の動き

**`ignore` はリクエストごとに別々にある**(useEffect が動くたびに `let ignore = false` が新しく作られる)。

```
0.0秒  useEffect が動く: ignore(A用) = false、Aを取りに行く
0.3秒  groupId が A → B に変わる
       ① 片付け: ignore(A用) = true    ← 切り替えた瞬間に A は不要になる
       ② useEffect が動く: ignore(B用) = false、Bを取りに行く
0.5秒  Bが届く → ignore(B用) は false → 表示 ✅
1.2秒  Aが届く → ignore(A用) は true → 捨てる 🗑️
```

```tsx
useEffect(() => {
  let ignore = false;            // 動くたびに新しい ignore が作られる
  fetch(`/api/groups/${groupId}/posts`)
    .then((r) => r.json())
    .then((data) => {
      if (!ignore) setPosts(data); // 自分の回の ignore を見る
    });
  return () => {
    ignore = true;               // 次の回が始まる前に、自分の回の ignore を true にする
  };
}, [groupId]);
```

関数の中で作った変数を、後から実行される関数(`.then` や `return` の関数)が覚えている仕組み = **クロージャ**。

### 片付け関数(クリーンアップ関数)

useEffect の中で `return` した関数は **自分では呼ばない**。React が預かっておき、次のときに **自動で呼ぶ**。

1. **依存配列の値が変わったとき**(`[groupId]` が A → B): 次の useEffect を動かす **直前に** 前の回の片付けを呼ぶ
2. **コンポーネントが画面から消えるとき**(別ページへの移動など)

→ 「次に切り替わるときに、React にこれを実行してもらう」予約のようなもの。

```tsx
// よくある使い方: 画面を離れたらタイマーを止める
useEffect(() => {
  const timer = setInterval(() => console.log("1秒たった"), 1000);
  return () => clearInterval(timer);
}, []);
```

---

## キャッシュの使い回し: 一度取ったデータを覚えておく

```
【useEffect】
ホームを開く → 取りに行く(読み込み中…)→ 表示
グループに移動 → ホームに戻る → また取りに行く(また読み込み中…)

【React Query】
ホームを開く → 取りに行く(読み込み中…)→ 表示 & ["posts"] として覚える
グループに移動 → ホームに戻る → 覚えているデータをすぐ表示 ✨
                               同時に裏で取り直し、変わっていたら差し替える
```

- 戻ったとき、読み込み中を待たずにすぐ表示
- 裏で取り直すので、古いままにならない
- サイドバーとメイン画面の両方で `["posts"]` を使えば、通信は1回で両方に出る

例え: useEffect は **見るたびに図書館へ借りに行く**。React Query は **借りた本を手元に置いておき、ときどき新しい版が出ていないか確かめる**。

---

## Zustand との違い

| | 扱うもの | 例 |
|---|---|---|
| React Query | **サーバーのデータ**(本物は DB にある) | 記事一覧、グループ |
| Zustand | **ブラウザだけの状態** | 下書き、タイマー |

---

## 追記(2026-12-02): メリットとデメリット

### メリット

| メリット | 内容 |
|---|---|
| 必要なときだけ取る | `enabled` で「開いたときだけ」などを指定できる。使わない人の分は通信しない |
| キャッシュ | `staleTime` の間は取り直さずにすぐ表示。同じ `queryKey` を使う場所が増えても通信は1回 |
| 読み込み中・エラーの状態 | `isPending` / `isError` / `refetch` がもらえる。Skeleton や「もう一度」が数行で書ける |
| 更新後の取り直し | `invalidateQueries` の1行で、その部分だけ新しくなる |
| 自動の再試行・再取得 | 失敗時の再試行、タブに戻ったときや一定時間ごとの取り直し |
| 部分だけ更新できる | SSR はページを丸ごと作り直す(`revalidatePath`)。React Query は変わった部分だけ |
| Devtools | キャッシュの中身といつ取ったかが画面で見える |

### デメリット

| デメリット | 内容 |
|---|---|
| 最初の表示が遅れる | 開いてから取りに行くので、Skeleton が一瞬出る。SSR なら最初から中身がある |
| 仕組みが二重になる | SSR(`revalidatePath`)と React Query(`invalidateQueries`)の両方で更新する。片方を忘れると表示がずれる |
| JavaScript が増える | ブラウザが読み込むファイルが大きくなる |
| キャッシュの扱いが難しい | `staleTime` の間は、ほかの人の変更がすぐには見えない |
| 通信が1回増える | Noname では中継口([bff.md](../2026-12-02/bff.md))を経由するため |

→ **全部を React Query にしない**。開いたときだけ必要なデータ、頻繁に変わるデータにだけ使う。SSR との使い分けは [ssr-csr.md](../2026-12-02/ssr-csr.md)。

## Noname では？

**2026-12-02 に、メンバー一覧のダイアログにだけ入れた**。ほかのページは SSR(Server Components)のまま。

### メンバー一覧を選んだ理由

- 開いたときだけ必要なデータ(前は開かない人の分までサーバーで組み立てていた)
- 除名・管理者の切り替えのあと、ダイアログを開いたまま一覧だけ更新したい
- SEO にも最初の表示にも関係ない(Skeleton が一瞬出ても困らない)
- 範囲が小さく、ほかのページに影響しない

### 作ったもの

| ファイル | 役割 |
|---|---|
| `components/QueryProvider.tsx` | `QueryClient` を作り、`layout.tsx` でアプリ全体を包む。`staleTime` 30秒、再試行1回 |
| `app/api/[...path]/route.ts` | 中継口(BFF)。GET だけを API に転送([bff.md](../2026-12-02/bff.md)) |
| `lib/apiClient.ts` | ブラウザ用の `apiGet()`。axios ではなく fetch を薄く包んだ。失敗したら例外を投げる |
| `groups/[id]/useGroupMembers.ts` | カスタムフック。`useGroupMembers`(`useQuery`、開いたときだけ)と `useMemberAction`(サーバーアクションを `useMutation` で包み、成功したら `invalidateQueries`) |
| `groups/[id]/MembersDialog.tsx` | 取得中は Skeleton([skeleton.md](../2026-12-02/skeleton.md))、失敗したら「もう一度読み込む」 |

### 前に「要らない」と書いた理由(今も、ほかのページには当てはまる)

| やりたいこと | React Query | Next.js(SSR) |
|---|---|---|
| データを取る | `useQuery` | Server Component で `await` |
| データを変える | `useMutation` | サーバーアクション |
| 変えた後に更新 | `invalidateQueries` | `revalidatePath` |
| 戻ったときすぐ表示 | キャッシュ | Router Cache |

### 今後の候補

- 検索(Debounce と組み合わせる)
- 新着のお知らせ・コメント(一定時間ごとに取り直す)
- 投稿一覧の無限スクロール(`useInfiniteQuery`)
