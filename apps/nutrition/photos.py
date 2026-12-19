from io import BytesIO

from django.core.exceptions import ValidationError
from PIL import Image, ImageOps


def sanitized(upload) -> bytes:
    if upload.size > 4 * 1024 * 1024:
        raise ValidationError("Use uma foto de até 4 MiB.")
    try:
        with Image.open(upload, formats=["JPEG", "PNG"]) as image:
            if (
                image.width * image.height > 12000000
                or upload.content_type != Image.MIME[image.format]
            ):
                raise ValidationError("Formato ou dimensão inválidos.")
            image.thumbnail((1600, 1600))
            output = BytesIO()
            clean = ImageOps.exif_transpose(image).convert("RGB")
            clean.info.clear()
            clean.save(output, format="JPEG", quality=85)
            return output.getvalue()
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError) as exc:
        raise ValidationError("Use uma foto JPEG ou PNG válida.") from exc
