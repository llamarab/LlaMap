# zod(2026-11-29)

**データの形とルール(スキーマ)を決めて、合っているかをチェックするライブラリ**(TypeScript 向け)。

---

## 基本の書き方

```ts
import { z } from "zod";

const signupSchema = z.object({
  username: z.string().min(1, "ユーザー名を入力してください").max(20),
  email: z.string().email("メールアドレスの形が正しくありません"),
  password: z.string().min(8, "8文字以上にしてください"),
});

const result = signupSchema.safeParse(data);
if (!result.success) {
  console.log(result.error.issues); // どこがどうダメだったか
} else {
  console.log(result.data); // チェック済みのデータ
}

// ルールから型も作れる
type Signup = z.infer<typeof signupSchema>;
```

## うれしいところ

1. **ルールから型が自動で作れる** → ルールと型がずれない
2. **実行時に中身を確かめる** → TypeScript の型は実行時には消えるので、外から来るデータは何も保証されていない
3. **ブラウザとサーバーで同じルールを使える**

## 一番大事な役割: DB に渡す前の関所

```
ブラウザ ──送信──▶ サーバーアクション ──▶ Prisma ──▶ DB
  ↑                   ↑
  zod(任意)           zod(必須)
  すぐエラーを見せる      DB に渡す前に止める
```

| 使う場所 | 目的 |
|---|---|
| クライアント(送る前) | ユーザーにすぐエラーを見せる → **使いやすさ** |
| サーバー(受け取った後) | 変なデータを DB に入れない → **安全** |

ブラウザのチェックは回避できる(開発者ツール、サーバーへの直接送信)ので、**サーバー側のチェックは必須**。
クライアント側は「親切のための追加」。

---

## zod を使わない場合、間違った型が来たらどうなる？

前提: フォームから来る値(`FormData`)は **全部文字列**。サーバーアクションは誰でも好きな中身で直接呼べる。

関門は3つある。

1. **自分のコード**: `String(...)` や `Number(...)` で変換する(ここでは止まらない)
2. **Prisma**: 実行時にも型をチェックする(ここでほぼ止まる)
3. **MariaDB**: 文字数など Prisma が見ないものを判断する

### Prisma に間違った型を渡した結果(実際に試した)

| 渡した値 | 結果 |
|---|---|
| `"abc"`(文字列) | ❌ `PrismaClientValidationError` |
| `NaN`(`Number("abc")`) | ❌ `PrismaClientValidationError`(値が無い扱い) |
| `"1"`(数字の文字列) | ⭕ 通る |

→ DB に変なデータは入らないが、例外でエラー画面になる(親切なメッセージにはならない)。

### MariaDB で文字数オーバー(`VARCHAR(255)` に 300 文字)

- strict モード(最近の既定): エラーにして入れない
- strict モードでない: **黙って 255 文字に切り詰める**

### まとめ

| | zod なし | zod あり |
|---|---|---|
| 型が違う | Prisma が例外 → エラー画面 | 最初に弾いて、わかりやすいメッセージ |
| 型は合っているが中身がダメ(空文字・長すぎる・形が変) | **素通り**(自分でチェックしない限り) | ルールで弾ける |

Noname の `if (!name) return { message: ... }` も「DB に渡す前のチェック」。zod はそれをまとめて書けるようにする道具。

---

## Noname に入れてみた(サーバー側のチェック)

ルールは `src/lib/validation.ts` に1か所にまとめた。各 `actions.ts` は、そのルールを呼ぶだけにしている。

- `validation.ts`：チェックの仕方と、エラーのときに表示する文言
- `limits.ts`：文字数の上限の数字だけ(ユーザー名20、グループ名50 など)
- `actions.ts`：`safeParse` でチェックして、ダメならメッセージを返す

`limits.ts` を分けた理由は、フォームの `maxLength` でも同じ数字を使いたいから。
`validation.ts` をブラウザ側で読み込むと、zod ごとブラウザに送られて重くなる。数字だけのファイルなら軽い。

```ts
// validation.ts
function requiredText(label: string, max: number) {
  return z
    .string("入力内容が正しくありません")
    .trim()
    .min(1, `${label}を入力してください`)
    .max(max, `${label}は${max}文字以内で入力してください`);
}

export const createGroupSchema = z.object({
  name: requiredText("グループ名", LIMITS.groupName),
  description: optionalText("グループの説明", LIMITS.groupDescription),
});

// actions.ts
const parsed = createGroupSchema.safeParse({
  name: formData.get("name"),
  description: formData.get("description"),
});
if (!parsed.success) {
  return { message: firstError(parsed.error) }; // 最初のエラーの文言だけ表示する
}
const { name, description } = parsed.data; // trim 済み・チェック済み
```

### よく使った書き方(zod 4)

| 書き方 | 意味 |
|---|---|
| `z.string(msg)` | 文字列でなければ msg(`null` もここで弾ける) |
| `.trim()` | 前後の空白を除いてからチェックする |
| `.min(1, msg)` / `.max(n, msg)` | 文字数。絵文字も1文字と数える(MariaDB と同じ) |
| `.pipe(z.email(msg))` | trim してからメールの形式をチェック |
| `z.uuid(msg)` | UUID の形式 |
| `.regex(/^[1-9][0-9]*$/)` + `.transform(Number)` | 数字の文字列 → 数値に変換 |
| `z.enum(["admin", "member"])` | 決まった値のどれか |
| `.optional().default("")` | 値が無ければ `""` にする |

`z.coerce.number()` も試したが、`"abc"` を渡すとエラー文が英語になった。そのため ID は「正規表現でチェック → 変換」にした。

---

## 2つの段階で入れた

| 段階 | 対象 | ダメなとき |
|---|---|---|
| 第1段階 | 手で入力するフォーム(登録、ログイン、グループ作成、投稿など) | 画面に赤字でメッセージ |
| 第2段階 | ボタンだけで送る値(除名、権限変更、削除、参加など)と、URL の ID | ボタン：「不正な操作です」で止める(例外)<br>URL：404 にする |

ボタンだけで送る値は、hidden の項目などでユーザーが手で入力しない。おかしな値が来るのは書き換えられたときだけなので、親切なメッセージは出さずに止めている。

```ts
// ボタン操作用：おかしければ例外
export function parseOrThrow(schema, input) { ... throw new Error("不正な操作です"); }

// URL 用：おかしければ null → ページ側で notFound()
const groupId = parseParam(groupIdParam, id);
if (groupId === null) notFound();
```

入れる前は `/groups/abc` を開くと `Number("abc")` が `NaN` になって Prisma が例外を出し、**500 エラー**になっていた。今は **404** になる。

---

## ブラウザのチェックとサーバーのチェック

パスワードに2文字だけ入れて送ると「このテキストは8文字以上で指定してください」と出る。
これは zod ではなく、**ブラウザが HTML の `minLength` を見て出しているメッセージ**。

```
送信ボタン
  ↓
① ブラウザ(required / minLength / maxLength / type="email")
  └ NG → ブラウザの吹き出し。サーバーには送らない
  ↓
② サーバー(zod)
  └ NG → validation.ts の文言を赤字で表示
  ↓
DB
```

- 文言はブラウザが用意しているので、Chrome・Safari・言語設定で変わる
- ①は開発者ツールで消せるので、②が本当の関所
- 自分の文言をブラウザ側でも出したいなら、React Hook Form + zod([react-hook-form.md](react-hook-form.md))

---

## zod で守れるもの・守れないもの

開発者ツールで hidden の値を書き換えられたときは、2パターンある。

| 書き換え方 | 例 | 守っているもの |
|---|---|---|
| 形がおかしい値 | `userId="abc"` | **zod**(値を見るだけで判断できる) |
| 形は正しい、別の人の ID | `userId="7"`、自分が管理者でないグループの `groupId` | **actions.ts の権限チェック**(DB を見ないと判断できない) |

権限チェックのポイントは、**「誰が操作しているか」をフォームではなく Cookie のセッションから取る**こと。

```ts
const user = await getCurrentUser(); // 操作している本人(Cookie から)

const myMembership = await prisma.groupMembership.findUnique({
  where: { groupId_userId: { groupId, userId: user.id } },
});
if (!myMembership || myMembership.role !== "admin") {
  throw new Error("権限がありません");
}
```

- 判断に使う DB のデータ：`group_memberships.role`、`group_table.created_by`、`posts.author_id` など
- 守っているのは DB の制約ではなく、この **if 文**。消すと他人を除名できてしまう
- 権限チェックが無いせいで他人のデータを操作できる脆弱性を **IDOR**(不適切な直接オブジェクト参照)という

```
フォームの値
  ↓
① zod          … 値の形は正しいか？
  ↓
② 権限チェック  … この人に許された操作か？(DB を見る)
  ↓
DB の操作
```

### ユーザー ID の中身

- `users.id` は登録順に DB が付ける通し番号(`BIGINT` の `AUTO_INCREMENT`)。意味のある情報は入っていない
- 削除された番号は再利用されないので、抜けがある(1, 4, 5, …)
- Prisma では `BIGINT` を JavaScript の `bigint`(`12n`)で扱う。普通の `number` は16桁を超えると正確に表せないため
- zod のルールでも `.transform((v) => BigInt(v))` で `bigint` にして、そのまま Prisma に渡している

---

## Noname では？

使っている(2026-11-29 に導入)。

- サーバー側のチェック：`src/lib/validation.ts` のルールを、すべての Server Actions とページの URL で使っている
- まだブラウザ側では使っていない(ブラウザ側は HTML の `minLength` などだけ)。自分の文言をブラウザでも出したくなったら、React Hook Form と一緒に入れる
- API を分ける(②)ときは、`validation.ts` をフロントと API の両方から使い回せる([api-separation.md](api-separation.md))
