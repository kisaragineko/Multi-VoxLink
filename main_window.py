import queue
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QTimer
from PyQt6.QtWidgets import QApplication, QWidget, QHBoxLayout, QVBoxLayout, QFrame
from PyQt6.QtGui import QIcon
from qfluentwidgets import (
    setTheme, Theme, SubtitleLabel, LineEdit, PrimaryPushButton, PushButton,
    ComboBox, Slider, CaptionLabel, ScrollArea, BodyLabel, TitleLabel, StrongBodyLabel
)

from models import AppConfig, CommentData
from ui_components import CommentCard
from chat_fetcher import YoutubeFetcher, TiktokFetcher
from voicevox_api import VoicevoxAPI
from audio_player import AudioPlayer
from color_themes import get_theme, THEME_NAMES

class VoiceWorker(QThread):
    def __init__(self, api: VoicevoxAPI, player: AudioPlayer):
        super().__init__()
        self.api = api
        self.player = player
        self.config = AppConfig()
        self.queue = queue.Queue()
        self.is_running = True
        
    def add_task(self, text: str):
        self.queue.put(text)
        
    def clear_queue(self):
        while not self.queue.empty():
            try:
                self.queue.get_nowait()
            except queue.Empty:
                break
        self.player.clear_queue()
        
    def run(self):
        while self.is_running:
            try:
                text = self.queue.get(timeout=1)
                wav_bytes = self.api.synthesize(
                    text, 
                    speaker_id=self.config.speaker_id,
                    speed=self.config.speed,
                    pitch=self.config.pitch
                )
                if wav_bytes:
                    self.player.add_to_queue(wav_bytes)
            except queue.Empty:
                pass

    def stop(self):
        self.is_running = False
        self.quit()
        self.wait()

class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.config = AppConfig()
        self.config.load()
        self.voicevox_api = VoicevoxAPI()
        self.audio_player = AudioPlayer(volume=self.config.volume)
        self.audio_player.start()
        
        self.voice_worker = VoiceWorker(self.voicevox_api, self.audio_player)
        self.voice_worker.start()

        self.youtube_fetcher = None
        self.tiktok_fetcher = None
        
        # UI初期化
        setTheme(Theme.DARK)
        self.setWindowTitle("Multi-Vox Link v1.0")
        self.setWindowIcon(QIcon("app_icon.png"))
        self.resize(1000, 700)
        self.setObjectName("MainWindow")
        self.initUI()
        self.apply_theme(self.config.color_theme)
        
        # VOICEOXキャラ読み込み
        self.load_speakers()

    def initUI(self):
        mainLayout = QHBoxLayout(self)
        mainLayout.setContentsMargins(10, 10, 10, 10)
        mainLayout.setSpacing(10)

        # ---------------------------------------------------------------------
        # 左側：設定パネル
        # ---------------------------------------------------------------------
        self.leftPanel = QFrame()
        self.leftPanel.setFixedWidth(320)
        leftLayout = QVBoxLayout(self.leftPanel)
        leftLayout.setContentsMargins(10, 10, 10, 10)
        leftLayout.setSpacing(15)

        title = TitleLabel("Multi-Vox Link", self)
        leftLayout.addWidget(title)
        
        # 接続設定エリア
        leftLayout.addWidget(StrongBodyLabel("■ 接続設定"))
        
        # YouTube
        self.urlInput = LineEdit(self)
        self.urlInput.setPlaceholderText("YouTube Live ID または URL")
        self.urlInput.setText(self.config.youtube_url)
        self.connectBtn = PrimaryPushButton('⚡ 接続 (YouTube)')
        
        leftLayout.addWidget(self.urlInput)
        leftLayout.addWidget(self.connectBtn)
        leftLayout.addSpacing(5)

        # TikTok
        self.tiktokInput = LineEdit(self)
        self.tiktokInput.setPlaceholderText("TikTok ユーザー名 (例: @name)")
        self.tiktokInput.setText(self.config.tiktok_id)
        self.tiktokConnectBtn = PrimaryPushButton('🎵 接続 (TikTok)')
        
        leftLayout.addWidget(self.tiktokInput)
        leftLayout.addWidget(self.tiktokConnectBtn)
        leftLayout.addSpacing(5)

        # 停止・スキップ
        self.stopBtn = PushButton('📴 すべて停止')
        self.stopBtn.setEnabled(False)
        self.skipBtn = PushButton('⏭ 読み上げをスキップ')
        self.statusLabel = CaptionLabel("ステータス: 待機中")

        leftLayout.addWidget(self.stopBtn)
        leftLayout.addWidget(self.skipBtn)
        leftLayout.addWidget(self.statusLabel)

        leftLayout.addSpacing(10)

        # キャラクター設定
        leftLayout.addWidget(StrongBodyLabel("■ キャラクター"))
        self.speakerCombo = ComboBox()
        leftLayout.addWidget(self.speakerCombo)

        # 音声調整エリア
        leftLayout.addWidget(StrongBodyLabel("■ 音声調整"))
        
        # 音量
        leftLayout.addWidget(CaptionLabel("音量 (Volume)"))
        self.volSlider = Slider(Qt.Orientation.Horizontal)
        self.volSlider.setRange(0, 100)
        self.volSlider.setValue(self.config.volume)
        leftLayout.addWidget(self.volSlider)
        
        # ピッチ
        leftLayout.addWidget(CaptionLabel("ピッチ (Pitch: -0.15 ~ 0.15)"))
        self.pitchSlider = Slider(Qt.Orientation.Horizontal)
        self.pitchSlider.setRange(-15, 15)
        self.pitchSlider.setValue(int(self.config.pitch * 100))
        leftLayout.addWidget(self.pitchSlider)
        
        # 速度
        leftLayout.addWidget(CaptionLabel("速度 (Speed: x0.5 ~ x2.0)"))
        self.speedSlider = Slider(Qt.Orientation.Horizontal)
        self.speedSlider.setRange(50, 200)
        self.speedSlider.setValue(int(self.config.speed * 100))
        leftLayout.addWidget(self.speedSlider)

        leftLayout.addSpacing(10)

        # カラーテーマ
        leftLayout.addWidget(StrongBodyLabel("■ カラーテーマ"))
        self.themeCombo = ComboBox()
        for name in THEME_NAMES:
            self.themeCombo.addItem(name)
        # 保存済みテーマを選択
        if self.config.color_theme in THEME_NAMES:
            self.themeCombo.setCurrentIndex(THEME_NAMES.index(self.config.color_theme))
        leftLayout.addWidget(self.themeCombo)

        leftLayout.addStretch()

        # ---------------------------------------------------------------------
        # 右側：ログパネル
        # ---------------------------------------------------------------------
        self.rightPanel = QFrame()
        rightLayout = QVBoxLayout(self.rightPanel)
        rightLayout.setContentsMargins(0, 0, 0, 0)
        
        self.scrollArea = ScrollArea(self.rightPanel)
        self.scrollArea.setWidgetResizable(True)
        self.scrollArea.setStyleSheet("QScrollArea { border: none; background-color: transparent; }")

        self.scrollWidget = QWidget()
        self.scrollWidget.setStyleSheet("background-color: transparent;")
        self.logLayout = QVBoxLayout(self.scrollWidget)
        self.logLayout.setAlignment(Qt.AlignmentFlag.AlignTop)
        
        self.scrollArea.setWidget(self.scrollWidget)
        rightLayout.addWidget(self.scrollArea)

        # 全体レイアウト追加
        mainLayout.addWidget(self.leftPanel)
        mainLayout.addWidget(self.rightPanel)

        # シグナルスロット接続
        self.connectBtn.clicked.connect(self.start_youtube)
        self.tiktokConnectBtn.clicked.connect(self.start_tiktok)
        self.stopBtn.clicked.connect(self.stop_all)
        self.skipBtn.clicked.connect(self.skip_audio)
        self.volSlider.valueChanged.connect(self.on_volume_changed)
        self.pitchSlider.valueChanged.connect(self.on_pitch_changed)
        self.speedSlider.valueChanged.connect(self.on_speed_changed)
        self.speakerCombo.currentIndexChanged.connect(self.on_speaker_changed)
        self.themeCombo.currentTextChanged.connect(self.on_theme_changed)

    def load_speakers(self):
        self.speakers = self.voicevox_api.get_speakers()
        if not self.speakers:
            self.speakerCombo.addItem("VOICEVOX未接続", 0)
            return

        for sp in self.speakers:
            self.speakerCombo.addItem(sp["name"], sp["id"])
            if sp["id"] == self.config.speaker_id:
                index = self.speakerCombo.count() - 1
                self.speakerCombo.setCurrentIndex(index)

    def on_volume_changed(self, value):
        self.config.volume = value
        self.audio_player.set_volume(value)

    def on_pitch_changed(self, value):
        self.config.pitch = value / 100.0
        self.voice_worker.config.pitch = self.config.pitch

    def on_speed_changed(self, value):
        self.config.speed = value / 100.0
        self.voice_worker.config.speed = self.config.speed

    def on_speaker_changed(self, index):
        speaker_id = self.speakerCombo.itemData(index)
        if speaker_id is not None:
            self.config.speaker_id = speaker_id
            self.voice_worker.config.speaker_id = speaker_id

    def on_theme_changed(self, theme_name: str):
        self.config.color_theme = theme_name
        self.apply_theme(theme_name)

    def apply_theme(self, theme_name: str):
        theme = get_theme(theme_name)
        # メイン背景
        self.setStyleSheet(f"QWidget#MainWindow {{ background-color: {theme['bg']}; }}")
        # 既存のコメントカードも再適用
        for i in range(self.logLayout.count()):
            widget = self.logLayout.itemAt(i).widget()
            if widget and isinstance(widget, CommentCard):
                comment = widget.comment
                sns_color = theme["yt_color"] if comment.sns_type == "youtube" else theme["tt_color"]
                widget.setStyleSheet(
                    f"QWidget#CommentCard {{ background-color: {theme['card_bg']}; "
                    f"border-radius: 6px; border: 1px solid {theme['card_border']}; }}"
                )
                widget.snsLabel.setStyleSheet(f"color: {sns_color}; font-weight: bold;")
                widget.countLabel.setStyleSheet(f"color: {theme['text_sub']};")
                widget.userLabel.setStyleSheet(f"color: {theme['text']}; font-weight: bold;")
                widget.messageLabel.setStyleSheet(f"color: {theme['text']};")

    def start_youtube(self):
        video_id = self.urlInput.text().strip()
        if not video_id:
            return
            
        if "youtube.com" in video_id or "youtu.be" in video_id:
             # URLからビデオIDを抽出 (v=, youtu.be/, /live/ などに対応)
            if "v=" in video_id:
                video_id = video_id.split("v=")[1].split("&")[0]
            elif "youtu.be/" in video_id:
                video_id = video_id.split("youtu.be/")[1].split("?")[0]
            elif "/live/" in video_id:
                video_id = video_id.split("/live/")[1].split("?")[0]
            elif "/watch?v=" in video_id:
                video_id = video_id.split("/watch?v=")[1].split("&")[0]

        self.youtube_fetcher = YoutubeFetcher(video_id)
        self.youtube_fetcher.new_comment_signal.connect(self.on_new_comment)
        self.youtube_fetcher.error_signal.connect(self.on_error)
        self.youtube_fetcher.finished_signal.connect(self.on_finished)
        
        self.youtube_fetcher.start()
        
        self.connectBtn.setEnabled(False)
        self.stopBtn.setEnabled(True)
        if self.tiktok_fetcher:
            self.statusLabel.setText("ステータス: YT & TT 監視中")
        else:
            self.statusLabel.setText("ステータス: ● YouTube 監視中 (1s間隔)")

    def start_tiktok(self):
        username = self.tiktokInput.text().strip()
        if not username:
            return

        if "tiktok.com" in username:
            parts = username.split("@")
            if len(parts) > 1:
                username = parts[1].split("?")[0].split("/")[0]

        self.tiktok_fetcher = TiktokFetcher(username)
        self.tiktok_fetcher.new_comment_signal.connect(self.on_new_comment)
        self.tiktok_fetcher.error_signal.connect(self.on_error)
        self.tiktok_fetcher.finished_signal.connect(self.on_finished)
        
        self.tiktok_fetcher.start()
        
        self.tiktokConnectBtn.setEnabled(False)
        self.stopBtn.setEnabled(True)
        if self.youtube_fetcher:
            self.statusLabel.setText("ステータス: YT & TT 監視中")
        else:
            self.statusLabel.setText(f"ステータス: 🎵 TikTok 監視中 (@{username})")

    def stop_all(self, keep_status=False):
        if self.youtube_fetcher:
            self.youtube_fetcher.stop()
            self.youtube_fetcher = None
        if self.tiktok_fetcher:
            self.tiktok_fetcher.stop()
            self.tiktok_fetcher = None
        
        self.connectBtn.setEnabled(True)
        self.tiktokConnectBtn.setEnabled(True)
        self.stopBtn.setEnabled(False)
        if not keep_status:
            self.statusLabel.setText("ステータス: 停止中")

    def on_new_comment(self, comment: CommentData):
        # UIへカード追加
        card = CommentCard(comment, theme_name=self.config.color_theme)
        self.logLayout.addWidget(card)
        
        # 自動スクロール (ウィジェット描画後に正しく一番下へ移動させるため少し遅延させる)
        scrollbar = self.scrollArea.verticalScrollBar()
        QTimer.singleShot(10, lambda: scrollbar.setValue(scrollbar.maximum()))
        
        # 読み上げキューに追加
        self.voice_worker.add_task(comment.message)

    def on_error(self, msg: str):
        self.stop_all(keep_status=True)
        self.statusLabel.setText(f"エラー: {msg}")

    def on_finished(self):
        self.stop_all()

    def skip_audio(self):
        self.voice_worker.clear_queue()

    def closeEvent(self, event):
        # 終了時に設定を保存
        self.config.youtube_url = self.urlInput.text().strip()
        self.config.tiktok_id = self.tiktokInput.text().strip()
        self.config.save()
        
        self.stop_all()
        self.voice_worker.stop()
        self.audio_player.stop()
        super().closeEvent(event)
