# CI/CD(2026-11-29)

**コードを変えてから本番に出すまでの「チェック」と「デプロイ」を、push をきっかけに自動で行う仕組み**。

---

## CI と CD

CI は「壊れていないかのチェック」、CD は「チェックに通ったものを本番に出す」こと。

| | CI(継続的インテグレーション) | CD(継続的デリバリー / デプロイ) |
|---|---|---|
| 一言でいうと | 変更が**壊れていないか**を自動でチェック | チェックに通った変更を**本番に自動で出す** |
| いつ動く | push したとき、PR を作ったとき<br>(Noname：**main に push**) | 特定のブランチにマージしたとき<br>(Noname：**release にマージ**、予定) |
| やること | lint、型チェック、テスト、ビルド | ビルドしてサーバーに置き、再起動する |
| 失敗したら | ❌ が付いて通知が来る | デプロイしない(本番は前のまま) |

CD の D には2つの意味がある。

- **デリバリー**：本番に出せる状態まで自動で用意し、最後のボタンは人が押す
- **デプロイ**：本番に出すところまで全部自動

CI と CD は、**別々のきっかけで動く2つの仕組み**。Noname では次のようにする(CD はまだ)。

```
【CI】main に push したとき(導入済み)
  インストール → lint → 型チェック → テスト
  → ✅ / ❌ が付くだけ。本番には何もしない

【CD】main を release にマージしたとき(予定)
  テスト → ビルド → サーバーへ送る → 再起動、マイグレーション
  → テストが通ったときだけ本番に出る
```

- 普段の開発は main に push する。そのたびに CI で壊れていないか確かめる
- 「本番に出したい」と決めたときだけ release にマージする。そこで CD が動く
- CD でもテストを実行するのは、「テストに通ったものだけをデプロイする」を確実にするため

### なぜ自動にするのか

- テストの実行し忘れを防ぐ
- 毎回まっさらな環境で動かすので、「自分のパソコンでは動いた」に気づける
- デプロイの手順を飛ばさない。誰がいつ何を出したかの記録も残る

---

## Vercel との違い

Vercel は「GitHub に push したら自動でデプロイ」してくれるサービスで、CD にあたる。

| | Vercel | GitHub Actions + VPS / EC2 |
|---|---|---|
| 手軽さ | ほぼ設定なし | 手順を自分で書く |
| やること | ビルドと公開(CD) | 書いた手順なら何でも(CI も CD も) |
| テスト | **標準では実行しない**(ビルドが通れば公開) | 「テストが通ったらデプロイ」を組める |
| サーバー | Vercel が用意(中身は触れない) | 自分で用意して管理する |

Vercel を使う場合でも、テストを通したいなら GitHub Actions で CI を回して組み合わせることが多い。

---

## GitHub Actions

GitHub に付いている CI/CD の機能。リポジトリに `.github/workflows/*.yml` を置くと、GitHub のサーバーがその手順を実行する。

```yaml
# .github/workflows/ci.yml(Noname のもの)
name: CI
on:
  push:
    branches: [main]   # main に push されたら(中身に関係なく)毎回動く
  pull_request:        # PR のときも動く
jobs:
  check:
    runs-on: ubuntu-latest      # GitHub が用意するまっさらな Linux
    env:
      DATABASE_URL: mysql://ci:ci@localhost:3306/ci   # ダミー(下で説明)
    steps:
      - uses: actions/checkout@v5      # push した時点のリポジトリを丸ごと取得
      - uses: actions/setup-node@v5
        with: { node-version: 24, cache: npm }
      - run: npm ci                    # package-lock.json どおりにインストール
      - run: npx prisma generate
      - run: npm run lint
      - run: npm run typecheck
      - run: npm test
```

- 結果はリポジトリの「Actions」タブで見られる。1つでも失敗すると、そこで止まって ❌
- 特定のファイルが変わったときだけ動かしたいなら `paths:` を使う(Noname では付けていない)

### チェックするのは「差分」ではなく「その時点のリポジトリ全体」

- `npm run lint` → `eslint` が `eslint.config.mjs` に従ってプロジェクト全体をチェック
- `npm run typecheck` → プロジェクト全体の型をチェック
- 変更していないファイルが、変更のせいで壊れることがあるため(関数名を変えたら、それを使う別のファイルが型エラーになる、など)

---

## テスト(Vitest)

どのファイルをテストとして実行するかは、`ci.yml` では指定しない。Vitest が**ファイル名のルール**で探す。

```
ci.yml           npm test
  ↓
package.json     "test": "vitest run"
  ↓
vitest.config    include: ["src/**/*.test.ts"] に合うファイルを全部実行
```

- `src/lib/nextPath.test.ts` を足せば、設定を変えずに次から自動で対象になる
- テストデータ(入力と期待する結果)は、テストファイルの中に直接書く

```ts
it("グループ名は50文字まで", () => {
  expect(errorOf(createGroupSchema, { name: "a".repeat(51), description: "" }))
    .toBe("グループ名は50文字以内で入力してください");
});
```

| コマンド | 内容 |
|---|---|
| `npm test` | 全部のテストを1回実行 |
| `npm run test:watch` | 保存するたびに、関係するテストを自動で実行 |
| `npx vitest run validation` | ファイル名に `validation` を含むテストだけ |
| `npx vitest run -t "招待コード"` | テスト名に「招待コード」を含むものだけ |

---

## 入れるときにハマったこと

手元では動くのに、まっさらな環境(CI)では動かないものが2つあった。`.env` のない作業フォルダで CI と同じ手順を試して見つけた。

| 問題 | 原因 | 対応 |
|---|---|---|
| `prisma generate` が失敗 | `prisma7.config.ts` が `DATABASE_URL` を必須にしている。CI には `.env` がない | ダミーの `DATABASE_URL` を入れた(generate は DB に接続しないので、実在しなくてよい) |
| 型チェックで `LayoutProps` が見つからない | Next.js が `next dev` のときに `.next/` に作る型。手元にはあったが、CI にはない | `"typecheck": "next typegen && tsc --noEmit"` にして、型だけを先に作る |

ほかにも、次のようなことがあった。

- **Vitest 5 が入らなかった**：`@types/node` 22 以上が必要だった(Noname は 20)。条件の合う Vitest 4 にした
- **前からあった型エラー**：`password.ts` の `Algorithm.Argon2id` は const enum で、`isolatedModules` が有効だと書けない。同じ値の `2` にした。ハッシュの方式は変わらない(`$argon2id$v=19$m=19456,t=2,p=1`)

---

## Noname では？

**CI は導入済み**(コミット 6010341、GitHub Actions で ✅ を確認)。

- main に push すると、lint → 型チェック → テスト(`validation.test.ts` の35件)が動く
- DB は使わないので、Pi の DB やパスワードは GitHub に渡していない
- push する前に手元で `npm run lint && npm run typecheck && npm test` を実行しておけば、CI で ❌ になることはほぼない
- **CD はまだ**：要件①でデプロイ先(VPS / EC2 / ECS)が決まってから、「release にマージしたらデプロイ」を `ci.yml` とは別のファイルで追加する
- 今のテストは DB を使わない部分だけ。Server Actions など DB を使うテストは、あとで考える
- 関連：[zod.md](zod.md)(テストしているルール)、[api-separation.md](api-separation.md)(次にやる②)
