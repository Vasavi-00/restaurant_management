import os
from django.core.exceptions import ValidationError
from PIL import Image, UnidentifiedImageError


MAX_IMAGE_SIZE_BYTES = 5 * 1024 * 1024  # 5 MB
ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
ALLOWED_IMAGE_FORMATS = {"JPEG", "PNG", "WEBP"}


def validate_uploaded_image(uploaded_file):
    """Validate file size, extension, and actual image binary content using Pillow."""
    if uploaded_file is None:
        return

    if uploaded_file.size > MAX_IMAGE_SIZE_BYTES:
        raise ValidationError("Image size must not exceed 5 MB.")

    ext = os.path.splitext(uploaded_file.name or "")[1].lower()
    if ext not in ALLOWED_IMAGE_EXTENSIONS:
        raise ValidationError(
            "Unsupported image format. Please upload a JPG, PNG, or WEBP image."
        )

    pos = uploaded_file.tell() if hasattr(uploaded_file, "tell") else None
    try:
        img = Image.open(uploaded_file)
        img.verify()
        if (img.format or "").upper() not in ALLOWED_IMAGE_FORMATS:
            raise ValidationError(
                "Invalid image content. Allowed formats are JPEG, PNG, and WEBP."
            )
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise ValidationError("Uploaded file is not a valid image.") from exc
    finally:
        if pos is not None and hasattr(uploaded_file, "seek"):
            uploaded_file.seek(pos)


ALLOWED_DOC_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".pdf"}


def validate_uploaded_document(uploaded_file):
    """Validate uploaded verification documents (images verified by Pillow, or PDF <= 5 MB)."""
    if uploaded_file is None:
        return

    if uploaded_file.size > MAX_IMAGE_SIZE_BYTES:
        raise ValidationError("Document size must not exceed 5 MB.")

    ext = os.path.splitext(uploaded_file.name or "")[1].lower()
    if ext not in ALLOWED_DOC_EXTENSIONS:
        raise ValidationError(
            "Unsupported document format. Allowed: JPG, PNG, WEBP, or PDF."
        )

    if ext != ".pdf":
        validate_uploaded_image(uploaded_file)
    else:
        pos = uploaded_file.tell() if hasattr(uploaded_file, "tell") else None
        try:
            header = uploaded_file.read(5)
            if header != b"%PDF-":
                raise ValidationError("Uploaded PDF file is invalid or corrupted.")
        finally:
            if pos is not None and hasattr(uploaded_file, "seek"):
                uploaded_file.seek(pos)
