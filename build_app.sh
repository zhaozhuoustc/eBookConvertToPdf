#!/bin/bash
# Get CustomTkinter path
CTK_PATH=$(python3 -c "import os; import customtkinter; print(os.path.dirname(customtkinter.__file__))")

echo "Packaging app..."
echo "CustomTkinter found at: $CTK_PATH"

# Run PyInstaller
# --onedir: Create a directory (faster startup than --onefile)
# --windowed: macOS .app bundle, no console
# --clean: Clean cache
pyinstaller --noconfirm --onedir --windowed --clean \
    --name "eBookConverter" \
    --add-data "$CTK_PATH:customtkinter" \
    app.py

echo "Build complete. Check dist/eBookConverter.app"
