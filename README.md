# TensorBoard Notifier

TensorBoardを定期的にngrokで公開し、Slackで通知を送信するツールです。

## 機能

- TensorBoardを自動起動・管理
- ngrokを使用して定期的に公開URLを生成
- Slackで公開URLを通知
- 設定した間隔で自動的に公開URLを切り替え
- Ctrl+Cでの安全な終了処理
- TensorBoardログの定期更新に自動対応（ログディレクトリに新しいファイルが追加されても自動で読み込まれます）

## 必要要件

- Python 3.7以上
- TensorBoardのログディレクトリ
- Slack Incoming Webhook URL
- ngrokアカウント（オプション）

## インストール

1. リポジトリをクローン
```bash
git clone <repository-url>
cd tb-notifier
```

2. 依存パッケージをインストール
```bash
pip install -r requirements.txt
```

3. 環境変数を設定
```bash
cp .env.example .env
```

`.env`ファイルを編集して、以下の情報を設定してください：

```
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/YOUR/WEBHOOK/URL
NGROK_AUTHTOKEN=your_ngrok_auth_token  # オプション
LOGDIR=./runs  # TensorBoardのログディレクトリ
```

## 設定

`main.py`の冒頭で以下の設定を変更できます：

```python
TB_PORT = 6006                 # TensorBoardのポート番号
INTERVAL_SECONDS = 6 * 3600    # 公開間隔（秒）デフォルト: 6時間
TB_START_TIMEOUT = 30          # TensorBoard起動待機時間（秒）
NOTIFY_ON_START = False        # 起動時にSlack通知するか
CHECK_INTERVAL = 5             # 終了チェック間隔（秒）
BIND_TLS = True               # ngrokでHTTPSを使用するか
```

## Slack Incoming Webhook の設定方法

1. Slackワークスペースで、アプリを追加したいチャンネルを開く
2. チャンネル名をクリック → 「インテグレーション」→「アプリを追加する」
3. 「Incoming Webhook」を検索して追加
4. または https://api.slack.com/messaging/webhooks から設定
5. Webhook URLをコピー
6. `.env`ファイルの`SLACK_WEBHOOK_URL`に設定

## 使い方

```bash
python main.py
```

プログラムを実行すると：

1. TensorBoardが起動します
2. 設定した間隔でngrok経由の公開URLを生成します
3. 公開URLがSlackに通知されます
4. 設定した時間が経過すると、URLを切断して再生成します
5. ログディレクトリに新しいファイルが追加されても、TensorBoardが自動的に読み込みます

停止する場合は`Ctrl+C`を押してください。安全に終了処理が実行されます。

## トラブルシューティング

### Slackメッセージが送信されない

- `SLACK_WEBHOOK_URL`が正しく設定されているか確認
- Webhook URLの有効期限を確認
- Slackワークスペースの権限を確認

### TensorBoardが起動しない

- `LOGDIR`で指定したディレクトリが存在するか確認
- ポート`6006`が他のプロセスで使用されていないか確認
- TensorBoardがインストールされているか確認：`tensorboard --version`

### ngrokが接続できない

- ngrokがインストールされているか確認
- `NGROK_AUTHTOKEN`を設定している場合、トークンが有効か確認
- ngrokの無料プランでは同時接続数に制限があります

## ライセンス

このプロジェクトは自由に使用できます。

## 注意事項

- ngrokの無料プランでは一定時間でURLが無効になります
- ngrokの無料プランでは同時接続数に制限があります（1セッション）
- TensorBoardのログディレクトリには書き込み権限が必要です
- TensorBoardは一度起動したら、ログディレクトリの変更を自動的に監視します
