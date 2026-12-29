"""Przycisk ⏩ / ⏸ u góry ćwiczenia: samo przechodzi dalej albo czeka na „Dalej ▶”.

Tak samo działa wersja na telefon. Wybór zapisuje się osobno dla każdego dziecka (children.auto_next).
Przy ⏸ „Dalej ▶” pojawia się w dolnym rzędzie w miejscu „Posłuchaj”, więc rysunek nie zmienia rozmiaru.
"""
from PySide6.QtCore import QObject, Qt
from PySide6.QtWidgets import QPushButton

from ..i18n import tr


class AutoNext(QObject):
    def __init__(self, screen, db, head, bottom, before):
        """head, bottom: górny i dolny rząd ekranu; before: przycisk zamknięcia (⏩ staje przed nim)."""
        super().__init__(screen)
        self.db, self.child, self._fn, self._hidden = db, None, None, []
        self._bottom = bottom
        self.toggle = QPushButton("⏩", screen)
        self.toggle.setObjectName("autoNextBtn")
        self.toggle.setFocusPolicy(Qt.NoFocus)
        self.toggle.setCursor(Qt.PointingHandCursor)
        self.toggle.setFixedSize(64, 46)
        self.toggle.setAccessibleName(tr("Dalej"))
        self.toggle.clicked.connect(self._toggle)
        head.insertWidget(head.indexOf(before), self.toggle)
        self.button = QPushButton(tr("Dalej ▶"), screen)
        self.button.setObjectName("dalejBtn")
        self.button.setFocusPolicy(Qt.NoFocus)
        self.button.setCursor(Qt.PointingHandCursor)
        self.button.setMinimumHeight(68)
        self.button.clicked.connect(self._go)
        self.button.hide()
        bottom.addWidget(self.button, 6)

    @property
    def on(self) -> bool:
        return not self.child or bool(self.child.get("auto_next", 1))

    @property
    def waiting(self) -> bool:
        return self._fn is not None

    def load(self, child):
        self.child = child
        self._paint()

    def _paint(self):
        self.toggle.setText("⏩" if self.on else "⏸")
        self.toggle.setStyleSheet("QPushButton#autoNextBtn { font-size:22px; padding:0; border-radius:14px; border-width:2px; }")

    def _toggle(self):
        if not self.child:
            return
        self.child["auto_next"] = 0 if self.on else 1
        self.db.update_child(self.child["id"], auto_next=self.child["auto_next"])
        self._paint()

    def ask(self, fn):
        """Pokazuje „Dalej ▶” i czeka na dotknięcie."""
        self.hide()
        self._fn = fn
        for i in range(self._bottom.count()):
            w = self._bottom.itemAt(i).widget()
            if w is not None and w is not self.button and not w.isHidden():
                w.hide()
                self._hidden.append(w)
        self.button.show()

    def hide(self):
        self._fn = None
        self.button.hide()
        for w in self._hidden:
            w.show()
        self._hidden = []

    def _go(self):
        fn = self._fn
        self.hide()
        if fn:
            fn()
