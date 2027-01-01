# 得点差と表計算出力（最新指定）にゃ

- 一番右は「得点差」＝現在の競走得点−昇級時の競走得点。未確認は—、実測0は計算する。昇降順を両方使えるにゃ。
- 表計算出力は表示中の並び順・絞り込みを反映し、1選手を縦1列、名前・県名等を行に配置する。ワンクリックで本物のxlsxを保存し、CSVも同じ向きにする。元データや期別固定を変更しない。

# 昇級一覧の直前2場所・期別固定（最新指定）にゃ

- 前回・前々回は削除しない。名前のすぐ後ろの細い1列に前々回／前回の2行で着順を置き、検証済みの動画直リンクを残す。氏名内プロフィールと赤い特、昇級日を表示しない指定は維持。
- 表示順は名前・直前2場所・現在の成績・昇級時の成績。S級初出走表の固定値と元のA級最終資料は出典付きで保持。未出走はA級最終資料を表示。
- 各期の現在値は次期初日までの資料で停止（2026年7月期は2027-01-01）。それより後の履歴・出走表を混ぜない。過去期・来季の切替と並べ替えを維持。

# 昇級一覧の氏名内プロフィールと映像リンクにゃ

- 最新指定で昇級日付は一覧・詳細とも表示しない。名前の直後に特別昇級だけ赤い「特」を付け、通常昇級には印を付けない。氏名の下の小さい1行は県名（先頭3文字）・期別/年齢、数字に期・歳は付けない。氏名セル全体を横スクロール固定するにゃ。
- 前場所・前々場所の一覧欄は撤去して幅を縮める。10場所の詳細は保持し、事故表示は落/失/欠/故/棄/除等の短い文字にするにゃ。確認済みのKドリdigest URLの開催場・日付・レース・グレードだけを使い、着順から同タブのMP4直リンクを開く。未照合の動画を推測で作らず、プレーヤーやポップアップは追加しないにゃ。保存データは維持する。

# 昇級日ラベルと固定する本人欄にゃ

- 昇級選手の一覧ラベルは年を省いて「昇給1月1日」「特昇12月23日」の形にするにゃ。例示の日付で保存済みの実際の昇級日を変更しない。県名末尾の「県」と期別・年齢の「期」「歳」を表示から省き、本人欄の幅を縮めるにゃ。
- 横スクロール中は氏名と県・期別/年齢の2列を固定するにゃ。県列のleftは実際の氏名列幅へ追従させ、PC・スマホ両方で重ねない。保存データ・並べ替え・期間切替は維持するにゃ。

# 昇級選手のコンパクト比較・期別保存にゃ

- 昇級選手一覧は全選手版と同じ小さな7項目カウント、得点、前々／前場所の2行で表示し、その直後の右側に固定A級カウント・得点を置くにゃ。現在値／固定値の基準切替と、得点・S/B・決まり手・総出走・期・年齢・県順・氏名の昇降順を使えるにゃ。保存値は変えない。
- 期は1月と7月。2027年1月期の恒久URLは `promotion-riders/202701/`、入口 `promotion-riders/` は日本時間の今期へ切り替えるにゃ。右上の前期・来季で移動する。未登録の期に旧期の111人を流用しない。前の期のS級最新値はその期末までの資料に限定し、履歴は最終掲載日の不変参照を使い、後の期の成績を混入させないにゃ。固定A級資料は既存の期別不変台帳を維持するにゃ。

# 昇級選手の期別台帳と比較一覧にゃ

- 2027年前期のA→S対象111人（12月特別昇級4人を含む）は `site/promotion-cohorts/202701/current.json` と不変の選手別JSONで保存するにゃ。登録番号・氏名・期別を照合し、昇級前10場所の実際の級班・着順・資料URLを保持するにゃ。休養等で以前のS級期まで遡る場合もA級と偽らないにゃ。
- `promotion-riders/index.html` は全員の左に昇級後S級の最新出走表、右に2026-12-31基準で取得したA級最終確認出走表のS/B/逃/捲/差/マ/総/得点を表示するにゃ。右の資料日は選手ごとに明記し、日次exportで上書きしない。未確認値を0や割合換算で埋めないにゃ。昇級前10場所は氏名を押すと比較詳細で開くにゃ。
- 現在/将来の基本メニューは全選手成績の隣に昇級選手を置き、全結果の直前で開催地メニューを改行するにゃ。2026-12-31以前のメニューは維持するにゃ。
- 選手台帳には実際にKドリで本人照合できた履歴だけを追加し、過去の不変版を保持するにゃ。DB/Auth/RLSや既存タイマーは変更しない。次の期の対象者は同じ出典照合と固定スナップショット方式で別期へ登録するにゃ。

# 未確認登録番号で履歴全体を止めないにゃ

- 2027年1月1日以降の楽天出走表は登録番号未確認の選手がいても確認済み選手の成績・前回を独立して公開するにゃ。未確認選手は車番・氏名・期別を照合した空履歴と明示フラグだけにし、JKA番号・共有ファイル・調子キーを捏造しないにゃ。過去ページの検証と読込JSは変更せず、新しい日付だけ派生したpartial読込JSを使うにゃ。楽天の前回取得は全車の本人照合後、登録番号未確認の車だけ保留するにゃ。

# PCの全表示レイアウトにゃ

- 12月31日以降、641px以上のPC表示はページ全体を左寄せ・1.5倍で表示するにゃ。スマホ（640px以下）は従来の358pxキャンバスのまま。
- ?view=allだけ左右配置にし、左は出走表・成績・前回、右はオッズ・コメント、右下は結果にするにゃ。コメント下の調子ボタンはユーザー指定で撤去。PC全表示のオッズは左の出走表へ座標合わせをせず、右欄内に独立した幅で配置するにゃ。データ・保存・取得タイマーを変えないにゃ。
- エンジョイ結果への切替は取得と全車本人照合、上り・勝敗因の公開取得を確認してから。2026-12-31の確認では通常HTTPと通常Chromeの正しい岸和田6R URLが404。ユーザー提供の静岡8R（https://www.yen-joy.net/kaisai/race/result/detail/202701/38/20261231/20261231/8）も通常Chromeで404。検索で見える順位だけで勝敗因や上りを作らず、切替済みと表示しないにゃ。

# 全表示とオッズボタンにゃ

- 上下のナビは「全結果」「オッズ」「全表示」の順。オッズは日別resultsページの?view=oddsを開き、従来の全表示と同じくオッズと結果を展開するにゃ。?view=allの全表示は成績・前回・オッズ・結果をすべて開くにゃ。成績・前回は読込準備後に既存ボタンを開催レースごとに1回だけ押し、利用者の開閉を上書きしない。取得値・調子保存・DB・スケジュールは変えないにゃ。

# 結果表の折り返し修正にゃ

- 調子欄のために名前・勝敗因を狭めないにゃ。現在/将来の結果表は名前と勝敗因を5.5emに戻し、折り返さない。着順見出しは「着」、着順1.1em・車番1.8emで左に詰め、調子1.5emを確保するにゃ。表幅24.8em、上限はカード内幅。値・並べ替え・保存・取得処理・過去ページは変えず表示だけを直すにゃ。

# G1の5走表示にゃ

- 12月31日以降の高グレード開催で実際の5走がある場合は、会場名＋1走目／残り4走の2行にするにゃ。例「小倉5」「3621」。出走なし日の空枠で先頭着順を押し出さず、5走すべての着順・映像リンク・日付を保持するにゃ。会場名は濃い黒（#111）、紫背景は少し濃い#dfc4e9。22px列幅は維持し、過去の共有readerは変更しないにゃ。

# 昇級得点の緑色表示にゃ

- A昇級枠の得点は緑（#16803c）。見出しの色は保持するにゃ。出走表上部の競走得点は昇級から暦の3か月間だけ薄い緑（#79bd91）にするにゃ。判定は閲覧日ではなく掲載レース日を使い、3か月後の同日から通常色へ戻すにゃ。月末は月末日に合わせるにゃ。期替わり前の確認済みS級初出走日からも適用し、期限は正式昇級日から計算するにゃ。通常昇級・特別昇級に共通で、既存の下線・成績値・レイアウトは維持するにゃ。

# 2026-12-31 昇級と結果表の調子にゃ

- 昇級は民間公開プロフィールの登録番号・氏名・期別・級班履歴を照合し、AからSへの実際の所属日だけを使うにゃ。通常の1月/7月と特別昇級を同じ日付付きイベントとして保存するにゃ。S級初出走時の出走表得点を出典付きで取得し、取れない値を現在点や例示93.25で埋めないにゃ。前10場所は昇級者だけ9場所とA昇級/得点の2行枠を時系列に入れるにゃ。元の10場所資料は削らないにゃ。
- 既存のカード更新後にpromotions.ymlを要求し、同じ開催で確認済みの級班資料は再利用するにゃ。新タイマーは追加せず、旧資料は不変ファイルとして保持するにゃ。現在/将来ページだけ新しい表示を使い、以前の日別HTMLと共有readerは保持するにゃ。
- 結果表と結果並びの車番も、確認済みの同じrace/date/JKA-IDを使う調子ボタンにするにゃ。名前とあがりの間に連動する調子を置き、元のボタン・認証・循環・デバウンス・失敗時復元・0非表示・保存キーを共有するにゃ。結果行の車番や略称だけでは本人を決めないにゃ。DB/Auth/RLSは変更しないにゃ。

# 2026-12-30 KEIRIN.JP停止中は楽天主体にゃ

- 最新のユーザー指定で稼働収集は楽天Kドリームスを使い、KEIRIN.JPへ新たな接続をしないにゃ。他の民間サイトも利用可能で、登録番号の不足16人はチャリロトの公開プロフィールで氏名・期別・番号を照合したにゃ。出典・確認時刻を verified_registrations.json に残すにゃ。昔の公式資料を楽天の取得物に名称変更しないにゃ。
- コアカードは kdreams_identity で保存済みの確認済み登録番号を結ぶにゃ。登録番号が不明でも楽天で確認できた出走表・並び・成績は掲載し、その選手の共有調子と本人依存の履歴だけ保留にするにゃ。仮のJKA番号を作らないにゃ。12月31日以降の明示的なschema2本人マニフェストだけ未確認IDを許可し、以前のschema1は厳密なままにゃ。
- update/rider-history/recent-flags の既存workflowは KEIRIN_SOURCE_POLICY=kdreams。前回2場所と個別S/Bは楽天から補い、保存済み最大10場所・公式H/B・元の出典時刻と全履歴を保持するにゃ。楽天にないHは未取得にゃ。公式の10場所プロフィール取得を実行せず、K補完済み文脈は別管理するにゃ。タイマー・DB/Auth/RLS・既存調子キーは変えないにゃ。

# 2026-12-26 順延時も他の開催を止めないにゃ

- 楽天KドリームスのレースURLの末尾4桁は順延日数2桁とレース番号2桁にゃ。0112は1日順延した12Rにゃ。元のリンクを保ち、実際の開催日で出走表・オッズ・結果を結び付けるにゃ。壊れた開催リンクだけ飛ばして残りを掲載するにゃ。

# 2026-12-21 掲載を優先するにゃ

- 1レースの失敗で他のレースも同じ会場も止めないにゃ。並び未確認なら車番順と明記し、推測のペアを表示しないにゃ。詳細取得・本人照合の失敗はそのレースに限定し、確認できた元リンクや車番・選手名を残すにゃ。毎時再確認し、全件空なら公開中のデータを残すにゃ。

# 2026-12-20 更新にゃ

- 表示と取得を分けるにゃ。mainへの通常pushと手動frontendは scripts/frontend.py から保存済み資料だけで生成し、取得元への接続・日別資料の上書き・履歴補完を行わないにゃ。公開後はHTTP照合と公開記録を保つにゃ。取得後も同じ表示生成を使うにゃ。詳しくは site/handoff/index.html を見てにゃ。
- 前日21時から当日20時30分まで15分ごとの95枠、日付指定で楽天Kドリームスの二車単を確認するにゃ。毎時と23時30分はカードの変更有無によらず同時に確認するにゃ。旧51枠の指定を置き換えるにゃ。
- 豊橋11Rのように括弧なしで唯一のp113が2車ラインの後ろにある場合は記載順を保つにゃ。括弧による競り、複数の競り印や壊れた括弧に対する検査は維持するにゃ。
- 12月12日からの表示は上位3色が赤・青・黄の太字、プラス調子はピンク、期別・年齢・県名は初期表示にゃ。全結果と全表示を両方保つにゃ。

# 2026-11-23以降の固定キャンバス・表示倍率仕様（最優先）にゃ
- `data-page-scale="fixed-canvas-20261123"` がある通常ページだけに適用するにゃ。公開時は `scripts/history_refinements.py` が2026-11-23以降の日別ページへ印を付けるにゃ。11-22以前のHTML・見た目・UA分岐は変更しないにゃ。
- 幅358pxの `#page-canvas` を `position:absolute; left:0; top:0` で配置し、`scale = viewport幅 / 358` のCSS `transform` でヘッダーとmain全体を拡大縮小するにゃ。9車基準の選手列幅は312px、9車単騎の最大336pxもカード内へ収めるにゃ。倍率はブラウザ名・UA・iPhone機種・テキスト計測から決めないにゃ。bodyのCSS `zoom` は1に固定し、拡大縮小には使わないにゃ。ライブ操作はレース見出し列の右端へ揃えるにゃ。
- `text-size-adjust:100%` でSafari独自の文字膨張を抑え、検索・コメント・認証欄も17px CSSのままキャンバス全体と同じ倍率で表示するにゃ。縦スクロールは `#page-canvas.scrollHeight × scale` をbody高へ反映して保ち、ピンチ操作を制限しないにゃ。入力・詳細開閉・スクロールでは倍率を変えないにゃ。
- 画面幅640px以下だけ固定キャンバスを使い、640pxを超えたら通常デスクトップ配置へ戻すにゃ。幅の異なるスマホではキャンバス内の配置と文字サイズを固定し、表示倍率だけを幅に合わせるにゃ。
- `tests/test_lineup_fit.cjs` で280〜640px、9車単騎・競り・7車、開閉・検索・画面幅変更を確認し、同じテストをChromiumとPlaywright WebKitで実行するにゃ。Playwright WebKitの結果は物理iPhone Safari実機確認とは別に報告するにゃ。

# 9車基準の初期倍率・全員中央・実測の絶対配置（2026-11-22追加）にゃ
- 端末名や特定のiPhone幅で点の位置を分けないにゃ。通常20261122以降は `data-lineup-fit="nine-centered-20261122"` を付け、車番・B行・二車単1着軸のライン境界を実際の車番中心の中点へ絶対配置するにゃ。上下位置も各車番/B行の中心から測り、フォント差を避けて3pxの円を描くにゃ。CSSの固定topやbody倍率で座標を決めず、要素の実寸と表示寸法の比でローカル座標へ換算するにゃ。
- これは2026-11-22以前の日別ページ用にゃ。2026-11-23以降の通常ページには上の固定キャンバス仕様を使うにゃ。古いページの保存データと表示は変えないにゃ。
- 今場所/前回/成績/プロフィール/オッズの開閉後も点と中央位置を再測定するにゃ。9車全部単騎・競り・7車だけの初期表示、280〜640pxとデスクトップ、横幅変更、検索後の復帰を `tests/test_lineup_fit.cjs` で確認するにゃ。以前の日別原稿・index2・数値・出典・保存データは保持するにゃ。
- Safari26.4未満を含むUA別の倍率分岐は、2026-11-22以前の日別ページにだけ残すにゃ。2026-11-23以降はUAを読まず、同じ絶対配置キャンバスをtransformで拡大するにゃ。WebKit CIと物理iPhone Safariは区別するにゃ。
- 結果ボタンと表の左端は中央に並べた先頭選手の列へ揃えるにゃ。結果の列順は維持し、勝敗因の列を余った幅へ伸ばさないにゃ。着順・車番・名前・あがり・勝敗因・決・SHB・着差を必要幅へまとめ、勝敗因のすぐ隣に後続列を置くにゃ。列間の右余白はあがりと同じ5.5px、あがりと着差の列幅は同じにし、理由全文は折り返して残すにゃ。配当4種類・右揃え・カンマなしの仕様を維持するにゃ。

# 入力時の画面不変・配当表・日別調子の右揃え（2026-11-22追加）にゃ
- コメント入力へのフォーカス・文字入力で倍率や位置を変更する処理を入れないにゃ。2026-11-22以前は保存済みの入力zoom補正を保つにゃ。2026-11-23以降は入力も17pxの固定キャンバス内に置き、本文の倍率と同じ比率で拡大するにゃ。ピンチ操作を制限したり、focus後に強制スクロールで戻したりしないにゃ。キーボード表示で倍率を再設定しないにゃ。ChromiumとPlaywright WebKitの検査を、実機Safari確認とは区別するにゃ。
- 今場所の各日の調子は、着順・SHBを動かさず、勝敗因の左端から6pxの漢字5文字分（30px）の右端へ右揃えするにゃ。数値・赤色・0の非表示・保存キーを変えないにゃ。
- 通常20261122以降と全結果ページは、上段に2車単/2車複、下段に3連単/ワイドの罫線なし配当表を使うにゃ。組番と金額を離し、各金額欄の「円」の右端を揃えるにゃ。ワイドは1行に最大3組、同着など追加的中は次行へ残し、金額に桁区切りカンマを付けないにゃ。APIの不順序組番「=」は保存形式を保って画面だけ「-」にするにゃ。
- 既存のJWT検証付きread-only race-resultsを拡張し、payouts.quinellaとpayouts.wideを追加するにゃ。4賭式で配当のみの発表状態も判定し、旧応答の追加キー未取得は空配列として扱うにゃ。出典の全的中・同着・特払を保持し、未取得金額を作らないにゃ。DB/Auth/RLS/Storageと定時実行は変更しないにゃ。

# iPhone 14 Pro / 8 Plusの入力・映像配置と補充選手（2026-11-22）にゃ
- 最新のユーザー指定で、通常ページの2026-11-22以降は映像・結果・ライブをレース情報のすぐ隣へ左詰めにするにゃ。11-22保存ページの旧レイアウトを維持し、11-23以降は上記の固定キャンバスへ置き換えるにゃ。32px選手列、ライン間隔、文書全体の横移動とピンチ操作を維持するにゃ。
- 横長の表の幅へコメント入力欄を伸ばさず、投稿済みコメントと検索を含めスマホの利用可能幅に収めるにゃ。入力文字17pxと投稿・認証の既存動作を保ち、iPhone 14 Pro（393×852）・iPhone 8 Plus（414×736）で検証するにゃ。以前の日別HTMLとindex2は保持するにゃ。
- 補充・追加選手もJKA番号・氏名・期別と実際の開催を照合し、確認済みの前回・成績を再利用して一覧へ追加するにゃ。楽天の過去成績テーブルが未掲載の時は「成績なしで取得完了」にせず保留とし、既存history更新で再取得するにゃ。失敗したレースだけ保留にし、他レースの成功分は反映するにゃ。
- 前回データの取得失敗でも共通成績台帳の追加・再利用と背景更新要求を進めるにゃ。未確認データを埋めず、取得済みの版・過去ページを保護し、新しい定時実行やDB書込は増やさないにゃ。公開仕様書 `site/handoff/index.html` と `SHARED_RIDER_HISTORY.md` にも残すにゃ。

# 投稿済みコメントを入力欄の真下へ（2026-11-21）にゃ
- 通常ページの20261121以降は、投稿済みコメントを右側からコメント入力欄の真下へ移すにゃ。二車単を上へ開いた時も同じ配置にするにゃ。
- `scripts/history_refinements.py` の日付限定CSSだけで配置と左余白を変えるにゃ。入力欄・選手列の幅、文字サイズ、投稿・認証・読込・保存・表示順は維持し、以前の日別HTML・共有コメントファイル・index2は変更しないにゃ。

# 競輪祭のダイヤモンドレース取得（2026-11-21）にゃ
- 6日間開催のURLは初日＋開催日数で検証し、1〜6日目を受け付けるにゃ。2026年11月21日の小倉12Rが欠けた原因は日数ではなく、楽天のタイトルが「Ｓ級」を含まない「ダイヤモンドレース」だったことにゃ。
- この特別名は小倉のG1開催だけで扱い、主出走表の全選手がSS/S1/S2であることを確認して、既存のS級データ形式へ正規化するにゃ。未知のレース名や不明・混在した級班は拒否し、日付・レース番号・全選手・並び・公式IDの照合を維持するにゃ。
- 修復は既存のupdate.ymlのcardsモードで当日を指定し、検証済みカードを新しい実行履歴へ追記して公開するにゃ。過去のカード・履歴・旧サイトは書き換えないにゃ。

# スマホの初期倍率・入力・上部メニューを安定化（2026-11-20）にゃ
- 640px以下は本文倍率を1〜1.2544倍の範囲にするにゃ。ライブボタンを右端へ保つため、上限を超える拡大の代わりにレース見出し列を横へ伸ばし、ボタン群を両端に配置するにゃ。
- 端末幅が変わった後に倍率とレース見出し幅を確定し、車番とB行の「•」をその後の実測位置へ合わせるにゃ。横スクロールやピンチ操作から倍率を変えないにゃ。
- iOS Safariの入力時拡大を避けるため、検索・コメント・メールの入力文字は17pxにするにゃ。日付欄は16pxを保つにゃ。
- 360px以下ではレース見出しのボタン間隔と左右余白だけを詰め、本文倍率が1倍を下回らないようにするにゃ。
- コンパクト上部の日時操作と基本メニューは各1行に固定し、開催地ボタンだけは開催数に合わせて折り返すにゃ。対象は `site/history-refinements.css/js` と `site/compact-navigation.css` にゃ。

# 車番・バック数・二車単1着軸の太字区切り（2026-11-17）にゃ
- ライン境界の「•」は太字にし、車番の段とバック数の段へ同じ横位置で置くにゃ。バック数側は選手グループ内で実際のB表示の中心に合わせ、補助表示を開閉した時も位置を更新するにゃ。
- 二車単表は1着軸のライン開始セルに「•」を置くにゃ。区切りは隣り合う車番の中心の中点、車番の高さに合わせるにゃ。
- 既存の選手列、ライン間隔、オッズ列の幅を増やさないにゃ。装飾は絶対配置で、既存の `--line-gap`、`col` の幅、競り内の小さいオッズを変えないにゃ。
- 関連実装は `site/history-refinements.css`、`site/history-refinements.js`、`site/odds-overlay.css`、`site/odds-overlay.js` にゃ。

# ページ内で上へ開く二車単オッズ（2026-11-16・軸と操作欄の訂正）にゃ

- 最新のユーザー訂正は、成績・前回と同じ普通のページ内展開で、方向だけ上にする指定にゃ。通常ページの20261116以降は独立した「二車単オッズ」ボタンを表示せず、ライン最上段の小さいオッズを押して、同じレース行の見出しより上に全二車単表を通常のgrid領域として差し込むにゃ。表の全高を文書に確保し、ほかの内容へ重ねたり、表を画面の高さに切って内側をスクロールさせたりしないにゃ。既存URLを保つ `odds-overlay.js/css` を `history_refinements.py` で内容ハッシュ付き出力するにゃ。
- オッズの開閉・最初の読込で増減した高さだけ文書を縦に調整し、見ている選手列の画面上の位置を保つにゃ。この明示的なオッズ操作に限り以前の「スクロールを操作しない」方針の例外にゃ。横位置は変えず、読込待ちの間にユーザーが手でスクロールした場合はその位置を新しい基準にするにゃ。二重補正を避けるためブラウザの自動アンカーを処理中だけ止め、読込後に戻すにゃ。成績・前回・検索・通常の横移動ではこの補正を始めないにゃ。
- 最新の試行指定は1着の列をライン順、2着の行を1番車から昇順にした1枚の表にゃ。既存readerの検証済みライン順表から行全体だけを車番順へ移し、セルのfirst-second識別子・価格を保つにゃ。2着側のライン境界余白は外し、1着側のライン境界と競りの小さいオッズを保つにゃ。元の車番順figureはlive statusを残して取り除くにゃ。価格・方向・競りの全組合せ、本人・全車番・観測時刻の検証、15分共有更新と失敗時保持を維持するにゃ。旧reader・以前の日別ページ・index2はそのままにゃ。各レースの独立開閉、再押下で閉じる動き、Enter・Spaceの操作も維持するにゃ。
- 「更新」と日本時間 `HH:mm` は、左上の2着見出し、つまり2着の車番軸の上の空きスペースへ置くにゃ。18pxの軸欄内で操作部品だけを配置し、選手名の親・文字位置・列幅・見出し高を変えないにゃ。1番車の名前へ横並びの枠を差し込む旧案は取りやめにゃ。大きい見出し・表下の説明・長い取得時刻は画面から外し、更新後も同じ操作部品を新しい表へ移すにゃ。失敗時は価格・時刻を保ち、時刻の色と説明で更新失敗を伝えるにゃ。
- `tests/test_history_refinements.cjs` は320/390/428pxで上向き展開・位置保持・普通のページスクロール・再開閉を検証するにゃ。上の1着が実際の並び、左の2着が車番順で、交点の値が元の組合せと同じことも確認するにゃ。左上の更新・時刻、操作部品を外した自然状態と全選手名の位置・表の高さが同一であること、失敗保持・古い値の拒否、キーボード、読込中の手動移動・横移動の保持を検証するにゃ。コードpush時は既存のupdate.ymlでデプロイ前に実行し、定時odds実行へブラウザ負荷を足さないにゃ。`test_odds_overlay.cjs` は通常と競りの異なる並び、全交点の方向・価格、更新後の操作、複数レースの独立開閉・検索再描画をDOM検証するにゃ。公開assetsの匿名HTTP照合とreceiptまで確認するにゃ。

# ライン区切りと小さいオッズの復旧（2026-11-16）にゃ

- 現在の幅を維持し、別線・単騎の境界ごとに車番と同じ高さで中央へ「•」を置くにゃ。例は `12•56•7•34` にゃ。絶対配置のspanを各line-groupの末尾へ置き、選手列やライン間隔を広げないにゃ。検索・再描画・オッズ読込前後も位置を保つにゃ。
- 旧eyebrowを削除した画面でオッズが消えた原因は日付読取だったにゃ。コンパクト画面のオッズは検証済み `data-all-results-date` を読み、別名・内容ハッシュ付きの `odds-current-compact.js` と `odds-comparison-compact.js` を生成するにゃ。旧readerと以前の通常ページは保持するにゃ。保存済みフィードの本人・全車番・全組合せ・方向・観測時刻の検証は維持し、初期表示と15分更新へ同じ日付を使うにゃ。
- 競りの小さいオッズは `1(73)` なら17/71、その次に13/31にゃ。この位置へ73/37を出さず、全行列には73・37も元の方向・価格で残すにゃ。広がった32px列では小さいオッズも列幅へ合わせるにゃ。通常・競り・未来日・更新失敗時の保持を両readerで検証するにゃ。

# 勝敗因の拡大・ライン間隔・ライブ基準の初期倍率（2026-11-16）にゃ

- 最新の間隔訂正：同じライン内と競り内の選手間を直前の0.5chから0へ、半角数字0.5個分だけ詰めるにゃ。32pxの選手列、6px・1行の勝敗因、別線・単騎間の間隔、ライブ基準の初期倍率は維持するにゃ。
- 最新のユーザー指定で、勝敗因は4pxから6pxへ2段階拡大し、最大5文字を1行に保つにゃ。折返しの代わりに選手列を広げることも明示的に選ばれたので、通常ページの20261116以降は32pxにするにゃ。今場所・前回・成績の幅と左端を合わせ、成績1場所15px、今場所3段23pxは維持するにゃ。以前の通常ページとindex2の22pxはそのままにゃ。
- ライン内と競り内に10px文字の半角数字0.5個分の間隔を追加し、別線・単騎間は従来の12px／19pxから同じ数字1個分を引くにゃ。競りの括弧・組合せ・データの対応を維持するにゃ。
- スマホは見出しの必要幅を測り、ライブボタンの右端が画面右から約1pxに収まるCSS zoomを初期設定するにゃ。viewportのinitial-scale=1、文書全体の横移動、ブラウザのピンチ操作は維持するにゃ。横幅が変わった時だけ倍率を見直し、成績開閉や横移動ではスクロール位置を操作しないにゃ。

# 出走表の成績配置・今場所の勝敗因（2026-11-16）にゃ

- 通常ページの20261116以降は `history_refinements.py` で成績の会場・月・着順を前回の着順左端へ揃えるにゃ。会場と月は6.5px、10場所は1場所15px・全体150pxを維持するにゃ。開催初日と確認済みの初出走日の差だけ先頭に空き枠を足し、未照合の日付から補充やレースを推測しないにゃ。以前の日別HTML・index2・既存共有readerはそのままにゃ。
- 着順のSHBは6px・通常の太さ・淡い色で、着順との間に半角スペースを1つ入れるにゃ。今場所は着順9px＋あがり8px＋勝敗因6pxの3段（合計23px）にするにゃ。勝敗因は確認済み楽天の記載を最大5文字で表示し、titleとaria-labelで全文を残すにゃ。
- 新しい `public-results-reader.js` の最大3並列・同一レース共有キューで、結果ボタンと今場所の勝敗因を読むにゃ。既存のJWT検証付きrace-resultsへのGETだけを使い、本人・過去車番・レースID・着順・あがりが一致した選手だけ表示するにゃ。未取得・不一致は空欄、DBやGitへの結果複製・認証変更・定時収集は追加しないにゃ。公開と匿名HTTP検証は新しいassetsも含めるにゃ。

# 23:30 JSTの追加出走表チェック（2026-11-16）にゃ

- `scripts/update_heartbeat.py` の既存常駐ワーカーで、毎時00分に加えて23:30 JSTにも `cards` を要求するにゃ。23:30は翌日の日付を明示し、Actionsの待ち行列で日付をまたいでも取得対象をずらさないにゃ。
- 1日の定時枠は出走表25枠、オッズは従来どおり08:00〜20:30 JSTの51枠にゃ。新しいcron・スケジューラ・DB書込は追加せず、既存の後継ワーカー起動と直列化を維持するにゃ。
- 全日分の枠と年越しの23:30→00:00を `tests/test_heartbeat.py` で検証するにゃ。カレンダー・選手検索・保存済みカードと履歴は、この変更で書き換えないにゃ。

# Compact card heading and navigation from November15

- The public handoff is https://itaingtr.github.io/keirin-lineup2/handoff/ (source site/handoff/index.html). It is a dated specification snapshot: read latest main and this file before changes, preserve parallel work, and update the handoff when behavior changes. Never put passphrases, secret keys, JWT values or sessions in the public document. export_pages copies its source and verify_pages checks the deployed HTML; no new DB writes or scheduler.

- The latest user asks for only 「M月D日 全Nレース・P人」 as the small heading. Remove the KEIRIN eyebrow, previous S級戦 heading, summary prose and static condition instructions from the compact view; retain live condition status feedback. Derive date/counts from the displayed verified card, never the wall clock. Keep the latest top card even when nightly publication has advanced to tomorrow.
- Arrange the top into three rows: small date selector / 昨日 / 翌日 / 更新; トップ / 日程 / 全選手成績; actual venue buttons / 全結果. 昨日/翌日 move by one calendar day relative to the displayed card and are disabled when that view's target file is unpublished. Preserve the existing full-player link to daily-results/index.html and its directory/search behavior.
- Repeat the quick links and venue/all-results links at the very bottom. Mirror the header's current venue anchors after redraw/search, with the same correct page fragments and date-bound all-results destination. Normal cards opt in from20261115; separately generated all-results viewers use the compact navigation on every supported date. Earlier normal cards, index2, numerical data and immutable histories remain unchanged. Verify November15's31 races/238 riders and navigation to/from November16, root/date identity, mobile layout and anonymous publication.

# Name-based rider search

- Latest readability correction: left-align names immediately after the rank, increase list count digits by two font steps at the428px iPhone14 Plus width, and keep finishing-method labels small. Pink now replaces the prior red count thresholds: S/逃/捲/差/マ from5 inclusive, B from10 inclusive. B is bold; its checked0 has an empty visual slot while its source value/accessible0 remain intact. Give only the self-powered name cell a pale pink background, preserving the existing checked/estimated role logic. Enlarge the selected rider heading, count digits and all ten-history ranks while keeping every ride/link and fitting the individual view in a428×926 portrait screen. This supersedes the old half-height/digit-size targets. Generic directory help stays on the directory; source/scope/status remain visible on the individual view. Preserve all stored numbers and archived pages.

- Latest density correction: remove per-rider 自力型/追込型 text; keep the existing filters with the short labels 自力/追込. Keep every list row horizontal even at320px: name, two-line profile (county above; period+age+small済 together below), compact S/B/逃/捲/差/マ/total counts, score, previous-two lines. The selected rider heading uses the same name/profile/count order. Make S one font step smaller. Colour S and the four finishing-method counts red from10 inclusive, B from15 inclusive; total starts and unknowns never inherit that threshold colour. Reduce list row height without discarding fields or rides. This changes only rider search presentation; immutable facts and archived cards remain untouched.

- Latest count/history correction: put county, period and current age directly beside the name. Between that identity and score show S/B/逃/捲/差/マ/total starts; to the right of score show exactly two compact history lines, older previous-previous first, then previous, with grade BEFORE the short venue (G3四 6 3 2 1). Use the same grade-first order in ten-history headings. Derive a small 済 after age from checked KEIRIN.JP birth_date and the current Japan fiscal year; reset every April1, including an already-open page. A bounded one-time birthday/count facts collection is authorized for the stored catalogue; append content-addressed rider-facts snapshots, retain every version, and reuse them without bulk profile requests on directory renders. Future normal-card observations retain optional exact total-start/count fields in new detail sidecars; do not recollect or rewrite old cards.

- Latest directory request: put the eight cycling regions in one row above the search, with score/period/age/north-to-south prefecture sorting and self-powered/chaser filters in the second row. Sort controls cycle off→ascending→descending; the last changed sort is primary, retaining earlier active sorts as tie-breakers. Default is score descending top30. The latest correction uses one page through200 riders, then exactly two pages: the first200 and all remaining riders on the second (201→200+1;553→200+353). Never balance or drop riders. History rows must retain every ride/link; use the latest iPhone14 Plus readability and screen-fit target. Bind saved prefecture/age details to full card identities; prefer confirmed official styles and label classifications derived from saved B/finishing-method totals as estimates. Do not collect every profile just to draw the directory.

- Latest user correction: daily-results/index.html is a rider-name/JKA-ID search across the whole stored catalogue, independent of race date and current entrants. Keep the former date-based view at daily-results/entries.html. Put the selected rider's latest techniques and up to ten meetings directly below their name, in compact vertical rows that fit 320px without horizontal scrolling. Keep existing cards, result pages, comments, odds and saved histories intact.
- Prefer KEIRIN.JP public profiles, with an Enjoy profile link. The read-only rider-profile Edge Function uses the existing public anon JWT and touches no database/Auth/Storage. Preserve bounded official-only source URLs, request size/time/concurrency and opaque-navigation exclusion. The latest correction displays only actual S/B/逃/捲/差/マ counts, followed by total starts, all from the same checked four-month K Dreams card table. Never convert official rounded percentages into counts. Keep unknown counts unavailable and preserve existing percentage snapshots as source records. A failed refresh retains the checked stock. Profile-only ride slots have unknown race dates/IDs/SHB; reuse stored links only after complete meeting/placing/accident matching. See RIDER_SEARCH_HANDOFF.md.

# On-demand inline results and all-results pages from November14

- The user requests one left-aligned 22px by12px 「結果」 button per race below the complete lineup/previous-results area. Opening it reads that exact public Rakuten result through the existing Supabase project's read-only race-results Edge Function, with platform JWT verification using its existing public anon key. Do not write result records, change Auth/RLS/comments or use a service key. Bound source URLs, redirects, request duration/size and concurrency; render public fields with textContent.
- Latest presentation order: 着順・車番・選手名・あがり・勝敗因・決・SHB・着差. Put margins last, abbreviating 車身→B, 車輪→W, タイヤ差→ﾀｲﾔ and retaining 微差, without altering source values. Use the original c1–c9 colours on separate, noninteractive result badges. Enlarge result text within the lineup width; keep 決/SHB compact and margins one font step smaller with the same column width as individual times. Place a small red plain 「映像」 anchor beside 「結果」 with a little gap, copying the matching header replay destination in the same tab; never add players or replay handlers.
- Keep placing order and published2車単/3連単 payouts, including ties. No published rows/payouts means only 「未定にゃ！」. Payouts may appear independently of placings. Source failures are errors, never unconfirmed results. Never invent H when Rakuten only publishes S/B.
- Latest user correction: the venue navigation label is 「全結果」, linking directly to resultsYYYYMMDD.html for the displayed card's verified date, including tomorrow's top and historical dates. The user explicitly authorizes this navigation-only addition to older official dated pages such as November13; leave their race data and other presentation intact and do not enable the new inline-result feature on those normal archived cards. all-results-nav.js is independent of the inline reader, so historical cards also receive their date-specific button. New resultsYYYYMMDD.html outputs reuse the full verified card with every result initially expanded and both 前回/成績 initially closed. Keep normal index/current-date identical and future automatic exports enabled. The index2 experiment and pre-official pages stay byte-identical; saved source cards and history records remain immutable.

# Publish the card before collecting optional history

- Latest correction: previous-two histories are prepared once per venue/meeting-start/JKA-ID/name/period and reused across all days, races and car-number changes of that meeting. seed_daily reads checked in-meeting daily records locally, retaining their original source receipts; a new meeting gets a new template. history mode reads only races containing unresolved riders and never discards a checked meeting because a later source response is incomplete.
- Ten-history merges must distinguish identified race dates from inferred profile dates. An inferred record cannot duplicate stronger identified rides at another venue on the same dates. Equal-strength contradictions leave only that rider pending and reuse its checked snapshot; they must never hide another rider or the entire card. Keep immutable source versions and strict archived-page validation intact.

- The latest user explicitly requires the verified entry card first and supplemental data afterward. Missing history may remain blank. Core cards verify K Dreams riders/lineup/stats/withdrawals and current KEIRIN.JP registration IDs with include_history=False. Reuse only exactly matched checked current-meeting results. Never wait for previous results, two-meeting history, SHB or ten-meeting profile collection before publishing a new venue or roster.
- previous_daily.seed_daily binds existing verified history to matching source/car/name/period/JKA identities and appends empty meeting arrays for new riders without source reads. Preserve original source observations and immutable runs. Purely local shared-history references may be prepared from the catalogue. A failed refresh must still export matching checked caches: previous and ten history are independent, and only an unavailable feature may be omitted. Never hide both because one later merge failed. Archived validation stays strict.
- Only after anonymous HTTP verification, update.yml requests its history mode using the existing Actions token. That later job collects current results and supplemental history; an unverified historical date/video meeting is omitted without guessing a replacement link or blocking the card. Core hourly and next-day checks remain on the existing heartbeat; no additional timer schedule. First deployment transitions the current saved card to this pipeline, never a past card.
- For K Dreams odds, an empty row/column is accepted as a cancelled combination only when the source rider table explicitly marks that car withdrawn. Preserve the full car-number matrix with null values for those pairs, verify all remaining prices/direction, and keep rejecting unexplained empty active pairs. Do not stop the other riders' quote update because a withdrawn car has blank quotes. Keep the08:00–20:30JST quarter-hour cadence.

# Plain official MP4 replay links

- The latest user reports accumulating background playback and failed automatic fullscreen. Remove all custom replay features: site/mobile-replay.js, in-page video/dialog/iframe hosts, small-window mode/buttons/styles, playback/fullscreen handlers and JavaScript popup windows. This supersedes every earlier replay presentation instruction, including the desktop750×470 popup, for normal current/future pages from20261113.
- scripts/direct_replay.py exports plain same-tab MP4 anchors for the main 映像 action, current-meeting results, 前回 and 成績. Use the exact wm.st.keirin.jp source format independently checked against Rakuten's digest player. Never prefetch, save or rehost video, and do not invent autoplay/fullscreen URL parameters. Playback and fullscreen belong to the browser's native media document; a plain external link cannot override OS/browser autoplay policy.
- Keep source race identities, original stored digest URLs, previous dated pages and index2 unchanged. Derive separately named previous-meetings-mp4.js and ten-meetings-mp4.js readers during export so the archived reader files and their versioned URLs stay byte-identical. They only render anchors and retain all existing identity/SHB/condition validation; they must contain no replay click handler. The small replayMp4Url function computes a URL without creating or loading any media.
- Require main/date DOM identity checks, unchanged archived exports, comparison with Rakuten's actual MP4, real-touch plain-link navigation under normal document-user-activation-required policy, native seeking, repeated browser Back cycles with one tab and zero site-owned media elements, anonymous HTTP checks for the new reader assets and a publication receipt. Physical iPhone verification is separate from mobile Chrome evidence. Keep comments, authentication, all card/history/odds data, layout and automatic schedules intact.

# Compact history and one-touch mobile replay from November13

- Latest user direction supersedes the earlier pink/ordering/S-position guidance for normal pages from 20261113. Apply scripts/compact_presentation.py with body data-history-layout="compact-20261113". Keep previous dated pages and the independent November12 index2 trial on their existing presentation, and keep source records/numerical race data immutable.
- Initial controls are 成績 then 前回, both closed with independent race-wide toggles. Ten-meeting venue names are5.5px for every grade; F1 and G3 prefix the observed meeting month (10防府), while G2+ has no prefix. Preserve the two-character venue convention and いわき平→平. Compact ten slots from18 to15px (7px heading/8px placings), retaining all starts,22px rider columns and the archived line gaps. Numeric/accident placings share8px. Finals and opening specials stay red; only semifinals are yellow #d4a000 across current/previous/ten results.
- Move aggregate S from after the period/profile to immediately between score and car. Keep zero blank, green positive counts and tied positive maxima bold. The period still opens race-wide profile details above the B/statistics rows. Move contest brackets to39px/74px with odds to align with the shifted car; keep source lineup units and all odds/ratings/media identities intact.
- Validate actual main/date DOM values and unchanged old-page exports; run mobile Chrome real-touch checks for the new order,15px slots, yellow colour,5.5px headings,8px ranks and S position. Replay now uses the plain MP4 navigation contract above. Preserve all existing timers, data caches, comments and authentication.

# Verified SHB for the previous two meetings

- The latest user requests actual per-race SHB flags in 前回/前々回 and permanent automatic collection. Keep the existing compact display, ranks/times, links, colours, current S/B totals and source identities. Do not substitute aggregate S/B counts for per-race flags.
- Actions probe of a verified October23 Nara result confirmed that KEIRIN.JP JSJ012 exposes BH (H/B), with no individual S field. H/B must come from official results; independently match S from K Dreams by exact date/venue/race/car/JKA/name/period/placing/time/B. Obtain its literal result URL from the checked historical calendar, never infer a meeting start from a rider's first participation. Keep S unknown if unavailable, never infer it from H/B.
- scripts/recent_flags.py stores shared immutable exact-race evidence at site/result-flags/RACE_ID/SHA256.json and advances current.json only after verification. Reuse complete races with no new source reads; partial S checks have an hourly retry interval. The two bounded workers share daily source calendars/programmes. Persist only public display fields and source receipts, with no raw pages/session/navigation values or Supabase writes.
- previous_daily.ensure_daily attaches cached flags to exact existing date/rider/placing/time rows and appends a new daily run when flags change, preserving old runs and ranks/times. The separate recent-flags.yml worker collects missing results outside the normal update lock, merges only result-flags against latest main, and requests normal publication. Normal publication requests missing evidence automatically; no extra timer schedule. Past date pointers/pages remain protected. Exact HTTP verification and mobile Chrome must cover the current formal top/date after enrichment.
- Historical entry validation selects only the exact requested races, so a foreign rider's explicitly empty period in an unrelated race cannot block domestic results. Keep full current-card validation strict. Accept explicit 事故棄権 and disqualification with a fall; an absence-only official response contributes only its identified absent rider. When K's compact history says 落/故 with no time but the official result ranks a finisher, attach flags only after independently observing matching 落滑入/事故入 (or explicit re-entry) details. Preserve the displayed K placing/time exactly; do not infer incident evidence or substitute the official finishing rank.

# Formal shared rider history from November13

- The user approved the ten-meeting experiment for normal index and every future daily automatic card. This supersedes the index2-only restriction below from 20261113 onward. Preserve all earlier dated HTML and every saved source run. Root and the current dated page must export byte-identically.
- Initial special selections and finals use the previous red #d32f2f; only semifinals are pink #e85a9a. Apply these colours to current, previous-two and previous-ten placings on opted-in pages. Preserve pale-red G3/pale-purple G2+ headings, compact two-line18px ten-meeting slots,22px columns, green S/maxima and bold aggregate B. Keep 前回 then 成績 collapsed initially, with race-wide independent toggles and exact Rakuten digest links.
- scripts/rider_history.py owns site/rider-history/current.json and immutable JKA-ID/content-hash player files. Bootstrap from the already checked ten-preview, preserving actual provenance. Daily snapshots under site/ten-daily/date/runs contain references bound to the full date/race/car/JKA/name/period identity. Old dated pages pin their old references; never overwrite immutable player versions or advance archived date snapshots.
- Normal publication reuses a checked rider within the same venue/meeting-start context without historical source reads. At a new meeting merge the existing checked K Dreams recent results immediately, then queue rider-history.yml for missing/new contexts. The separate worker reads verified KEIRIN.JP profiles, reuses unchanged checked historical meetings and joins only new/changed programme coordinates. Merge against latest main without force, then request the existing publisher. Source errors retain the checked page; do not invent unavailable links or block normal cards on a long background history collection. Current-meeting results/statistics remain in the existing daily card.
- Browser history reads fetch only the small date manifest initially and the selected race's immutable player files when 成績 opens; reuse them in memory. No Supabase writes, schema/auth changes, additional timer schedule or new credential. Keep the existing hourly card checks and08:00–20:30JST quarter-hour odds/heartbeat.
- See SHARED_RIDER_HISTORY.md for the storage/update contract. Require actual-main DOM checks, mobile Chrome touch/colour/geometry checks, anonymous exact-byte HTTP verification and a publication receipt before reporting completion.

# Isolated ten-meeting index2 trial (historical scope)

- Latest user requests a new index2-only experiment. Keep normal index/date HTML, previous-history shared styling, source records, comments/auth and daily schedules unchanged. Collect up to10 prior completed meetings principally from KEIRIN.JP public rider profiles, validating full JKA ID/name/period and exact source race coordinates. Never guess video race numbers or relabel provider provenance.
- Place race-wide 成績 controls below 前回, collapsed initially. Ten meetings run oldest to newest in18px two-line slots,22px rider columns. Venue uses first2characters (いわき平→平), F1 prefixes actualmonth, G3 pale-red and G1/G2 pale-purple. Five or more starts put the excess first starts beside the venue and last4 ranks below. Every verified rank links to its matching Rakuten digest. In this experiment only, special/final/semifinal ranks are pink and aggregate B count bold.
- ten_preview freezes independent two-meeting and ten-meeting display data plus its own page under site/ten-preview, with checksummed immutable runs and pointer. The original site/index2 and previous-preview checksum remain intact; exporter chooses the new trial for public/index2. Dedicated manual-only ten-preview workflow collects outside the normal updater lock, then requests existing publication. No new daily scheduler or server DB writes. Source discovery reports omit opaque navigation values; never commit raw source pages.

# Daily previous-meeting presentation from November 10

- The user approved the index2 layout for normal index.html and line20261110.html, and for every future automatic daily card. This supersedes the preview-only restrictions below. Apply the scoped history display from 20261110 only after checking the complete date/race/car/name/period/JKA identity. Preserve the earlier dated pages and all immutable source records.
- During the interrupted task the normal site advanced to November11. Keep that latest top card; the user's explicit approval still covers the November10 presentation. Reuse its already checked frozen preview with original source observations, and add the approved daily display pointer for that date only. Never regress the top or alter other past dates.
- Show verified semifinal ranks (準決勝) in orange #ef6c00; initial special selections and finals remain red. Do not classify 準々決勝 as a semifinal or final. Keep venue names at most3Unicodecharacters, G3 pale-red/G2+ pale-purple headings, 16px result rows, green S counts and bold tied positive maxima.
- scripts/previous_daily.py appends site/previous-daily/YYYYMMDD/runs/run-*.json and advances a checksummed date pointer only after complete validation. Reuse matching checked data on unchanged hourly/odds runs; collect new K Dreams previous meetings when the date or roster changes. Today may reuse the identical checked index2 snapshot. Future daily cards must use their own date and actual riders, never the fixed preview as a fallback for other dates. Keep known official flags and optional shared condition reads; no server database writes or auth changes.
- Export normal root/current-date byte-identically, with data-previous-meetings-src="previous-daily.json" and date-bound data/YYYYMMDD/previous-daily.json. The frozen index2 preview retains its independent previous-meetings.json. Content-hash shared feature URLs, actual-page DOM checks and anonymous HTTP verification cover both. Keep the existing hourly card checks and08:00–20:30JST quarter-hour odds schedule unchanged.

# Isolated previous-meeting preview (historical scope)

- Latest index2 appearance: replace prior-meeting headings with atmost3Unicodecharacters of venue name, retaining fullvenue in title. G3(code3) has pale-red background; G2/G1/GP(code4–6) pale-purple. Previousresult rows are16px (8pxrankline+8pxtimeline) with8pxindividualtimes, keeping22pxcolumns and alignedatleast4slots. Initialspecial/finalrankspans are red; semifinals stay ordinary. Derive current-result race types from exact savedKraceIDs, never assume a highrace number meansfinal or inferredday1 meansinitialspecial. Only index2 uses these presentationfields. S counts are green, positive race maxima includingties bold; zero stays blank. Keepotherstats/flags/ratingsweights intact. Export adds derived metadata and JS/CSS content-hash queryversions without changing the frozen sourcepage or immutable history JSON.

- The user requests index2.html only as an experimental page. Keep normal index.html, dated pages, sharedlayout/readers, comments/auth and the running card/odds/heartbeat schedules intact. The preview replaces its empty 初日 placeholder with a race-wide 前回 toggle below the existing meeting results. Show previous-previous then previous completed meeting vertically, rank/verifiedSHB plus exact individual time; reserve at least4slots in bothgroups for everyrider, including blanks for shorter meetings. Preserve extra starts rather than truncate them, using chronologicalride slots and actualdates without claiming inferred meetingstartdates are authoritative.
- previous_meetings.py reads K Dreams' exact recent-results table, validating all current cars/names/periods/registrationIDs and literal historicalvideo venue/date/race URLs. Preserveunknown flags/identities as null; previous_flags.py may add only independently matching saved KEIRIN.JP history flags with source receipts. Do not relabel old WINTICKET observations as official or fetch it actively. The new browser reader uses the existing boardclient for read-only exact historical race/rider conditions, including zero clears; no schema/auth changes, secret extraction or newDB records.
- The explicit preview mode performs one collection into immutable site/previous-preview/date/runs/run-*.json plus a checksummed pointer and the requested site/index2.html displayartifact. It is a fixed-date trial; ordinary hourlyjobs copy/export it without recollecting previous meetings or changing main-pageHTML. previous-preview.yml only requests this manual mode on sourcefeature changes; it adds no daily schedule. Export/HTTP checks include the prototype and its own JS/CSS/JSON. Keep all old source data and pages.

# Verified publication and continuous handoff from November10

- A collected card or main-branch commit is not proof that Pages was published. Only after DOM checks, deployment and anonymous exact-byte HTTP verification append a publication receipt under fallback/publication/date/runs and advance its checked current pointer. If the current checked card lacks a matching receipt, every updater run retries publication even when the source data is unchanged. Preserve all saved runs and past pages.
- First-day cards correctly have no earlier meeting results. Validate their current condition controls without inventing history; also run the cross-day regression against a real archived card with earlier results. Never block publication simply because today is a meeting's first day.
- The timer now self-dispatches its production successor after300minutes while continuing through350minutes. Retry handoff failures and fail visibly if no successor was queued; hourly cron is only a watchdog. A90/30-second handoff probe must verify the successor actually starts with350/300-minute production defaults. A startup API failure must not skip the resident worker. automation-recovery.yml replaces old heartbeat runs and starts this bounded live probe without touching updater runs or stored data.
- Source-check failures preserve the checked current/future card and allow a pending saved-page publication and independent odds update to finish. Report source failure after those steps; never mark an unverified artifact as published. Queued updater runs check out latest main.

# Hourly source checks and reliable odds dispatch from November9

- The user now explicitly authorizes hourly changes to the current/future card: check tomorrow from21:00 JST and that same race date hourly through20:00. A changed verified lineup, withdrawal, mark, profile, statistics or meeting result may update that current/date page; past dates and stored runs remain immutable. This supersedes the earlier in-progress-day replacement prohibition only for the authorized card-check mode. Compare semantic display data without observation timestamps and skip creating a new card when unchanged.
- GitHub cron starts were delayed for hours. heartbeat.yml now owns scheduling: a350-minute resident runner dispatches update.yml using the existing GITHUB_TOKEN/actions:write, and an hourly watchdog queues its continuation. No direct update.yml cron remains. At each hour dispatch cards with an explicit target date (tomorrow from21JST, today otherwise); during08:00–20:30 collect odds on those hourly updates plus dedicated15/30/45-minute odds dispatches (51 periods/day). Startup dispatches one checked card immediately. Keep concurrency serialization, immutable source runs and latest odds replacement. No Supabase publication writes or credential extraction.
- An hourly source failure on an already checked current-day card preserves that card and still updates its matched saved-card odds. Report the card error and fail visibly after the independent odds attempt; never silently label a source failure as unchanged. Missing/next-day collection failures still preserve the working page and fail.
- November9 onward opts into data-auto-odds=true: one shared saved feed refreshes compact odds and open comparison panels every15min and on returning to a visible tab (at most once/minute). Keep closed panels closed, source timestamps and quote precision intact; transient errors or older quotes retain the last confirmed values. Earlier archives retain their existing behavior. Export versions the new reader URL. There is no promise that GitHub outages can be eliminated.
- K calendar wrappers can change. A fallback may select a unique calendar table by its verified requested-date race URLs; keep all date/venue/grade checks, reject ambiguous/missing tables and never redate an older calendar.

# Missing current-day publication recovery

- K Dreams rider cells may append an explicit `(欠車)` withdrawal to a complete profile. Read only recognized terminal withdrawal labels, retain absent=true and keep all identity/statistic validation. Unknown suffixes still fail; a withdrawn rider in an earlier result must not block every other rider's verified history.
- If the checked published card is older than today, retry only the missing current-day card from08:00 JST onward, including after09:00. This supersedes the earlier08–09 recovery limit. An already published current/future card and all past cards remain protected from late replacement. A recovered current-day card may also collect odds within the existing08:00–20:30 window. Preserve the21:00/23:30 card schedules,15-minute odds schedules, immutable runs, historical HTML and zero database writes.

# Verified contested lineups and pair odds

- K Dreams marks competing riders using separate bracket_open/bracket_close icons. Preserve them as contest units (1(73)/26/54), reject missing/nested/unclosed markers or unbracketed competition labels, and retain every car exactly once. Do not flatten 7 and3 into a normal successive line.
- Current/future verified cards opt in with body data-contest-odds=true. Use the original22px rider columns, contest padding0 5px/margin0 .75px and archived line gaps. A 1(73) compact odds band shows17/71 after1 and13/31 after7 (the7/3 boundary), never73/37. The full exacta matrices still retain every valid pair and the original prices/timestamps. Unmarked archived pages retain the prior compact-odds behavior.
- The one-time current-card repair reads only current K card lineups after complete car/name/period verification. Append a new checksummed card run with lineup_sources receipts, preserve old runs and all saved rider scores/stats/history/marks/IDs/details/odds, and update only the current top/date. Future nightly cards use the fixed parser. No DB writes, no edits to the independent calendar task.

# Calendar handoff and public link index

- Read CALENDAR_HANDOFF.md for the daily storage/publication contract. The user authorizes a separate calendar task to create/edit site/calendar/index.html and its static assets; the earlier no-calendar-files reminder applied only to the navigation-button task.
- export_pages copies site/calendar/ to public/calendar/ and generates calendar/dates.json from actually exported date pages. dates.json is reserved/generated, not a hand-maintained source. No placeholder calendar UI is supplied by the handoff task.
- Use days[].href for date links and venues[].href for the first published S-class race at each venue. Keep full /keirin-lineup2/ paths. current_date is the latest top-page card, possibly tomorrow after21JST; missingdatesmeanunpublished, notconfirmedno-racing. Calendar publicindex changes onlywithpagepublication, notodds-only updates. Preserve all old HTML and source data; no new DB calls or schedulers.

# Latest race-wide profile toggle and calendar link

- Any rider's period button opens prefecture/age for every member of that same race. Pressing any period in the open race closes every member. State is keyed by source race URL, with unique per-rider aria-controls IDs; searching preserves each race's state. Other races stay independent. This supersedes the previous per-rider toggle.
- On current/future pages opted into rider-details.json, place a same-style 「日程」 button immediately after 「更新」「トップ」. Navigate in the same tab to /keirin-lineup2/calendar/index.html. The user assigned calendar page creation to another chat: do not create or replace calendar files. Preserve old pages without the details asset and all source/odds/comment/rating data.

# Latest period details and result alignment

- Current/future cards with rider-details.json opt into rider_details_page.apply_details. Keep old pages without this asset byte-identical. Rank rows start at the same shared 8px/4ch inset as the tens digit of the individual time, retaining compact SHB + red condition, 22px rider columns and existing line gaps.
- Pressing any native period button opens the same two 10px rows beneath all members in its race: the first two prefecture characters horizontally in 8px, then age. Press again to close. When any profile in a race is open, reserve the same 20px on all riders in that race so S/B/stat rows stay aligned. Closing the last profile removes the reserved rows. State stays in memory through searches; no network request or database write on a toggle.
- Actual full prefecture and integer age come from verified K Dreams card rows matched by all cars/names/periods (and registration ID where supplied). New nightly cards reuse their original card observations. For the existing current card collect only profile fields, append immutable fallback/details/date/runs/run-*.json and add the display asset; do not recollect or alter ranks, statistics, lineup, odds, comments or ratings.

# Latest official-provider migration (November 4 onward)

- The latest user explicitly chooses Rakuten K Dreams plus the official KEIRIN.JP site for all active data collection; no active WINTICKET fallback. This supersedes the earlier prohibition on K Dreams odds and the older WINTICKET collection instructions below. Never relabel retained old records.
- update.yml runs scripts/official_publication.py. Cards, lineup, scores, S/B/逃/捲/差/マ, marks and exacta are read from K Dreams. keirin_jp_provider enriches every car/name/period with official JKA IDs, entry/withdrawal status and earlier meeting results (rank, exact individual time, H and B). kdreams_history joins the actual S/B result column to those IDs using date/race/car/name/period/rank/time; S is never inferred from H/B. Use the isolated fallback/kdreams/exacta/date feed, parser_version 2 (columns first / rows second). Existing legacy feeds and historical HTML remain intact. No active WINTICKET fallback.
- All tested public OddsPark SP and PC race/result routes returned HTTP403 in Actions on November 4 JST. Do not bypass access denials or claim OddsPark is connected. The user then authorized KEIRIN.JP results instead. Preserve independent S/H/B semantics; only display verified flags, leaving unknown flags unavailable. Never infer H from B.
- New official pages display rank, S, H, B, then saved red condition with no spaces, left aligned, within the original 22px columns. Aggregate S count 0 keeps its 12px row but has empty content. Existing font sizes, red condition style, source ranks, individual times, lineup groups/gaps and media behavior remain unchanged. Preserve explicit official withdrawals.
- Ordinary comment keys retain the legacy venue spelling even when the actual K source uses an alias (e.g. iwakitaira); derive official links from the actual source URL. Stable JKA IDs and race IDs preserve shared condition records across providers. No Supabase schema or data writes for publication.
- The explicit one-time provider migration may replace the same currently published date when it is today or tomorrow; never replace a past card or regress the top page. Validate and export before advancing immutable card pointers. Keep the existing 21:00/23:30 JST card schedules and 08:00-20:30 every-15-minute odds schedules.

# Public keirin-lineup2

- Latest user appearance change, November 3 onward: move S count immediately after period and before B count, retaining its 12px row height. Move competing-line brackets up by the removed top S row (39→27px; with odds 74→62px). Previous-result individual times are 8px. Both signs of condition ratings are red, 8px like the historical B flag, with weight400. B counts retain their existing 10px size but weight400; historical B flags remain 8px with weight400. Preserve 22px columns and all archived line gaps. Apply only from 20261103 with a body marker and page-scoped inline styles; earlier HTML and shared base CSS remain unchanged. Zero still hides the rating on every date. The shared condition reader keeps the original appearance on unmarked archived pages.

- Latest explicit layout correction: restore the archived lineup geometry, including the original 22px rider columns, zero gap inside a line, 12px desktop gaps between lines and 19px mobile gaps (12px for nine riders). Remove the condition feature's 30px rider-width override and inherit the archived styles. Keep each single rider in its own source line group. The user explicitly rejected changing the size or placement of condition numbers beside ranks to adjust line spacing; preserve those published styles exactly. Do not add wider columns, group resizing, B-flag resizing or smaller condition text for this fix.

- From November 2, keep media actions in this order: red 「映像」 (existing Rakuten replay and 750×470 desktop popup), green 「結果」, blue 「ライブ」. Live uses the original site's official Rakuten stadium/live URL with the correct venue code. The user approved Rakuten results temporarily because a public Betimo race-results URL could not be verified. Preserve earlier daily HTML.
- Shared rider condition notes cycle 1→2→3→4→5→-2→-1→0→1 when pressing the current car number. Positive values are green, negative values yellow. Zero is a saved cleared value: show no number for it today or beside any later historical result, and never fall back to an older nonzero value. Match the actual race ID and stable public rider ID, never a car number or abbreviated name. Verify rider-identities.json against every car/name/period and saved history before export. Future source cards retain player_id/playerId. Prior-day ratings appear beside that day's rank; today's value sits below meeting results. Do not change official ranks, B flags or individual times.
- Store condition notes as new race_comments entries only: race_key is condition:v1:YYYY-MM-DD:RRVVYYYYMMDD:PLAYER_ID, body is exactly one of -2, -1, 0, 1, 2, 3, 4, 5, and user_id is the authenticated writer. The reader selects the newest valid value per key, including zero. Debounce rapid taps, preserve confirmed values on failure, and keep ordinary comments separate. Do not overwrite/delete comments or condition records, create duplicate daily copies, alter existing RLS, or add race-publication database writes.
- Current/future pages use comments-passphrase.js with the user-selected passphrase and persistent Supabase Auth sessions. It shares the existing auth storage key with older pages. A new confirmed board Auth user and one new writer membership were registered; previous users/comments/policies remain intact. The one-time setup Edge Function is closed (HTTP 410, verify_jwt true); do not re-enable it. Never publish passphrases, passwords, tokens, service keys or private setup receipts.

- Latest odds direction: every day on the published race date at 08:00, 08:15, …, 20:30 Asia/Tokyo, inclusive (51 runs/day). The user permits overwriting updated odds; advance the latest odds display while retaining successful quotes and their actual source observation times on failure. update.yml owns UTC */15 23,0-10 and 0,15,30 11; keep the 21:00/23:30 next-day card schedules unchanged. Scheduled jobs delayed by Actions may collect within one hour of the last matching slot on the same race day. Manual odds runs must stay inside 08:00-20:30. This replaces the earlier hourly 09:00-20:00 odds instructions. Do not rewrite historical pages or write Supabase for this scheduling change.
- Month-start repair: Rakuten titles can zero-pad calendar days (for example 2026年11月01日); validate their numeric date while retaining complete rider/race checks. If a night collection failed and the saved card is still older than today, a morning publish/odds run between 08:00 and the existing 09:00 publication cutoff retries today's missing card first. Already published current/future dates are not recollected by this recovery. Later odds slots then refresh its saved feed normally.

- Latest user request: from October 30, display the actual Rakuten K Dreams prediction marks and point visible race-heading links to Rakuten. Remove the visible ウィンチケット/WINTICKET wording on current/future pages. Do not relabel existing lineup, statistics, odds, result URLs or stored provenance: only prediction marks come from the newly verified Rakuten source. scripts/rakuten_marks.py matches the complete car/name/period set and the calendar date/race before accepting a mark, including blanks and ×/注. Append immutable marks runs under fallback/marks/date/runs; keep source HTML and existing stored records unchanged. Nightly cards collect and archive these marks with their display assets. The current migration uses the newly collected October 30 marks.
- The exporter applies the Rakuten mark overlay and visible race URLs from October 30, removes the old AI supplement script, and generates odds-current-rakuten.js to retain the original validated odds identity through data-race-source. Earlier pages keep their original reader and markup. Preserve comment keys, paired odds, mobile zoom, venue jumps, video behavior and the existing schedules.

- Canonical website: https://itaingtr.github.io/keirin-lineup2/ . It is publicly readable without ChatGPT login.
- Generate public/index.html and the requested public/lineYYYYMMDD.html with identical HTML using scripts/export_pages.py. Preserve all old cards and numeric values. Root and date files use /keirin-lineup2/data/YYYYMMDD/ for data and /keirin-lineup2/ for shared assets.
- Keep the original layout, side-by-side exacta tables, AI marks and previous meeting results. Live links open the original WINTICKET HTTPS page in the same tab. From October 27, 「映像を見る」 opens the matching Rakuten K Dreams /stadium/digest/ URL with venue, actual race date, grade and race number, using the original site's 750×470 desktop popup and same-tab mobile navigation at max-width 640px. Preserve earlier daily HTML. Future cards keep the verified meeting grade map from the normalized dataset. The current October 27 meeting grades (京王閣・小田原: 2) were checked against their official K Dreams pages. This is a video-link change only; keep lineup/odds providers and collectors intact. GitHub Pages has no /open-web backend.
- Collect next-day WINTICKET public S-class cards at 21:00 and 23:30 Asia/Tokyo. Missing lineups omit the whole meeting; empty/invalid/network-failed collections preserve the working page. Nightly cards do not collect odds.
- Collect odds for the published card on its race day every 15 minutes from 08:00 through 20:30 Asia/Tokyo. Keep original observation times and last successful quotes. Append immutable runs in odds-diagnostics, and update the latest public odds values. Do not write raw pages, user comments, tokens or database backups to Git.
- No Supabase writes, schema changes, credential extraction, stored-data overwrite or deletion for publication. Existing client-side comments use their existing publishable key and RLS; backend data and authentication policies remain unchanged.
- scripts/update_publication.py uses the repository's normal GITHUB_TOKEN. The default-branch workflow publishes Pages itself after its bot commit. No human approval is part of a scheduled update.
- Validate Python source/export tests and tests/test_pages.cjs with actual saved display odds. After publication, scripts/verify_pages.py verifies anonymous HTTP access and exact bytes for root, current date and assets. Verify saved feed commits directly to avoid a temporarily stale raw branch CDN response.
- Keep the original itaingtr/keirin-lineup site and all its stored data intact. Stop the old fallback schedulers only after this new public deployment and its automatic writer have passed.

- The user requested another 12% increase after the first 1.12 enlargement, plus a fix for horizontal panning snapping back on iPhone. From October 25, keep the browser viewport at initial-scale=1 and use mobile-only layout zoom 1.2544 (1.12 × 1.12). Keep the live button right-aligned and use document-level horizontal scrolling on phones: the table wrapper and odds content must not create competing inner horizontal scrollers. Preserve pinch zoom and older page layouts; do not add JavaScript that forces a scroll position.

- From October 25, the public exporter places a same-size 「トップ」 button immediately after 「更新」. Reuse the refresh-button styling and navigate in the same tab to /keirin-lineup2/ so date-page data bases cannot redirect it into a data directory. Keep it in future nightly exports too.

- On October 28 morning JST, the user requested October 29 and reconfirmed 21:00/23:30 next-day cards and 09:00-20:00 hourly race-day odds. Keep those three existing cron entries and avoid duplicate schedulers. October 27's 21:00 card run failed on a source race-page 404; the 23:30 run began at 00:09 JST and successfully published October 28 without shifting the target date. Source reads now make at most three attempts for temporary 404/408/5xx or network errors, waiting 2s and 5s. Access denials/rate limits and validation failures still stop; never publish an incomplete card. A requested future card whose source entries are not finalized must preserve the working page and be retried by the nightly schedule.

- From October 28, order whole meetings by descending grade, then their earliest published S-class start time so daytime meetings precede night meetings of the same grade; keep race numbers ascending within each meeting. The current order is 小田原5R, 岐阜6R, 京王閣5R. Put venue buttons above the race list, in display order, linking to the first listed race for each venue. Fragment links must use the current page path because the data base URL points into data/date/. Search rebuilds the buttons for visible races. Apply this to the current root/date and future nightly cards, preserving all earlier HTML and race values.

- From October 29, prior-day rank links open the matching Rakuten K Dreams race video, using each result's meeting_day and race_number with its verified venue and meeting grade. Use the existing 750×470 desktop popup and same-tab mobile navigation. scripts/export_pages.py converts public links and descriptions; keep source HTML, saved result_url/player_id, ranks, B and individual times intact. Preserve earlier daily HTML, including October 28. Verify each historical race date and number in the public DOM tests.
