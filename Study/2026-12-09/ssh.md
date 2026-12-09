# SSH(2026-12-09)

**離れたサーバーに、鍵を使って安全に入るための仕組み**。Mac から EC2 に入るのと、EC2 から GitHub のコードを取ってくるのに使った。

---

## 入り方

```sh
ssh -i ~/.ssh/tsumee.pem ubuntu@<Elastic IP>
```

- `-i` で使う秘密鍵を指定する。Ubuntu の AMI のユーザー名は `ubuntu`
- 初めてつなぐときの `Are you sure you want to continue connecting?` は `yes` → `known_hosts` に記録される
- 抜けるときは `exit`
- 秘密鍵は自分だけが読めるようにする(`chmod 400`)。ゆるいと ssh に使うのを断られる

---

## ~/.ssh に入っているもの

| ファイル | 中身 | 役割 |
|---|---|---|
| `github_deploy` | 秘密鍵 | EC2 が GitHub に「この鍵の持ち主だ」と証明する。外に出さない |
| `github_deploy.pub` | 公開鍵 | GitHub に預ける |
| `authorized_keys` | 公開鍵の一覧 | 「この鍵を持つ人は入ってよい」という名簿。EC2 を作ったときに、`tsumee.pem` と組の公開鍵が入った |
| `known_hosts` | つないだ相手の記録 | 次につないだとき、別のサーバーにすり替わっていないかを確かめる |
| `config` | 設定 | 「github.com には、この鍵を使う」などの決まり |

---

## 鍵の組の関係

| つなぐ人 → つなぐ先 | 持っておく秘密鍵 | 相手に預ける公開鍵 |
|---|---|---|
| Mac → EC2 | Mac の `~/.ssh/tsumee.pem` | EC2 の `authorized_keys` |
| EC2 → GitHub | EC2 の `~/.ssh/github_deploy` | GitHub の Deploy keys |

- 仕組みは [public-key-crypto.md](public-key-crypto.md)

---

## デプロイキー

**1つのリポジトリ専用の鍵**。GitHub のアカウント全体の鍵ではないので、漏れても、ほかのリポジトリには触れない。

```sh
ssh-keygen -t ed25519 -f ~/.ssh/github_deploy -N "" -C "tsumee-ec2"   # 鍵を作る
cat ~/.ssh/github_deploy.pub                                         # GitHub に貼る公開鍵
ssh -T git@github.com                                                # 「Hi llamarab/Noname!」なら OK
git clone git@github.com:llamarab/Noname.git ~/noname
```

- GitHub の リポジトリ → Settings → Deploy keys に登録する
- **Allow write access はチェックしない**(サーバーは読むだけ)
- `~/.ssh/config` に `IdentityFile ~/.ssh/github_deploy` と `IdentitiesOnly yes` を書いて、この鍵を使わせる

---

## つながらないとき

| 症状 | よくある原因 |
|---|---|
| `Identity file ... not accessible` | 鍵がその場所にない(Downloads に残っていた) |
| `Operation timed out` | サーバーまで届いていない。セキュリティグループの 22番の送信元が違う・家の IP が変わった → [aws.md](aws.md) |
| `Permission denied (publickey)` | 鍵かユーザー名が違う |

---

## Noname では？

- 本番の EC2 には、Mac から `tsumee.pem` で SSH して入る
- EC2 はデプロイキーで `llamarab/Noname` を読むだけ。コードの更新は `git pull`
- ③ CD を作るときは、GitHub Actions から EC2 に入る方法(SSH か SSM)を決める
