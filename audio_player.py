import queue
import io
import pygame
from threading import Thread

class AudioPlayer(Thread):
    """取得したWAVデータをキューにためて順番に再生するクラス"""
    
    def __init__(self, volume: int = 50):
        super().__init__()
        self.daemon = True
        self.audio_queue = queue.Queue()
        self.is_running = True
        self.volume = volume  # 0 to 100
        
        # Pygame mixer 初期化
        pygame.mixer.init()

    def set_volume(self, volume: int):
        self.volume = volume
        if pygame.mixer.get_init() and pygame.mixer.music.get_busy():
            pygame.mixer.music.set_volume(self.volume / 100.0)

    def add_to_queue(self, wav_bytes: bytes):
        """再生キューに追加"""
        self.audio_queue.put(wav_bytes)

    def clear_queue(self):
        """現在の再生を停止し、キューも全てクリアする"""
        while not self.audio_queue.empty():
            try:
                self.audio_queue.get_nowait()
            except queue.Empty:
                break
        if pygame.mixer.get_init() and pygame.mixer.music.get_busy():
            pygame.mixer.music.stop()

    def run(self):
        while self.is_running:
            try:
                # タイムアウト付きでキューを待機
                wav_bytes = self.audio_queue.get(timeout=1)
                
                # 再生前の音量設定
                pygame.mixer.music.set_volume(self.volume / 100.0)
                
                # BytesIO経由でpygameにロードして再生
                wav_io = io.BytesIO(wav_bytes)
                pygame.mixer.music.load(wav_io)
                pygame.mixer.music.play()
                
                # 再生が終わるまで待機
                while pygame.mixer.music.get_busy() and self.is_running:
                    pygame.time.Clock().tick(10)
                    
            except queue.Empty:
                continue
            except Exception as e:
                print(f"オーディオ再生エラー: {e}")

    def stop(self):
        self.is_running = False
        if pygame.mixer.get_init():
            pygame.mixer.music.stop()
            pygame.mixer.quit()
