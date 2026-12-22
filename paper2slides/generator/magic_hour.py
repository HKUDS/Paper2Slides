"""Magic Hour image generation via its asynchronous project API."""

import base64
import os
import time
import uuid
from io import BytesIO
from urllib.parse import quote

import requests
from PIL import Image

DEFAULT_BASE_URL = "https://api.magichour.ai/v1"
DEFAULT_MODEL = "nano-banana-pro"
POLL_INTERVAL = 5
POLL_TIMEOUT = 600
MAX_ATTEMPTS = 4
EXTENSIONS = {"image/png": "png", "image/jpeg": "jpg", "image/webp": "webp"}


def _request(method: str, url: str, headers: dict, **kwargs) -> dict:
    """Call the API, retrying dropped connections, 429 and 5xx responses.

    Every call is safe to repeat: Magic Hour returns the original project when
    a submission repeats its Idempotency-Key, so a retry is not charged twice.
    """
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            response = requests.request(method, url, headers=headers, timeout=120, **kwargs)
        except (requests.Timeout, requests.ConnectionError) as exc:
            if attempt == MAX_ATTEMPTS:
                raise RuntimeError("Could not reach Magic Hour") from exc
        else:
            if response.ok:
                return response.json()
            transient = response.status_code == 429 or response.status_code >= 500
            if not transient or attempt == MAX_ATTEMPTS:
                try:
                    message = response.json().get("message")
                except ValueError:
                    message = None
                raise RuntimeError(
                    f"Magic Hour request failed (HTTP {response.status_code}): {message or 'no details'}"
                )
        time.sleep(POLL_INTERVAL * attempt)
    raise AssertionError("unreachable")


def _decode(image: dict) -> tuple[str, bytes]:
    """Return a reference figure as (extension, bytes) in a format Magic Hour accepts."""
    content = base64.b64decode(image["base64"])
    extension = EXTENSIONS.get(image["mime_type"])
    if extension:
        return extension, content
    output = BytesIO()
    with Image.open(BytesIO(content)) as picture:
        picture.convert("RGBA").save(output, "PNG")
    return "png", output.getvalue()


def _upload(base_url: str, headers: dict, reference_images: list[dict]) -> list[str]:
    """Upload reference figures and return their Magic Hour file paths, in order."""
    images = [
        _decode(image)
        for image in reference_images
        if image.get("base64") and image.get("mime_type")
    ]
    if not images:
        return []
    items = [{"type": "image", "extension": extension} for extension, _ in images]
    uploads = _request("POST", f"{base_url}/files/upload-urls", headers, json={"items": items})["items"]
    for (_, content), upload in zip(images, uploads):
        # The upload URL is already signed, so the API key is not sent to it.
        response = requests.put(upload["upload_url"], data=content, timeout=120)
        if not response.ok:
            raise RuntimeError(f"Reference image upload failed (HTTP {response.status_code})")
    return [upload["file_path"] for upload in uploads]


def _poll(url: str, headers: dict) -> str:
    deadline = time.monotonic() + POLL_TIMEOUT
    while time.monotonic() < deadline:
        project = _request("GET", url, headers)
        status = project["status"]
        if status == "complete":
            if not project["downloads"]:
                raise RuntimeError("Magic Hour completed without an image URL")
            return project["downloads"][0]["url"]
        if status in ("error", "canceled"):
            reason = (project.get("error") or {}).get("message") or status
            raise RuntimeError(f"Magic Hour generation failed: {reason}")
        time.sleep(POLL_INTERVAL)
    raise TimeoutError(f"Magic Hour generation did not finish within {POLL_TIMEOUT}s")


def _download(url: str) -> tuple[bytes, str]:
    """Download the result without forwarding the API key."""
    try:
        response = requests.get(url, timeout=120)
    except requests.RequestException:
        # Signed download URLs can contain credentials.
        raise RuntimeError("Magic Hour image download failed") from None
    if not response.ok:
        raise RuntimeError(f"Magic Hour image download failed (HTTP {response.status_code})")
    try:
        with Image.open(BytesIO(response.content), formats=["PNG", "JPEG", "WEBP"]) as image:
            mime = Image.MIME[image.format]
            image.verify()
    except (OSError, SyntaxError, ValueError) as exc:
        raise RuntimeError("Magic Hour returned an invalid image") from exc
    return response.content, mime


def generate_image(
    base_url: str, api_key: str, model: str, prompt: str, reference_images: list[dict]
) -> tuple[bytes, str]:
    """Submit one image, then poll and download its result."""
    if not api_key:
        raise ValueError("Set IMAGE_GEN_API_KEY for Magic Hour")
    base_url = base_url.rstrip("/")
    headers = {"Authorization": f"Bearer {api_key}"}
    payload = {
        "model": model,
        "style": {"prompt": prompt},
        "image_count": 1,
        "aspect_ratio": os.getenv("IMAGE_GEN_ASPECT_RATIO") or "16:9",
    }
    file_paths = _upload(base_url, headers, reference_images)
    if file_paths:
        payload["assets"] = {"image_file_paths": file_paths}
    project = _request(
        "POST",
        f"{base_url}/{'ai-image-editor' if file_paths else 'ai-image-generator'}",
        {**headers, "Idempotency-Key": str(uuid.uuid4())},
        json=payload,
    )
    url = f"{base_url}/image-projects/{quote(project['id'], safe='')}"
    return _download(_poll(url, headers))
