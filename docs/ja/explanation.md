# GLEIF API 仕様書の改良内容について(日本語解説)

GLEIF 公式の API ドキュメント(Postman)をもとにしたオリジナルの OpenAPI 仕様書
(`src/gleif_openapi/upstream/original.yaml`)を、Python のパッケージ `gleif_openapi` で自動的に加工し、
`dist/` 以下に改良版を生成しています。原本は一切書き換えていないので、GLEIF 側の仕様が更新されたら
原本を差し替えて `gleif-openapi build-all` を再実行するだけで、同じ改良を再度適用できます。

それぞれの改良は「修正(fix)」という単位に分かれていて、ID が付いています。
**プロファイル**(どの修正を適用するかを書いた設定ファイル)を選ぶことで、
目的に合わせて修正を ON/OFF できます。修正の一覧は [docs/fixes.md](../fixes.md)
(英語)、使い方は [README.ja.md](../../README.ja.md) を参照してください。

以下、行った改良を「なぜ必要か」も含めて、OpenAPI に詳しくない方にもわかるように説明します。
各見出しの下に、対応する修正 ID を記載しています。

## 1. 明らかな誤りと記載漏れの修正

### 1-1. パスの誤字

> 対応する修正 ID: `export-path-typo`
`/export/v1/lei-records./{format}` という記載がありましたが、`.` の後に余計な `/` が入っていました。実際にGLEIFのサーバーに `https://api.gleif.org/export/v1/lei-records.csv?...` というURLでリクエストを送って200 OKが返ることを確認し、正しいパスが `/export/v1/lei-records.{format}` であると確定させて修正しました。

### 1-2. 空っぽだった `responses`

> 対応する修正 ID: `isins-response`
`GET /api/v1/lei-records/{id}/isins`(LEIに紐づくISINコード一覧を取得するAPI)の `responses` が空の `{}` になっていました。これは OpenAPI の仕様上も不正(バリデーションエラー)です。実際にこのエンドポイントを呼び出してレスポンス内容を確認し、正しいレスポンススキーマを追加しました。

### 1-3. `default` レスポンスの誤用

> 対応する修正 ID: `default-response-to-200`
7つのエンドポイント(`vlei-issuers`、`fields`、`official-organizational-roles` など)で、レスポンスのキーが `default` になっていましたが、説明文には「Succesful Request with HTTP Response Code **200**」と明記されていました。`default` は「他のどのステータスコードにも該当しない場合」を表すキーであり、「200番のときの説明」という意図であれば `200` と書くのが正しい書き方です。該当箇所をすべて `200` に修正しました。

### 1-4. 宣言されたContent-Typeと実際のサーバー応答の不一致

> 対応する修正 ID: `vnd-api-content-type`
`vlei-issuers` と `official-organizational-roles` は仕様書上 `application/json` と書かれていましたが、実際にリクエストを送って確認したところサーバーは `application/vnd.api+json`(JSON:API形式)を返していました。他の類似エンドポイントとの一貫性のためにも、実際の挙動に合わせて修正しました。

### 1-5. 実際のレスポンスに存在するのに仕様書に記載がなかったフィールド

> 対応する修正 ID: `lei-record-attributes`
`GET /api/v1/lei-records/{id}` を実際に呼び出したところ、レスポンスの `attributes` オブジェクトに `mic`、`ocid`、`qcc`、`gem`、`spglobal`、`conformityFlag` という6つのフィールドが含まれていましたが、オリジナルの仕様書には一切記載がありませんでした。これらを追加し、`nullable: true` として(値が無い場合は `null` になり得ることを示す)定義しました。

### 1-6. GLEIF公式ドキュメントに記載されている未反映の変更点(Web調査)

> 対応する修正 ID: `entity-fields`, `lei-record-relationships`
GLEIF公式サイトに [`GLEIF-API-Changes-Documentation.html`](https://www.gleif.org/content/4_lei-data/1_access-and-use-lei-data/6_supporting-documents/GLEIF-API-Changes-Documentation.html) という「APIの変更点」を説明するドキュメントが存在することがわかりました。CDF(Common Data File)3.1対応にあたって追加された項目が記載されていましたが、`original.yaml` にはこれらが反映されていませんでした。

- `entity.creationDate`(法人の設立日)
- `entity.subCategory`(法人のサブカテゴリ)
- `entity.successorEntities`(後継法人の**複数形**リスト。従来の単数形 `entity.successorEntity` は後方互換性のため残る)
- `entity.eventGroups`(合併・社名変更などのイベント履歴)
- `relationships` に追加された各種リレーションシップ: `ultimate-children`、`associated-entity`、`successor-entity`、`successor-entities`、`field-modifications`、およびファンド関連(`fund-manager`、`managed-funds`、`umbrella-fund`、`sub-funds`、`master-fund`、`feeder-funds`)・支店関連(`head-office`、`branches`)のリレーションシップ

これらをすべて改良版の仕様書に追加しました(該当する関係が実際に存在する場合のみレスポンスに含まれるため、いずれも必須項目にはしていません)。

### 1-7. `registration-agents` の `id` の形式が他と異なっていた

> 対応する修正 ID: `id-path-patterns`
`registration-authorities`(登録機関)と `registration-agents`(登録代理人)は似た名前のリソースですが、`id` の形式はまったく異なります。オリジナルの仕様書は `registration-agents` の `id` の `example` が空文字列になっており、形式の手がかりがありませんでした。実際に `GET /api/v1/registration-agents` を呼び出して確認したところ、`id` は `5d10d4dc929ab6.72309473` のような「14桁の16進数 + `.` + 8桁の数字」という形式でした(`registration-authorities` の `RA000001` のような形式とは無関係)。それぞれ別のパターンとして正しく分離しました。

### 1-8. ページネーションが実は使えるのに未記載だったエンドポイント

> 対応する修正 ID: `pagination-other-endpoints`
オリジナルの仕様書では `page[size]` / `page[number]` パラメータが `/api/v1/lei-records` にしか定義されていませんでした。しかし実際に `page[size]=3` を付けて他の一覧系エンドポイントを呼び出して確認したところ、以下の9つのエンドポイントでも問題なくページネーションが機能することがわかりました。

`lei-issuers` / `vlei-issuers` / `fields` / `countries` / `entity-legal-forms` / `official-organizational-roles` / `jurisdictions` / `regions` / `registration-authorities`

これらすべてに `page` パラメータ(`PageParam`)を追加しました。一方 `registration-agents` だけは `page[size]` を指定しても無視され、常に全件(70件)が返ってくることを確認したため、意図的に対象外としています。

### 1-9. `field` / `q` パラメータの誤り

> 対応する修正 ID: `completion-params`
`fuzzycompletions` と `autocompletions` の `field` パラメータについて、当初は「`/api/v1/fields` エンドポイントが返す全フィールドが使える」という前提で定義していましたが、これは誤りでした。実際に `field=entity.legalName` を `autocompletions` に投げると `"Field 'entity.legalName' not supported for autocompletion."` という400エラーが返り、`fuzzycompletions` と `autocompletions` とでは使えるフィールドの集合が異なることが確認できました。それぞれ個別に `enum` を定義し、`field` と `q` の両方を必須(`required: true`)に修正しています。

### 1-10. 網羅的な実リクエスト調査で判明したその他の差分

> 対応する修正 ID: `sort-params`, `filter-other-endpoints`, `error-responses`
ここまでは「オリジナルの仕様書の記載」や「Web上の公式ドキュメント」を起点に確認すべき箇所を絞り込み、実リクエストは確認程度に留めていました。しかし、それでは実際の挙動と仕様書の差を埋めきれないため、42個の全エンドポイントに対して `sort` / `filter` / `page` の境界値や未文書のパラメータ組み合わせを一つずつ実際に試し、以下の追加の差分を発見しました。

**`sort` パラメータが使えるのは実は `lei-records`・`countries`・`jurisdictions` の3つだけ**
`entity-legal-forms`・`regions`・`registration-authorities`・`lei-issuers`・`vlei-issuers`・`fields`・`official-organizational-roles`・`registration-agents` に `sort=name` 等を試したところ、すべて `"Sort parameter name is not allowed."` という400エラーになりました。`countries` と `jurisdictions` では `sort=code` と `sort=name` の両方が実際に動作することを確認したため、この2エンドポイントにのみ `sort` パラメータ(`enum: [code, name, -code, -name]`。先頭の `-` は降順)を追加しました。

**`filter` が「効いているように見えて実は何もしていない」エンドポイントがあった**
これが今回の調査で最も重要な発見です。`filter[country]=US` のような形で `entity-legal-forms` にリクエストを送ると、一見正しく絞り込まれた結果が返るように見えました。しかし `filter[country]=ZZZ_NONEXISTENT`(存在しないはずの値)や `filter[bogusxyz]=US`(存在しないキー)を試しても**まったく同じ結果 (全3599件) が返り続けた**ため、`entity-legal-forms` の `filter` パラメータは実際には何の絞り込みも行っておらず、指定したキーの値に関わらず常に全件を返す「サイレントな無視(no-op)」であることが判明しました。同様の挙動が `vlei-issuers`、`registration-authorities`、`regions` でも確認されました。これらのエンドポイントには誤解を招くため `filter` パラメータを**追加しませんでした**。

一方で、以下のエンドポイントは「存在しない値を指定すると0件になる」ことを実際に確認できたため、本物のフィルタ機能として `filter` パラメータを追加しました。

- `official-organizational-roles`: `filter[name]`、`filter[countryCode]`
- `fields`: `filter[data_type]`(`STRING`/`ENUM`/`DATE`/`RESOURCE`)
- `countries`: `filter[name]`(`filter[code]` ではなく `name` のみ有効)
- `jurisdictions`: `filter[name]`(同上。ただし下位区分は `name` が `null` のことが多い)
- `registration-agents`: `filter[lei]`

`lei-issuers` については `filter[lei]`、`filter[website]`、`filter[marketing_name]` などいくつかのキーを試しましたが、すべて `"Filter should contain only allowed values."` エラーとなり、有効なキーを特定できませんでした。そのため `lei-issuers` には `filter` パラメータを追加していません。

**エラーレスポンスの形式が判明**
オリジナルの仕様書にはエラーレスポンス(4xx)が一切定義されていませんでした。実際にエラーを発生させて確認したところ、クエリパラメータの検証エラー(`page[size]` が範囲外、`sort`/`filter` が不正、`field`/`q` の欠落など)は次のような JSON:API 風のエラー形式で返ってきました。

```json
{"errors": [{"status": "400", "title": "Invalid Query Parameter", "detail": "The page.size must be between 1 and 200.", "source": {"parameter": "page.size"}}]}
```

ただし、エラーの種類によって含まれるキーの組み合わせが異なる(`sort` エラーは `source` のみ、フィールドエラーは `status`/`code`/`title`/`detail` を含むなど)ことも確認したため、`Error` スキーマはすべての項目を任意(optional)にして定義しています。

また、存在しないLEIなど不正なパスパラメータを指定した場合は、JSONではなく **プレーンテキストの `404 Not Found`** が返ることも確認しました(他のエンドポイントとレスポンス形式が異なる点として明記しています)。

これらを踏まえ、クエリパラメータを持つエンドポイントには `400` レスポンスを、`{id}` を持つエンドポイントには `404` レスポンスを追加しました。

## 2. パラメータへの検証ルール(enum / pattern / minimum / maximum)の追加

> 対応する修正 ID: `id-path-patterns`, `export-format-enum`, `completion-params`, `filter-value-patterns`

改良前は、たとえば「LEIコードを渡すべきパラメータ」でも `type: string` としか書かれておらず、どんな文字列でも(たとえば空文字列でも)仕様上は許容されてしまう状態でした。これでは、クライアント側のコード生成ツールを使っても入力ミスに気づけません。

- **`id` パスパラメータ**: リソースの種類ごとに正しい形式を `pattern`(正規表現)で指定しました。
  - LEIコード(20桁の英数字): `^[A-Z0-9]{18}[0-9]{2}$`
  - ISO国コード: `^[A-Z]{2}$`
  - ELFコード(法人格コード、4桁): `^[A-Z0-9]{4}$`
  - Registration Authorityコード: `^RA[0-9]{6}$` など
- **`page[size]`**: 「1〜200の範囲」と説明文に書かれていたのに検証ルールが無かったため、`minimum: 1, maximum: 200` を追加。
- **`page[number]`**: `minimum: 1` を追加。
- **`format`(エクスポートAPI)**: 説明文に「csv, xlsx, json, xml が使える」と書かれていたので `enum` にしました。
- **`filter`(下記参照)**: 取り得る値が決まっている `registration.status`(登録状況)と `entity.category`(法人の種類)には、値を検査する `pattern` を付けました。
  単純な `enum` にしなかったのは、フィルタの値には演算子が付けられるためです。`!LAPSED`(LAPSED 以外)、`ISSUED,LAPSED`(どちらか)、`!ISSUED,LAPSED`(どちらでもない)はどれも正しいリクエストですが、`enum: [ISSUED, LAPSED, ...]` だとクライアント側の検証で弾かれてしまいます。そこで「先頭に `!` があってもよく、決まった値をカンマでつないだもの」を表す正規表現 `^!?(ISSUED|LAPSED|...)(,(ISSUED|LAPSED|...))*$` にしています。実際の API にこれらの演算子を送り、正しく絞り込まれることを契約テストで確認しています。

こうすることで、OpenAPIを読み込むツール(Swagger UI、コード生成ツールなど)が自動的に「範囲外の値」や「不正な形式」をエラーとして検出できるようになります。

## 3. `page[size]` / `page[number]` の統合(deepObjectスタイル)

> 対応する修正 ID: `page-deep-object`

改良前は、ページネーションのための2つのパラメータが別々に定義されていました。

```
page[size]=15&page[number]=2
```

OpenAPIには「オブジェクトの各プロパティをクエリパラメータの角括弧記法として展開する」ための `style: deepObject` という仕組みがあります。これを使うと、この2つを論理的に1つの `page` パラメータとして表現できます。

```yaml
- name: page
  in: query
  style: deepObject
  explode: true
  schema:
    type: object
    properties:
      size: { type: integer, minimum: 1, maximum: 200 }
      number: { type: integer, minimum: 1 }
```

URL上の見た目(`page[size]=15&page[number]=2`)は変わりませんが、仕様書上は「pageという1つのオブジェクトパラメータ」として扱われるため、コード生成ツールで `page: { size: 15, number: 2 }` のような自然なオブジェクトとして扱えるようになります。

## 4. `filter[x]` の明示的なパラメータ化

> 対応する修正 ID: `filter-deep-object`, `sort-params`

これが今回もっとも大きな改良点です。改良前の `GET /api/v1/lei-records` には、実は検索条件を指定する `filter[x]` パラメータが**OpenAPIのパラメータとして一切定義されていませんでした**。「`filter[fulltext]=bank` のように使える」という説明が、Markdown形式の長い説明文(`info.description`)の中に埋め込まれているだけだったのです。これでは、コード生成ツールはこのAPIにフィルタ機能があることに気づけません。

GLEIF公式ドキュメント(documenter.getpostman.com)を確認し、実際に使われているフィルタの一覧と検索演算子の仕様(完全一致・否定・OR・範囲・比較演算子)を洗い出し、`page` と同様に `style: deepObject` の `filter` パラメータとして明示的に定義しました。

```
filter[entity.legalAddress.country]=DE
filter[registration.status]=LAPSED
```

上記のような使い方を、以下のようなスキーマで表現しています。

```yaml
- name: filter
  in: query
  style: deepObject
  explode: true
  schema:
    type: object
    properties:
      fulltext: { type: string }
      lei: { type: string }
      entity.legalName: { type: string }
      entity.legalAddress.country: { type: string, example: DE }
      registration.status: { type: string, pattern: '^!?(ISSUED|LAPSED|...)(,(ISSUED|LAPSED|...))*$' }
      # ...
    additionalProperties:
      type: string   # fields エンドポイントで列挙される他のフィールドにも対応
```

あわせて、説明文中にのみ登場していた `sort` パラメータ(検索結果の並び替え)も、正式なクエリパラメータとして追加しました。

## 5. 冗長な記載のマージと `$ref` 化

> 対応する修正 ID: `dedupe-schemas`, `shared-id-parameters`

オリジナルの仕様書は `components` を一切使っておらず、42個のエンドポイントすべてでレスポンスのスキーマが完全にベタ書きされていました。特にLEIレコードを返すエンドポイント(直接の親・究極の親・子会社一覧など、十数個)は、ほぼ同じ構造のJSONを返すにもかかわらず、それぞれ数百行のスキーマが重複して記述されていました。

これを解消するため、スキーマ全体を走査し、**構造的に完全一致する部分を自動検出して `components/schemas` に切り出し、`$ref` で参照する**処理をスクリプトで実装しました。

- 住所を表す `Address` スキーマ
- ページネーション情報を表す `PaginationMeta` / `PaginationLinks`
- 多言語名称を表す `LocalizedName`
- 各リソース固有の `Attributes` / `Items` など

これにより、「同じ情報を直す時に1箇所直せば済む」状態になりました。あわせて、同じく重複していた `id` パスパラメータや `page` パラメータも `components/parameters` に集約しています。

切り出した部品の名前は、3段階で決めています。

1. **自動命名(`dedupe-schemas`)**: 部品が最初に使われている場所(キー名・パス・親スキーマ)から機械的に名前を付けます。同じ名前がすでにあれば `2`、`3` と番号を付けるため、`LeiRecordsSchema2` や `ItemsAttributes4` のような、意味の読み取れない名前になります。
2. **意味のある名前への置き換え(`schema-names`)**: 「どこで使われているか」と「付けたい名前」の対応表(`fixes/codegen.py` の `SCHEMA_NAMES`)を使い、`LeiRecordListResponse`(LEIレコード一覧のレスポンス)、`LeiRecord`(LEIレコード1件)、`CountryAttributes`(国の属性)のような名前に置き換えます。
3. **残りのインラインオブジェクトの切り出し(`inline-schema-names`)**: 重複していないために 1〜2 で部品にならなかったオブジェクトや列挙型(`enum`)も、別の対応表(`INLINE_SCHEMA_NAMES`)で名前を付けて `components` に移します。各エンドポイントのレスポンス全体(`CountryResponse` など)、`links`(`SelfLinks`)、`meta`(`GoldenCopyMeta`、`PageMeta`)、リレーションシップ(`RelatedRelationship`)などです。

対応表は「自動で付いた名前」ではなく「使われている場所」で部品を指定しています。たとえば `LeiRecord` は「`LeiRecordResponse` の `data`」、`LeiRecordAttributes` は「`LeiRecord` の `attributes`」です。こうしておくと、上流の仕様書に部品が増えて自動命名の番号がずれても、APIの構造が変わらない限り同じ名前が付きます。

名前は JSON:API の用語に合わせ、リソース本体は `<リソース名>`、その属性は `<リソース名>Attributes`、1件を返すレスポンスは `<リソース名>Response`、一覧を返すレスポンスは `<リソース名>ListResponse` としています。コード生成ツールはこれらをそのままクラス名にするため、生成されたコードが読みやすくなります。

3 を行う理由は、コード生成ツールがインラインのオブジェクトにプロパティ名からクラス名を付けるためです。たとえば `links` という名前のオブジェクトがあちこちにあると `Links`、`Links2`、…… と番号が付き、`lei-issuer` というリレーションシップには `LeiIssuer` という名前が付いて、本物の LEI 発行機関のクラスが `LeiIssuer1` になってしまいます。すべてを名前付きの部品にしておけば、どのコード生成ツールを使っても同じ、意味のあるクラス名になります。

同じリソースでも、一覧と1件取得とでオリジナルの記述が少し違う(片方だけ `nullable` になっている、片方にだけ項目がある)場合は、両方を受け入れる形にまとめて1つの部品にしています。

対応表にない部品が上流に増えた場合は自動命名の名前のまま残るか、インラインのまま残ります。そのときはテスト(`test_every_schema_has_a_chosen_name`、`test_no_inline_object_is_left`)が失敗して知らせます。

## 6. コード生成ツール向けの改良

> 対応する修正 ID: `operation-ids`, `single-tags`

- **`operationId` の付与**: 原本の各操作には `operationId`(操作の名前)がありませんでした。コード生成ツールは `operationId` をメソッド名にするため、無いとパスから機械的に作った長い名前になります。すべての操作に `getLeiRecord`(1件取得)、`listLeiRecords`(一覧)、`listDirectChildren` のような名前を付けました。
- **タグを1つに**: 原本では1つの操作に複数のタグ(分類)が付いていることがあり、コード生成ツールが同じメソッドを複数のクラスに重複して生成していました。操作ごとにリソースを表すタグを1つだけ残し、タグの一覧を仕様書の先頭に宣言しています。

## 7. その他の改良

> 対応する修正 ID: `openapi-3-0-3`, `export-content-types`, `spec-metadata`

- `openapi: 3.0.0` → `3.0.3`(3.0系の最新パッチバージョン)に更新しました。3.1への移行も検討しましたが、`nullable` の扱いなど破壊的な変更を伴い、3.1 に対応していないツールもまだあるため見送りました。
- エクスポートAPI(`/export/v1/lei-records.{format}`)のレスポンスに、フォーマットごとのContent-Type(`text/csv`, `application/xml` など)を明記しました。
- 仕様書の説明文(`info.description`)の先頭に「GLEIF 公式ではなく、このプロジェクトが修正した非公式の仕様書であること」と問題の報告先を書き、`info.contact`(報告先)、`info.termsOfService`(GLEIF のデータ利用規約)、`externalDocs`(GLEIF 公式の Postman ドキュメント)を追加しました。APIs.guru のような API ディレクトリやドキュメント表示ツールは、これらの項目を読者に表示します。

## 8. 実 API との自動照合で見つかった差分

GitHub Actions で全 GET エンドポイントを実際に呼び出し、レスポンスを仕様書と機械的に照合する仕組み(契約テスト)を作りました。初回の実行で 37 件の不一致が見つかり、以下の修正を追加・訂正しています。

- **LEI レコードのスキーマの統一**(`unify-lei-records`)
  原本はエンドポイントごとに1つの例からスキーマを作っているため、同じ「LEI レコード」でも場所によって項目や `nullable` の有無がバラバラでした。全バリエーションの「和集合」を取り、どこでも同じスキーマになるようにしました。結果として `$ref` での共通化も進み、コード生成では1つのクラスになります。
- **CDF で任意項目のフィールドを `nullable` に**(`lei-record-optional-fields`)
  `entity.registeredAs` や `registration.validatedAs` など、LEI のデータ形式(CDF)で任意とされている項目は、実際に `null` が返ります。
- **その他の `null` 許容**(`nullable-attributes`、`jsonapi-meta-and-links`)
  `jurisdictions` の `name`、登録機関の `website`、変更履歴の `valueNew`、ページ情報の `from` / `to`(結果が0件のとき)などです。
- **型の指定がない項目に型を追加**(`untyped-fields`)
  原本の例が `null` や空の配列だった項目には、型がありませんでした。実際のレスポンスを調べ、`entity.category`、`entity.otherAddresses`、変更履歴の `valueOld` などに型を付けました。`entity.expiration` のように `null` しか確認できない項目は、推測せず未指定のままにしています。
- **誤った `format` の削除**(`bogus-formats`)
  郵便番号や登記番号に `utc-millisec`(タイムスタンプ)や `color` という形式が付いていました。例の値から形式を推測するツールの誤りと考えられます。
- **未記載の項目の追加**(`lei-record-attributes`、`resource-attributes`、`entity-other-names`、`jsonapi-meta-and-links`)
  `permid`、`openSupplyHub`、`meta.goldenCopy.publishDate`、`fields` の `jsonPath` / `xpath`、`regions` の `names`、LEI 発行機関の `fundJurisdictions` などです。
- **以前の改良の誤りの訂正**
  - `mic` は文字列ではなく配列でした(`lei-record-attributes`)。
  - `openSupplyHub` は型を指定していませんでしたが、実際には `{osid, entityLevel}` のオブジェクトの配列、または `null` でした(`lei-record-attributes`)。型の指定がないスキーマはどんな値も受け入れるため、検証では見つかりませんでした。今は、型のない項目に値が入っていると実 API テストが知らせます。
  - 存在しない ID に対する 404 の本文は、プレーンテキストではなく JSON:API 形式のエラーでした。プレーンテキストになるのは一部の不正なパスのときだけです(`error-responses`)。
  - `{id}` パラメータの共通化で、LEI 発行機関のパスに LEI レコードの例が付いてしまっていました。リソースごとに1つ(`LeiRecordId`、`LeiIssuerId` など)に分けました(`shared-id-parameters`)。

## 検証方法

1. `openapi-spec-validator` ライブラリを使い、OpenAPI 3.0 の公式JSON Schemaに対して検証しています。原本 `original.yaml` には1件のバリデーションエラー(空の `responses`)がありますが、生成物はすべてエラー0件です。テスト(`tests/test_build.py`)では、全プロファイルに加えて「修正を1つだけ外した場合」「修正を1つだけ適用した場合」もすべて検証しています。
2. 開発時にブラウザ経由で実際に以下のエンドポイントを呼び出し、レスポンスの実データと仕様書のスキーマを突き合わせました。
   - `GET /api/v1/lei-records/{id}`
   - `GET /api/v1/lei-records`(一覧)
   - `GET /api/v1/lei-records/{id}/isins`
   - `GET /api/v1/official-organizational-roles`
   - `GET /api/v1/vlei-issuers`
   - `GET /api/v1/fields`
   - `GET /export/v1/lei-records.csv`(エクスポートAPIのパス修正確認)
3. スクリプトが決定論的であること(同じ入力から常に同じ出力が生成されること)を確認しています。
4. 毎週 GitHub Actions で全 GET エンドポイントを実際に呼び出し、レスポンスが仕様どおりか、仕様に無いフィールドが増えていないかを自動チェックします(`tests/live/`)。まれな値も見つけられるように、国や地域などの一覧は全ページを、LEI レコードは国・登録状態・種別ごとに200件ずつ調べます。

## ファイル構成

```
gleif-openapi/
├── src/gleif_openapi/
│   ├── upstream/original.yaml   # GLEIF のオリジナル仕様書(編集しない)
│   ├── fixes/                   # 修正の本体(1 修正 = 1 関数、ID 付き)
│   ├── profiles/                # 同梱プロファイル(default / minimal / no-deep-object)
│   ├── pipeline.py              # 読み込み → 修正の適用 → 書き出し
│   └── cli.py                   # gleif-openapi コマンド
├── dist/                        # 生成された仕様書(プロファイルごと)
├── docs/fixes.md                # 修正一覧(コードから自動生成)
├── docs/ja/explanation.md       # 本ドキュメント
├── tests/                       # オフラインのテストと、実 API への契約テスト
└── scripts/check_upstream.py    # GLEIF のドキュメント更新の検知
```

## 実行方法

```bash
uv sync
uv run gleif-openapi build-all            # dist/ を全プロファイル分再生成
uv run gleif-openapi build -p minimal -o my.yaml
uv run gleif-openapi build --disable page-deep-object -o my.yaml
uv run gleif-openapi list                 # 修正の一覧
```

## 今後の改善候補

- OpenAPI 3.1 版の提供(`nullable` を `type` の配列表記に置き換えるなど)。3.0.3 版と並べて選べるようにする案です。
- `filter` パラメータで指定できるフィールドを `/api/v1/fields` エンドポイントの内容から生成すること(現状は代表的なフィールドのみ手動で列挙し、残りは `additionalProperties` で受け付けています)。
- レート制限(`429 Too Many Requests`)のレスポンスの追加。
