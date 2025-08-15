import csv
import random
import re
from pathlib import Path
from typing import Dict, Set

from PyQt6.QtWidgets import (
    QWidget, QLabel, QLineEdit, QPushButton, QListWidget,
    QComboBox, QTableWidget, QTableWidgetItem,
    QVBoxLayout, QHBoxLayout, QHeaderView, QMessageBox, QDialog
)
from PyQt6.QtCore import Qt


DATA_DIR = Path(__file__).resolve().parent
CANDIDATES_CSV = DATA_DIR / "candidates.csv"
VOTES_CSV = DATA_DIR / "votes.csv"


class WinnerDialog(QDialog):
    """Modal dialog announcing the winner with quick actions."""

    def __init__(self, parent: QWidget, winner: str, votes: int) -> None:
        super().__init__(parent)
        self.setWindowTitle("Winner")
        self.setFixedSize(420, 220)
        self.setModal(True)

        layout = QVBoxLayout(self)

        msg = QLabel(f"🎉 CONGRATS {winner}! 🎉\n{votes} Votes!")
        msg.setAlignment(Qt.AlignmentFlag.AlignCenter)
        msg.setStyleSheet("font-size:20px; font-weight:bold; color:green;")
        layout.addWidget(msg)

        row = QHBoxLayout()
        self.btn_rand = QPushButton("Randomize Again")
        self.btn_reset = QPushButton("Reset Poll")
        self.btn_close = QPushButton("Close")
        row.addWidget(self.btn_rand)
        row.addWidget(self.btn_reset)
        row.addWidget(self.btn_close)
        layout.addLayout(row)

        self.btn_rand.clicked.connect(self._do_rand)
        self.btn_reset.clicked.connect(self._do_reset)
        self.btn_close.clicked.connect(self.close)

    def _do_rand(self) -> None:
        parent = self.parent()
        if isinstance(parent, PollApp):
            parent.randomize_votes()
        self.close()

    def _do_reset(self) -> None:
        parent = self.parent()
        if isinstance(parent, PollApp):
            parent.reset_poll()
        self.close()


class PollApp(QWidget):
    """Main polling application window."""

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Poll Application")
        self.setFixedSize(420, 520)

        self.candidates: Dict[str, Dict[str, int]] = {}
        self.candidate_keys: Set[str] = set()

        self.states: Dict[str, int] = {
            "Alabama": 5024279, "Alaska": 733391, "Arizona": 7151502, "Arkansas": 3011524,
            "California": 39538223, "Colorado": 5773714, "Connecticut": 3605944, "Delaware": 989948,
            "Florida": 21538187, "Georgia": 10711908, "Hawaii": 1455271, "Idaho": 1839106,
            "Illinois": 12812508, "Indiana": 6785528, "Iowa": 3190369, "Kansas": 2937880,
            "Kentucky": 4505836, "Louisiana": 4657757, "Maine": 1362359, "Maryland": 6177224,
            "Massachusetts": 7029917, "Michigan": 10077331, "Minnesota": 5706494, "Mississippi": 2961279,
            "Missouri": 6154913, "Montana": 1084225, "Nebraska": 1961504, "Nevada": 3104614,
            "New Hampshire": 1377529, "New Jersey": 9288994, "New Mexico": 2117522, "New York": 20201249,
            "North Carolina": 10439388, "North Dakota": 779094, "Ohio": 11799448, "Oklahoma": 3959353,
            "Oregon": 4237256, "Pennsylvania": 13002700, "Rhode Island": 1097379, "South Carolina": 5118425,
            "South Dakota": 886667, "Tennessee": 6910840, "Texas": 29145505, "Utah": 3271616,
            "Vermont": 643077, "Virginia": 8631393, "Washington": 7705281, "West Virginia": 1793716,
            "Wisconsin": 5893718, "Wyoming": 576851
        }
        self.states["Entire US"] = sum(self.states.values())

        self._init_ui()
        self._load_candidates()

    # ---------- UI ----------

    def _init_ui(self) -> None:
        """Builds the interface."""
        layout = QVBoxLayout()

        row = QHBoxLayout()
        row.addWidget(QLabel("Enter Candidate Name:"))
        self.name_input = QLineEdit()
        row.addWidget(self.name_input)
        layout.addLayout(row)

        self.add_btn = QPushButton("Add Candidate")
        self.add_btn.clicked.connect(self.add_candidate)
        layout.addWidget(self.add_btn)

        self.listbox = QListWidget()
        layout.addWidget(self.listbox)

        srow = QHBoxLayout()
        srow.addWidget(QLabel("Select State:"))
        self.state_box = QComboBox()
        self.state_box.addItems(self.states.keys())
        srow.addWidget(self.state_box)
        layout.addLayout(srow)

        self.rand_btn = QPushButton("Randomize Votes")
        self.rand_btn.clicked.connect(self.randomize_votes)
        layout.addWidget(self.rand_btn)

        self.reset_btn = QPushButton("Reset Poll")
        self.reset_btn.clicked.connect(self.reset_poll)
        layout.addWidget(self.reset_btn)

        self.winner_label = QLabel("")
        self.winner_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.winner_label.setStyleSheet("font-size:18px;font-weight:bold;color:green;")
        layout.addWidget(self.winner_label)

        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(["Candidate", "State", "Votes"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.table)

        self.setLayout(layout)


    def add_candidate(self) -> None:
        """Adds a candidate after validating input and saves to CSV."""
        name = self.name_input.text().strip()
        if not name:
            QMessageBox.warning(self, "Invalid", "Please enter a candidate name.")
            return
        if not re.match(r"^[A-Za-z ]+$", name):
            QMessageBox.warning(self, "Invalid", "Names can only contain letters and spaces.")
            return
        key = name.lower()
        if key in self.candidate_keys:
            QMessageBox.critical(self, "Duplicate", f"'{name}' already exists.")
            return

        self.candidates[name] = {s: 0 for s in self.states}
        self.candidate_keys.add(key)
        self.listbox.addItem(name)
        self.name_input.clear()

        try:
            self._save_candidates()
        except Exception as e:
            QMessageBox.critical(self, "Save Error", f"Could not save candidates.csv\n{e}")

    def randomize_votes(self) -> None:
        """Randomizes votes for the selected state and persists results to CSV."""
        state = self.state_box.currentText()
        if not state or not self.candidates:
            return

        self.table.setRowCount(0)
        totals: Dict[str, int] = {}
        denom = max(1, len(self.candidates))
        for cand in self.candidates:
            votes = random.randint(0, self.states[state] // denom)
            self.candidates[cand][state] = votes
            r = self.table.rowCount()
            self.table.insertRow(r)
            self.table.setItem(r, 0, QTableWidgetItem(cand))
            self.table.setItem(r, 1, QTableWidgetItem(state))
            self.table.setItem(r, 2, QTableWidgetItem(str(votes)))
            totals[cand] = votes

        try:
            self._save_votes(state, totals)
        except Exception as e:
            QMessageBox.critical(self, "Save Error", f"Could not save votes.csv\n{e}")

        self._show_winner(totals)

    def reset_poll(self) -> None:
        """Clears all in-memory data and CSV files."""
        self.candidates.clear()
        self.candidate_keys.clear()
        self.listbox.clear()
        self.table.setRowCount(0)
        self.winner_label.clear()
        self.name_input.clear()
        self.state_box.setCurrentIndex(0)


        try:
            if CANDIDATES_CSV.exists():
                CANDIDATES_CSV.unlink()
            if VOTES_CSV.exists():
                VOTES_CSV.unlink()
        except Exception as e:
            QMessageBox.critical(self, "Reset Error", f"Could not clear saved files\n{e}")



    def _show_winner(self, totals: Dict[str, int]) -> None:
        """Opens modal dialog showing the winner for the last randomization."""
        if not totals:
            return
        winner = max(totals, key=totals.get)
        votes = totals[winner]
        self.winner_label.setText("")
        dlg = WinnerDialog(self, winner, votes)
        dlg.exec()

    # I used AI to help complete some of the following to be able to save the data onto a csv file.

    def _load_candidates(self) -> None:
        """Loads candidate names from CSV into the app."""
        if not CANDIDATES_CSV.exists():
            return
        try:
            with CANDIDATES_CSV.open(newline="", encoding="utf-8") as f:
                reader = csv.reader(f)
                for row in reader:
                    if not row:
                        continue
                    name = row[0].strip()
                    if not name:
                        continue
                    self.candidates[name] = {s: 0 for s in self.states}
                    self.candidate_keys.add(name.lower())
                    self.listbox.addItem(name)
        except Exception as e:
            QMessageBox.critical(self, "Load Error", f"Could not read candidates.csv\n{e}")

    def _save_candidates(self) -> None:
        """Writes candidate names to CSV."""
        with CANDIDATES_CSV.open("w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            for name in self.candidates.keys():
                writer.writerow([name])

    def _save_votes(self, state: str, totals: Dict[str, int]) -> None:
        """Appends the latest voting results for a state to CSV."""
        header_needed = not VOTES_CSV.exists()
        with VOTES_CSV.open("a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            if header_needed:
                writer.writerow(["candidate", "state", "votes"])
            for cand, v in totals.items():
                writer.writerow([cand, state, v])
