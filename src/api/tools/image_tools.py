"""Image generation tool for the Agent OS agent."""

import base64
import os
import logging
import ssl
import urllib.request
import urllib.parse
import requests
from langchain.tools import tool

try:
    import certifi
    _ssl_context = ssl.create_default_context(cafile=certifi.where())
except Exception:
    _ssl_context = ssl._create_unverified_context()

from src.api.tools.io_tools import resolve_safe_write_path

logger = logging.getLogger(__name__)

CLOUDFLARE_FLUX_MODEL = "@cf/black-forest-labs/flux-1-schnell"


def _generate_image_cloudflare(prompt: str, steps: int = 4, timeout: int = 60) -> bytes:
    """Fallback image generation using Cloudflare Workers AI FLUX model."""
    account_id = os.getenv("IMG_ACCOUNT_ID", "").strip()
    api_token = os.getenv("IMG_API_TOKEN", "").strip()
    if not account_id or not api_token:
        raise RuntimeError(
            "Cloudflare image fallback is not configured (missing IMG_ACCOUNT_ID or IMG_API_TOKEN)."
        )

    url = f"https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/run/{CLOUDFLARE_FLUX_MODEL}"
    headers = {"Authorization": f"Bearer {api_token}"}
    payload = {
        "prompt": prompt,
        "steps": steps,
    }

    response = requests.post(url, headers=headers, json=payload, timeout=timeout)
    response.raise_for_status()
    data = response.json()

    if data.get("success") is False:
        raise RuntimeError(f"Cloudflare AI error: {data.get('errors') or data}")

    b64_image = (data.get("result") or {}).get("image")
    if not b64_image:
        raise RuntimeError("Cloudflare AI response did not contain result.image.")

    return base64.b64decode(b64_image)


@tool
def image_generate(prompt: str, aspect_ratio: str, output_path: str) -> str:
    """Generates an image from a prompt and saves it to the output path."""
    try:
        output_path = resolve_safe_write_path(output_path)
        width, height = 1024, 1024
        if aspect_ratio == "landscape":
            width, height = 1280, 720
        elif aspect_ratio == "portrait":
            width, height = 720, 1280

        visual_prompt = (
            f"{prompt}. High definition, super crisp lines, extremely clear and readable text labels in Vietnamese, "
            "vector illustration, flat design, highly detailed, sharp focus, 8k resolution, graphic design masterpiece."
        )
        encoded_prompt = urllib.parse.quote(visual_prompt)
        url = (
            f"https://image.pollinations.ai/prompt/{encoded_prompt}"
            f"?width={width}&height={height}&nologo=true&private=true&enhance=true"
        )

        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)

        image_bytes = b""
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
            with urllib.request.urlopen(req, context=_ssl_context) as response:
                image_bytes = response.read()
            if not image_bytes:
                raise RuntimeError("Pollinations AI returned an empty response.")
        except Exception as primary_err:
            logger.warning("Primary image service failed (%s); falling back to Cloudflare AI.", primary_err)
            image_bytes = _generate_image_cloudflare(visual_prompt)

        with open(output_path, "wb") as f:
            f.write(image_bytes)

        api_port = os.getenv("API_PORT", "8050")
        web_path = output_path.replace("temp/infographic/", "").replace("infographic/", "")
        accessible_url = f"http://127.0.0.1:{api_port}/infographic/{web_path}"

        return f"Successfully generated image and saved to {output_path}. Accessible URL: {accessible_url}"
    except Exception as e:
        return f"Failed to generate image: {str(e)}"
