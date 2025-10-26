#!/usr/bin/env python3
"""
tb_ngrok_loop_slack.py

TensorBoard + ngrok を定期公開し、Slack で通知する版
設定はファイル冒頭の定数 + .env で行う
"""

import os
import time
import subprocess
import threading
import signal
from pathlib import Path
from dotenv import load_dotenv
import requests
from pyngrok import ngrok, conf

# -----------------------------
# 設定（ここを編集）
TB_PORT = 6006
INTERVAL_SECONDS = 6 * 3600
TB_START_TIMEOUT = 30
NOTIFY_ON_START = False
CHECK_INTERVAL = 5
BIND_TLS = True
# -----------------------------

# .env 読み込み
load_dotenv()
SLACK_WEBHOOK_URL = os.getenv("SLACK_WEBHOOK_URL")
LOGDIR = os.getenv("LOGDIR", "./runs")

if not SLACK_WEBHOOK_URL:
    print("⚠️ SLACK_WEBHOOK_URL が設定されていません")
    print("Slack 通知は行われません")

NGROK_AUTHTOKEN = os.getenv("NGROK_AUTHTOKEN")
if NGROK_AUTHTOKEN:
    conf.get_default().auth_token = NGROK_AUTHTOKEN

stop_event = threading.Event()

def send_slack(message: str):
    if not SLACK_WEBHOOK_URL:
        print("[Slack] WEBHOOK_URL 未設定。コンソール出力のみ:\n", message)
        return

    data = {"text": message}
    try:
        r = requests.post(SLACK_WEBHOOK_URL, json=data, timeout=10)
        r.raise_for_status()
        print("[Slack] メッセージ送信成功")
    except Exception as e:
        print("[Slack] 送信失敗:", e)

def wait_for_tensorboard(port: int, timeout: int = TB_START_TIMEOUT, interval: float = 1.0) -> bool:
    url = f"http://127.0.0.1:{port}"
    start = time.time()
    while time.time() - start < timeout:
        if stop_event.is_set():
            return False
        try:
            r = requests.get(url, timeout=2)
            if r.status_code == 200:
                return True
        except Exception:
            pass
        time.sleep(interval)
    return False

class TensorBoardProcess:
    def __init__(self, logdir: str, port: int):
        self.logdir = logdir
        self.port = port
        self.proc = None

    def start(self):
        if self.proc and self.proc.poll() is None:
            print("[TB] 既に起動中 (pid=%s)" % self.proc.pid)
            return
        cmd = ["tensorboard", "--logdir", self.logdir, "--port", str(self.port)]
        self.proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        print("[TB] 起動中 pid=", self.proc.pid)

    def stop(self):
        if not self.proc:
            return
        try:
            self.proc.terminate()
            self.proc.wait(timeout=5)
            print("[TB] 正常終了")
        except Exception:
            self.proc.kill()
            print("[TB] 強制終了")
        self.proc = None

def shutdown(signum, frame):
    print("[MAIN] シグナル受信、シャットダウンします...")
    stop_event.set()

def main_loop():
    tb = TensorBoardProcess(LOGDIR, TB_PORT)
    signal.signal(signal.SIGINT, shutdown)
    try:
        signal.signal(signal.SIGTERM, shutdown)
    except Exception:
        pass

    tb.start()
    if not wait_for_tensorboard(TB_PORT):
        print("[MAIN] TensorBoard 起動確認タイムアウト")

    if NOTIFY_ON_START and not stop_event.is_set():
        try:
            t = ngrok.connect(TB_PORT, bind_tls=BIND_TLS)
            send_slack(f"📊 TensorBoard 起動しました\n{t.public_url}\n(logdir: {LOGDIR})")
            ngrok.disconnect(t.public_url)
        except Exception as e:
            print("[ngrok] 起動時通知失敗:", e)

    cycle = 0
    try:
        while not stop_event.is_set():
            cycle += 1
            print(f"[MAIN] サイクル {cycle} 開始")
            public_url = None
            try:
                t = ngrok.connect(TB_PORT, bind_tls=BIND_TLS)
                public_url = t.public_url
                print("[ngrok] 公開 URL:", public_url)
            except Exception as e:
                print("[ngrok] 接続失敗:", e)

            if public_url:
                if wait_for_tensorboard(TB_PORT):
                    send_slack(f"📊 TensorBoard 公開 (cycle {cycle})\n{public_url}\n(logdir: {LOGDIR})")
                else:
                    send_slack(f"⚠️ TensorBoard が応答しませんが URL を公開しました\n{public_url}")
            else:
                send_slack(f"⚠️ ngrok 公開に失敗しました (cycle {cycle})")

            slept = 0
            while slept < INTERVAL_SECONDS and not stop_event.is_set():
                to_sleep = min(CHECK_INTERVAL, INTERVAL_SECONDS - slept)
                time.sleep(to_sleep)
                slept += to_sleep

            if public_url:
                try:
                    print("[ngrok] 切断:", public_url)
                    ngrok.disconnect(public_url)
                except Exception as e:
                    print("[ngrok] 切断失敗:", e)

    finally:
        send_slack("🔒 TensorBoard 公開ループを停止しました")
        try:
            for t in ngrok.get_tunnels():
                try:
                    ngrok.disconnect(t.public_url)
                except Exception:
                    pass
        except Exception:
            pass
        tb.stop()
        print("[MAIN] 完了")

if __name__ == "__main__":
    logdir_path = Path(LOGDIR)
    if not logdir_path.exists():
        print(f"⚠️ エラー: LOGDIRが存在しません: {LOGDIR}")
        print("TensorBoardのログディレクトリを作成してから実行してください")
        exit(1)
    if not logdir_path.is_dir():
        print(f"⚠️ エラー: LOGDIRがディレクトリではありません: {LOGDIR}")
        exit(1)

    print(f"LOGDIR={LOGDIR}, TB_PORT={TB_PORT}, INTERVAL_SECONDS={INTERVAL_SECONDS}")
    main_loop()
