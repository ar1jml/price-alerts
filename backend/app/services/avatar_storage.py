from io import BytesIO
from pathlib import Path
from uuid import uuid4

from PIL import Image, ImageOps

AVATAR_DIRECTORY = Path(__file__).resolve().parents[2] / "uploads" / "avatars"
AVATAR_URL_PREFIX = "/uploads/avatars"
MAX_AVATAR_BYTES = 5 * 1024 * 1024
MAX_AVATAR_PIXELS = 25_000_000

_IMAGE_EXTENSIONS = {
    "JPEG": ".jpg",
    "PNG": ".png",
    "WEBP": ".webp",
}


class AvatarValidationError(ValueError):
    pass


class AvatarTooLargeError(ValueError):
    pass


def save_avatar(content: bytes) -> tuple[str, Path]:
    if not content:
        raise AvatarValidationError("Avatar image is empty")

    try:
        with Image.open(BytesIO(content)) as image:
            image_format = image.format
            if image_format not in _IMAGE_EXTENSIONS:
                raise AvatarValidationError("Use a JPEG, PNG, or WebP image")
            if image.width * image.height > MAX_AVATAR_PIXELS:
                raise AvatarValidationError("Avatar image dimensions are too large")
            image.verify()

        with Image.open(BytesIO(content)) as image:
            image.load()
            image = ImageOps.exif_transpose(image)
            if image_format == "JPEG":
                image = image.convert("RGB")

            output = BytesIO()
            image.save(output, format=image_format)
    except AvatarValidationError:
        raise
    except (Image.DecompressionBombError, OSError, ValueError) as error:
        raise AvatarValidationError("Avatar file is not a valid supported image") from error

    encoded = output.getvalue()
    if len(encoded) > MAX_AVATAR_BYTES:
        raise AvatarTooLargeError("Processed avatar image must be 5 MB or smaller")

    AVATAR_DIRECTORY.mkdir(parents=True, exist_ok=True)
    filename = f"{uuid4().hex}{_IMAGE_EXTENSIONS[image_format]}"
    saved_path = AVATAR_DIRECTORY / filename
    saved_path.write_bytes(encoded)

    return f"{AVATAR_URL_PREFIX}/{filename}", saved_path


def delete_avatar(avatar_url: str) -> None:
    prefix = f"{AVATAR_URL_PREFIX}/"
    if not avatar_url.startswith(prefix):
        return

    filename = avatar_url.removeprefix(prefix)
    if not filename or Path(filename).name != filename:
        return

    avatar_path = AVATAR_DIRECTORY / filename
    if avatar_path.resolve().parent != AVATAR_DIRECTORY.resolve():
        return
    avatar_path.unlink(missing_ok=True)
