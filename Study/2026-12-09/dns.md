# DNS と Cloudflare(2026-12-09)

**DNS は「ドメイン名 → 行き先」を教えてくれる電話帳**。`tsumee.com` を Cloudflare で取り、DNS も Cloudflare で管理している。

---

## レコードの種類

| 種類 | 書くこと | 今回の例 |
|---|---|---|
| A | ドメイン → IPv4 アドレス | `tsumee.com` → EC2 の Elastic IP |
| CNAME | ドメイン → 別のドメイン(転送) | `xxxx._domainkey.tsumee.com` → `xxxx.dkim.amazonses.com`(→ [dkim.md](dkim.md)) |

- Cloudflare の Name 欄の `@` は、ドメインそのもの(`tsumee.com`)のこと
- Name に `xxxx._domainkey` だけ入れると、後ろに自動でドメインが付く

---

## Proxy status(オレンジの雲と灰色の雲)

| | オレンジ(Proxied) | 灰色(DNS only) |
|---|---|---|
| 動き | Cloudflare が間に入って、アクセスを中継する | 行き先を教えるだけ |
| 向いているもの | Web サイト(守り・キャッシュが効く) | メールの DKIM など、名前を引くだけのもの |

- DKIM の CNAME をオレンジのまま足そうとすると、`is not allowed for a proxied record` で断られる
- サイトの A レコードも、最初は灰色にした → caddy が HTTPS の証明書を取るとき、Let's Encrypt がサーバーを直接確かめられるように

---

## 確かめ方

```sh
dig +short tsumee.com                    # ドメインが指しているアドレス
curl -s https://checkip.amazonaws.com    # サーバーの外から見たアドレス
```

- 2つが同じなら、ドメインはサーバーを向いている
- DNS の変更が届くまで、数分〜数時間かかることがある

---

## Email Routing(2026-12-11 追記)

**`support@tsumee.com` に来たメールを、自分の Gmail に転送する Cloudflare の無料の機能**。個人のアドレスを公開せずに、問い合わせ先を作れる。

1. Cloudflare →「メール」→「Email Routing」→ 開始する
2. カスタムアドレス `support` → 宛先に自分の Gmail(確認のメールのリンクを押す)
3. 「レコードを追加して有効にする」→ MX(3つ)と TXT(SPF)が自動で足される

| レコード | 役目 |
|---|---|
| MX | 「このドメイン宛てのメールは、ここに届けて」という案内 |
| TXT(SPF) | 「このサーバーは、このドメインのメールを扱ってよい」という宣言 |

- SES とはぶつからない(SES は**送る**側、Email Routing は**受け取る**側)
- 試すときは、転送先とは別のアドレスから送る(自分から自分だと受信トレイに出ないことがある)
- Gmail からそのまま返信すると、Gmail のアドレスが相手に見える

---

## Noname では？

- A レコード(サイト)と、SES の DKIM の CNAME 3つを登録している。どれも灰色
- Email Routing で `support@tsumee.com` を Gmail に転送している(MX・SPF は Cloudflare が足した)
- `www.tsumee.com` はまだ用意していない
- あとで A レコードをオレンジにするかは検討中
