from pathlib import Path

from PyInstaller.utils.hooks import copy_metadata

root = Path(SPECPATH).resolve().parents[1]
frontend = root / "frontend"
fixture_names = (
    "architecture-columns-r2000.dxf",
    "structure-columns-r2000.dxf",
    "dimensions-r2000.dxf",
)
datas = [
    (str(frontend / filename), "frontend")
    for filename in ("index.html", "app.js", "style.css", "studio.html", "studio.js", "studio.css")
]
datas += [(str(frontend / "cad/dist"), "frontend/cad/dist")]
datas += [(str(root / "gateway/fixtures" / name), "gateway/fixtures") for name in fixture_names]
datas += copy_metadata("building-ai-studio")

analysis = Analysis(
    [str(Path(SPECPATH) / "launcher.py")],
    pathex=[str(root)],
    datas=datas,
    excludes=["pytest", "ruff"],
)
archive = PYZ(analysis.pure)
exe = EXE(
    archive, analysis.scripts, [], exclude_binaries=True,
    name="BuildingAIStudio", console=True, upx=False,
)
collection = COLLECT(
    exe, analysis.binaries, analysis.datas, upx=False, name="Building-AI-Studio",
)
