import os
import io
import time
import zipfile
import logging
import asyncio
from typing import Optional, Dict, Any, Tuple
import httpx

logger = logging.getLogger("poledoc.mineru_cloud")

DEFAULT_MINERU_BASE_URL = "https://mineru.net/api/v4"
TIMEOUT_SECONDS = 180
POLL_INTERVAL = 3.0
MAX_POLL_TIME = 900  # 15 minutes


def get_mineru_cloud_config() -> Tuple[str, str]:
    api_key = os.getenv("PDF_MINERU_CLOUD_API_KEY", "").strip()
    base_url = (os.getenv("PDF_MINERU_CLOUD_BASE_URL") or DEFAULT_MINERU_BASE_URL).rstrip("/")
    return api_key, base_url


async def parse_with_mineru_cloud(
    file_path: str,
    api_key: Optional[str] = None,
    base_url: Optional[str] = None,
) -> Optional[str]:
    """Parse a document via MinerU Cloud API v4.

    Returns the extracted markdown content (full.md) from the result ZIP,
    or None if parsing failed or was unconfigured.
    """
    key = api_key or os.getenv("PDF_MINERU_CLOUD_API_KEY", "").strip()
    root_url = (base_url or os.getenv("PDF_MINERU_CLOUD_BASE_URL") or DEFAULT_MINERU_BASE_URL).rstrip("/")

    if not key:
        logger.info("[MinerU Cloud] No API key provided; skipping MinerU Cloud.")
        return None

    if not os.path.exists(file_path):
        raise FileNotFoundError(f"File not found: {file_path}")

    filename = os.path.basename(file_path)
    file_size = os.path.getsize(file_path)
    logger.info(f"[MinerU Cloud] Submitting '{filename}' ({file_size} bytes) to {root_url}...")

    headers = {
        "Authorization": f"Bearer {key}",
        "Content-Type": "application/json",
    }

    payload = {
        "files": [{"name": filename}],
        "enable_formula": True,
        "enable_table": True,
        "model_version": "vlm",
        "language": "ch",
    }

    async with httpx.AsyncClient(timeout=60.0) as client:
        # 1. Create extraction batch & get presigned upload URL
        try:
            res = await client.post(f"{root_url}/file-urls/batch", json=payload, headers=headers)
            res.raise_for_status()
            res_data = res.json()
        except Exception as e:
            logger.warning(f"[MinerU Cloud] Failed to create batch: {e}")
            return None

        if res_data.get("code") != 0 or not res_data.get("data"):
            logger.warning(f"[MinerU Cloud] API error creating batch: {res_data}")
            return None

        data = res_data["data"]
        batch_id = data.get("batch_id")
        upload_urls = data.get("file_urls") or data.get("files") or []

        if not batch_id or not upload_urls:
            logger.warning("[MinerU Cloud] No batch_id or upload URL returned.")
            return None

        upload_url = upload_urls[0]

        # 2. Upload file binary via PUT
        try:
            with open(file_path, "rb") as f:
                file_bytes = f.read()

            put_res = await client.put(
                upload_url,
                content=file_bytes,
                timeout=TIMEOUT_SECONDS,
            )
            put_res.raise_for_status()
            logger.info(f"[MinerU Cloud] Upload complete for batch {batch_id}.")
        except Exception as e:
            logger.error(f"[MinerU Cloud] File binary upload failed: {e}")
            return None

        # 3. Poll for batch completion
        start_time = time.time()
        last_state = ""

        while time.time() - start_time < MAX_POLL_TIME:
            await asyncio.sleep(POLL_INTERVAL)
            try:
                poll_res = await client.get(
                    f"{root_url}/extract-results/batch/{batch_id}",
                    headers={"Authorization": f"Bearer {key}"},
                    timeout=30.0,
                )
                poll_res.raise_for_status()
                poll_data = poll_res.json()
            except Exception as e:
                logger.warning(f"[MinerU Cloud] Poll error: {e}")
                continue

            extract_result = poll_data.get("data", {}).get("extract_result")
            rows = extract_result if isinstance(extract_result, list) else [extract_result] if extract_result else []
            if not rows:
                continue

            row = rows[0] or {}
            state = row.get("state")

            if state != last_state:
                last_state = state
                logger.info(f"[MinerU Cloud] Batch {batch_id} status: {state}")

            if state == "failed":
                err_msg = row.get("err_msg", "Unknown error")
                logger.error(f"[MinerU Cloud] Extraction failed: {err_msg}")
                return None

            if state == "done":
                zip_url = row.get("full_zip_url")
                if not zip_url:
                    logger.warning("[MinerU Cloud] Batch state done, but full_zip_url is missing.")
                    return None

                # 4. Download and extract full.md from ZIP
                logger.info(f"[MinerU Cloud] Downloading result ZIP for batch {batch_id}...")
                zip_res = await client.get(zip_url, timeout=TIMEOUT_SECONDS)
                zip_res.raise_for_status()

                with zipfile.ZipFile(io.BytesIO(zip_res.content)) as zf:
                    for name in zf.namelist():
                        if name.endswith("full.md") or name == "full.md":
                            with zf.open(name) as mf:
                                md_text = mf.read().decode("utf-8", errors="replace")
                                logger.info(f"[MinerU Cloud] Successfully extracted full.md ({len(md_text)} chars).")
                                return md_text

                logger.warning("[MinerU Cloud] ZIP archive did not contain 'full.md'.")
                return None

        logger.error(f"[MinerU Cloud] Timed out waiting for batch {batch_id}.")
        return None
