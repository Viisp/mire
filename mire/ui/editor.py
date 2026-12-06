"""Page « Viseur » : aperçu, modèles et réglages du profil actif."""
from PySide6.QtCore import QEasingCurve, QPropertyAnimation, Qt, Signal
from PySide6.QtWidgets import (QFileDialog, QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QScrollArea,
                               QVBoxLayout, QWidget)

from . import theme as T
from .preview import ArmPicker, PresetTile, Preview, SCENES
from .icons import make_icon
from .widgets import Collapsible, ColorSwatch, Row, Segmented, Slider, Switch, button
from ..model import PRESETS, Crosshair, Store

PANEL_W = 372

# réglages d'apparence communs à toutes les couches ; la géométrie (longueur, écart...) ne touche que la première
SHARED_FIELDS = ("color", "opacity", "outline", "outline_thickness", "outline_color")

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

        # --- colonne gauche : titre, aperçu, outils, modèles ---
        left = QVBoxLayout()
        left.setSpacing(16)
        head = QHBoxLayout()
        head.setSpacing(12)
        self.name = QLineEdit()
        self.name.setMaxLength(32)
        self.name.setMinimumWidth(120)
        self.name.setStyleSheet(f"QLineEdit {{ font-size: 18px; background: transparent; border: 1px solid transparent; "
                                f"padding: 0 8px; min-height: 36px; }}"
                                f"QLineEdit:hover {{ border-color: {T.LINE}; }}"
                                f"QLineEdit:focus {{ background: {T.SURFACE}; border-color: {T.TEXT_3}; }}")
        self.name.textEdited.connect(self._rename)
        head.addWidget(self.name, 1)
        self.edit_btn = button("Modifier le viseur", "sliders", "primary")
        self.edit_btn.setFixedHeight(36)
        self.edit_btn.setMinimumWidth(176)
        self.edit_btn.clicked.connect(self.toggle_panel)
        head.addWidget(self.edit_btn)
        left.addLayout(head)

        self.preview = Preview()
        left.addWidget(self.preview, 1)

        tools = QHBoxLayout()
        tools.setSpacing(12)
        self.scene_pick = Segmented(SCENES, 0, flat=True)
        self.scene_pick.setFixedWidth(216)
        self.scene_pick.changed.connect(self._scene)
        tools.addWidget(self.scene_pick)
        tools.addStretch(1)
        self.zoom_pick = Segmented(["×2", "×4", "×8"], 1, flat=True)
        self.zoom_pick.setFixedWidth(108)
        self.zoom_pick.changed.connect(self._zoom)
        tools.addWidget(self.zoom_pick)
        left.addLayout(tools)

        row = QHBoxLayout()
        row.setSpacing(4)
        presets_label = QLabel("Modèles")
        presets_label.setStyleSheet(f"color: {T.TEXT_3}; font-size: 12px;")
        presets_label.setFixedWidth(72)
        row.addWidget(presets_label)
        for preset in PRESETS:
            tile = PresetTile(preset, compact=True)
            tile.setToolTip(f"Appliquer le modèle « {preset.name} »")
            tile.clicked.connect(lambda p=preset: self._apply_preset(p))
            row.addWidget(tile)
        row.addStretch(1)
        left.addLayout(row)
        left.addSpacing(16)
        root.addLayout(left, 1)
        root.addSpacing(24)

        # --- panneau de réglages : replié au départ, s'ouvre avec « Modifier le viseur » ---
        self.side = QFrame()
        self.side.setObjectName("side")
        self.side.setStyleSheet(f"QFrame#side {{ border-left: 1px solid {T.LINE_SOFT}; background: {T.BG}; }}")
        self.side.setMinimumWidth(0)
        self.side.setMaximumWidth(0)
        self.side.hide()
        side_lay = QVBoxLayout(self.side)
        side_lay.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        T.style_scroll(scroll)
        scroll.setFixedWidth(PANEL_W)
        body = QWidget()
        self.col = QVBoxLayout(body)
        self.col.setContentsMargins(24, 16, 14, 24)
        self.col.setSpacing(0)
        scroll.setWidget(body)
        side_lay.addWidget(scroll)
        root.addWidget(self.side)
        self._anim = QPropertyAnimation(self.side, b"maximumWidth", self)
        self._anim.setDuration(180)
        self._anim.setEasingCurve(QEasingCurve.OutCubic)
        self._anim.setEndValue(0)
        self._anim.finished.connect(self._panel_settled)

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
        self.kind = Segmented(["Dessiné", "Image"], 0)
        self.kind.changed.connect(self._kind)
        c.addWidget(self.kind)
        self.layers_note = QLabel("")
        self.layers_note.setWordWrap(True)
        self.layers_note.setStyleSheet(f"color: {T.TEXT_3}; font-size: 12px; padding-top: 8px;")
        c.addWidget(self.layers_note)
        self.empty_note = QLabel("Rien ne s'affiche : active une branche, le point central ou le cercle.")
        self.empty_note.setWordWrap(True)
        self.empty_note.setStyleSheet(f"color: {T.DANGER}; font-size: 12px; padding-top: 8px;")
        self.empty_note.hide()
        c.addWidget(self.empty_note)
        c.addSpacing(16)

        # -- dessiné --
        self.shape_box = QWidget()
        sb = QVBoxLayout(self.shape_box)
        sb.setContentsMargins(0, 0, 0, 0)
        sb.setSpacing(0)
        branches = Collapsible("Branches", open=True)
        arms_row = QHBoxLayout()
        arms_row.setContentsMargins(0, 4, 0, 8)
        self.arms = ArmPicker()
        self.arms.changed.connect(self._arms)
        arms_row.addWidget(self.arms)
        hint = QLabel("Clique sur une branche pour l'activer ou la couper")
        hint.setWordWrap(True)
        hint.setStyleSheet(f"color: {T.TEXT_3}; font-size: 12px;")
        arms_row.addWidget(hint, 1)
        branches.body.addLayout(arms_row)
        for f in ("length", "thickness", "gap", "rotation"):
            self._slider(f, branches.body)
        sb.addWidget(branches)

        dot = Collapsible("Point central")
        self.dot = self._switch_row("Afficher", "dot", dot.body)
        self.dot_shape = Segmented(["Carré", "Rond"], 0)
        self.dot_shape.setFixedWidth(160)
        self.dot_shape.changed.connect(lambda i: self._set("dot_round", i == 1))
        self.rows["dot_round"] = Row("Forme", self.dot_shape)
        dot.body.addWidget(self.rows["dot_round"])
        self._slider("dot_size", dot.body)
        sb.addWidget(dot)

        ring = Collapsible("Cercle")
        self.ring = self._switch_row("Afficher", "ring", ring.body)
        self._slider("ring_radius", ring.body)
        self._slider("ring_thickness", ring.body)
        sb.addWidget(ring)
        c.addWidget(self.shape_box)

        # -- image --
        self.image_box = Collapsible("Image", open=True)
        pick = QHBoxLayout()
        pick.setContentsMargins(0, 4, 0, 0)
        self.pick_btn = button("Choisir une image", "image")
        self.pick_btn.clicked.connect(self._choose_image)
        pick.addWidget(self.pick_btn)
        pick.addStretch(1)
        self.image_box.body.addLayout(pick)
        self.image_name = QLabel("")
        self.image_name.setStyleSheet(f"color: {T.TEXT_3}; font-size: 12px; padding: 8px 0;")
        self.image_box.body.addWidget(self.image_name)
        self._slider("image_scale", self.image_box.body)
        c.addWidget(self.image_box)

        # -- apparence --
        look = Collapsible("Apparence", open=True)
        self.appearance_shape = QWidget()
        ab = QVBoxLayout(self.appearance_shape)
        ab.setContentsMargins(0, 0, 0, 0)
        ab.setSpacing(0)
        self.color = ColorSwatch()
        self.color.changed.connect(lambda v: self._set("color", v))
        ab.addWidget(Row("Couleur", self.color))
        look.body.addWidget(self.appearance_shape)
        self._slider("opacity", look.body)
        self.outline_box = QWidget()
        ob = QVBoxLayout(self.outline_box)
        ob.setContentsMargins(0, 0, 0, 0)
        ob.setSpacing(0)
        self.outline = self._switch_row("Contour", "outline", ob)
        self._slider("outline_thickness", ob)
        self.outline_color = ColorSwatch("#000000")
        self.outline_color.changed.connect(lambda v: self._set("outline_color", v))
        ob.addWidget(Row("Couleur", self.outline_color))
        look.body.addWidget(self.outline_box)
        c.addWidget(look)

        # -- position --
        pos = Collapsible("Position")
        self._slider("offset_x", pos.body)
        self._slider("offset_y", pos.body)
        rec = QHBoxLayout()
        rec.setContentsMargins(0, 8, 0, 0)
        reset = button("Recentrer", "reset", "quiet")
        reset.clicked.connect(self._recenter)
        rec.addWidget(reset)
        rec.addStretch(1)
        pos.body.addLayout(rec)
        c.addWidget(pos)
        c.addStretch(1)

    # ------------------------------------------------------------------ panneau de réglages
    def toggle_panel(self):
        self.set_panel_open(not self.panel_open)

    @property
    def panel_open(self) -> bool:
        return self._anim.endValue() == PANEL_W

    def set_panel_open(self, v: bool, animate: bool = True):
        self._anim.stop()
        self.edit_btn.setText("Terminé" if v else "Modifier le viseur")
        self.edit_btn.setStyleSheet(self._btn_style(v))
        self.edit_btn.setIcon(make_icon("sliders", T.TEXT_2 if v else T.BG))
        if v:
            self.side.show()
        if not animate:
            self.side.setMaximumWidth(PANEL_W if v else 0)
            self.side.setVisible(v)
            self._anim.setEndValue(PANEL_W if v else 0)
            return
        self._anim.setStartValue(self.side.maximumWidth())
        self._anim.setEndValue(PANEL_W if v else 0)
        self._anim.start()

    def _panel_settled(self):
        if self._anim.endValue() == 0:
            self.side.hide()

    @staticmethod
    def _btn_style(open_: bool) -> str:
        base = "border-radius: 8px; padding: 0 16px; font-size: 13px;"
        if open_:
            return (f"QPushButton {{ background: {T.SURFACE}; color: {T.TEXT}; border: 1px solid {T.LINE}; {base} }}"
                    f"QPushButton:hover {{ background: {T.RAISED}; border-color: {T.TEXT_3}; }}")
        return (f"QPushButton {{ background: {T.TEXT}; color: {T.BG}; border: none; {base} }}"
                f"QPushButton:hover {{ background: #FFFFFF; }}")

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
        n = len(ch.layers)
        self.layers_note.setVisible(n > 0)
        self.empty_note.setVisible(not self._has_visible_part(ch))
        self.layers_note.setText(f"Ce viseur a {n} couche{'s' if n > 1 else ''} de plus (import). "
                                 "Les réglages ci-dessous modifient la première.")
        self.image_name.setText(ch.image_path.replace("\\", "/").split("/")[-1] if ch.image_path else "Aucune image choisie")
        self._loading = False
        self._refresh_visibility()
        self.preview.set_crosshair(ch)

    @staticmethod
    def _has_visible_part(ch) -> bool:
        if ch.kind == "image":
            return bool(ch.image_path)
        return any((ch.arm_top, ch.arm_right, ch.arm_bottom, ch.arm_left, ch.dot, ch.ring)) or bool(ch.layers)

    def _refresh_visibility(self):
        ch = self.store.current
        self.empty_note.setVisible(not self._has_visible_part(ch))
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
        ch = self.store.current
        setattr(ch, field, value)
        if field in SHARED_FIELDS:            # l'apparence vaut pour toutes les couches d'un viseur importé
            for layer in ch.layers:
                layer[field] = value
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
        if not path:
            return
        try:
            imported = self.store.import_image(path)
        except (ValueError, OSError):
            self.image_name.setText("Cette image n'a pas pu être lue.")
            return
        self.store.current.image_path = imported
        self.store.current.kind = "image"
        self.load()
        self.changed.emit()
