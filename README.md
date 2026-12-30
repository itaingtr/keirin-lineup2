# keirin-lineup2

[公開サイト](https://itaingtr.github.io/keirin-lineup2/)は、S級の出走表、今場所の着順、過去成績、二車単オッズ、レース結果を表示するにゃ。画面の仕様と運用の引き継ぎは[公開仕様書](https://itaingtr.github.io/keirin-lineup2/handoff/)を参照するにゃ。

## コードの入口

| 役割 | ファイル |
| --- | --- |
| 定時実行 | [heartbeat.yml](.github/workflows/heartbeat.yml)、[update_heartbeat.py](scripts/update_heartbeat.py) |
| 取得と保存 | [update.yml](.github/workflows/update.yml)、[official_publication.py](scripts/official_publication.py) |
| 楽天Kドリームスの出走表・予想印・オッズ、保存済み登録番号の照合 | [kdreams_provider.py](scripts/kdreams_provider.py)、[kdreams_identity.py](scripts/kdreams_identity.py)、[official_odds.py](scripts/official_odds.py) |
| 「前回」「成績」の保存と補完 | [previous_daily.py](scripts/previous_daily.py)、[rider_history.py](scripts/rider_history.py)、[recent_flags.py](scripts/recent_flags.py) |
| 表示だけの公開 | [frontend.py](scripts/frontend.py) |
| 日別ページと共有アセットの生成 | [export_pages.py](scripts/export_pages.py)、[public_assets.py](scripts/public_assets.py) |
| ブラウザのオッズ・結果・履歴表示 | [site/odds-overlay.js](site/odds-overlay.js)、[site/race-results.js](site/race-results.js)、[site/history-refinements.js](site/history-refinements.js) |
| 公開後の確認 | [verify_pages.py](scripts/verify_pages.py)、[publication_state.py](scripts/publication_state.py) |

出走表は日本時間の毎時00分と23:30に確認するにゃ。21時以降は翌日を対象にするにゃ。オッズは前日21:00〜当日20:30（深夜を含む95枠）に15分間隔で取得するにゃ。検証済みの出走表を先に公開してから、着順や過去成績の不足分を補うにゃ。

12月30日からKEIRIN.JPの稼働取得を停止し、既存workflowは `KEIRIN_SOURCE_POLICY=kdreams` で楽天主体にするにゃ。出走表は登録番号の不足で止めず、確認済み番号だけ共有調子・履歴に結ぶにゃ。不足16人の番号はチャリロトの公開プロフィールで照合した記録を保存するにゃ。前回2場所・個別S/Bは楽天から補い、確認できないHは未取得のまま、保存済み10場所と元の公式出典は保持するにゃ。手元で補完処理を実行するときも同じ環境変数を付けるにゃ。

[update.yml](.github/workflows/update.yml) の手動実行では、表示だけを更新する `frontend`、保存内容を同期して必要なら取得する `publish`、出走表を取る `cards`、オッズを更新する `odds`、指定日の成績を補う `history` を使えるにゃ。各更新の結果と公開確認はActionsで確認できるにゃ。

## 表示の更新

通常のmainへのpushと手動の `frontend` は、保存済みの出走表・オッズを読み、外部の競輪サイトへ取り直しに行かずに公開するにゃ。手動なら日付は空欄にするにゃ。取得処理と同じ表示生成・DOM検査・公開後のHTTP照合を使うにゃ。手元での表示生成は `python3 scripts/export_pages.py` だけでできるにゃ。

## データの置き場所

- `site/` に検証済みの出走表、日付ごとの表示データ、共有のブラウザコードを置くにゃ。
- `public/` はGitHub Pages向けの生成先だにゃ。トップと最新日付ページのHTMLは同じで、日別データは `data/YYYYMMDD/` に入るにゃ。
- `odds-diagnostics` ブランチには取得時刻つきの実行記録と最新データへの索引を保存するにゃ。
- [日程カレンダー](CALENDAR_HANDOFF.md)と[選手検索](RIDER_SEARCH_HANDOFF.md)の運用は、それぞれの引き継ぎを参照するにゃ。

## 手元で確認する

```sh
python3 -m unittest discover -s tests -v
python3 scripts/export_pages.py
```

Actionsは生成したページを [DOM検査](tests/verify_public_dom.sh) と [ブラウザ検査](tests/verify_public_layout.sh) で確認するにゃ。ブラウザ検査はChromiumとWebKitを使うにゃ。手元でブラウザ検査を再実行するときは、Playwrightの準備後に `bash tests/verify_public_layout.sh public` を使うにゃ。
