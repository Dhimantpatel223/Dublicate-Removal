# Smart Duplicate File Finder

A professional Windows desktop application to find and safely remove duplicate files.

## Features
- Select multiple folders or entire drives for scanning.
- Ultra-fast 2-stage scanning engine (Size Grouping -> Chunked SHA256 Hashing).
- Identifies true duplicates even if filenames or extensions differ.
- Modern, responsive Dark Mode UI built with PySide6.
- SQLite database to save and review past scan results.
- Safe deletion (moves files to the Windows Recycle Bin).
- CSV export for reporting.
- Dashboard with statistics on wasted storage.

## Requirements
- Python 3.8+
- Windows OS (for Recycle Bin integration via `send2trash`)

## Installation & Setup
1. Clone or download this repository.
2. Create a virtual environment (optional but recommended):
   ```bash
   python -m venv venv
   venv\Scripts\activate
   ```
3. Install the required dependencies:
   ```bash
   pip install PySide6 send2trash
   ```

## Running the Application
```bash
python main.py
```

## Building a Windows Executable (.exe)
To package this application into a standalone `.exe` file that can be distributed without requiring Python to be installed on the target machine, use `PyInstaller`.

1. Install PyInstaller:
   ```bash
   pip install pyinstaller
   ```
2. Build the executable (this hides the console window and packages everything into a single file or directory):
   ```bash
   pyinstaller --noconfirm --windowed --name "SmartDuplicateFinder" main.py
   ```
   *(Note: For a single-file executable, add `--onefile`, but it will take longer to start up. A directory build is recommended for GUI apps).*
3. The executable will be available in the `dist\SmartDuplicateFinder` folder. You can create a shortcut to `SmartDuplicateFinder.exe` and distribute the folder.
