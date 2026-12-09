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

## Noname では？

- A レコード(サイト)と、SES の DKIM の CNAME 3つを登録している。どれも灰色
- `www.tsumee.com` はまだ用意していない
- あとで A レコードをオレンジにするかは検討中
