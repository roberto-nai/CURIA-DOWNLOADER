"""Utility functions for the InfoCuria scraper project."""

from pathlib import Path
from typing import Union


def create_directory_with_gitkeep(
    directory: Union[str, Path],
    create_gitkeep: bool = False,
) -> Path:
    """Ensure that a directory exists and optionally create a .gitkeep file.

    Args:
        directory: Directory path to verify or create.
        create_gitkeep: When True, create a .gitkeep file inside the directory.

    Returns:
        The directory path as a ``Path`` object.

    Raises:
        NotADirectoryError: If the path exists but is not a directory.
    """
    dir_path = Path(directory)

    if dir_path.exists() and not dir_path.is_dir():
        raise NotADirectoryError(f"Path exists but is not a directory: {dir_path}")

    dir_path.mkdir(parents=True, exist_ok=True)

    if create_gitkeep:
        gitkeep_path = dir_path / ".gitkeep"
        gitkeep_path.touch(exist_ok=True)

    return dir_path
