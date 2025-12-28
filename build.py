import PyInstaller.__main__
import customtkinter
import os
import shutil

# Get CustomTkinter path
ctk_path = os.path.dirname(customtkinter.__file__)
print(f"CustomTkinter path: {ctk_path}")

# Run PyInstaller
PyInstaller.__main__.run([
    'app.py',
    '--noconfirm',
    '--onedir',   # One directory bundle (faster startup)
    '--windowed', # No console
    '--clean',
    '--name', 'eBookConverter',
    '--add-data', f'{ctk_path}:customtkinter',
    '--hidden-import', 'reportlab.graphics.barcode.code128',
    '--hidden-import', 'reportlab.graphics.barcode.code39',
    '--hidden-import', 'reportlab.graphics.barcode.code93',
    '--hidden-import', 'reportlab.graphics.barcode.common',
    '--hidden-import', 'reportlab.graphics.barcode.usps',
    '--hidden-import', 'reportlab.graphics.barcode.usps4s',
    '--hidden-import', 'reportlab.graphics.barcode.eanbc',
    '--hidden-import', 'reportlab.graphics.barcode.fourstate',
    '--hidden-import', 'reportlab.graphics.barcode.qrencoder',
    '--hidden-import', 'reportlab.graphics.barcode.ecc200datamatrix',
    '--hidden-import', 'reportlab.graphics.barcode.lto',
    '--hidden-import', 'reportlab.graphics.barcode.qr',
    '--hidden-import', 'reportlab.graphics.barcode.dmtx',
    '--hidden-import', 'reportlab.graphics.barcode.widgets',
])

print("Build complete.")
