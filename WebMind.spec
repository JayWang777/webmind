# -*- mode: python ; coding: utf-8 -*-

a = Analysis(
    ['run.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('static', 'static'),
        ('titles.json', '.'),
        ('.env', '.'),
        (r'C:\Users\Wangc\AppData\Local\Python\pythoncore-3.14-64\Lib\site-packages\rfc3987_syntax', 'rfc3987_syntax'),
    ],
    hiddenimports=[
        'sentence_transformers',
        'chromadb',
        'pdfplumber',
        'markdown',
        'flask',
        'bs4',
        'requests',
        'dotenv',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    name='WebMind',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='app.ico',
)
