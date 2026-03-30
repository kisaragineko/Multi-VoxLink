import requests
from typing import List, Dict, Optional

class VoicevoxAPI:
    """VOICEVOXエンジンエンジンと通信するAPIクラス"""
    
    def __init__(self, host="127.0.0.1", port=50021):
        self.base_url = f"http://{host}:{port}"

    def get_speakers(self) -> List[Dict]:
        """利用可能なキャラクターリストを取得"""
        try:
            res = requests.get(f"{self.base_url}/speakers", timeout=3)
            res.raise_for_status()
            speakers = res.json()
            result = []
            for sp in speakers:
                name = sp["name"]
                for style in sp["styles"]:
                    result.append({
                        "id": style["id"],
                        "name": f"{name} ({style['name']})",
                        "speaker_uuid": sp["speaker_uuid"]
                    })
            return result
        except Exception as e:
            print(f"VOICEVOX接続エラー: {e}")
            return []

    def synthesize(self, text: str, speaker_id: int, speed: float = 1.0, pitch: float = 0.0) -> Optional[bytes]:
        """テキストからWAVデータを生成して返す"""
        try:
            # 1. audio_queryの作成
            query_res = requests.post(f"{self.base_url}/audio_query", params={
                "text": text,
                "speaker": speaker_id
            }, timeout=5)
            query_res.raise_for_status()
            query = query_res.json()

            # 設定適用
            query['speedScale'] = speed
            query['pitchScale'] = pitch

            # 2. synthesisの実行
            synth_res = requests.post(
                f"{self.base_url}/synthesis",
                params={"speaker": speaker_id},
                json=query,
                timeout=10
            )
            synth_res.raise_for_status()
            return synth_res.content
        except Exception as e:
            print(f"音声合成エラー: {e}")
            return None
