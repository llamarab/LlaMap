# AWS(2026-12-09)

**Tsumee を公開するために使った AWS のサービスと、その設定のまとめ**。アカウントの用意 → メール(SES) → 写真置き場(S3) → 許可(IAM) → サーバー(EC2)の順に作った。リージョンは全部「東京(ap-northeast-1)」。

---

## 使ったサービスの一覧

| サービス | ひとことで | Tsumee での役目 |
|---|---|---|
| Budgets | 使いすぎの通知 | 月 30 ドルを超えそうになったらメールが来る |
| IAM | 「だれが・何をしてよいか」の許可の管理 | EC2 に S3 を使う許可を渡す |
| SES | メールを送るサービス | ログインの認証コードのメール |
| S3 | ファイル置き場 | アイコンの写真 |
| EC2 | 借りるサーバー | caddy・web・api・db を Docker Compose で動かす |
| Elastic IP | 固定のアドレス | `tsumee.com` の向き先 |

- 料金の目安: EC2(t4g.small)が月 15〜20 ドル、公開 IPv4 アドレスが月 3〜4 ドル、S3・SES はほぼ数十円

---

## アカウントの用意

### 無料プランと有料プラン

2025年7月以降に作ったアカウントは、まず「無料プラン」で始まる。

| | 無料プラン | 有料プラン |
|---|---|---|
| 使えるサービス | 一部だけ | すべて |
| 料金 | クレジットの範囲内だけ。超えそうになると止まる | クレジットを使い切ったら、カードに請求される |
| 期限 | 6か月かクレジットを使い切ると、アカウントが閉じられる | なし |

- 本番のサイトを長く動かすなら、有料プランが必要
- 有料にすると「超えたら止まる」安全装置がなくなる → **Budgets で通知を作っておく**

### ログインの種類

右上のメニューで、今だれでログインしているか分かる。

| 種類 | 見分け方 | 説明 |
|---|---|---|
| ルートユーザー | アカウント ID だけが出る | アカウントを作ったメールアドレスで入る。何でもできるので、ふだんは使わないのが基本 |
| IAM ユーザー | `admin @ 1234-...` のように出る | アカウントの中に作るユーザー |
| ロール(フェデレーション) | `AccountFullAccessRole/...` のように出る | ほかのログイン(GitHub など)から、役割を借りて入る |

- 今回は GitHub でログインし、Organizations の管理アカウントに `AccountFullAccessRole` で入っていた → ルートユーザーではないので、ふだん用のユーザーは作らなかった
- 新しいアカウントの画面では、IAM ユーザーにログイン用のパスワードを付けられなかった(人が入るためのユーザーは IAM Identity Center で作るように案内される)
- 入口が GitHub なので、**GitHub の 2段階認証が大事**

---

## SES(メールの送信)

1. ドメイン `tsumee.com` を登録(Easy DKIM)
2. 表示された DKIM の CNAME を3つ、Cloudflare の DNS に足す → [dkim.md](dkim.md)
3. 「本番稼働用アクセス」を申請する

- **サンドボックス**: 最初は「確認したメールアドレスにしか送れない」状態。申請して審査(1日ほど)が通ると、だれにでも送れる
- **SMTP 認証情報**: アプリがメールを送るための専用のユーザー名とパスワード。AWS のログインとは別物。一度しか表示されない
- **専用 IP プール**: 送り元の IP を自分専用に借りる(有料)。毎日大量に送る会社向けなので、使わない

---

## S3(ファイル置き場)

- バケットタイプ: **汎用**(ディレクトリは、超高速の特別な用途向け)
- 名前空間: 推奨の**リージョナル**にした(名前の後ろにアカウントやリージョンの文字が付く)
- **パブリックアクセスをすべてブロック**: オンのまま。写真はアプリを通してしか見せない

---

## IAM のポリシーとロール

| 言葉 | ひとことで |
|---|---|
| ポリシー | 「何をしてよいか」を書いた紙(JSON) |
| ロール | ポリシーを束ねた「許可証」。人やサーバーに貸す |

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["s3:GetObject", "s3:PutObject", "s3:DeleteObject"],
      "Resource": "arn:aws:s3:::バケット名/avatars/*"
    }
  ]
}
```

- ロール `tsumee-ec2` に付けたもの
  - 上のポリシー(写真のフォルダの読み書き・削除だけ)
  - `AmazonSSMManagedInstanceCore`(ブラウザから EC2 の中に入るための許可)
- **ロールを EC2 に付けると、アクセスキーを置かずに S3 を使える**
  - アクセスキーは漏れると危ない。特に何でもできるユーザーのキーは作らない
- 必要なものだけを許す(**最小権限**)

---

## EC2(サーバー)

| 項目 | 選んだもの | 理由 |
|---|---|---|
| AMI(OS) | Ubuntu Server 24.04 LTS、64 ビット(Arm) | Docker の公式の手順がそのまま使える。t4g は Arm の CPU |
| インスタンスタイプ | `t4g.small`(メモリ 2GB) | 安くて、全部を1台で動かせる |
| キーペア | ED25519、`.pem` | Mac から SSH で入るための鍵 → [ssh.md](ssh.md) |
| ストレージ | 20GiB、gp3 | Docker の箱とビルドで場所を使う |
| IAM インスタンスプロフィール | `tsumee-ec2` | S3 を使うため |

### Elastic IP

- EC2 は止めて起動し直すと、アドレスが変わる → 固定のアドレス(Elastic IP)を付けて、DNS の向き先を変えずに済むようにする

### セキュリティグループ(入口の門番)

| ポート | 用途 | 送信元 |
|---|---|---|
| 22 | SSH | **自分の IP だけ**(`123.45.67.89/32`) |
| 80 | HTTP | どこからでも(`0.0.0.0/0`) |
| 443 | HTTPS | どこからでも |

- 「マイ IP」= 今つないでいる場所のグローバル IP。家の IP が変わったら選び直す
- `/32` は「このアドレス1つだけ」という意味

### つまずいたところ

| 起きたこと | 原因 | 直し方 |
|---|---|---|
| SSH がタイムアウトする | 22番の送信元が IPv6 になっていて、IPv4 の接続が通らなかった | 行を消して作り直し、IPv4 の `/32` にした |
| `既存の IPv6 CIDR ルールに IPv4 CIDR を指定できません` | IPv6 用の行に IPv4 を入れようとした | 同上 |

- 自分の IPv4 の調べ方: `curl -4 https://checkip.amazonaws.com`
- SSH がつながらないときの予備: EC2 の「接続」→ EC2 Instance Connect / セッションマネージャー(ブラウザから入れる)

---

## SES のサンドボックス(2026-12-10 追記)

**サンドボックス = 外に迷惑がかからないように囲った、試し用の場所**(もとは子どもが遊ぶ「砂場」)。新しい SES のアカウントは、最初はこの状態。

| | サンドボックス | 本番(審査が通ったあと) |
|---|---|---|
| 送れる相手 | SES で確認済みのメールアドレスだけ | だれにでも |
| 送れる数 | 1日 200 通・1秒に 1 通まで | 1日 5 万通など(アカウントごと) |

- いきなり迷惑メールを大量に送られると、共有の送り元 IP の評判が下がり、ほかの利用者のメールまで届きにくくなる → 最初は囲いの中で試してもらう
- 「本番稼働用アクセスのリクエスト」が「囲いを外して」という申請。サンドボックスは**リージョンごと**
- 確かめ方: SES の「アカウントダッシュボード」に「サンドボックス」の注意の枠が出ていなければ外れている

---

## SMTP 認証情報は「IAM」のほうを使う(2026-12-10 追記)

SES の「SMTP 設定」の画面には、2種類の作り方が並んでいる。

| | Mail Manager SMTP 情報(画面では「推奨」) | **IAM SMTP 認証情報** |
|---|---|---|
| 中身 | パスワードの自動入れ替えなどが付いた、管理してもらう形 | 自分で管理する、昔からの形 |
| ユーザー名 | `inp-...`(28文字) | `AKIA...`(20文字) |
| パスワード | 32文字 | 44文字 |
| 料金 | Mail Manager の処理料金・Secrets Manager の料金がかかる | 鍵そのものは無料 |

- アプリ(nodemailer)から SES で送るなら **IAM SMTP 認証情報**。「推奨」に釣られない
- 表示される「Username (Base64)」「Password (Base64)」は使わない。nodemailer が自分で Base64 に変えるので、そのままの値を渡す → [base64.md](../2026-12-10/base64.md)
- SMTP 認証情報は**作ったリージョンでしか使えない**

### 535 Authentication Credentials Invalid が出たとき

SMTP のログインに失敗している(送り先やサンドボックスの問題ではない)。

| 原因 | 見分け方 |
|---|---|
| Mail Manager の認証情報を入れた | ユーザー名が `inp-...` |
| Base64 の版を入れた | ユーザー名が 28 文字 |
| IAM のアクセスキーを入れた | パスワードが 40 文字 |
| 別のリージョンで作った | 形は合っているのに通らない |

値を表示せずに、長さと先頭だけ確かめる。

```sh
docker compose exec api sh -c 'echo "USER: ${#SMTP_USER}文字, 先頭=$(echo "$SMTP_USER" | cut -c1-4)"; echo "PASS: ${#SMTP_PASSWORD}文字"'
```

- `.env` を直したら `docker compose up -d api`(`restart` では `.env` を読み直さない)

---

## 組織(Organizations)の中のアカウント(2026-12-10 追記)

有料プランにしたときに AWS Organizations ができ、サインインの一覧にアカウントが3つ並ぶようになった。

| アカウント | 役目 |
|---|---|
| **Team-Street Management Account** | 組織のまとめ役。請求はここに集まる。**Tsumee の EC2・S3・SES はここ** |
| Team-Street Identity Delegated Admin | IAM Identity Center の管理を任されたアカウント。EC2 は使えない。触らない |
| Lift Off Soon | 空。使っていない |

- AWS のアカウントはそれぞれ**別の部屋**。リソースは作ったアカウントの中にしかない
- 何も作っていないアカウントは 0 円。無理に消さなくてよい
- どのアカウントでいくら使っているか: Cost Explorer で「リンクされたアカウント」でグループ化
- AWS のおすすめは「管理アカウントには何も作らず、アプリは別のアカウントで動かす」。1人で1つのサイトなら今のままで困らない

### ルート権限

- GitHub からロール(`AccountFullAccessRole`)を借りて入っている。ルートユーザーではないが、**できることはほぼ同じ**
- 守るのは **GitHub** と **アカウントを作ったときのメールアドレス**(どちらも 2段階認証)

---

## EC2 を止めるとき(2026-12-10 追記)

| 止め方 | やり方 | 止めている間の料金 |
|---|---|---|
| アプリだけ止める | `docker compose stop` / 再開は `docker compose start` | EC2 の料金はそのまま |
| EC2 ごと止める | 「インスタンスの状態」→「インスタンスを停止」/ 再開は「開始」 | EC2 本体は 0。ディスク(月 2 ドルほど)と Elastic IP(月 3〜4 ドルほど)だけ |

- 止めてもディスクの中身(DB・写真・`.env`)と Elastic IP はそのまま
- EC2 を開始すると、`restart: unless-stopped` のおかげで Docker のアプリも自動で立ち上がる
- **「インスタンスを終了」は削除**。ディスクごと消えて戻せない。「停止」とまちがえない

---

## GitHub Actions から AWS を使う(OIDC)(2026-12-11 追記)

**アクセスキーを GitHub に置かずに、GitHub Actions が IAM ロールを一時的に借りる仕組み**。

```
GitHub Actions ──「私は llamarab/Noname の release です」という身分証(OIDC トークン)──→ AWS STS
AWS STS ── ロールの信頼ポリシーと照らし合わせる ──→ 合えば、一時的な鍵を渡す(1時間ほどで切れる)
```

| 用意するもの | 中身 |
|---|---|
| IAM の ID プロバイダ | OpenID Connect。URL `https://token.actions.githubusercontent.com`、対象者 `sts.amazonaws.com` |
| IAM ロール(`tsumee-github-deploy`) | **信頼ポリシー**: だれに貸すか / **許可ポリシー**: 借りた人が何をできるか |
| GitHub の Variables | ロールの ARN(秘密ではない) |

- IAM は「グローバル」なサービス。画面の右上がグローバルなのは正常

### 信頼ポリシーの sub は「番号付き」だった

GitHub が名乗る `sub` は、名前の後ろに**変わらない番号**が付く形だった。

```
古い形(断られた): repo:llamarab/Noname:ref:refs/heads/release
実際の形        : repo:llamarab@212984579/Noname@1354441136:ref:refs/heads/release
```

- 番号はアカウントとリポジトリの ID。名前を変えたり、同じ名前で作り直されたりしても、なりすまされない
- 比べるときは大文字・小文字も区別される

### 断られたときの調べ方

エラーの文で、どこが悪いか絞れる。

| エラー | 原因 |
|---|---|
| `No OpenIDConnect provider found` | ID プロバイダがない |
| `Incorrect token audience` | ID プロバイダの対象者が違う |
| `Not authorized to perform sts:AssumeRoleWithWebIdentity` | 借りに行くロールが違う、または信頼ポリシーと合わない |

推測で直さず、**実際に名乗っている中身を見る**のが早い。ワークフローに一時的なステップを足して、トークンの中身(`sub` など)だけを表示した(トークンそのものは表示しない)。

```sh
token=$(curl -s -H "Authorization: bearer ${ACTIONS_ID_TOKEN_REQUEST_TOKEN}" \
  "${ACTIONS_ID_TOKEN_REQUEST_URL}&audience=sts.amazonaws.com" | jq -r .value)
payload=$(echo "${token}" | cut -d. -f2 | tr '_-' '/+')
while [ $(( ${#payload} % 4 )) -ne 0 ]; do payload="${payload}="; done   # Base64 の詰め物
echo "${payload}" | base64 -d | jq '{sub, aud, iss, repository, ref}'
```

- トークン(JWT)は `ヘッダー.中身.署名` の3つを `.` でつないだもの。真ん中が Base64 → [base64.md](../2026-12-10/base64.md)

---

## SSM の Run Command(2026-12-11 追記)

**SSH のポートを開けずに、AWS 経由で EC2 にコマンドを送る仕組み**。

| | SSH | SSM(Run Command) |
|---|---|---|
| 入口 | 22番を開ける(GitHub から使うなら世界中に) | ポートを開けない。EC2 の中のエージェントが AWS に取りに行く |
| 鍵 | 秘密鍵を GitHub に置く | IAM ロールで許可する |
| 要るもの | — | EC2 のロールに `AmazonSSMManagedInstanceCore`。フリートマネージャーに「オンライン」で出る |

```sh
aws ssm send-command --instance-ids i-... --document-name AWS-RunShellScript \
  --parameters file://params.json --query Command.CommandId --output text
aws ssm get-command-invocation --command-id ... --instance-id i-... --query Status
```

- コマンドは root で動く → `runuser -l ubuntu -c '...'` で ubuntu として動かす(デプロイキーや docker の権限が ubuntu にあるため)
- デプロイ用ロールの許可は「その EC2 に `AWS-RunShellScript` を送る」と「結果を見る」だけに絞った

---

## Noname では？

- 2026-12-09 に `https://tsumee.com` として公開した。上の全部を使っている → 全体の流れは [deploy.md](deploy.md)
- アイコンの写真は、本番では S3、開発ではローカルのフォルダに置く(`S3_BUCKET` があるかで切り替え)
- 2026-12-10: SES のサンドボックスが外れ、IAM SMTP 認証情報でメールが送れるようになった
- 2026-12-11: CD を作った(OIDC で借りたロールから、SSM で EC2 にデプロイ)
- 2026-12-12: DB のバックアップを S3 にも置いた → [backup.md](../2026-12-12/backup.md)
