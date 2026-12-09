# デプロイ(2026-12-09)

**作ったアプリをインターネット上のサーバーに載せて、だれでも使える状態にすること**。Tsumee は EC2 1台の上で Docker Compose を動かし、`https://tsumee.com` で公開した。

---

## できあがった形

```
ブラウザ
  ↓ tsumee.com を引く
Cloudflare DNS(A レコード → Elastic IP)
  ↓
EC2 t4g.small(Ubuntu・Docker Compose)
  caddy(HTTPS)→ web(Next)→ api(Hono)→ db(MariaDB)
                                      ├→ S3(アイコンの写真)
                                      └→ SES(ログインのメール)
```

| 箱(サービス) | 役目 |
|---|---|
| caddy | 入口。HTTPS の証明書を自動で取り、web に中継する |
| web | Next の画面 |
| api | Hono の API |
| db | MariaDB |
| migrate | 起動のたびにマイグレーションを流して、終わったら止まる |

- AWS 側の設定は [aws.md](aws.md)、DNS は [dns.md](dns.md)

---

## 手順の全体

| # | やること | なぜ |
|---|---|---|
| 1 | 本番用の Docker Compose を作る | 1台のサーバーで、全部を同じ形で動かすため |
| 2 | AWS を用意する(Budgets・SES・S3・IAM ロール・EC2・Elastic IP) | → [aws.md](aws.md) |
| 3 | ドメインを取り、DNS をサーバーに向ける | → [dns.md](dns.md) |
| 4 | SSH でサーバーに入り、Docker とスワップを入れる | 動かす土台を作る |
| 5 | デプロイキーでコードを取ってくる | 非公開のリポジトリを読むため → [ssh.md](ssh.md) |
| 6 | `.env` を作る | 秘密の値はサーバーの中だけに置く |
| 7 | `docker compose up -d --build` | 起動! |

---

## サーバーの中でやったこと

### スワップ

ディスクの一部を、メモリの予備に使うもの。

- t4g.small はメモリが 2GB なので、サーバーの上でビルドすると足りなくなることがある → 2GB のスワップを作った

```sh
sudo fallocate -l 2G /swapfile
sudo chmod 600 /swapfile
sudo mkswap /swapfile
sudo swapon /swapfile
echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab   # 再起動しても使う
```

### 本番の .env

- git にも Docker の箱にも入れず、**サーバーの中だけ**に置く(`chmod 600` で自分だけが読める)
- 見本の `.env.production.example` をコピーして埋める
- DB のパスワードは `openssl rand -hex 24` で作り、パスワード管理アプリにも控える

### 起動と確認

```sh
docker compose up -d --build       # 箱を作って、裏で起動する
docker compose ps -a               # 状態を見る(migrate は Exited (0) なら正常)
docker compose logs --tail 30 api  # うまくいかないときのログ
```

---

## HTTPS の証明書

- caddy が Let's Encrypt から自動で証明書を取り、期限が来る前に自動で更新する
- 取るときに Let's Encrypt が「このドメインは本当にこのサーバーを指しているか」を確かめに来る
  - そのため、DNS を先にサーバーに向けておく
  - Cloudflare は灰色の雲(DNS only)にしておく

---

## 公開したあと

| やること | コマンド・方法 |
|---|---|
| 新しいコードを載せる | `cd ~/noname && git pull && docker compose up -d --build` |
| 毎日のバックアップ | cron で `scripts/backup-db.sh` を毎日 4時(UTC)に動かす |

---

## Noname では？

- 非機能要件の「① デプロイ」として、2026-12-09 に公開した
- 次は「③ CD」: main に push したら、自動でサーバーに載せる仕組みを作る
