from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPaintEvent, QPen
from PySide6.QtWidgets import QWidget


CARD_WIDTH = 74
CARD_HEIGHT = 106


def _suit_paths() -> dict[str, QPainterPath]:
    heart = QPainterPath()
    heart.moveTo(0, 9)
    heart.cubicTo(-4, 6, -10, 1, -10, -4)
    heart.cubicTo(-10, -10, -3, -11, 0, -5)
    heart.cubicTo(3, -11, 10, -10, 10, -4)
    heart.cubicTo(10, 1, 4, 6, 0, 9)
    heart.closeSubpath()

    spade = QPainterPath()
    spade.moveTo(0, -10)
    spade.cubicTo(4, -6, 10, -2, 10, 3)
    spade.cubicTo(10, 8, 4, 9, 1, 5)
    spade.quadTo(2, 8, 4, 10)
    spade.lineTo(-4, 10)
    spade.quadTo(-2, 8, -1, 5)
    spade.cubicTo(-4, 9, -10, 8, -10, 3)
    spade.cubicTo(-10, -2, -4, -6, 0, -10)
    spade.closeSubpath()

    club = QPainterPath()
    club.setFillRule(Qt.FillRule.WindingFill)
    for x, y in ((-5, -10), (-10, -3), (0, -3)):
        club.addEllipse(QRectF(x, y, 10, 10))
    club.moveTo(-2, 1)
    club.lineTo(2, 1)
    club.quadTo(2, 7, 4, 10)
    club.lineTo(-4, 10)
    club.quadTo(-2, 7, -2, 1)
    club.closeSubpath()

    diamond = QPainterPath()
    diamond.moveTo(0, -10)
    diamond.lineTo(8, 0)
    diamond.lineTo(0, 10)
    diamond.lineTo(-8, 0)
    diamond.closeSubpath()
    return {"♠": spade, "♥": heart, "♣": club, "♦": diamond}


SUIT_PATHS = _suit_paths()


def _pip_rows(*rows: int) -> tuple[tuple[int, int], ...]:
    return tuple((x, y) for y in rows for x in (25, 49))


PIP_POSITIONS = {
    "2": ((37, 26), (37, 80)),
    "3": ((37, 26), (37, 53), (37, 80)),
    "4": _pip_rows(26, 80),
    "5": _pip_rows(26, 80) + ((37, 53),),
    "6": _pip_rows(26, 53, 80),
    "7": _pip_rows(26, 53, 80) + ((37, 40),),
    "8": _pip_rows(26, 53, 80) + ((37, 40), (37, 66)),
    "9": _pip_rows(26, 44, 62, 80) + ((37, 53),),
    "10": _pip_rows(26, 44, 62, 80) + ((37, 35), (37, 71)),
}


class PlayingCard(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setFixedSize(CARD_WIDTH, CARD_HEIGHT)
        self.card: str | None = None
        self.highlighted = False

    def set_card(self, card: str | None, *, highlighted: bool = False) -> None:
        if card == self.card and highlighted == self.highlighted:
            return
        self.card = card
        self.highlighted = highlighted
        self.update()

    def paintEvent(self, event: QPaintEvent) -> None:
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            outline = QRectF(1, 1, CARD_WIDTH - 2, CARD_HEIGHT - 2)

            if self.card is None:
                painter.setBrush(QColor("#245448"))
                painter.setPen(QPen(QColor("#86b2a1"), 1, Qt.PenStyle.DashLine))
                painter.drawRoundedRect(outline, 8, 8)
                painter.setPen(QColor("#b7d4c8"))
                self._draw_text(painter, "—", QRectF(0, 0, CARD_WIDTH, CARD_HEIGHT), 20)
                return

            rank, suit = self.card[:-1], self.card[-1]
            red = suit in ("♥", "♦")
            ink = QColor("#a52236" if red else "#192c28")
            painter.setBrush(QColor("#fffdf8"))
            if self.highlighted:
                outline.adjust(0.5, 0.5, -0.5, -0.5)
                painter.setPen(QPen(QColor("#e9b644"), 2.5))
            else:
                painter.setPen(QPen(QColor("#dce4dc"), 1))
            painter.drawRoundedRect(outline, 8, 8)
            painter.setPen(ink)
            self._draw_index(painter, rank, suit)
            painter.save()
            painter.translate(CARD_WIDTH, CARD_HEIGHT)
            painter.rotate(180)
            self._draw_index(painter, rank, suit)
            painter.restore()

            if rank in PIP_POSITIONS:
                for x, y in PIP_POSITIONS[rank]:
                    self._draw_suit(painter, suit, x, y, 13, flipped=y > CARD_HEIGHT / 2)
            elif rank == "A":
                self._draw_suit(painter, suit, 37, 53, 34)
            else:
                painter.setBrush(QColor("#fae8e8" if red else "#e6efe9"))
                painter.setPen(Qt.PenStyle.NoPen)
                painter.drawRoundedRect(QRectF(19, 28, 36, 50), 6, 6)
                painter.setPen(ink)
                self._draw_text(painter, rank, QRectF(19, 30, 36, 28), 25, bold=True)
                self._draw_suit(painter, suit, 37, 64, 13)

    def _draw_index(self, painter: QPainter, rank: str, suit: str) -> None:
        self._draw_text(painter, rank, QRectF(4, 4, 19, 18), 15, bold=True)
        self._draw_suit(painter, suit, 13.5, 26, 10)

    @staticmethod
    def _draw_suit(
        painter: QPainter, suit: str, x: float, y: float, size: int, *, flipped: bool = False
    ) -> None:
        painter.save()
        painter.translate(x, y)
        if flipped:
            painter.rotate(180)
        painter.scale(size / 20, size / 20)
        painter.fillPath(SUIT_PATHS[suit], painter.pen().color())
        painter.restore()

    @staticmethod
    def _draw_text(
        painter: QPainter, text: str, bounds: QRectF, size: int, *, bold: bool = False
    ) -> None:
        font = QFont("Segoe UI")
        font.setPixelSize(size)
        font.setBold(bold)
        painter.setFont(font)
        painter.drawText(bounds, Qt.AlignmentFlag.AlignCenter, text)
