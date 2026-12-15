# gleif-openapi

[English](README.md)

LEI(取引主体識別子)のデータを無料で取得できる [GLEIF API](https://www.gleif.org/en/lei-data/gleif-api)
の OpenAPI 仕様書を、誤りの修正・検証ルールの追加・構造の整理を行って使いやすくしたものです。

GLEIF の公式ドキュメントは [Postman](https://documenter.getpostman.com/view/7679680/SVYrrxuU) でのみ公開されています。
これをもとにした OpenAPI ファイルにはスキーマ違反やパスの誤り、記載漏れが多く、そのままではクライアントのコード生成などに使えません。

このプロジェクトでは原本には手を加えず、**修正(fix)** を順に適用して改良版を作ります。
修正にはそれぞれ ID があり、**プロファイル**(設定ファイル)で ON/OFF を選べます。
すべての修正は実際の API で確認していて、毎週自動でチェックしています。

## 改良版のダウンロード

[`dist/`](dist/) と[リリース](https://github.com/ts-shimp/gleif-openapi/releases)に生成済みのファイルがあります。

| ファイル | プロファイル | 向いている用途 |
|---|---|---|
| [`openapi.yaml`](dist/openapi.yaml) | `default` | すべての修正を適用。まずはこれを使ってください。 |
| [`openapi.no-deep-object.yaml`](dist/openapi.no-deep-object.yaml) | `no-deep-object` | コード生成ツールが `style: deepObject` にうまく対応していない場合。 |
| [`openapi.minimal.yaml`](dist/openapi.minimal.yaml) | `minimal` | 明らかな誤りの修正だけを適用し、原本に近い形を保ちたい場合。 |

## 自分でビルドする

```bash
pip install git+https://github.com/ts-shimp/gleif-openapi

gleif-openapi list                     # 修正の一覧
gleif-openapi profiles                 # 同梱プロファイルの一覧
gleif-openapi build -o openapi.yaml    # default プロファイルでビルド
gleif-openapi build -p minimal --enable id-path-patterns -o openapi.yaml
```

プロファイルは次のような YAML ファイルで、`-p` にパスを渡して使います。

```yaml
description: スキーマの共通化だけ外したもの
extends: default            # 省略可
enable: [all]               # 修正 ID、"category:<カテゴリ名>"、"all" が使える
disable: [dedupe-schemas]
```

## 詳しい解説

- 修正の一覧(英語): [docs/fixes.md](docs/fixes.md)
- 各改良の背景と確認方法(日本語、初めての方向け): [docs/ja/explanation.md](docs/ja/explanation.md)

## ライセンス

コードは [MIT License](LICENSE) です。仕様書は GLEIF が公開している API ドキュメントをもとにしています(本プロジェクトは GLEIF とは無関係です)。
