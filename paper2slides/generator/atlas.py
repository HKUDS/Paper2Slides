"""Atlas Cloud image generation via its asynchronous prediction API."""

import os
import time
from io import BytesIO
from urllib.parse import quote, urlsplit

import requests
from PIL import Image

DEFAULT_BASE_URL = "https://api.atlascloud.ai/api/v1/model"
DEFAULT_MODEL = "bytedance/seedream-v4"
POLL_INTERVAL = 5
POLL_TIMEOUT = 600
USER_AGENT = "paper2slides/1"


def _edit_model(model: str) -> str:
    """Select the edit task without dropping a vendor, model or task variant."""
    parts = model.split("/")
    if len(parts) < 3:
        return model + "/edit"
    task = parts[-1]
    if task.startswith("text-to-image"):
        parts[-1] = "edit" + task[len("text-to-image") :]
    elif task == "sequential":
        parts[-1] = "edit-sequential"
    # Explicit edit variants and custom model IDs are already user-selected.
    return "/".join(parts)


def _payload(model: str, prompt: str, reference_images: list[dict]) -> dict:
    images = [
        f"data:{image['mime_type']};base64,{image['base64']}"
        for image in reference_images
        if image.get("base64") and image.get("mime_type")
    ]
    payload = {"model": _edit_model(model) if images else model, "prompt": prompt}
    if images:
        payload["images"] = images
    if "nano-banana" in model:
        payload["aspect_ratio"] = os.getenv("IMAGE_GEN_ASPECT_RATIO") or "16:9"
    else:
        size = os.getenv("IMAGE_GEN_SIZE", "").strip()
        if not size and "seedream" in model:
            size = "2048x1152"
        if size:
            payload["size"] = size.lower().replace("x", "*")
    return payload


def _prediction_data(response: requests.Response, action: str) -> dict:
    if not 200 <= response.status_code < 300:
        raise RuntimeError(f"Atlas {action} failed (HTTP {response.status_code})")
    body = response.json()
    if not isinstance(body, dict) or not isinstance(body.get("data"), dict):
        raise RuntimeError(f"Atlas {action} returned no prediction data")
    return body["data"]


def _poll(url: str, headers: dict) -> str:
    """Retry transient reads of the same prediction, bounded by a deadline."""
    deadline = time.monotonic() + POLL_TIMEOUT
    failures = 0
    while True:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError(f"Atlas prediction did not finish within {POLL_TIMEOUT}s")
        try:
            response = requests.get(
                url, headers=headers, timeout=min(remaining, 120), allow_redirects=False
            )
        except (requests.Timeout, requests.ConnectionError):
            response = None
        if response is None or response.status_code == 429 or response.status_code >= 500:
            failures += 1
            if failures >= 3:
                raise RuntimeError("Atlas polling failed three times for the same prediction")
        else:
            failures = 0
            data = _prediction_data(response, "poll")
            status = data.get("status")
            if status == "completed":
                outputs = data.get("outputs")
                if not isinstance(outputs, list) or not outputs or not isinstance(outputs[0], str):
                    raise RuntimeError("Atlas completed without an image URL")
                return outputs[0]
            if status not in ("created", "queued", "pending", "processing", "running"):
                raise RuntimeError(f"Atlas prediction stopped with status {status!r}")
        time.sleep(min(POLL_INTERVAL, max(0, deadline - time.monotonic())))


def _download(url: str) -> tuple[bytes, str]:
    """Download a signed result without forwarding the prediction API key."""
    parsed = urlsplit(url)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username is not None:
        raise RuntimeError("Atlas returned an invalid image URL")
    try:
        response = requests.get(
            url, headers={"User-Agent": USER_AGENT}, timeout=120, allow_redirects=False
        )
    except requests.RequestException:
        # Signed download URLs can contain credentials.
        raise RuntimeError("Atlas image download failed") from None
    if response.status_code != 200:
        raise RuntimeError(f"Atlas image download failed (HTTP {response.status_code})")
    # Results may use a different container on each call or a generic Content-Type.
    try:
        with Image.open(BytesIO(response.content), formats=["PNG", "JPEG", "WEBP"]) as image:
            mime = Image.MIME[image.format]
            image.verify()
    except (OSError, SyntaxError, ValueError) as exc:
        raise RuntimeError("Atlas returned an invalid image") from exc
    return response.content, mime


def generate_image(
    base_url: str, api_key: str, model: str, prompt: str, reference_images: list[dict]
) -> tuple[bytes, str]:
    """Submit a single billable task, then poll and download its result."""
    if not api_key:
        raise ValueError("Set IMAGE_GEN_API_KEY for Atlas Cloud")
    base_url = base_url.rstrip("/")
    headers = {"Authorization": f"Bearer {api_key}", "User-Agent": USER_AGENT}
    response = requests.post(
        f"{base_url}/generateImage",
        headers=headers,
        json=_payload(model, prompt, reference_images),
        timeout=120,
        allow_redirects=False,
    )
    prediction_id = _prediction_data(response, "submit").get("id")
    if not isinstance(prediction_id, str) or not prediction_id:
        raise RuntimeError("Atlas returned no prediction id")
    url = f"{base_url}/prediction/{quote(prediction_id, safe='')}"
    return _download(_poll(url, headers))
