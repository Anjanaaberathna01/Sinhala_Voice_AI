
import os
import shutil
from pathlib import Path
from sys import path

from backend.services.file_security_service import validate_path
from backend.services.folder_permission_service import (
    get_authorized_folders
)

def _check_path_access(target_path: str, must_exist: bool = False) -> dict:
    """
    Check whether ARIA has permission to access a path.
    Uses the dynamic authorized_folders database.
    """
    return validate_path(target_path, must_exist=must_exist)


def list_folder_contents(folder_path: str) -> dict:
    """List files and subfolders in a directory."""

    try:
        access = _check_path_access(folder_path, must_exist=True)

        if access["status"] != "success":
            return access

        path = Path(access["path"])

        if not path.exists():
            return {
                "status": "error",
                "message": "Folder does not exist."
            }

        if not path.is_dir():
            return {
                "status": "error",
                "message": "The provided path is not a folder."
            }

        folders = []
        files = []

        with os.scandir(path) as entries:
            for entry in entries:
                try:
                    if entry.is_dir(follow_symlinks=False):
                        folders.append(entry.name)

                    elif entry.is_file(follow_symlinks=False):
                        files.append(entry.name)

                except OSError:
                    continue

        return {
            "status": "success",
            "folder_path": str(path),
            "total_folders": len(folders),
            "total_files": len(files),
            "folders": sorted(folders, key=str.lower),
            "files": sorted(files, key=str.lower)
        }

    except (OSError, ValueError) as e:
        return {
            "status": "error",
            "message": "Unable to read folder contents.",
            "details": str(e)
        }


def list_all_authorized_files() -> dict:
    """
    List files and subfolders from all active
    authorized folders.
    """

    try:
        authorized = get_authorized_folders()

        if authorized["status"] != "success":
            return authorized

        folders = authorized["folders"]

        if not folders:
            return {
                "status": "success",
                "total_authorized_folders": 0,
                "total_files": 0,
                "total_subfolders": 0,
                "results": [],
                "message": "No authorized folders available."
            }

        all_results = []
        total_files = 0
        total_subfolders = 0

        for folder in folders:
            folder_path = folder["folder_path"]

            result = list_folder_contents(folder_path)

            if result["status"] != "success":
                continue

            total_files += result["total_files"]
            total_subfolders += result["total_folders"]

            all_results.append(result)

        return {
            "status": "success",
            "total_authorized_folders": len(folders),
            "total_files": total_files,
            "total_subfolders": total_subfolders,
            "results": all_results
        }

    except (OSError, ValueError, RuntimeError, KeyError) as e:
        return {
            "status": "error",
            "message": "Unable to list authorized files.",
            "details": str(e)
        }


def get_folder_info(folder_path: str) -> dict:
    """Get basic information about a folder."""

    try:
        access = _check_path_access(folder_path, must_exist=True)

        if access["status"] != "success":
            return access

        path = Path(access["path"])
        
        if not path.exists():
            return {
                "status": "error",
                "message": "Folder does not exist."
            }

        if not path.is_dir():
            return {
                "status": "error",
                "message": "The provided path is not a folder."
            }

        return {
            "status": "success",
            "folder_name": path.name or str(path),
            "folder_path": str(path),
            "parent_folder": str(path.parent)
        }

    except (OSError, ValueError) as e:
        return {
            "status": "error",
            "message": "Unable to get folder information.",
            "details": str(e)
        }


def open_folder(folder_path: str) -> dict:
    """Open a folder in Windows File Explorer."""

    try:
        access = _check_path_access(folder_path, must_exist=True)

        if access["status"] != "success":
            return access

        path = Path(access["path"])
        
        if not path.exists():
            return {
                "status": "error",
                "message": "Folder does not exist."
            }

        if not path.is_dir():
            return {
                "status": "error",
                "message": "The provided path is not a folder."
            }

        if os.name != "nt":
            return {
                "status": "error",
                "message": "Opening folders is supported on Windows only."
            }

        os.startfile(str(path))

        return {
            "status": "success",
            "message": "Folder opened successfully.",
            "folder_path": str(path)
        }

    except (OSError, ValueError) as e:
        return {
            "status": "error",
            "message": "Unable to open folder.",
            "details": str(e)
        }


def search_files(folder_path: str, query: str) -> dict:
    """Search for files and folders by name."""

    try:
        access = _check_path_access(folder_path, must_exist=True)

        if access["status"] != "success":
            return access

        path = Path(access["path"])

        if not path.exists() or not path.is_dir():
            return {
                "status": "error",
                "message": "Folder does not exist or is invalid."
            }

        if not query or not query.strip():
            return {
                "status": "error",
                "message": "Search query cannot be empty."
            }

        results = []

        for root, dirs, files in os.walk(path):
            dirs[:] = [
                d for d in dirs
                if not (Path(root) / d).is_symlink()
            ]

            for name in dirs + files:
                if query.strip().lower() in name.lower():
                    results.append({
                        "name": name,
                        "path": str(Path(root) / name),
                        "type": (
                            "folder"
                            if (Path(root) / name).is_dir()
                            else "file"
                        )
                    })

        return {
            "status": "success",
            "query": query,
            "total_found": len(results),
            "results": results
        }

    except (OSError, ValueError) as e:
        return {
            "status": "error",
            "message": "Unable to search files.",
            "details": str(e)
        }

def search_all_authorized_folders(query: str) -> dict:
    """
    Search for files and folders across all
    active authorized folders.
    """

    if not query or not query.strip():
        return {
            "status": "error",
            "message": "Search query cannot be empty."
        }

    try:
        authorized = get_authorized_folders()

        if authorized["status"] != "success":
            return authorized

        folders = authorized["folders"]

        if not folders:
            return {
                "status": "success",
                "query": query,
                "total_found": 0,
                "results": [],
                "message": "No authorized folders available."
            }

        all_results = []
        seen_paths = set()

        for folder in folders:

            folder_path = folder["folder_path"]

            result = search_files(
                folder_path,
                query.strip()
            )

            if result["status"] != "success":
                continue

            for item in result["results"]:

                normalized_path = str(
                    Path(item["path"]).resolve()
                ).casefold()

                if normalized_path in seen_paths:
                    continue

                seen_paths.add(normalized_path)
                all_results.append(item)

        return {
            "status": "success",
            "query": query,
            "total_found": len(all_results),
            "results": all_results
        }

    except (OSError, ValueError, RuntimeError) as e:
        return {
            "status": "error",
            "message": "Unable to search authorized folders.",
            "details": str(e)
        }

def find_and_open_file(query: str) -> dict:
    """Find a file in authorized folders and open it."""

    search_result = search_all_authorized_folders(query)

    if search_result["status"] != "success":
        return search_result

    file_results = [
        item for item in search_result["results"]
        if item["type"] == "file"
    ]

    if not file_results:
        return {
            "status": "not_found",
            "message": "No matching file found.",
            "query": query
        }

    if len(file_results) > 1:
        return {
            "status": "multiple_found",
            "message": "Multiple matching files found. Please select one.",
            "results": file_results
        }

    selected_file = file_results[0]

    return open_file(selected_file["path"])


def find_and_open_folder(query: str) -> dict:
    """Find a folder in authorized locations and open it."""

    search_result = search_all_authorized_folders(query)

    if search_result["status"] != "success":
        return search_result

    folder_results = [
        item for item in search_result["results"]
        if item["type"] == "folder"
    ]

    if not folder_results:
        return {
            "status": "not_found",
            "message": "No matching folder found.",
            "query": query
        }

    if len(folder_results) > 1:
        return {
            "status": "multiple_found",
            "message": "Multiple matching folders found. Please select one.",
            "results": folder_results
        }

    selected_folder = folder_results[0]

    return open_folder(selected_folder["path"])


def open_file(file_path: str) -> dict:
    """Open a file using its default Windows application."""

    try:
        access = _check_path_access(file_path, must_exist=True)

        if access["status"] != "success":
            return access

        path = Path(access["path"])

        if not path.exists():
            return {
                "status": "error",
                "message": "File does not exist."
            }

        if not path.is_file():
            return {
                "status": "error",
                "message": "The provided path is not a file."
            }

        if os.name != "nt":
            return {
                "status": "error",
                "message": "Opening files is supported on Windows only."
            }

        os.startfile(str(path))

        return {
            "status": "success",
            "message": "File opened successfully.",
            "file_path": str(path)
        }

    except (OSError, ValueError) as e:
        return {
            "status": "error",
            "message": "Unable to open file.",
            "details": str(e)
        }


def create_folder(parent_path: str, folder_name: str) -> dict:
    """Create a new folder inside the specified parent folder."""

    try:
        access = _check_path_access(parent_path, must_exist=True)

        if access["status"] != "success":
            return access

        parent = Path(access["path"])

        if not parent.exists() or not parent.is_dir():
            return {
                "status": "error",
                "message": "Parent folder does not exist or is invalid."
            }

        if not folder_name or not folder_name.strip():
            return {
                "status": "error",
                "message": "Folder name cannot be empty."
            }

        folder_name = folder_name.strip()

        if folder_name in {".", ".."} or Path(folder_name).name != folder_name:
            return {
                "status": "error",
                "message": "Invalid folder name."
            }

        new_folder = parent / folder_name

        if new_folder.exists():
            return {
                "status": "error",
                "message": "Folder already exists."
            }

        new_folder.mkdir()

        return {
            "status": "success",
            "message": "Folder created successfully.",
            "folder_path": str(new_folder)
        }

    except (OSError, ValueError) as e:
        return {
            "status": "error",
            "message": "Unable to create folder.",
            "details": str(e)
        }


def create_file(folder_path: str, file_name: str, content: str = "") -> dict:
    """Create a new text file with optional content."""

    try:
        access = _check_path_access(folder_path, must_exist=True)

        if access["status"] != "success":
            return access

        folder = Path(access["path"])

        if not folder.exists() or not folder.is_dir():
            return {
                "status": "error",
                "message": "Folder does not exist or is invalid."
            }

        if not file_name or not file_name.strip():
            return {
                "status": "error",
                "message": "File name cannot be empty."
            }

        file_name = file_name.strip()

        if file_name in {".", ".."} or Path(file_name).name != file_name:
            return {
                "status": "error",
                "message": "Invalid file name."
            }

        new_file = folder / file_name

        if new_file.exists():
            return {
                "status": "error",
                "message": "File already exists."
            }

        with new_file.open("x", encoding="utf-8") as file:
            file.write(content)

        return {
            "status": "success",
            "message": "File created successfully.",
            "file_path": str(new_file)
        }

    except (OSError, ValueError) as e:
        return {
            "status": "error",
            "message": "Unable to create file.",
            "details": str(e)
        }


def read_file(file_path: str) -> dict:
    """Read the text content of a file."""

    try:
        access = _check_path_access(file_path, must_exist=True)

        if access["status"] != "success":
            return access

        path = Path(access["path"])

        if not path.exists() or not path.is_file():
            return {
                "status": "error",
                "message": "File does not exist or is invalid."
            }

        with path.open("r", encoding="utf-8") as file:
            content = file.read()

        return {
            "status": "success",
            "file_name": path.name,
            "file_path": str(path),
            "content": content
        }

    except UnicodeDecodeError:
        return {
            "status": "error",
            "message": "This file is not a supported UTF-8 text file."
        }

    except (OSError, ValueError) as e:
        return {
            "status": "error",
            "message": "Unable to read file.",
            "details": str(e)
        }


def search_file_content(folder_path: str, query: str) -> dict:
    """Search for text inside authorized text files."""

    MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB

    try:
        access = _check_path_access(folder_path, must_exist=True)

        if access["status"] != "success":
            return access

        path = Path(access["path"])

        if not path.is_dir():
            return {
                "status": "error",
                "message": "Folder does not exist or is invalid."
            }

        if not query or not query.strip():
            return {
                "status": "error",
                "message": "Search query cannot be empty."
            }

        supported_extensions = {
            ".txt", ".py", ".md", ".json",
            ".csv", ".html", ".css", ".js",
            ".xml", ".log", ".yaml", ".yml"
        }

        results = []
        scanned_files = 0
        skipped_files = 0

        for root, dirs, files in os.walk(path):

            dirs[:] = [
                d for d in dirs
                if not (Path(root) / d).is_symlink()
            ]

            for name in files:
                file_path = Path(root) / name

                if file_path.is_symlink():
                    skipped_files += 1
                    continue

                if file_path.suffix.lower() not in supported_extensions:
                    skipped_files += 1
                    continue

                file_access = _check_path_access(
                    str(file_path),
                    must_exist=True
                )

                if file_access["status"] != "success":
                    skipped_files += 1
                    continue

                # Skip files larger than 10 MB.
                try:
                    file_size = file_path.stat().st_size

                    if file_size > MAX_FILE_SIZE:
                        skipped_files += 1
                        continue

                except OSError:
                    skipped_files += 1
                    continue

                scanned_files += 1

                try:
                    with file_path.open(
                        "r",
                        encoding="utf-8"
                    ) as file:
                        for line_number, line in enumerate(file, start=1):

                            if query.strip().casefold() in line.casefold():
                                results.append({
                                    "file_name": name,
                                    "file_path": str(file_path),
                                    "line_number": line_number,
                                    "matching_text": line.strip()
                                })

                except (UnicodeDecodeError, OSError):
                    skipped_files += 1
                    continue

        return {
            "status": "success",
            "query": query,
            "scanned_files": scanned_files,
            "skipped_files": skipped_files,
            "total_matches": len(results),
            "results": results
        }

    except (OSError, ValueError) as e:
        return {
            "status": "error",
            "message": "Unable to search file contents.",
            "details": str(e)
        }


def append_to_file(file_path: str, content: str) -> dict:
    """Append new text to an existing file."""

    try:
        access = _check_path_access(file_path, must_exist=True)

        if access["status"] != "success":
            return access

        path = Path(access["path"])

        if not path.exists() or not path.is_file():
            return {
                "status": "error",
                "message": "File does not exist or is invalid."
            }

        with path.open("a", encoding="utf-8") as file:
            file.write(content)

        return {
            "status": "success",
            "message": "Content appended successfully.",
            "file_path": str(path)
        }

    except (OSError, ValueError) as e:
        return {
            "status": "error",
            "message": "Unable to append content to file.",
            "details": str(e)
        }


def rename_file(file_path: str, new_name: str) -> dict:
    """Rename an existing file without changing its content."""

    try:
        access = _check_path_access(file_path, must_exist=True)

        if access["status"] != "success":
            return access

        path = Path(access["path"])

        if not path.exists() or not path.is_file():
            return {
                "status": "error",
                "message": "File does not exist or is invalid."
            }

        if not new_name or not new_name.strip():
            return {
                "status": "error",
                "message": "New file name cannot be empty."
            }

        new_name = new_name.strip()

        if new_name in {".", ".."} or Path(new_name).name != new_name:
            return {
                "status": "error",
                "message": "Invalid file name."
            }

        new_path = path.with_name(new_name)

        if new_path.exists():
            return {
                "status": "error",
                "message": "A file or folder with that name already exists."
            }

        path.rename(new_path)

        return {
            "status": "success",
            "message": "File renamed successfully.",
            "old_path": str(path),
            "new_path": str(new_path)
        }

    except (OSError, ValueError) as e:
        return {
            "status": "error",
            "message": "Unable to rename file.",
            "details": str(e)
        }


def rename_folder(folder_path: str, new_name: str) -> dict:
    """Rename an existing folder."""

    try:
        access = _check_path_access(folder_path, must_exist=True)

        if access["status"] != "success":
            return access

        path = Path(access["path"])

        if not path.exists() or not path.is_dir():
            return {
                "status": "error",
                "message": "Folder does not exist or is invalid."
            }

        if not new_name or not new_name.strip():
            return {
                "status": "error",
                "message": "New folder name cannot be empty."
            }

        new_name = new_name.strip()

        if new_name in {".", ".."} or Path(new_name).name != new_name:
            return {
                "status": "error",
                "message": "Invalid folder name."
            }

        new_path = path.with_name(new_name)

        if new_path.exists():
            return {
                "status": "error",
                "message": "A file or folder with that name already exists."
            }

        path.rename(new_path)

        return {
            "status": "success",
            "message": "Folder renamed successfully.",
            "old_path": str(path),
            "new_path": str(new_path)
        }

    except (OSError, ValueError) as e:
        return {
            "status": "error",
            "message": "Unable to rename folder.",
            "details": str(e)
        }


def copy_file(file_path: str, destination_folder: str) -> dict:
    """Copy a file into another folder without overwriting."""

    try:
        source_access = _check_path_access(file_path, must_exist=True)

        if source_access["status"] != "success":
            return source_access

        destination_access = _check_path_access(
            destination_folder,
            must_exist=True
        )

        if destination_access["status"] != "success":
            return destination_access

        source = Path(source_access["path"])
        destination = Path(destination_access["path"])

        if not source.exists() or not source.is_file():
            return {
                "status": "error",
                "message": "Source file does not exist or is invalid."
            }

        if not destination.exists() or not destination.is_dir():
            return {
                "status": "error",
                "message": "Destination folder does not exist or is invalid."
            }

        new_path = destination / source.name

        if new_path.exists():
            return {
                "status": "error",
                "message": "A file with that name already exists."
            }

        shutil.copy2(source, new_path)

        return {
            "status": "success",
            "message": "File copied successfully.",
            "source_path": str(source),
            "destination_path": str(new_path)
        }

    except (OSError, ValueError) as e:
        return {
            "status": "error",
            "message": "Unable to copy file.",
            "details": str(e)
        }


def move_file(file_path: str, destination_folder: str) -> dict:
    """Move a file into another folder without overwriting."""

    try:
       
        source_access = _check_path_access(file_path, must_exist=True)

        if source_access["status"] != "success":
            return source_access

        destination_access = _check_path_access(
            destination_folder,
            must_exist=True
        )

        if destination_access["status"] != "success":
            return destination_access

        source = Path(source_access["path"])
        destination = Path(destination_access["path"])
       
        if not source.exists() or not source.is_file():
            return {
                "status": "error",
                "message": "Source file does not exist or is invalid."
            }

        if not destination.exists() or not destination.is_dir():
            return {
                "status": "error",
                "message": "Destination folder does not exist or is invalid."
            }

        new_path = destination / source.name

        if new_path.exists():
            return {
                "status": "error",
                "message": "A file with that name already exists."
            }

        shutil.move(str(source), str(new_path))

        return {
            "status": "success",
            "message": "File moved successfully.",
            "old_path": str(source),
            "new_path": str(new_path)
        }

    except (OSError, ValueError) as e:
        return {
            "status": "error",
            "message": "Unable to move file.",
            "details": str(e)
        }

def copy_folder(folder_path: str, destination_folder: str) -> dict:
    """Copy a folder and its contents without overwriting."""

    try:
        source_access = _check_path_access(folder_path, must_exist=True)

        if source_access["status"] != "success":
            return source_access

        destination_access = _check_path_access(
            destination_folder,
            must_exist=True
        )

        if destination_access["status"] != "success":
            return destination_access

        source = Path(source_access["path"])
        destination = Path(destination_access["path"])

        if not source.exists() or not source.is_dir():
            return {
                "status": "error",
                "message": "Source folder does not exist or is invalid."
            }

        if not destination.exists() or not destination.is_dir():
            return {
                "status": "error",
                "message": "Destination folder does not exist or is invalid."
            }

        new_path = destination / source.name

        if new_path.exists():
            return {
                "status": "error",
                "message": "A folder with that name already exists."
            }

        shutil.copytree(source, new_path)

        return {
            "status": "success",
            "message": "Folder copied successfully.",
            "source_path": str(source),
            "destination_path": str(new_path)
        }

    except (OSError, ValueError) as e:
        return {
            "status": "error",
            "message": "Unable to copy folder.",
            "details": str(e)
        }

def move_folder(folder_path: str, destination_folder: str) -> dict:
    """Move a folder without overwriting."""

    try:
        source_access = _check_path_access(folder_path, must_exist=True)

        if source_access["status"] != "success":
            return source_access

        destination_access = _check_path_access(
            destination_folder,
            must_exist=True
        )

        if destination_access["status"] != "success":
            return destination_access

        source = Path(source_access["path"])
        destination = Path(destination_access["path"])

        if not source.exists() or not source.is_dir():
            return {
                "status": "error",
                "message": "Source folder does not exist or is invalid."
            }

        if not destination.exists() or not destination.is_dir():
            return {
                "status": "error",
                "message": "Destination folder does not exist or is invalid."
            }

        new_path = destination / source.name

        if new_path.exists():
            return {
                "status": "error",
                "message": "A folder with that name already exists."
            }

        if destination == source or source in destination.parents:
            return {
                "status": "error",
                "message": "Cannot move a folder into itself or its subfolder."
            }

        shutil.move(str(source), str(new_path))

        return {
            "status": "success",
            "message": "Folder moved successfully.",
            "old_path": str(source),
            "new_path": str(new_path)
        }

    except (OSError, ValueError) as e:
        return {
            "status": "error",
            "message": "Unable to move folder.",
            "details": str(e)
        }

def delete_file(file_path: str) -> dict:
    """Delete a file."""

    try:
        access = _check_path_access(file_path, must_exist=True)

        if access["status"] != "success":
            return access

        path = Path(access["path"])

        if not path.exists() or not path.is_file():
            return {
                "status": "error",
                "message": "File does not exist or is invalid."
            }

        path.unlink()

        return {
            "status": "success",
            "message": "File deleted successfully.",
            "deleted_path": str(path)
        }

    except (OSError, ValueError) as e:
        return {
            "status": "error",
            "message": "Unable to delete file.",
            "details": str(e)
        }

def delete_folder(folder_path: str) -> dict:
    """Delete a folder and all its contents."""

    try:
        access = _check_path_access(folder_path, must_exist=True)

        if access["status"] != "success":
            return access

        path = Path(access["path"])

        if not path.exists() or not path.is_dir():
            return {
                "status": "error",
                "message": "Folder does not exist or is invalid."
            }

        shutil.rmtree(path)

        return {
            "status": "success",
            "message": "Folder deleted successfully.",
            "deleted_path": str(path)
        }

    except (OSError, ValueError) as e:
        return {
            "status": "error",
            "message": "Unable to delete folder.",
            "details": str(e)
        }