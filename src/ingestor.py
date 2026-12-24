# src/ingestor.py
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import List

IGNORED_DIRS = {'.git', 'node_modules', 'venv', '.venv', '__pycache__',
                'dist', 'build', '.next', 'vendor'}
IGNORED_FILES = {'package-lock.json', 'yarn.lock', 'poetry.lock'}
MINIFIED_SUFFIX = '.min.js'
MAX_FILE_SIZE = 100 * 1024

PY_EXTS = {'.py'}
JS_EXTS = {'.js', '.ts', '.tsx'}
CPP_EXTS = {'.cpp', '.h'}
JAVA_EXTS = {'.java'}
SUPPORTED_EXTS = PY_EXTS | JS_EXTS | CPP_EXTS | JAVA_EXTS


def clone_repo(repo_url: str) -> Path:
    tmp_dir = Path(tempfile.mkdtemp())
    result = subprocess.run(
        ['git', 'clone', '--depth', '1', repo_url, str(tmp_dir)],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(f'git clone failed: {result.stderr}')
    return tmp_dir


def _is_binary(file_path: Path) -> bool:
    try:
        with open(file_path, 'rb') as fp:
            chunk = fp.read(1024)
            return b'\x00' in chunk
    except Exception:
        return True


def _valid_file(file_path: Path) -> bool:
    if file_path.suffix.lower() not in SUPPORTED_EXTS:
        return False
    if file_path.name in IGNORED_FILES:
        return False
    if file_path.name.endswith(MINIFIED_SUFFIX):
        return False
    if file_path.stat().st_size > MAX_FILE_SIZE:
        return False
    return not _is_binary(file_path)


def collect_files(root: Path) -> List[Path]:
    files = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in IGNORED_DIRS]
        for fname in filenames:
            fp = Path(dirpath) / fname
            if _valid_file(fp):
                files.append(fp)
    return files


def clean(tmp_dir: Path) -> None:
    shutil.rmtree(tmp_dir, ignore_errors=True)
