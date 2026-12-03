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

---

## 追記(2026-12-03): zod と組み合わせて、サーバーアクションを呼ぶ

React Hook Form は **フォームの状態を管理するライブラリ** で、入力チェックはその仕事の1つ。

| 担当 | やること |
|---|---|
| zod | 「何が正しいか」というルールと文 |
| React Hook Form | いつチェックして、エラーをどこに出して、いつ送るか |

### 書き方

```tsx
const [state, formAction] = useActionState(registerUser, initialState); // サーバーのエラー用
const [pending, startTransition] = useTransition();

const { register, handleSubmit, formState: { errors } } = useForm<FormInput, unknown, FormOutput>({
  resolver: zodResolver(signupFormSchema), // ルールはサーバーと共通の zod スキーマ
  mode: "onTouched",                       // 離れたときにチェック、そのあとは入力のたびに
});

// チェックが全部通ったときだけ呼ばれる → いつものサーバーアクションに FormData で渡す
function onValid(values: FormOutput) {
  const formData = new FormData();
  formData.set("email", values.email);
  startTransition(() => formAction(formData));
}

<form onSubmit={handleSubmit(onValid)} noValidate>  {/* noValidate: ブラウザ標準の吹き出しを使わない */}
  <Input aria-invalid={!!errors.email} aria-describedby="email-error" {...register("email")} />
  <FieldError id="email-error" message={errors.email?.message} />
</form>
```

- `useForm` の型は `<入力の型, 使わない, チェック後の型>`。zod で `trim()` などをしていると、入力と出力の型が変わるため
- サーバーアクションは `startTransition` の中で呼ぶ(`pending` が「送信中」になる)
- ブラウザのチェックが通っても、**サーバーのチェックは残す**。サーバーでしか分からないエラー(メールアドレスの重複など)は `useActionState` の `state` で出す

### mode(いつチェックするか)

| mode | チェックするタイミング |
|---|---|
| `onSubmit`(初期値) | 送信したとき |
| `onBlur` | 入力欄から離れたとき |
| `onChange` | 入力するたび(打ち始めからエラーが出てうるさい) |
| `onTouched` | 最初は離れたとき、そのあとは入力するたび(よく使う) |

### 2つの欄を見比べる(パスワードと確認用)

```ts
export const signupFormSchema = signupSchema
  .extend({ passwordConfirm: z.string().min(1, "確認用のパスワードを入力してください") })
  .refine((d) => d.password === d.passwordConfirm, {
    message: "パスワードが一致しません",
    path: ["passwordConfirm"], // エラーを確認用の欄に付ける
  });
```

**つまずいたこと**: パスワードの欄に `deps: ["passwordConfirm"]`(この欄が変わったら、あの欄もチェックする)を付けたら、**TAB で確認用の欄に移っただけで**「確認用のパスワードを入力してください」が出た。パスワードの欄から離れたときに、まだ触っていない確認用の欄までチェックしていたため。

```ts
register("password", {
  onChange: () => {
    // 確認用の欄を触ったあとだけ見直す
    if (getFieldState("passwordConfirm").isTouched) void trigger("passwordConfirm");
  },
});
```

## Noname では？

**2026-12-03 に、新規登録とログインに入れた**(フロントエンドの非機能要件 (8))。前は「アカウント登録を作り込むときに検討する」としていた。

| ファイル | 内容 |
|---|---|
| `packages/shared/src/validation.ts` | 新規登録の画面用 `signupFormSchema`(`signupSchema` + 確認用のパスワード)。API は今までどおり `signupSchema` |
| `apps/web/src/components/FieldError.tsx` | 入力欄の下に出すエラー(`aria-describedby` で読み上げにも対応) |
| `app/signup/SignupForm.tsx` | 確認用のパスワード付き。確認用はサーバーに送らない |
| `app/login/LoginForm.tsx` | `loginSchema`(空でないかだけ。形式や長さのルールは見せない) |

- サーバーアクションと API のチェックは変えていない(ブラウザのチェックは回避できるため)
- **代わりに、ブラウザで読み込むファイルに zod が入る**。前は避けていた(`limits.ts` に数字だけを分けていた)が、サーバーと同じルール・同じ文を使うことを優先した
- まだ: グループ作成・編集、記事の編集、`/home`(下書きの保存や確認ダイアログが絡むので最後)
- 関連: [zod.md](zod.md)
