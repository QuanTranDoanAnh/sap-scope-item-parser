import zipfile
from pathlib import Path
from uuid import uuid4


SUPPORTED_EXTENSIONS = {".pdf", ".docx"}


def save_uploaded_zip(uploaded_file, upload_dir: Path) -> Path:
    upload_dir.mkdir(parents=True, exist_ok=True)

    package_id = str(uuid4())
    zip_path = upload_dir / f"{package_id}_{uploaded_file.name}"

    with open(zip_path, "wb") as f:
        f.write(uploaded_file.getbuffer())

    return zip_path


def extract_zip(zip_path: Path, extract_base_dir: Path) -> list[Path]:
    extract_dir = extract_base_dir / zip_path.stem
    extract_dir.mkdir(parents=True, exist_ok=True)

    extracted_files: list[Path] = []

    with zipfile.ZipFile(zip_path, "r") as zip_ref:
        zip_ref.extractall(extract_dir)

    for path in extract_dir.rglob("*"):
        if path.is_file() and path.suffix.lower() in SUPPORTED_EXTENSIONS:
            extracted_files.append(path)

    return extracted_files
