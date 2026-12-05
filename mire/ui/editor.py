"""Page « Viseur » : aperçu, modèles et réglages du profil actif."""
from PySide6.QtCore import QRectF, Qt, Signal
from PySide6.QtGui import QPainter, QPen, QColor
from PySide6.QtWidgets import (QFileDialog, QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QScrollArea,
                               QVBoxLayout, QWidget)

from . import theme as T
from .preview import ArmPicker, PresetTile, Preview, SCENES
from .widgets import ColorSwatch, Row, Segmented, Slider, Switch, button
from ..model import PRESETS, Crosshair, Store

# (champ, minimum, maximum, unité)
SLIDERS = {
    "length": (1, 60, " px"), "thickness": (1, 20, " px"), "gap": (0, 40, " px"), "rotation": (0, 90, "°"),
    "dot_size": (1, 20, " px"), "ring_radius": (4, 60, " px"), "ring_thickness": (1, 12, " px"),
    "opacity": (5, 100, " %"), "outline_thickness": (1, 6, " px"),
    "offset_x": (-300, 300, " px"), "offset_y": (-300, 300, " px"), "image_scale": (10, 400, " %"),
}
LABELS = {
    "length": "Longueur", "thickness": "Épaisseur", "gap": "Écart", "rotation": "Rotation",
    "dot_size": "Taille", "ring_radius": "Rayon", "ring_thickness": "Épaisseur",
    "opacity": "Opacité", "outline_thickness": "Épaisseur",
    "offset_x": "Horizontal", "offset_y": "Vertical", "image_scale": "Échelle",
}


def _section(title):
    wrap = QWidget()
    lay = QVBoxLayout(wrap)
    lay.setContentsMargins(0, 24, 0, 4)
    lay.setSpacing(0)
    lab = QLabel(title)
    lab.setStyleSheet(f"color: {T.TEXT_3}; font-size: 12px;")
    lay.addWidget(lab)
    return wrap


def _rule():
    f = QFrame()
    f.setFixedHeight(1)
    f.setStyleSheet(f"background: {T.LINE_SOFT};")
    return f


class EditorPage(QWidget):
    changed = Signal()            # le viseur actif a été modifié
    nameChanged = Signal(str)

    def __init__(self, store: Store, parent=None):
        super().__init__(parent)
        self.store = store
        self._loading = False
        root = QHBoxLayout(self)
        root.setContentsMargins(24, 24, 0, 0)
        root.setSpacing(0)

        # --- colonne gauche : titre, aperçu, modèles ---
        left = QVBoxLayout()
        left.setSpacing(16)
        head = QHBoxLayout()
        head.setSpacing(8)
        self.name = QLineEdit()
        self.name.setMaxLength(32)
        self.name.setMinimumWidth(120)
        self.name.setStyleSheet(f"QLineEdit {{ font-size: 18px; background: transparent; border: 1px solid transparent; "
                                f"padding: 0 8px; min-height: 36px; }}"
                                f"QLineEdit:hover {{ border-color: {T.LINE}; }}"
                                f"QLineEdit:focus {{ background: {T.SURFACE}; border-color: {T.TEXT_3}; }}")
        self.name.textEdited.connect(self._rename)
        head.addWidget(self.name, 1)
        self.scene_pick = Segmented(SCENES, 0)
        self.scene_pick.setFixedWidth(216)
        self.scene_pick.changed.connect(self._scene)
        head.addWidget(self.scene_pick)
        self.zoom_pick = Segmented(["×2", "×4", "×8"], 1)
        self.zoom_pick.setFixedWidth(108)
        self.zoom_pick.changed.connect(self._zoom)
        head.addWidget(self.zoom_pick)
        left.addLayout(head)

        self.preview = Preview()
        left.addWidget(self.preview, 1)

        presets_label = QLabel("Modèles")
        presets_label.setStyleSheet(f"color: {T.TEXT_3}; font-size: 12px;")
        left.addWidget(presets_label)
        grid = QGridLayout()
        grid.setSpacing(8)
        for i, preset in enumerate(PRESETS):
            tile = PresetTile(preset)
            tile.clicked.connect(lambda p=preset: self._apply_preset(p))
            grid.addWidget(tile, i // 4, i % 4)
        grid.setColumnStretch(4, 1)
        left.addLayout(grid)
        left.addSpacing(24)
        root.addLayout(left, 1)
        root.addSpacing(24)

        # --- colonne droite : réglages ---
        side = QFrame()
        side.setFixedWidth(372)
        side.setStyleSheet(f"QFrame#side {{ border-left: 1px solid {T.LINE_SOFT}; background: {T.BG}; }}")
        side.setObjectName("side")
        side_lay = QVBoxLayout(side)
        side_lay.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        body = QWidget()
        self.col = QVBoxLayout(body)
        self.col.setContentsMargins(24, 0, 14, 24)
        self.col.setSpacing(0)
        scroll.setWidget(body)
        side_lay.addWidget(scroll)
        root.addWidget(side)

        self.rows: dict[str, Row] = {}
        self._build_controls()
        self.load()

    # ------------------------------------------------------------------ construction
    def _slider(self, field, box):
        lo, hi, unit = SLIDERS[field]
        s = Slider(lo, hi, getattr(self.store.current, field))
        row = Row(LABELS[field], s, f"{getattr(self.store.current, field)}{unit}")
        s.valueChanged.connect(lambda v, f=field, u=unit, r=row: self._set(f, v, r, u))
        self.rows[field] = row
        box.addWidget(row)
        return s

    def _switch_row(self, label, field, box):
        sw = Switch()
        sw.toggled.connect(lambda v, f=field: self._set(f, bool(v)))
        row = Row(label, sw)
        self.rows[field] = row
        box.addWidget(row)
        return sw

    def _build_controls(self):
        c = self.col
        c.addWidget(_section("Forme"))
        self.kind = Segmented(["Dessiné", "Image"], 0)
        self.kind.changed.connect(self._kind)
        c.addSpacing(8)
        c.addWidget(self.kind)

        # -- dessiné --
        self.shape_box = QWidget()
        sb = QVBoxLayout(self.shape_box)
        sb.setContentsMargins(0, 0, 0, 0)
        sb.setSpacing(0)
        sb.addWidget(_section("Branches"))
        arms_row = QHBoxLayout()
        arms_row.setContentsMargins(0, 8, 0, 0)
        self.arms = ArmPicker()
        self.arms.changed.connect(self._arms)
        arms_row.addWidget(self.arms)
        hint = QLabel("Clique sur une branche pour l'activer ou la couper")
        hint.setWordWrap(True)
        hint.setStyleSheet(f"color: {T.TEXT_3}; font-size: 12px;")
        arms_row.addWidget(hint, 1)
        sb.addLayout(arms_row)
        sb.addSpacing(8)
        for f in ("length", "thickness", "gap", "rotation"):
            self._slider(f, sb)
        sb.addWidget(_section("Point central"))
        self.dot = self._switch_row("Afficher", "dot", sb)
        self.dot_shape = Segmented(["Carré", "Rond"], 0)
        self.dot_shape.setFixedWidth(160)
        self.dot_shape.changed.connect(lambda i: self._set("dot_round", i == 1))
        self.rows["dot_round"] = Row("Forme", self.dot_shape)
        sb.addWidget(self.rows["dot_round"])
        self._slider("dot_size", sb)
        sb.addWidget(_section("Cercle"))
        self.ring = self._switch_row("Afficher", "ring", sb)
        self._slider("ring_radius", sb)
        self._slider("ring_thickness", sb)
        c.addWidget(self.shape_box)

        # -- image --
        self.image_box = QWidget()
        ib = QVBoxLayout(self.image_box)
        ib.setContentsMargins(0, 0, 0, 0)
        ib.setSpacing(0)
        ib.addWidget(_section("Image"))
        pick = QHBoxLayout()
        pick.setContentsMargins(0, 8, 0, 0)
        self.pick_btn = button("Choisir une image", "image")
        self.pick_btn.clicked.connect(self._choose_image)
        pick.addWidget(self.pick_btn)
        pick.addStretch(1)
        ib.addLayout(pick)
        self.image_name = QLabel("")
        self.image_name.setStyleSheet(f"color: {T.TEXT_3}; font-size: 12px; padding-top: 8px;")
        ib.addWidget(self.image_name)
        ib.addSpacing(8)
        self._slider("image_scale", ib)
        c.addWidget(self.image_box)

        # -- apparence --
        c.addWidget(_section("Apparence"))
        self.appearance_shape = QWidget()
        ab = QVBoxLayout(self.appearance_shape)
        ab.setContentsMargins(0, 0, 0, 0)
        ab.setSpacing(0)
        self.color = ColorSwatch()
        self.color.changed.connect(lambda v: self._set("color", v))
        ab.addSpacing(8)
        ab.addWidget(Row("Couleur", self.color))
        c.addWidget(self.appearance_shape)
        self._slider("opacity", c)
        self.outline_box = QWidget()
        ob = QVBoxLayout(self.outline_box)
        ob.setContentsMargins(0, 0, 0, 0)
        ob.setSpacing(0)
        self.outline = self._switch_row("Contour", "outline", ob)
        self._slider("outline_thickness", ob)
        self.outline_color = ColorSwatch("#000000")
        self.outline_color.changed.connect(lambda v: self._set("outline_color", v))
        ob.addWidget(Row("Couleur", self.outline_color))
        c.addWidget(self.outline_box)

        # -- position --
        c.addWidget(_section("Position"))
        c.addSpacing(8)
        self._slider("offset_x", c)
        self._slider("offset_y", c)
        rec = QHBoxLayout()
        rec.setContentsMargins(0, 8, 0, 0)
        reset = button("Recentrer", "reset", "quiet")
        reset.clicked.connect(self._recenter)
        rec.addWidget(reset)
        rec.addStretch(1)
        c.addLayout(rec)
        c.addStretch(1)

    # ------------------------------------------------------------------ lecture / écriture
    def load(self):
        """Remplit les contrôles depuis le profil actif, sans déclencher de modification."""
        self._loading = True
        ch = self.store.current
        self.name.setText(ch.name)
        self.kind.setIndex(0 if ch.kind == "shape" else 1)
        self.arms.set_arms(ch.arm_top, ch.arm_right, ch.arm_bottom, ch.arm_left)
        for f, row in self.rows.items():
            ctl = row.control
            v = getattr(ch, f)
            if isinstance(ctl, Slider):
                ctl.setValue(v)
                row.setValueText(f"{v}{SLIDERS[f][2]}")
            elif isinstance(ctl, Switch):
                ctl.blockSignals(True)
                ctl.setChecked(bool(v))
                ctl._pos = 1.0 if v else 0.0
                ctl.update()
                ctl.blockSignals(False)
            elif isinstance(ctl, Segmented):
                ctl.setIndex(1 if v else 0)
        self.color.setColor(ch.color)
        self.outline_color.setColor(ch.outline_color)
        self.image_name.setText(ch.image_path.replace("\\", "/").split("/")[-1] if ch.image_path else "Aucune image choisie")
        self._loading = False
        self._refresh_visibility()
        self.preview.set_crosshair(ch)

    def _refresh_visibility(self):
        ch = self.store.current
        shape = ch.kind == "shape"
        self.shape_box.setVisible(shape)
        self.image_box.setVisible(not shape)
        self.appearance_shape.setVisible(shape)
        self.outline_box.setVisible(shape)
        # réglages inactifs : atténués plutôt que cachés, pour que la mise en page ne saute pas
        for f in ("dot_round", "dot_size"):
            self.rows[f].setEnabled(ch.dot)
        for f in ("ring_radius", "ring_thickness"):
            self.rows[f].setEnabled(ch.ring)
        for f in ("outline_thickness",):
            self.rows[f].setEnabled(ch.outline)
        self.outline_color.setEnabled(ch.outline)

    def _after(self):
        self._refresh_visibility()
        self.preview.set_crosshair(self.store.current)
        self.changed.emit()

    def _set(self, field, value, row=None, unit=""):
        if self._loading:
            return
        setattr(self.store.current, field, value)
        if row is not None:
            row.setValueText(f"{value}{unit}")
        self._after()

    def _arms(self):
        if self._loading:
            return
        a, ch = self.arms.arms, self.store.current
        ch.arm_top, ch.arm_right, ch.arm_bottom, ch.arm_left = a["top"], a["right"], a["bottom"], a["left"]
        self._after()

    def _kind(self, i):
        self._set("kind", "shape" if i == 0 else "image")

    def _rename(self, text):
        self.store.current.name = text or "Sans nom"
        self.nameChanged.emit(text)
        self.changed.emit()

    def _scene(self, i):
        self.preview.scene = i
        self.preview.update()

    def _zoom(self, i):
        self.preview.zoom = (2, 4, 8)[i]
        self.preview.update()

    def _recenter(self):
        ch = self.store.current
        ch.offset_x = ch.offset_y = 0
        self.load()
        self.changed.emit()

    def _apply_preset(self, preset: Crosshair):
        ch = self.store.current
        keep = (ch.name, ch.offset_x, ch.offset_y)
        new = preset.copy()
        new.name, new.offset_x, new.offset_y = keep
        self.store.profiles[self.store.active] = new
        self.load()
        self.changed.emit()

    def _choose_image(self):
        path, _ = QFileDialog.getOpenFileName(self, "Choisir une image", "", "Images (*.png *.jpg *.jpeg *.bmp *.gif *.webp)")
        if path:
            self.store.current.image_path = self.store.import_image(path)
            self.store.current.kind = "image"
            self.load()
            self.changed.emit()
