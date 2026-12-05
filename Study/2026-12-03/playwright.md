# Playwright(2026-12-03)

**ブラウザを自動で操作して、画面がちゃんと動くかを確かめるテストの道具**。「この操作をしたら、こうなるはず」をコードに書いておくと、ブラウザが勝手に動いて確かめてくれる。

---

## 何をしてくれるのか

人が手でやっている確認を、ロボットに任せるイメージ。

- 手でやる確認: ページを開く → 何も入れずにボタンを押す → エラーが出るか見る → 入力してエラーが消えるか見る
- Playwright: この操作と確認をコードに書いておくと、本物のブラウザ(Chromium)が数秒で全部やり、✔️ か ❌ で教えてくれる

```ts
test("空のまま登録するとエラーが出る", async ({ page }) => {
  await page.goto("/signup");                                  // ページを開く
  await page.getByRole("button", { name: "登録する" }).click(); // ボタンを押す
  await expect(page.getByText("ユーザー名を入力してください")).toBeVisible(); // 出ているか
  await page.getByLabel("ユーザー名").fill("t");               // 入力する
  await expect(page.getByText("ユーザー名を入力してください")).toBeHidden();  // 消えたか
});
```

- `getByRole` / `getByLabel` / `getByText`: 画面の「役割」「ラベル」「文字」で要素を探す。人が画面を見るのと同じ探し方なので、見た目のクラス名を変えてもテストが壊れにくい
- `expect(...).toBeVisible()` などは、出てくるまで少し待ってくれる(待ち時間を自分で書かなくてよい)

---

## Vitest(単体テスト)との違い

| | Vitest | Playwright |
|---|---|---|
| 確かめるもの | 関数1つ(例: zod のスキーマ) | **画面全体の流れ**(開く → 入力 → 押す → 次のページ) |
| ブラウザ | 使わない | 本物のブラウザを動かす |
| サーバー・DB | 使わない | web・API・DB を全部動かす |
| 速さ | 一瞬 | 1つ数秒 |
| 呼び名 | 単体テスト | **E2E テスト**(End to End = 端から端まで) |

---

## 知っておくこと

- **書いたことしか確かめない**。テストが無い機能は、壊れても気づけない。大事な機能を足したり直したりしたら、テストも足す
- **自分で実行したときだけ動く**。push のたびに動かしたいなら CI に入れる([ci-cd.md](../2026-11-29/ci-cd.md))
- ❌ になったときは2通り
  - アプリが本当に壊れた → コードを直す
  - わざと動きを変えた(ボタンの文字を変えた等) → テストを直す
- **本物の画面で登録まで押すので、DB にデータが本当に作られる**。普段の DB ではなく、テスト専用の DB で動かす

### 便利なコマンド

| コマンド | やること |
|---|---|
| `npx playwright test` | 全部実行 |
| `npx playwright test --ui` | 画面付きで実行。ブラウザの動きを1つずつ見られる |
| `npx playwright show-report` | 結果のページを開く。失敗したときの操作の記録(トレース)も見られる |
| `npx playwright install chromium` | テスト用のブラウザをダウンロード(最初に1回) |

---

## 設定(playwright.config.ts)の要点

```ts
export default defineConfig({
  testDir: "./e2e",
  globalSetup: "./e2e/global-setup.ts", // テストの前に1回だけ(DB の準備)
  use: { baseURL: "http://localhost:3100", trace: "retain-on-failure" },
  webServer: [ // テストの前にサーバーを自動で起動し、終わったら止める
    { command: "npm run start -w @noname/api", url: "http://127.0.0.1:4100/health", env: e2eEnv },
    { command: "npm run build -w @noname/web && npm run start -w @noname/web -- -p 3100", url: "...", env: e2eEnv },
  ],
});
```

- `webServer`: テストの前に、指定したコマンドでサーバーを起動し、`url` が返事をするまで待つ
- web は `next build` → `next start` で起動(本番に近い形で試す。Next.js のドキュメントのおすすめ)
- `fullyParallel: true`: テストを同時に動かす。ぶつからないよう、テストごとに時刻入りのメールアドレスで新しいユーザーを作る

## Noname では？

**2026-12-03 に入れた**(フロントエンドの非機能要件 (11))。手元では `npm run test:e2e` で12件が通る。CI にはまだ入れていない。

| | 普段の開発(`npm run dev`) | E2E テスト(`npm run test:e2e`) |
|---|---|---|
| DB | Pi の MariaDB | Mac のローカル MySQL の `noname_e2e`(自動で作る) |
| ポート | web 3000 / api 4000 | web 3100 / api 4100(開発中のサーバーと同時に動かせる) |
| web のビルド先 | `.next/dev` | `.next/e2e`(`next.config.ts` の `distDir` を環境変数で変える) |

- **安全装置**(`e2e/env.ts`): 接続先が `localhost` で、DB 名が `_e2e` で終わっていなければ止まる。前に Pi の DB にテスト用ユーザーを作ってしまったので、その対策
- `next build` が `tsconfig.json` に `.next/e2e/types` の行を自動で足す。消してもまた足されるので、残している
- テストしていること: 新規登録・ログイン・`/home` の投稿のフォームの動き([react-hook-form.md](../2026-11-29/react-hook-form.md) で決めた「ボタンを押したらエラー、入力したら消える」)、下書きの復元、非公開の確認ダイアログ
- 次: CI に入れる(GitHub Actions で MySQL も一緒に立ち上げる)
