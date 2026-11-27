
from io import BytesIO
from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException, UploadFile
from PIL import Image, UnidentifiedImageError

from backend.schemas.application import Evidence, EvidenceSourceType


PROJECT_ROOT = Path(__file__).resolve().parents[2]
UPLOAD_DIRECTORY = PROJECT_ROOT / "storage" / "uploads"

MAX_FILE_SIZE = 5 * 1024 * 1024
MAX_SCREENSHOTS = 10
MAX_IMAGE_PIXELS = 20_000_000

ALLOWED_FORMATS = {
    "PNG": ".png",
    "JPEG": ".jpg",
    "WEBP": ".webp",
}


def validate_image(content: bytes) -> str:
    """Verify image contents and return a normalized extension."""
    try:
        with Image.open(BytesIO(content)) as image:
            image_format = image.format

            if image_format not in ALLOWED_FORMATS:
                raise HTTPException(
                    status_code=400,
                    detail="Only PNG, JPEG, and WebP images are allowed.",
                )

            width, height = image.size

            if width * height > MAX_IMAGE_PIXELS:
                raise HTTPException(
                    status_code=400,
                    detail="Image dimensions exceed the permitted limit.",
                )

            image.verify()

    except HTTPException:
        raise
    except (
        UnidentifiedImageError,
        OSError,
        Image.DecompressionBombError,
        Image.DecompressionBombWarning,
    ) as exc:
        raise HTTPException(
            status_code=400,
            detail="The uploaded file is not a valid supported image.",
        ) from exc

    return ALLOWED_FORMATS[image_format]


async def register_evidence(
    app_name: str,
    description: str,
    screenshots: list[UploadFile],
) -> list[Evidence]:
    """Validate uploads, store images, and create evidence records."""
    if len(screenshots) > MAX_SCREENSHOTS:
        raise HTTPException(
            status_code=400,
            detail=f"A maximum of {MAX_SCREENSHOTS} screenshots is allowed.",
        )

    prepared_images = []

    # Validate every image before writing any files.
    for screenshot in screenshots:
        content = await screenshot.read(MAX_FILE_SIZE + 1)

        if not content:
            raise HTTPException(
                status_code=400,
                detail="Empty screenshot files are not allowed.",
            )

        if len(content) > MAX_FILE_SIZE:
            raise HTTPException(
                status_code=413,
                detail="Each screenshot must be 5 MB or smaller.",
            )

        extension = validate_image(content)
        prepared_images.append((content, extension))

    if prepared_images:
        UPLOAD_DIRECTORY.mkdir(parents=True, exist_ok=True)

    evidence_records = [
        Evidence(
            evidence_id=f"ev_{uuid4().hex}",
            source_type=EvidenceSourceType.DESCRIPTION,
            description=description,
        )
    ]

    # Don't create an upload directory when no images were submitted.
    if prepared_images:
        UPLOAD_DIRECTORY.mkdir(parents=True, exist_ok=True)

    created_paths = []

    try:
        for content, extension in prepared_images:
            filename = f"{uuid4().hex}{extension}"
            destination = UPLOAD_DIRECTORY / filename

            # Register the path first so a partial write can be cleaned up.
            created_paths.append(destination)

            with destination.open("xb") as image_file:
                image_file.write(content)

            evidence_records.append(
                Evidence(
                    evidence_id=f"ev_{uuid4().hex}",
                    source_type=EvidenceSourceType.SCREENSHOT,
                    description=f"Screenshot for {app_name}",
                    source_reference=destination.relative_to(
                        PROJECT_ROOT
                    ).as_posix(),
                )
            )

    except Exception:
        for path in created_paths:
            path.unlink(missing_ok=True)
        raise

    return evidence_records
 