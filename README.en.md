# Poker Analyzer

[简体中文](README.md) · [Windows downloads](../../releases/latest)

Poker Analyzer is an offline Windows desktop app for learning Texas Hold’em. It shows which five cards make your best hand, what can beat it now, and how the remaining community cards can change the outcome.

## Getting started

1. Download `PokerAnalyzer-Windows-x64.zip` from **Releases** and extract the entire archive.
2. Open the `PokerAnalyzer` folder and double-click `PokerAnalyzer.exe`. Keep the executable and its supporting files together. Python and an internet connection are not required.
3. Select two hole cards, three flop cards, one turn card, and one river card. The analysis updates as each stage is completed.
4. Choose **1–9 opponents** on the right. Click a selected card again to remove it, or use **Undo** and **Reset cards**. Use the menu at the top to switch languages.

Gold outlines show your best five cards. The highlighted row in the hand rankings shows your current hand. The percentages in that list show the chance that **at least one opponent** currently has the corresponding hand. Each row represents a separate event.

Showdown odds assume uniformly random opponents and deal from one shared deck without replacement. Heads-up showdown odds on the turn and river and current hand rankings against one opponent are exact. Other results use Monte Carlo sampling.

## Development

From the repository folder in PowerShell, with Python 3.12 installed:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
.\.venv\Scripts\python.exe -m pytest -q
```

To build the Windows ZIP, install `requirements-build.txt` in the same environment and run `.\build-windows.ps1`. See [third-party notices and source links](THIRD_PARTY_NOTICES.md).
