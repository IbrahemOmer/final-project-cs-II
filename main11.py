from poll_gui import PollApp
from PyQt6.QtWidgets import QApplication
import sys

def main():
    app = QApplication(sys.argv)
    window = PollApp()
    window.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()



