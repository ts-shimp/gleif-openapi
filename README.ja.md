# gleif-openapi

[![CI](https://github.com/ts-shimp/gleif-openapi/actions/workflows/ci.yml/badge.svg)](https://github.com/ts-shimp/gleif-openapi/actions/workflows/ci.yml)
[![Weekly check](https://github.com/ts-shimp/gleif-openapi/actions/workflows/weekly.yml/badge.svg)](https://github.com/ts-shimp/gleif-openapi/actions/workflows/weekly.yml)

[English](README.md)

LEI(取引主体識別子)のデータを無料で取得できる [GLEIF API](https://www.gleif.org/en/lei-data/gleif-api)
の OpenAPI 仕様書を、誤りの修正・検証ルールの追加・構造の整理を行って使いやすくしたものです。

GLEIF の公式ドキュメントは [Postman](https://documenter.getpostman.com/view/7679680/SVYrrxuU) でのみ公開されています。
これをもとにした OpenAPI ファイルにはスキーマ違反やパスの誤り、記載漏れが多く、そのままではクライアントのコード生成などに使えません。

このプロジェクトでは原本には手を加えず、**修正(fix)** を順に適用して改良版を作ります。
修正にはそれぞれ ID があり、**プロファイル**(設定ファイル)で ON/OFF を選べます。
API の挙動に関わる修正はすべて実際の API で確認していて、生成した仕様書と実際の API との照合も毎週自動で行っています。

## 改良版のダウンロード

[`dist/`](dist/) と[リリース](https://github.com/ts-shimp/gleif-openapi/releases)に生成済みのファイルがあります。

| ファイル | プロファイル | 向いている用途 |
|---|---|---|
| [`openapi.yaml`](dist/openapi.yaml) | `default` | すべての修正を適用。まずはこれを使ってください。 |
| [`openapi.no-deep-object.yaml`](dist/openapi.no-deep-object.yaml) | `no-deep-object` | コード生成ツールが `style: deepObject` にうまく対応していない場合。 |
| [`openapi.minimal.yaml`](dist/openapi.minimal.yaml) | `minimal` | 明らかな誤りの修正だけを適用し、原本に近い形を保ちたい場合。 |

いずれも OpenAPI 3.0.3 です。

## 改良内容の概要

すべての修正とその理由は [docs/fixes.md](docs/fixes.md)(英語)にあります。主なものは次のとおりです。

- **誤りの修正**: エクスポート API のパスの誤字、原本を不正な OpenAPI にしている空の `responses`、`default` になっている成功レスポンス、誤った Content-Type。
- **記載漏れの補完**: 実際のレスポンスにあるのに原本に無いフィールドやリレーションシップ、実際に動作を確認できたページネーション・フィルタ・並び替え、400/404 のエラーレスポンス。
- **検証ルール**: 各種 `{id}` の `pattern`、エクスポート形式や補完フィールドの `enum`、演算子(`!LAPSED`、`ISSUED,LAPSED`)も受け付ける法人種別・登録状況フィルタの `pattern`。
- **パラメータの形式**: `page[size]`/`page[number]` と `filter[...]` を `deepObject` 形式の1つのパラメータにまとめ、クライアントで `page`・`filter` を型付きで扱えるようにしました。
- **構造の整理**: 同じスキーマの重複を `components` にまとめ、`$ref` で参照。
- **コード生成向け**: すべての操作に `operationId`、操作ごとにタグを1つ、すべてのオブジェクトと列挙型に `LeiRecord`・`LeiRecordListResponse` のような意味のある名前を付け、生成されるクラスやメソッドの名前が読みやすく安定するようにしました。

## 自分でビルドする

Python 3.11 以上が必要です。

```bash
pip install git+https://github.com/ts-shimp/gleif-openapi
# クローンした場合: uv sync && uv run gleif-openapi ...

gleif-openapi list                     # 修正の一覧
gleif-openapi profiles                 # 同梱プロファイルの一覧
gleif-openapi build -o openapi.yaml    # default プロファイルでビルド
gleif-openapi build -p minimal --enable id-path-patterns -o openapi.yaml
gleif-openapi build --disable category:style --disable filter-other-endpoints -o openapi.yaml
```

プロファイルは次のような YAML ファイルで、`-p` にパスを渡して使います。

```yaml
description: スキーマの共通化だけ外したもの
extends: default            # 省略可
enable: [all]               # 修正 ID、"category:<カテゴリ名>"、"all" が使える
disable: [dedupe-schemas]
```

無効にした修正を前提とする修正が有効になっていると、ビルドは止まり、どの修正が原因かを表示します。

## 詳しい解説

- 修正の一覧(英語): [docs/fixes.md](docs/fixes.md)
- 各改良の背景と確認方法(日本語、初めての方向け): [docs/ja/explanation.md](docs/ja/explanation.md)

## 不具合の報告・貢献

不具合の報告を歓迎します。特に仕様書と実際の API の挙動が違う場合は、送ったリクエストと返ってきた内容を添えて [Issue](https://github.com/ts-shimp/gleif-openapi/issues/new/choose) を作成してください。Issue・プルリクエストはできれば英語でお願いします。プルリクエストの前に [CONTRIBUTING.md](CONTRIBUTING.md) をご覧ください。

## ライセンス

コードは [MIT License](LICENSE) です。仕様書は GLEIF が公開している API ドキュメントをもとにしています(本プロジェクトは GLEIF とは無関係です)。LEI のデータ自体は GLEIF が CC0 で公開しています。
