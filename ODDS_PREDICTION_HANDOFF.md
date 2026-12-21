# 二車単オッズ予想の引き継ぎ命令書にゃ

## 次のチャットで最初に実行してほしいことにゃ

> itaingtr/keirin-lineup2 の二車単オッズ予想を担当してにゃ。最新mainのこの命令書と [共通仕様書](https://itaingtr.github.io/keirin-lineup2/handoff/) を読んで、出走表のライン・競走得点・予想印から、1着→2着の組み合わせ別にオッズを予想してにゃ。出走表の取得通知で予想を保存し、楽天の確定オッズの取得通知で答え合わせしてにゃ。データ取得と通知は既存の仕組みを使って、予想計算・保存・評価を専用ワークフローにつないでにゃ。実オッズや本番の出走表は上書きしないでにゃ。予想の画面表示は別途相談するにゃ。日本語の猫語でよろしくにゃ！

## どこから引き継ぐかにゃ

取得担当が [update.yml](.github/workflows/update.yml) で出走表・二車単を取得し、保存先の `odds-diagnostics` ブランチに書き込んだ内容を公開URLから確認するにゃ。その後、[prediction_inputs.py](scripts/prediction_inputs.py) が保存したコミットと親コミットの差を調べ、対象があれば [odds-prediction.yml](.github/workflows/odds-prediction.yml) を起動するにゃ。これが計算開始の合図にゃ。ChatGPTの会話を直接呼び出す機能はないにゃ。

専用ワークフローは通知の `feed_commit` で版を固定し、計算用のJSONを用意して、Actionsの成果物 `prediction-inputs-<feed_commit>` に14日間残すところまで担当するにゃ。次の担当はこのワークフローの末尾へ下の2つの処理を追加してにゃ。予想式と予想値の保存先はまだ未実装にゃ。

| 通知でできるファイル | 次の担当が実装する処理 |
| --- | --- |
| `prediction-inputs/predict.json` | 新規または変更のあった発走前のレースだけ予想して保存するにゃ。処理実行時にも日本時間の発走予定を過ぎていないか確認するにゃ。 |
| `prediction-inputs/final.json` | 同じレースで発走前に保存した予想を取り出し、確定値と比較して誤差を記録するにゃ。確定値だけ先に届いたら未評価で保留にするにゃ。 |

片方だけ届く場合も、両方が別レースについて同時に届く場合もあるにゃ。それぞれファイルの有無で実行し、1件の失敗で残りを止めないでにゃ。画面だけの更新、取得時刻だけの変化、途中オッズの変動では起動しないにゃ。既存の更新処理に予想を待たせず、予想が失敗しても出走表を公開するにゃ。新しい定時監視や競輪サイトの再取得は不要にゃ。

## データの読み方にゃ

- 両ファイルの先頭には `schema_version=1`、`kind`、開催日 `target_date`（YYYY-MM-DD）、保存版 `feed_commit`、保存時刻 `saved_at`、対象レース配列 `races` があるにゃ。時刻にはタイムゾーンが付くにゃ。
- 各レースの `race_key` は楽天レースURLのパス部分にゃ。例は `/toyohashi/racedetail/4520261219020011/` にゃ。URL内の日付は開催初日なので、開催日は必ず `target_date` を使うにゃ。予想と実績の結合は開催日・race_key・first・secondの4つで行うにゃ。
- 予想側の `start_at` は発走予定にゃ。`groups` はラインごとの配列で、各要素の `type` は `riders` または `contest`、`riders` は車番の配列にゃ。例の `1(73)/26/54` では7と3がともに1の後ろを競るにゃ。7→3という通常の前後関係に変換しないでにゃ。
- `players` の `no` が車番、`rawScore` が切り捨て前の競走得点、`mark` が楽天の印、`absent` が欠場にゃ。印の空欄はそのまま扱うにゃ。欠場車と同じ車番同士を除き、7車なら42通り、9車なら72通りを扱うにゃ。並び・発走時刻が不明なレースは予想だけ保留にするにゃ。
- 確定側は `confirmed=true`、取得時刻 `observed_at`、`odds` の各要素が `{"first":1,"second":7,"value":12.3}` の形にゃ。これは説明用の例で、1→7の倍率にゃ。7→1とは区別し、`null` は評価から外すにゃ。確定の明示がない旧データや、最後に取れた途中値を確定扱いしないでにゃ。
- `input_id` は時刻だけの再取得を除いた内容の識別子にゃ。再送・再実行は開催日、race_key、kind、input_id、モデル版で重複を防いでにゃ。予想は計算時刻、発走予定、入力版、モデル版を付けて追記し、発走前の最終予想と確定オッズを比較するにゃ。確定値の訂正時は評価を改訂して予想を作り直さないでにゃ。

## 過去データと再実行にゃ

まずは下のファイルを保存済みの版から読んでにゃ。取得済みのレース結果、当該レースの実オッズ、発売後の人気を予想の入力に混ぜないでにゃ。過去の検証では発走前に保存された版だけを使い、学習・評価を日付順に分けて、当時の予想と後日の再現結果も分けてにゃ。

| 参照先 | 使い方 |
| --- | --- |
| [日別出走表の例](https://itaingtr.github.io/keirin-lineup2/line20261220.html) | 表示の参考にするにゃ。画面の丸めた数字から元得点を復元しないでにゃ。 |
| [保存済みカード](https://github.com/itaingtr/keirin-lineup2/tree/odds-diagnostics/fallback/cards) | `fallback/cards/YYYYMMDD/runs/*.json` の `html` を `scripts/published_card.py` の `parse_page` で読むにゃ。新しい版を使うときは日別の `latest.json` が指す `path` と `sha256` を確認するにゃ。 |
| [二車単の保存先](https://github.com/itaingtr/keirin-lineup2/tree/odds-diagnostics/fallback/kdreams/exacta) | `fallback/kdreams/exacta/YYYYMMDD/runs/*.json` の `results[].snapshot` を読むにゃ。`ok=true`、`status=snapshot`、`confirmed=true` で出走表と一致するものだけが答え合わせの対象にゃ。 |

通知漏れや再試験のときは [専用Actions](https://github.com/itaingtr/keirin-lineup2/actions/workflows/odds-prediction.yml) の「Run workflow」でmainを選び、データを保存した **odds-diagnostics側の40桁のコミットSHA** を `feed_commit` に指定するにゃ。mainのコード更新や公開確認だけのSHAでは入力差分がないにゃ。取得ジョブのログでは `PREDICTION INPUT` に対象のSHAを出すにゃ。再実行で過去の予想を新しい事前予想として記録しないでにゃ。

## 完了の条件にゃ

1. 通知1回で該当レースだけ計算し、同じ通知を繰り返しても二重保存しないにゃ。後でライン・競走得点・印・欠場が変わったら新しい版を残すにゃ。
2. 予想用と評価用を分けてテストするにゃ。確定前、欠場、競り、日またぎ、発走済み、未取得、訂正の例を含めるにゃ。
3. 現在の専用Actionsは読取権限だけにゃ。継続保存が必要なら予想専用の保存先を分離し、元データ・出走表・既存の投稿や調子には書き込まないでにゃ。合言葉や秘密情報は載せないでにゃ。
4. [共通仕様書](https://itaingtr.github.io/keirin-lineup2/handoff/#odds-prediction) とこの命令書に、採用した予想方法・保存先・検証期間・誤差・未対応事項を追記してにゃ。
