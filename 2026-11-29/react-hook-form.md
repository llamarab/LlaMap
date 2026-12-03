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
  mode: "onSubmit",                        // ボタンを押したときにチェック
  reValidateMode: "onSubmit",              // 押したあとも、次に押すまでチェックし直さない
});

// チェックが全部通ったときだけ呼ばれる → いつものサーバーアクションに FormData で渡す
function onValid(values: FormOutput) {
  const formData = new FormData();
  formData.set("email", values.email);
  startTransition(() => formAction(formData));
}

<form onSubmit={handleSubmit(onValid)} noValidate>  {/* noValidate: ブラウザ標準の吹き出しを使わない */}
  <Input
    aria-invalid={!!errors.email}
    aria-describedby="email-error"
    {...register("email", { onChange: () => clearErrors("email") })} // 入力したら、その欄のエラーを消す
  />
  <FieldError id="email-error" message={errors.email?.message} />
</form>
```

- `useForm` の型は `<入力の型, 使わない, チェック後の型>`。zod で `trim()` などをしていると、入力と出力の型が変わるため
- サーバーアクションは `startTransition` の中で呼ぶ(`pending` が「送信中」になる)
- ブラウザのチェックが通っても、**サーバーのチェックは残す**。サーバーでしか分からないエラー(メールアドレスの重複など)は `useActionState` の `state` で出す

### 送り方: フォームの中身をそのまま送る

```tsx
function onValid(_values: FormOutput, e?: BaseSyntheticEvent) {
  const form = e?.target;
  if (!(form instanceof HTMLFormElement)) return;
  startTransition(() => formAction(new FormData(form))); // hidden の uuid や、チェックボックスもそのまま送られる
}
```

- `<form action={...}>` で送ると、React は送ったあとにフォームを空に戻す。`onSubmit` + `handleSubmit` で送ると **空に戻らない** ので、サーバーでエラーになっても書いた内容が残る(前は `key` を変えて入れ直していた)

### mode と reValidateMode(いつチェックするか)

| 設定 | 意味 |
|---|---|
| `mode` | **最初の** チェックのタイミング |
| `reValidateMode` | **ボタンを押したあと** のチェックのタイミング |

| 値 | タイミング |
|---|---|
| `onSubmit` | ボタンを押したとき(`mode` の初期値) |
| `onBlur` | 入力欄から離れたとき |
| `onChange` | 入力するたび(`reValidateMode` の初期値) |
| `onTouched` | 最初は離れたとき、そのあとは入力するたび(`mode` だけで使える) |

### 動きを決めるまでに試したこと

| 試した形 | 感想 |
|---|---|
| `mode: "onTouched"` | TAB で移るだけ、途中まで書いただけでエラーが出る。急かされる感じ |
| `mode: "onSubmit"` + `reValidateMode: "onBlur"` | 押したあとは、欄を離れるたびにまたエラーが出る |
| `mode: "onSubmit"` + `reValidateMode: "onSubmit"` | ボタンを押したときだけ。ただ、直してもエラーが残ったまま |
| **↑ + 入力したら `clearErrors`** | **採用**。押したらまとめて出て、直し始めたその欄のエラーは消える。チェックし直すのは次に押したとき |

→ **チェックするタイミング** と **エラーを消すタイミング** は別に決められる。「チェックし直す」と「消すだけ」は違う

### 2つの欄を見比べる(パスワードと確認用)

```ts
export const signupFormSchema = signupSchema
  .extend({ passwordConfirm: z.string().min(1, "確認用のパスワードを入力してください") })
  .refine((d) => d.password === d.passwordConfirm, {
    message: "パスワードが一致しません",
    path: ["passwordConfirm"], // エラーを確認用の欄に付ける
  });
```

**つまずいたこと**(`onTouched` のころ): パスワードの欄に `deps: ["passwordConfirm"]`(この欄が変わったら、あの欄もチェックする)を付けたら、**TAB で確認用の欄に移っただけで**「確認用のパスワードを入力してください」が出た。パスワードの欄から離れたときに、まだ触っていない確認用の欄までチェックしていたため。

今は「ボタンを押したときだけチェック」なので `deps` は使わず、パスワードを入力したら確認用の「一致しません」も一緒に消すだけにしている。

```ts
register("password", {
  // パスワードを直すと一致することもあるので、確認用のエラーも消す
  onChange: () => clearErrors(["password", "passwordConfirm"]),
});
```

### ブラウザのチェックとサーバーのチェック

```
ボタンを押す → ① ブラウザでチェック(React Hook Form + zod) → 全部 OK のときだけ → ② サーバー(API)でもう一度チェック → 保存
```

| | ① ブラウザ | ② サーバー(API) |
|---|---|---|
| 目的 | 使う人のため(通信を待たずに、すぐ知らせる) | データを守るため(おかしなデータを DB に入れない) |
| 回避できるか | **できる**(開発者ツールで書き換える、API を直接呼ぶ) | できない |
| 分かること | 形だけ(空、長さ、形式、一致) | DB を見ないと分からないことも(重複、権限) |

→ **ブラウザのチェックは「親切」、サーバーのチェックは「守り」**。ブラウザでチェックしても、サーバーのチェックは消せない

## Noname では？

**2026-12-03 に、すべての入力フォームに入れた**(フロントエンドの非機能要件 (8))。前は「アカウント登録を作り込むときに検討する」としていた。

動きは全部そろえている: **ボタンを押したときだけチェックしてエラーを出し、エラーが出た欄に入力したらそのエラーを消す**。

| ファイル | 内容 |
|---|---|
| `packages/shared/src/validation.ts` | 新規登録の画面用 `signupFormSchema`(`signupSchema` + 確認用のパスワード)。API は今までどおり `signupSchema` |
| `apps/web/src/components/FieldError.tsx` | 入力欄の下に出すエラー(`aria-describedby` で読み上げにも対応) |
| `app/signup/SignupForm.tsx` | 確認用のパスワード付き。確認用はサーバーに送らない |
| `app/login/LoginForm.tsx` | `loginSchema`(空でないかだけ。形式や長さのルールは見せない) |
| `app/groups/new/CreateGroupForm.tsx`・`app/groups/[id]/edit/EditGroupForm.tsx` | `createGroupSchema`(編集も入力欄は同じなので同じスキーマ。`groupId` は hidden で送る) |
| `app/posts/[uuid]/edit/EditPostForm.tsx` | `postFieldsSchema`(`createPostSchema` からタイトルと本文だけを取り出したもの) |
| `components/HomePostForm.tsx` | `postFieldsSchema`。下書きは `subscribe` で入力を受け取って保存、`reset(下書き)` で復元。非公開の確認は、送る中身を state に取っておき「非公開で投稿する」で送る |

- サーバーアクションと API のチェックは変えていない(ブラウザのチェックは回避できるため)
- **代わりに、ブラウザで読み込むファイルに zod が入る**。前は避けていた(`limits.ts` に数字だけを分けていた)が、サーバーと同じルール・同じ文を使うことを優先した
- 公開範囲の変更(チェックボックスだけで、全部外すのも正しい操作)と、サイドバーの招待コードの入力(リンクを丸ごと貼る人もいる)には入れていない
- `/home` で、送る中身を ref に取っておいたら、React Compiler の lint に「描画中に ref を読んでいる」と言われた(`handleSubmit(onValid)` を描画中に呼んでいるため)。state にして解決。ダイアログが開いているかも「中身があるか」で決めるようにして、state が1つ減った
- 関連: [zod.md](zod.md)
