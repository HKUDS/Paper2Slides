"""Image generation through the LiteLLM SDK or a LiteLLM proxy."""

import base64
from io import BytesIO
from typing import Optional
from urllib.parse import urlsplit

import requests
from PIL import Image


def _image_mime(content: bytes) -> str:
    """Providers return PNG, JPEG or WebP, often without saying which."""
    try:
        with Image.open(BytesIO(content), formats=["PNG", "JPEG", "WEBP"]) as image:
            mime = Image.MIME[image.format]
            image.verify()
    except (OSError, SyntaxError, ValueError) as exc:
        raise RuntimeError("LiteLLM returned an invalid image") from exc
    return mime


def _download(url: str) -> bytes:
    """Fetch a result URL without forwarding the API key."""
    parsed = urlsplit(url)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username is not None:
        raise RuntimeError("LiteLLM returned an invalid image URL")
    try:
        response = requests.get(url, timeout=120, allow_redirects=False)
    except requests.RequestException:
        # Signed result URLs can contain credentials.
        raise RuntimeError("LiteLLM image download failed") from None
    if response.status_code != 200:
        raise RuntimeError(f"LiteLLM image download failed (HTTP {response.status_code})")
    return response.content


def _references(reference_images: list[dict]) -> tuple[list[BytesIO], str]:
    """Edit endpoints take files, so figure labels move into the prompt in file order.

    BytesIO is the one file type every LiteLLM edit provider reads; Gemini and
    Vertex reject (name, bytes, mime) tuples.
    """
    files, labels = [], []
    for image in reference_images:
        if not (image.get("base64") and image.get("mime_type")):
            continue
        fig_id = image.get("figure_id", "Figure")
        caption = image.get("caption", "")
        files.append(BytesIO(base64.b64decode(image["base64"])))
        label = f"Image {len(files)} is [{fig_id}]"
        labels.append(f"{label}: {caption}" if caption else label)
    return files, "\n".join(labels)


def generate_image(
    model: Optional[str],
    prompt: str,
    reference_images: list[dict],
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
    size: Optional[str] = None,
) -> tuple[bytes, str]:
    """Create one image, or edit the reference figures into one, and return its bytes."""
    if not model or not model.strip():
        raise ValueError("Set IMAGE_GEN_MODEL for LiteLLM, e.g. openai/gpt-image-1")

    try:
        import litellm
    except ModuleNotFoundError as exc:
        if exc.name != "litellm":
            raise
        raise RuntimeError(
            "Install the optional LiteLLM provider with python -m pip install -r requirements-litellm.txt"
        ) from exc

    files, labels = _references(reference_images)
    kwargs = {
        "model": model.strip(),
        "prompt": f"{prompt}\n\n{labels}" if labels else prompt,
        "drop_params": True,
    }
    if api_key:
        kwargs["api_key"] = api_key
    if api_base:
        kwargs["api_base"] = api_base
    if size:
        kwargs["size"] = size

    # Some SDK backends already retry requests. Replaying the call here
    # multiplies submissions and can duplicate a billable generation.
    if files:
        response = litellm.image_edit(image=files, **kwargs)
    else:
        response = litellm.image_generation(**kwargs)

    if not response.data:
        raise RuntimeError("LiteLLM returned no image")
    image = response.data[0]
    if image.b64_json:
        content = base64.b64decode(image.b64_json)
    elif image.url:
        content = _download(image.url)
    else:
        raise RuntimeError("LiteLLM returned neither image data nor an image URL")
    return content, _image_mime(content)
