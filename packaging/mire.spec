# PyInstaller : programme autonome (sans Python installé).
# Lancer depuis la racine du projet :  .venv\Scripts\pyinstaller packaging\mire.spec --noconfirm
from pathlib import Path

ROOT = Path(SPECPATH).parent

datas = [(str(ROOT / "assets" / "icon.ico"), "assets"), (str(ROOT / "assets" / "icon.png"), "assets")]

a = Analysis(
    [str(ROOT / "main.py")],
    pathex=[str(ROOT)],
    datas=datas,
    excludes=["tkinter", "matplotlib", "PIL", "pytest", "IPython", "numpy",
              "PySide6.QtQml", "PySide6.QtQuick", "PySide6.QtPdf", "PySide6.QtSvg", "PySide6.QtOpenGL",
              "PySide6.Qt3DCore", "PySide6.QtWebEngineCore", "PySide6.QtMultimedia", "PySide6.QtDesigner"],
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, [],
    exclude_binaries=True,
    name="Mire",
    console=False,
    icon=str(ROOT / "assets" / "icon.ico"),
)
coll = COLLECT(exe, a.binaries, a.datas, name="Mire", upx=False)
