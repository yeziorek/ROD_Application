# PyInstaller spec file for ROD Manager
# Generate with: pyinstaller rod_manager.spec

block_cipher = None

from PyInstaller.utils.hooks import collect_submodules

a = Analysis([
    'rod_manager/ui/app.py'
],
    pathex=[],
    binaries=[],
    datas=[('rod_manager/templates/*.html','templates')],
    hiddenimports=collect_submodules('rod_manager'),
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)
exe = EXE(pyz,
          a.scripts,
          a.binaries,
          a.zipfiles,
          a.datas,
          name='RODManager',
          console=False)
