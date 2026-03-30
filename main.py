import sys
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt
from main_window import MainWindow

def main():
    # 高解像度ディスプレイ(High-DPI)への対応
    QApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    
    app = QApplication(sys.argv)
    
    # メインウィンドウの起動
    w = MainWindow()
    w.show()
    
    sys.exit(app.exec())

if __name__ == '__main__':
    main()
