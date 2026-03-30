import time
import asyncio
from datetime import datetime
from typing import Optional

from PyQt6.QtCore import QThread, pyqtSignal
from models import CommentData
import pytchat
from TikTokLive import TikTokLiveClient
from TikTokLive.events import ConnectEvent, CommentEvent

class YoutubeFetcher(QThread):
    new_comment_signal = pyqtSignal(CommentData)
    error_signal = pyqtSignal(str)
    finished_signal = pyqtSignal()

    def __init__(self, video_id: str):
        super().__init__()
        self.video_id = video_id
        self.is_running = True
        self.sns_count = 0

    def run(self):
        try:
            chat = pytchat.create(video_id=self.video_id, interruptable=False)
            if not chat.is_alive():
                self.error_signal.emit(f"有効な配信が見つかりません。IDやURLを確認してください。")
                return

            while chat.is_alive() and self.is_running:
                for c in chat.get().sync_items():
                    self.sns_count += 1
                    
                    # pytchatのdatetimeフォーマットパース
                    try:
                        dt = datetime.strptime(c.datetime, "%Y-%m-%d %H:%M:%S")
                    except Exception:
                        dt = datetime.now()

                    comment = CommentData(
                        id=c.id,
                        sns_type='youtube',
                        sns_count=self.sns_count,
                        user_name=c.author.name,
                        message=c.message,
                        timestamp=dt
                    )
                    self.new_comment_signal.emit(comment)
                time.sleep(1) # 指定の1秒間隔
            
            if self.is_running:
                # ユーザーが停止ボタンを押す前にループから抜けた＝配信終了やエラー
                self.error_signal.emit("配信が終了したか、コメント取得が許可されていません。")
            else:
                self.finished_signal.emit()
        except Exception as e:
            self.error_signal.emit(f"YouTube接続エラー: {str(e)}")

    def stop(self):
        self.is_running = False
        self.quit()
        self.wait()

class TiktokFetcher(QThread):
    new_comment_signal = pyqtSignal(CommentData)
    error_signal = pyqtSignal(str)
    finished_signal = pyqtSignal()

    def __init__(self, username: str):
        super().__init__()
        # ユーザー名から@を外す
        self.username = username.replace('@', '')
        self.is_running = True
        self.sns_count = 0
        self.client: Optional[TikTokLiveClient] = None

    def run(self):
        try:
            self.client = TikTokLiveClient(unique_id=self.username)
            
            @self.client.on(CommentEvent)
            async def on_comment(event: CommentEvent):
                self.sns_count += 1
                comment = CommentData(
                    id=f"tt_{datetime.now().timestamp()}",
                    sns_type='tiktok',
                    sns_count=self.sns_count,
                    user_name=event.user.nickname,
                    message=event.comment,
                    timestamp=datetime.now()
                )
                self.new_comment_signal.emit(comment)

            @self.client.on(ConnectEvent)
            async def on_connect(event: ConnectEvent):
                pass
            
            self.client.run()
            
            # 手動停止以外で抜けた場合
            if self.is_running:
                self.error_signal.emit("TikTokの配信が終了しているか、見つかりません。")
            else:
                self.finished_signal.emit()
        except Exception as e:
            self.error_signal.emit(f"TikTok接続エラー: {str(e)}")

    def stop(self):
        self.is_running = False
        if self.client and hasattr(self.client, 'loop') and self.client.loop and self.client.loop.is_running():
            self.client.loop.call_soon_threadsafe(self.client.stop)
        self.quit()
        self.wait()
