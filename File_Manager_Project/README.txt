# 🗂️ Automated Python File Manager

A command-line file management and directory organization system built using Python's standard libraries (`os`, `shutil`, `fnmatch`, `datetime`). It automates sorting unorganized directories, performs batch file operations with safety confirmations, and provides fast wildcard search and multi-criteria sorting.

---

## ✨ Key Features

* **Automated Directory Categorization:** Scans unorganized folders and automatically sorts files into dedicated subdirectories (`Documents`, `Images`, `Videos`, `Archives`, `Audio`, `Programs_Code`, and `Others`) based on file extensions, with built-in duplicate filename handling.
* **Safe File & Folder Operations:** Supports creating files/directories, renaming items, batch moving, batch copying, and permanent deletion—enforcing explicit user confirmation prompts (`y/n` or `DELETE`) before modifying data.
* **Fast Wildcard Searching:** Uses `fnmatch` pattern matching (e.g., `*.pdf`, `report_*`) across single directories or recursively through subdirectories.
* **Multi-Criteria Sorting:** Sorts and displays search results in a formatted table by **File Size**, **Modification Date**, or **File Extension**.
* **Audit & Operations Logging:** Automatically logs every file movement, rename, creation, and deletion with timestamps into `file_operations.log` for traceability.

---

## 📁 Project Structure

```text
File_Manager_Project/
│
├── file_manager.py        # Main Python application
├── file_operations.log    # Auto-generated timestamped audit log
├── test_messy_folder/     # Sample directory used for testing organization & search
└── README.md              # Project documentation
```

---

## ⚙️ Prerequisites & Setup

* **Python 3.x** installed on your system.
* **Zero External Dependencies:** Uses only Python built-in modules (`os`, `shutil`, `fnmatch`, `datetime`).

### How to Run
1. Open your terminal or command prompt and navigate to the project folder:
   ```bash
   cd File_Manager_Project
   ```
2. Run the application:
   ```bash
   python file_manager.py
   ```

---

## 🖥️ Usage Menu

Once started, select an option from the interactive menu:

1. **Auto-Organize Directory into Categories** – Sorts loose files into categorized folders.
2. **Create New File or Folder** – Creates a new text file (with optional content) or directory.
3. **Rename File or Folder** – Safely renames a target file or folder after confirmation.
4. **Batch Move / Copy Files** – Moves or copies multiple files matching a wildcard pattern (e.g., `*.jpg`).
5. **Delete Files Safely** – Removes single or wildcard-matched files only after typing `DELETE`.
6. **Wildcard Search & Sort** – Searches files by pattern and sorts by size, date, or extension.
7. **Exit** – Closes the application.
