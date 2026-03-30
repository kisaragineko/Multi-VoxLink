from dataclasses import dataclass
from datetime import datetime

@dataclass
class CommentData:
    id: str             # ユニークID
    sns_type: str       # 'youtube' or 'tiktok'
    sns_count: int      # そのSNSでの何回目か
    user_name: str      # ユーザー名
    message: str        # 本文
    timestamp: datetime # 取得時間
    is_read: bool = False # 読み上げ済みフラグ

@dataclass
class AppConfig:
    volume: int = 50        # 0 ~ 100
    pitch: float = 0.0      # -0.15 ~ 0.15
    speed: float = 1.0      # 0.5 ~ 2.0
    speaker_id: int = 3     # 3: ずんだもん(ノーマル), 2: 四国めたん(ノーマル) など
    voicevox_host: str = "127.0.0.1"
    voicevox_port: int = 50021
    youtube_url: str = ""
    tiktok_id: str = ""
    color_theme: str = "ダーク (デフォルト)"

    def load(self, filepath="settings.json"):
        import json, os
        if os.path.exists(filepath):
            try:
                with open(filepath, "r", encoding="utf-8") as f:
                    data = json.load(f)
                for k, v in data.items():
                    if hasattr(self, k):
                        setattr(self, k, v)
            except Exception as e:
                print(f"設定読込エラー: {e}")

    def save(self, filepath="settings.json"):
        import json
        import dataclasses
        try:
            with open(filepath, "w", encoding="utf-8") as f:
                json.dump(dataclasses.asdict(self), f, ensure_ascii=False, indent=4)
        except Exception as e:
            print(f"設定保存エラー: {e}")
