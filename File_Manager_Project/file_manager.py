import os
import shutil
import fnmatch
import datetime

LOG_FILE = "file_operations.log"

# Category mapping for automatic organization
FILE_CATEGORIES = {
    "Documents": [".pdf", ".doc", ".docx", ".txt", ".xlsx", ".xls", ".csv", ".ppt", ".pptx"],
    "Images": [".jpg", ".jpeg", ".png", ".gif", ".bmp", ".svg", ".webp"],
    "Videos": [".mp4", ".mkv", ".avi", ".mov", ".wmv", ".flv"],
    "Archives": [".zip", ".rar", ".7z", ".tar", ".gz"],
    "Audio": [".mp3", ".wav", ".aac", ".flac", ".ogg"],
    "Programs_Code": [".py", ".java", ".cpp", ".c", ".html", ".css", ".js", ".exe", ".msi"]
}

def log_action(action_details):
    """Records all file actions with timestamps for audit and safety tracking."""
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(LOG_FILE, "a", encoding="utf-8") as log:
        log.write(f"[{timestamp}] {action_details}\n")

def format_size(bytes_size):
    """Converts raw bytes into human-readable KB/MB/GB format."""
    for unit in ["B", "KB", "MB", "GB"]:
        if bytes_size < 1024:
            return f"{bytes_size:.2f} {unit}"
        bytes_size /= 1024
    return f"{bytes_size:.2f} TB"

def get_valid_directory():
    """Prompts user for a target directory path (defaults to current directory if blank)."""
    path = input("Enter target folder path (press Enter for current folder): ").strip()
    if not path:
        path = os.getcwd()
    if not os.path.isdir(path):
        print("❌ Error: Directory does not exist!")
        return None
    return path

def auto_organize_directory():
    """Bullet 1 & 2: Categorizes and sorts unorganized files into dedicated folders."""
    target_dir = get_valid_directory()
    if not target_dir:
        return

    files = [f for f in os.listdir(target_dir) if os.path.isfile(os.path.join(target_dir, f))]
    # Exclude script and log file from being moved
    files = [f for f in files if f not in ["file_manager.py", LOG_FILE]]

    if not files:
        print("ℹ️ No loose files found to organize in this directory.")
        return

    print(f"\n📂 Found {len(files)} files in '{target_dir}'.")
    confirm = input("Proceed with automatic categorization into folders? (y/n): ").strip().lower()
    if confirm != "y":
        print("⚠️ Operation cancelled.")
        return

    moved_count = 0
    for filename in files:
        file_path = os.path.join(target_dir, filename)
        ext = os.path.splitext(filename)[1].lower()

        destination_folder = "Others"
        for category, extensions in FILE_CATEGORIES.items():
            if ext in extensions:
                destination_folder = category
                break

        dest_dir_path = os.path.join(target_dir, destination_folder)
        os.makedirs(dest_dir_path, exist_ok=True)
        dest_file_path = os.path.join(dest_dir_path, filename)

        # Handle duplicate filenames safely
        if os.path.exists(dest_file_path):
            base, extension = os.path.splitext(filename)
            timestamp = datetime.datetime.now().strftime("%H%M%S")
            dest_file_path = os.path.join(dest_dir_path, f"{base}_{timestamp}{extension}")

        shutil.move(file_path, dest_file_path)
        log_action(f"AUTO-ORGANIZE: Moved '{filename}' -> '{destination_folder}/'")
        moved_count += 1

    print(f"✅ Successfully organized {moved_count} files into categorized folders!")

def create_file_or_folder():
    """Bullet 3: Create a new file or directory."""
    target_dir = get_valid_directory()
    if not target_dir:
        return

    choice = input("Create (1) New File or (2) New Folder? Enter 1 or 2: ").strip()
    name = input("Enter name (e.g., notes.txt or Project_Docs): ").strip()
    full_path = os.path.join(target_dir, name)

    if os.path.exists(full_path):
        print("⚠️ An item with that name already exists!")
        return

    if choice == "1":
        content = input("Enter optional text content (or press Enter for empty file): ")
        with open(full_path, "w", encoding="utf-8") as f:
            f.write(content)
        print(f"✅ File '{name}' created successfully.")
        log_action(f"CREATE FILE: '{full_path}'")
    elif choice == "2":
        os.makedirs(full_path)
        print(f"✅ Folder '{name}' created successfully.")
        log_action(f"CREATE FOLDER: '{full_path}'")
    else:
        print("⚠️ Invalid selection.")

def rename_item():
    """Bullet 3: Rename a file or folder with safety confirmation."""
    target_dir = get_valid_directory()
    if not target_dir:
        return

    old_name = input("Enter exact current file/folder name: ").strip()
    old_path = os.path.join(target_dir, old_name)

    if not os.path.exists(old_path):
        print("❌ Error: File or folder not found!")
        return

    new_name = input("Enter new name: ").strip()
    new_path = os.path.join(target_dir, new_name)

    confirm = input(f"Confirm rename '{old_name}' -> '{new_name}'? (y/n): ").strip().lower()
    if confirm == "y":
        os.rename(old_path, new_path)
        print("✅ Renamed successfully.")
        log_action(f"RENAME: '{old_name}' -> '{new_name}' in '{target_dir}'")
    else:
        print("⚠️ Rename cancelled.")

def batch_move_or_copy():
    """Bullet 3: Batch move or copy files matching a wildcard pattern."""
    src_dir = get_valid_directory()
    if not src_dir:
        return

    pattern = input("Enter wildcard pattern to match (e.g., *.pdf, *.jpg, test_*): ").strip()
    matched_files = [
        f for f in os.listdir(src_dir)
        if os.path.isfile(os.path.join(src_dir, f)) and fnmatch.fnmatch(f, pattern)
    ]

    if not matched_files:
        print(f"ℹ️ No files matched pattern '{pattern}'.")
        return

    print(f"\n🔍 Matched {len(matched_files)} files: {', '.join(matched_files)}")
    action = input("Choose action: (M)ove or (C)opy? ").strip().upper()
    if action not in ["M", "C"]:
        print("⚠️ Invalid action.")
        return

    dest_dir = input("Enter destination folder path: ").strip()
    if not os.path.isdir(dest_dir):
        create_dest = input("Destination folder doesn't exist. Create it? (y/n): ").strip().lower()
        if create_dest == "y":
            os.makedirs(dest_dir, exist_ok=True)
        else:
            return

    confirm = input(f"Confirm batch {'MOVE' if action == 'M' else 'COPY'} of {len(matched_files)} files? (y/n): ").strip().lower()
    if confirm != "y":
        print("⚠️ Batch operation cancelled.")
        return

    for f in matched_files:
        src_path = os.path.join(src_dir, f)
        dst_path = os.path.join(dest_dir, f)
        if action == "M":
            shutil.move(src_path, dst_path)
        else:
            shutil.copy2(src_path, dst_path)

    op_word = "Moved" if action == "M" else "Copied"
    print(f"✅ Successfully {op_word.lower()} {len(matched_files)} files to '{dest_dir}'.")
    log_action(f"BATCH {op_word.upper()}: {len(matched_files)} files matching '{pattern}' -> '{dest_dir}'")

def delete_with_safety():
    """Bullet 3: Delete single or wildcard-matched files with strict confirmation."""
    target_dir = get_valid_directory()
    if not target_dir:
        return

    pattern = input("Enter filename or wildcard to delete (e.g., old_file.txt or *.tmp): ").strip()
    matched = [
        f for f in os.listdir(target_dir)
        if fnmatch.fnmatch(f, pattern) and f not in ["file_manager.py", LOG_FILE]
    ]

    if not matched:
        print("ℹ️ No matching files/folders found.")
        return

    print("\n⚠️ WARNING: The following items will be PERMANENTLY deleted:")
    for item in matched:
        print(f"   - {item}")

    confirm = input("Type 'DELETE' to confirm permanent deletion: ").strip()
    if confirm != "DELETE":
        print("✅ Deletion aborted safely.")
        return

    for item in matched:
        item_path = os.path.join(target_dir, item)
        if os.path.isfile(item_path):
            os.remove(item_path)
        elif os.path.isdir(item_path):
            shutil.rmtree(item_path)
        log_action(f"DELETE: Permanently removed '{item}' from '{target_dir}'")

    print(f"🗑️ Deleted {len(matched)} item(s).")

def search_and_sort_files():
    """Bullet 4: Fast wildcard searching and sorting by size, date, or extension."""
    target_dir = get_valid_directory()
    if not target_dir:
        return

    pattern = input("Enter wildcard search pattern (press Enter for all '*'): ").strip() or "*"
    recursive = input("Search inside subfolders too? (y/n): ").strip().lower() == "y"

    results = []
    if recursive:
        for root, _, files in os.walk(target_dir):
            for f in files:
                if fnmatch.fnmatch(f, pattern):
                    results.append(os.path.join(root, f))
    else:
        for f in os.listdir(target_dir):
            full_p = os.path.join(target_dir, f)
            if os.path.isfile(full_p) and fnmatch.fnmatch(f, pattern):
                results.append(full_p)

    if not results:
        print(f"ℹ️ No files found matching '{pattern}'.")
        return

    print("\nSort results by:")
    print("1. File Size (Largest first)")
    print("2. Modification Date (Newest first)")
    print("3. File Extension (Alphabetical)")
    sort_choice = input("Choose sorting option (1-3, default 1): ").strip() or "1"

    if sort_choice == "1":
        results.sort(key=lambda x: os.path.getsize(x), reverse=True)
    elif sort_choice == "2":
        results.sort(key=lambda x: os.path.getmtime(x), reverse=True)
    elif sort_choice == "3":
        results.sort(key=lambda x: os.path.splitext(x)[1].lower())

    print(f"\n📊 Found {len(results)} matching file(s):")
    print("-" * 85)
    print(f"{'Filename':<32} | {'Ext':<8} | {'Size':<12} | {'Last Modified'}")
    print("-" * 85)
    for file_path in results:
        name = os.path.basename(file_path)
        if len(name) > 30:
            name = name[:27] + "..."
        ext = os.path.splitext(file_path)[1].lower() or "None"
        size = format_size(os.path.getsize(file_path))
        mtime = datetime.datetime.fromtimestamp(os.path.getmtime(file_path)).strftime("%Y-%m-%d %H:%M")
        print(f"{name:<32} | {ext:<8} | {size:<12} | {mtime}")
    print("-" * 85)

def main():
    while True:
        print("\n==============================================")
        print("      🗂️  AUTOMATED PYTHON FILE MANAGER")
        print("==============================================")
        print("1. Auto-Organize Directory into Categories")
        print("2. Create New File or Folder")
        print("3. Rename File or Folder (with Confirmation)")
        print("4. Batch Move / Copy Files (Wildcard Support)")
        print("5. Delete Files Safely (Strict Confirmation)")
        print("6. Wildcard Search & Sort (Size / Date / Ext)")
        print("7. Exit")
        print("==============================================")

        choice = input("Select an option (1-7): ").strip()

        if choice == "1":
            auto_organize_directory()
        elif choice == "2":
            create_file_or_folder()
        elif choice == "3":
            rename_item()
        elif choice == "4":
            batch_move_or_copy()
        elif choice == "5":
            delete_with_safety()
        elif choice == "6":
            search_and_sort_files()
        elif choice == "7":
            print("Exiting File Manager. Goodbye!")
            break
        else:
            print("⚠️ Invalid choice. Enter a number between 1 and 7.")

if __name__ == "__main__":
    main()
