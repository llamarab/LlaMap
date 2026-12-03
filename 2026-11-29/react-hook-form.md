# React Hook Form(2026-11-29)

React で **フォームを扱うためのライブラリ**。入力値の管理・バリデーション(入力チェック)・エラー表示をまとめて楽にする。

---

## 基本の書き方

```tsx
import { useForm } from "react-hook-form";

type Form = { title: string; body: string };

function PostForm() {
  const { register, handleSubmit, formState: { errors } } = useForm<Form>();
  const onSubmit = (data: Form) => console.log(data); // { title, body }

  return (
    <form onSubmit={handleSubmit(onSubmit)}>
      <input {...register("title", { required: "タイトルを入力してください" })} />
      {errors.title && <p>{errors.title.message}</p>}
      <button type="submit">投稿する</button>
    </form>
  );
}
```

- `register("title")`: 入力欄をフォームに登録する(値を集めてくれる)
- `handleSubmit`: 送信時にチェック → OK なら `onSubmit` にデータを渡す
- `errors`: どの欄がどんな理由でダメだったか

## 特徴

- **速い**: 入力値をブラウザ(DOM)に持たせたままにするので、1文字ごとの描き直しが少ない
- **入力中にエラーを出せる**: 送信前に「必須です」などをその場で表示
- **zod と組み合わせやすい**: `useForm({ resolver: zodResolver(schema) })`([zod.md](zod.md) を参照)

## Noname の今の書き方との違い

今は **サーバーアクション + `useActionState`**(チェックはサーバーで、送信後)。

| | 今の Noname | React Hook Form |
|---|---|---|
| チェックする場所 | サーバー(送信後) | ブラウザ(入力中・送信前) |
| エラーが出るタイミング | 送信して戻ってきたとき | すぐ |
| JavaScript なしで動く | 動く | 動かない |

## Noname では？

今は要らない(項目が少なく、`required` / `maxLength` とサーバーのチェックで足りている)。
**アカウント登録を作り込むとき**に検討する。

- パスワードと確認用が一致するか
- パスワードの強さ(8文字以上など)
- メールアドレスの形式
- ユーザー名がもう使われていないか

※ 入れても **サーバー側のチェックは消せない**(ブラウザのチェックは回避できるため)
