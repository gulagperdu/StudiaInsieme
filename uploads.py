"""Safe handling of uploaded files (extension whitelist, signature check, random name)."""
import uuid
from pathlib import Path

from flask import current_app
from werkzeug.utils import secure_filename

from constants import ALLOWED_EXTENSIONS

# First bytes of a genuine file of each type ("magic numbers").
SIGNATURES = {
    "pdf": (b"%PDF-",),
    "png": (b"\x89PNG\r\n\x1a\n",),
    "jpg": (b"\xff\xd8\xff",),
    "jpeg": (b"\xff\xd8\xff",),
}


class UploadError(Exception):
    """Raised with a message in Italian, ready to be shown to the user."""


def save_upload(storage):
    """Validate and store an uploaded file.

    Returns (clean_original_name, stored_name) or None when no file was sent.
    """
    if storage is None or not storage.filename:
        return None

    clean_name = secure_filename(storage.filename)  # removes paths and strange characters
    extension = clean_name.rsplit(".", 1)[-1].lower() if "." in clean_name else ""
    if extension not in ALLOWED_EXTENSIONS:
        raise UploadError("Formato non consentito: puoi caricare solo file PDF, PNG o JPG.")

    header = storage.stream.read(8)
    storage.stream.seek(0)
    if not any(header.startswith(sig) for sig in SIGNATURES[extension]):
        raise UploadError("Il contenuto del file non corrisponde al formato dichiarato.")

    # The stored name is random: the user can never choose where the file goes.
    stored_name = f"{uuid.uuid4().hex}.{extension}"
    storage.save(Path(current_app.config["UPLOAD_DIR"]) / stored_name)
    return clean_name, stored_name


def delete_upload(stored_name):
    if not stored_name:
        return
    path = Path(current_app.config["UPLOAD_DIR"]) / Path(stored_name).name
    try:
        path.unlink()
    except FileNotFoundError:
        pass
