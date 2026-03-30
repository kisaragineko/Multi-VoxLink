from PyQt6.QtWidgets import QVBoxLayout, QHBoxLayout
from PyQt6.QtCore import Qt
from qfluentwidgets import SimpleCardWidget, CaptionLabel, BodyLabel
from models import CommentData
from color_themes import get_theme

class CommentCard(SimpleCardWidget):
    """1件のコメントを表示するためのモダンなカードUI部品"""
    
    def __init__(self, comment: CommentData, theme_name: str = "ダーク (デフォルト)", parent=None):
        super().__init__(parent)
        self.comment = comment
        theme = get_theme(theme_name)

        # 背景色を明示的に指定して文字を見やすくする
        self.setObjectName("CommentCard")
        self.setStyleSheet(
            f"QWidget#CommentCard {{ background-color: {theme['card_bg']}; "
            f"border-radius: 6px; border: 1px solid {theme['card_border']}; }}"
        )

        # メインレイアウト
        self.vBoxLayout = QVBoxLayout(self)
        self.vBoxLayout.setContentsMargins(16, 12, 16, 12)
        
        # ヘッダーレイアウト（SNSアイコン、回数、ユーザー名）
        self.headerLayout = QHBoxLayout()
        self.headerLayout.setAlignment(Qt.AlignmentFlag.AlignLeft)
        
        # SNSラベル
        sns_text = "YT" if comment.sns_type == "youtube" else "TT"
        sns_color = theme["yt_color"] if comment.sns_type == "youtube" else theme["tt_color"]
        self.snsLabel = CaptionLabel(f"({sns_text})")
        self.snsLabel.setStyleSheet(f"color: {sns_color}; font-weight: bold;")
        
        # カウントラベル
        self.countLabel = CaptionLabel(f" [ #{comment.sns_count} ] ")
        self.countLabel.setStyleSheet(f"color: {theme['text_sub']};")

        # ユーザー名ラベル
        self.userLabel = BodyLabel(comment.user_name)
        self.userLabel.setStyleSheet(f"color: {theme['text']}; font-weight: bold;")
        
        self.headerLayout.addWidget(self.snsLabel)
        self.headerLayout.addWidget(self.countLabel)
        self.headerLayout.addWidget(self.userLabel)
        self.headerLayout.addStretch(1)
        
        # メッセージラベル
        self.messageLabel = BodyLabel(comment.message)
        self.messageLabel.setWordWrap(True)
        self.messageLabel.setStyleSheet(f"color: {theme['text']};")
        
        self.vBoxLayout.addLayout(self.headerLayout)
        self.vBoxLayout.addWidget(self.messageLabel)
