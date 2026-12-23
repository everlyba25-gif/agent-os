#!/usr/bin/env python3
"""Local Apple Vision OCR (macOS), Vision LLM OCR (Gemini / OCR_API_*), and MinerU Cloud API."""

from __future__ import annotations

import base64
import concurrent.futures
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

SCRIPTS_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPTS_DIR.parent.parent.parent
DEFAULT_MINERU_CLOUD_URL = "https://mineru.net/api/v4"
DEFAULT_GEMINI_OPENAI_URL = "https://generativelanguage.googleapis.com/v1beta/openai"
DEFAULT_GEMINI_OCR_MODEL = "gemini-2.5-flash"

_SWIFT_OCR_SOURCE = r'''import Foundation
import Vision
import AppKit

func recognizeImage(at path: String, languages: [String]) -> String {
    guard let image = NSImage(contentsOfFile: path),
          let cgImage = image.cgImage(forProposedRect: nil, context: nil, hints: nil) else {
        return ""
    }
    var lines: [(x: CGFloat, y: CGFloat, h: CGFloat, text: String)] = []
    let request = VNRecognizeTextRequest { req, _ in
        guard let obs = req.results as? [VNRecognizedTextObservation] else { return }
        for item in obs {
            guard let top = item.topCandidates(1).first else { continue }
            let txt = top.string.trimmingCharacters(in: .whitespacesAndNewlines)
            if !txt.isEmpty {
                lines.append((item.boundingBox.origin.x, item.boundingBox.origin.y, item.boundingBox.size.height, txt))
            }
        }
    }
    request.recognitionLevel = .accurate
    request.usesLanguageCorrection = true
    if !languages.isEmpty {
        request.recognitionLanguages = languages
    }
    let handler = VNImageRequestHandler(cgImage: cgImage, options: [:])
    do {
        try handler.perform([request])
    } catch {
        return ""
    }
    // Vision origin is bottom-left; sort top-to-bottom, and left-to-right within the same horizontal band
    lines.sort { a, b in
        let band = max(0.008, min(a.h, b.h) * 0.45)
        if abs(a.y - b.y) <= band {
            return a.x < b.x
        }
        return a.y > b.y
    }
    if lines.isEmpty { return "" }

    var paragraphs: [String] = []
    var curPara: [String] = [lines[0].text]
    for i in 1..<lines.count {
        let prev = lines[i - 1]
        let cur = lines[i]
        let gap = prev.y - cur.y
        let threshold = max(prev.h, cur.h, 0.012) * 1.85
        if gap > threshold {
            paragraphs.append(curPara.joined(separator: " "))
            curPara = [cur.text]
        } else {
            curPara.append(cur.text)
        }
    }
    if !curPara.isEmpty {
        paragraphs.append(curPara.joined(separator: " "))
    }
    return paragraphs.joined(separator: "\n\n")
}

let args = CommandLine.arguments
var langs: [String] = ["en-US", "vi-VN"]
var paths: [String] = []
var idx = 1
while idx < args.count {
    if args[idx] == "--langs", idx + 1 < args.count {
        langs = args[idx + 1].split(separator: ",").map { String($0).trimmingCharacters(in: .whitespaces) }.filter { !$0.isEmpty }
        idx += 2
    } else if args[idx] == "--stdin" {
        while let line = readLine() {
            let trimmed = line.trimmingCharacters(in: .whitespacesAndNewlines)
            if !trimmed.isEmpty { paths.append(trimmed) }
        }
        idx += 1
    } else {
        paths.append(args[idx])
        idx += 1
    }
}

var results = Array(repeating: "", count: paths.count)
let lock = NSLock()
let queue = OperationQueue()
queue.maxConcurrentOperationCount = min(6, max(1, ProcessInfo.processInfo.activeProcessorCount))
for (i, p) in paths.enumerated() {
    queue.addOperation {
        let text = recognizeImage(at: p, languages: langs)
        lock.lock()
        results[i] = text
        lock.unlock()
    }
}
queue.waitUntilAllOperationsAreFinished()

let payload: [[String: String]] = zip(paths, results).map { ["path": $0.0, "text": $0.1] }
if let data = try? JSONSerialization.data(withJSONObject: payload, options: []),
   let outStr = String(data: data, encoding: .utf8) {
    print(outStr)
} else {
    print("[]")
}
'''


def _pdf_page_count(pdf_path: str) -> int:
    pdfinfo = shutil.which("pdfinfo")
    if not pdfinfo:
        return 0
    try:
        res = subprocess.run([pdfinfo, pdf_path], capture_output=True, text=True, timeout=10)
        m = re.search(r"^Pages:\s*(\d+)", res.stdout or "", re.MULTILINE)
        return int(m.group(1)) if m else 0
    except Exception:
        return 0


def is_scanned_pdf_via_pdftotext(pdf_path: str, sample_pages: int = 8) -> bool:
    """Fast check (<0.1s) whether a PDF lacks a real selectable text layer."""
    pdftotext = shutil.which("pdftotext")
    if not pdftotext or not os.path.isfile(pdf_path):
        return False
    pages = _pdf_page_count(pdf_path)
    if pages <= 0:
        return False
    last = min(pages, sample_pages)
    try:
        res = subprocess.run(
            [pdftotext, "-f", "1", "-l", str(last), pdf_path, "-"],
            capture_output=True,
            text=True,
            errors="replace",
            timeout=15,
        )
        if res.returncode != 0:
            return False
        non_ws = re.sub(r"\s+", "", res.stdout or "")
        # Scanned PDFs emit only form-feeds or negligible noise (< 40 chars/page)
        return len(non_ws) < max(60, last * 25)
    except Exception:
        return False


def is_scanned_markdown(md_text: str) -> bool:
    """Fallback check on converted Markdown: mostly image tags with virtually no prose."""
    if not md_text:
        return False
    md_imgs = re.findall(r"!\[[^\]]*\]\([^)]+\)", md_text)
    html_imgs = re.findall(r"<img\b[^>]*>", md_text, re.IGNORECASE)
    img_count = len(md_imgs) + len(html_imgs)
    if img_count < 3:
        return False
    stripped = re.sub(r"!\[[^\]]*\]\([^)]+\)", " ", md_text)
    stripped = re.sub(r"<[^>]+>", " ", stripped)
    stripped = re.sub(r"<!--[\s\S]*?-->", " ", stripped)
    stripped = re.sub(r"\s+", "", stripped)
    return len(stripped) < max(300, img_count * 40)


def render_pdf_pages_png(
    pdf_path: str,
    out_dir: str,
    dpi: int = 180,
    first_page: Optional[int] = None,
    last_page: Optional[int] = None,
) -> List[Path]:
    """Render PDF pages into sequentially named PNG files using pdftoppm."""
    pdftoppm = shutil.which("pdftoppm")
    if not pdftoppm:
        raise RuntimeError("pdftoppm not found; install poppler to rasterize PDF pages for OCR.")
    os.makedirs(out_dir, exist_ok=True)
    prefix = os.path.join(out_dir, "page")
    cmd = [pdftoppm, "-png", "-r", str(dpi)]
    if first_page is not None:
        cmd.extend(["-f", str(first_page)])
    if last_page is not None:
        cmd.extend(["-l", str(last_page)])
    cmd.extend([pdf_path, prefix])
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
    if res.returncode != 0:
        raise RuntimeError(f"pdftoppm failed ({res.returncode}): {res.stderr[:300]}")
    pages = sorted(Path(out_dir).glob("page-*.png"))
    if not pages:
        pages = sorted(Path(out_dir).glob("page*.png"))
    return pages


def _ensure_apple_vision_runner() -> Tuple[List[str], Optional[Path]]:
    """Compile cached Swift Apple Vision OCR binary in temp dir if swiftc is present; fallback to swift script."""
    src_hash = hashlib.sha256(_SWIFT_OCR_SOURCE.encode("utf-8")).hexdigest()[:16]
    cache_dir = Path(tempfile.gettempdir())
    swift_src = cache_dir / f"agent_os_apple_vision_ocr_{src_hash}.swift"
    bin_path = cache_dir / f"agent_os_apple_vision_ocr_{src_hash}"

    if not swift_src.is_file():
        swift_src.write_text(_SWIFT_OCR_SOURCE, encoding="utf-8")

    if bin_path.is_file():
        return [str(bin_path)], None

    swiftc = shutil.which("swiftc")
    if swiftc:
        try:
            tmp_bin = cache_dir / f".tmp_av_ocr_{os.getpid()}"
            res = subprocess.run(
                [swiftc, "-O", str(swift_src), "-o", str(tmp_bin)],
                capture_output=True,
                text=True,
                timeout=120,
            )
            if res.returncode == 0 and tmp_bin.is_file():
                os.replace(tmp_bin, bin_path)
                return [str(bin_path)], None
        except Exception:
            pass

    swift = shutil.which("swift")
    if swift:
        return [swift, str(swift_src)], swift_src
    raise RuntimeError("Neither swiftc nor swift is available on this macOS host for Apple Vision OCR.")


def ocr_images_with_apple_vision(
    image_paths: Sequence[Path],
    languages: Sequence[str] = ("en-US", "vi-VN"),
    batch_size: int = 40,
) -> List[str]:
    """Run macOS Apple Vision OCR on ordered page PNGs and return recognized text per image."""
    if not image_paths:
        return []
    if sys.platform != "darwin":
        raise RuntimeError("Apple Vision OCR is only supported on macOS.")

    cmd_prefix, _ = _ensure_apple_vision_runner()
    lang_arg = ",".join(languages)
    outputs: List[str] = []

    for start in range(0, len(image_paths), batch_size):
        slice_paths = image_paths[start : start + batch_size]
        stdin_data = "\n".join(str(p) for p in slice_paths) + "\n"
        res = subprocess.run(
            [*cmd_prefix, "--langs", lang_arg, "--stdin"],
            input=stdin_data,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=300,
        )
        if res.returncode != 0:
            raise RuntimeError(f"Apple Vision OCR failed ({res.returncode}): {res.stderr[:300]}")
        try:
            parsed = json.loads(res.stdout or "[]")
            text_by_path = {item.get("path", ""): item.get("text", "") for item in parsed if isinstance(item, dict)}
            for p in slice_paths:
                outputs.append(text_by_path.get(str(p), ""))
        except json.JSONDecodeError as exc:
            raise RuntimeError(f"Apple Vision OCR returned invalid JSON: {exc}") from exc

    return outputs


def load_ocr_env_map(env_file: Optional[Path] = None) -> Dict[str, str]:
    """Load config from .env and os.environ without mutating os.environ (.env overrides stale process env)."""
    env_map: Dict[str, str] = {k: v for k, v in os.environ.items() if v}
    target = env_file if env_file is not None else (PROJECT_ROOT / ".env")
    if target.is_file():
        try:
            from dotenv import dotenv_values
            for k, v in dotenv_values(target).items():
                if v is not None and str(v).strip():
                    env_map[k] = str(v).strip()
        except Exception:
            for raw_line in target.read_text(encoding="utf-8", errors="replace").splitlines():
                line = raw_line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                k = k.strip()
                v = v.strip().strip('"').strip("'")
                if k and v:
                    env_map[k] = v
    return env_map


def _map_mineru_language(lang: Optional[str]) -> str:
    low = (lang or "").strip().lower()
    if low in ("ch", "zh", "zh-cn", "zh_cn", "chinese"):
        return "ch"
    if low in ("zh-tw", "zh_tw", "chinese_cht"):
        return "chinese_cht"
    if low in ("ja", "jp", "japan", "japanese"):
        return "japan"
    if low in ("ko", "kr", "korean"):
        return "korean"
    if low in ("vi", "fr", "de", "es", "pt", "it", "latin"):
        return "latin" if low == "latin" else "en"
    return "en"


def resolve_mineru_cloud_config(
    env_map: Optional[Dict[str, str]] = None,
    lang_hint: Optional[str] = None,
) -> Dict[str, Any]:
    """Resolve MinerU Cloud API settings from .env / environment variables."""
    env = env_map if env_map is not None else load_ocr_env_map()
    raw_key = (
        env.get("PDF_MINERU_CLOUD_API_KEY")
        or env.get("MINERU_CLOUD_API_KEY")
        or env.get("MINERU_API_KEY")
        or ""
    ).strip()
    if raw_key.lower().startswith("bearer "):
        raw_key = raw_key[7:].strip()
    api_key = raw_key
    base_url = (
        env.get("PDF_MINERU_CLOUD_BASE_URL")
        or env.get("MINERU_CLOUD_BASE_URL")
        or DEFAULT_MINERU_CLOUD_URL
    ).strip().rstrip("/")
    model_version = (
        env.get("PDF_MINERU_CLOUD_MODEL")
        or env.get("PDF_MINERU_MODEL_VERSION")
        or "vlm"
    ).strip()
    language_raw = (env.get("PDF_MINERU_CLOUD_LANGUAGE") or "").strip()
    language = language_raw if language_raw else _map_mineru_language(lang_hint)
    try:
        timeout_sec = max(120, int(env.get("PDF_MINERU_CLOUD_TIMEOUT") or "1800"))
    except ValueError:
        timeout_sec = 1800
    try:
        max_pages = max(1, min(200, int(env.get("PDF_MINERU_CLOUD_MAX_PAGES") or "180")))
    except ValueError:
        max_pages = 180
    return {
        "api_key": api_key,
        "base_url": base_url,
        "model_version": model_version,
        "language": language,
        "ocr_mode": (env.get("PDF_MINERU_CLOUD_OCR") or "auto").strip().lower(),
        "timeout_sec": timeout_sec,
        "max_pages_per_part": max_pages,
    }


def _dedupe_configs(configs: Sequence[Dict[str, str]]) -> List[Dict[str, str]]:
    seen = set()
    out: List[Dict[str, str]] = []
    for c in configs:
        base_url = (c.get("base_url") or "").strip().rstrip("/")
        model = (c.get("model") or "").strip()
        api_key = (c.get("api_key") or "").strip()
        if not base_url or not model or not api_key:
            continue
        k = (base_url, model)
        if k not in seen:
            seen.add(k)
            out.append({
                "provider": (c.get("provider") or "vision").strip(),
                "base_url": base_url,
                "api_key": api_key,
                "model": model,
            })
    return out


def resolve_gemini_vision_configs(env_map: Optional[Dict[str, str]] = None) -> List[Dict[str, str]]:
    """Build ordered Gemini Vision configs from .env (GEMINI_* and FALLBACK_*)."""
    env = env_map if env_map is not None else load_ocr_env_map()
    configs: List[Dict[str, str]] = []

    fallback_gemini_url = ""
    fallback_gemini_model = ""
    fallback_gemini_key = ""
    for i in range(1, 10):
        prov = (env.get(f"FALLBACK_{i}_PROVIDER") or "").strip()
        burl = (env.get(f"FALLBACK_{i}_BASE_URL") or "").strip().rstrip("/")
        mdl = (env.get(f"FALLBACK_{i}_MODEL") or "").strip()
        key = (env.get(f"FALLBACK_{i}_API_KEY") or "").strip()
        if "gemini" in prov.lower() or "generativelanguage.googleapis.com" in burl.lower():
            if not fallback_gemini_url and burl:
                fallback_gemini_url = burl
            if not fallback_gemini_model and mdl:
                fallback_gemini_model = mdl
            if not fallback_gemini_key and key:
                fallback_gemini_key = key

    gemini_key = (
        env.get("GEMINI_OCR_API_KEY")
        or env.get("GEMINI_API_KEY")
        or env.get("GOOGLE_API_KEY")
        or fallback_gemini_key
        or ""
    ).strip()
    gemini_url = (
        env.get("GEMINI_OCR_BASE_URL")
        or env.get("GEMINI_BASE_URL")
        or fallback_gemini_url
        or DEFAULT_GEMINI_OPENAI_URL
    ).strip().rstrip("/")
    gemini_model = (
        env.get("GEMINI_OCR_MODEL")
        or env.get("GEMINI_VISION_MODEL")
        or env.get("GEMINI_MODEL")
        or fallback_gemini_model
        or DEFAULT_GEMINI_OCR_MODEL
    ).strip()

    if gemini_key:
        configs.append({
            "provider": "Gemini",
            "base_url": gemini_url,
            "api_key": gemini_key,
            "model": gemini_model,
        })
    if fallback_gemini_key and fallback_gemini_model:
        configs.append({
            "provider": "GeminiFallback",
            "base_url": fallback_gemini_url or DEFAULT_GEMINI_OPENAI_URL,
            "api_key": fallback_gemini_key,
            "model": fallback_gemini_model,
        })
    # If configured explicitly as Gemini via OCR_API_*
    ocr_url = (env.get("OCR_API_URL") or "").strip().rstrip("/")
    ocr_key = (env.get("OCR_API_KEY") or "").strip()
    ocr_model = (env.get("OCR_API_MODEL") or "").strip()
    if ocr_key and ocr_model and ("gemini" in ocr_model.lower() or "googleapis.com" in ocr_url.lower()):
        configs.append({
            "provider": "OCR_API_Gemini",
            "base_url": ocr_url or DEFAULT_GEMINI_OPENAI_URL,
            "api_key": ocr_key,
            "model": ocr_model,
        })
    return _dedupe_configs(configs)


def resolve_vision_ocr_configs(
    engine: str = "vision-ocr",
    env_map: Optional[Dict[str, str]] = None,
) -> List[Dict[str, str]]:
    """Resolve ordered Vision LLM provider configs for `gemini-ocr` or `vision-ocr`."""
    env = env_map if env_map is not None else load_ocr_env_map()
    gemini_cfgs = resolve_gemini_vision_configs(env)

    dedicated_ocr: List[Dict[str, str]] = []
    ocr_key = (env.get("OCR_API_KEY") or "").strip()
    ocr_url = (env.get("OCR_API_URL") or "").strip().rstrip("/")
    ocr_model = (env.get("OCR_API_MODEL") or "").strip()
    if ocr_key and ocr_url and ocr_model:
        dedicated_ocr.append({
            "provider": "OCR_API",
            "base_url": ocr_url,
            "api_key": ocr_key,
            "model": ocr_model,
        })

    general_cfgs: List[Dict[str, str]] = []
    try:
        if str(SCRIPTS_DIR) not in sys.path:
            sys.path.insert(0, str(SCRIPTS_DIR))
        from batch_translator import load_llm_configs
        for c in load_llm_configs():
            if "ollama" in (c.get("provider") or "").lower():
                continue
            general_cfgs.append(c)
    except Exception:
        pass

    if engine == "gemini-ocr":
        ordered = [*gemini_cfgs, *dedicated_ocr, *general_cfgs]
    else:
        ordered = [*dedicated_ocr, *gemini_cfgs, *general_cfgs]
    return _dedupe_configs(ordered)


def _normalize_gemini_openai_url(base_url: str) -> str:
    url = (base_url or "").strip().rstrip("/")
    if (
        "generativelanguage.googleapis.com" in url.lower()
        and "/openai" not in url.lower()
        and not url.lower().endswith("/chat/completions")
    ):
        return f"{url}/openai"
    return url


_VISION_COOLDOWN_LOCK = threading.Lock()
_VISION_COOLDOWNS: Dict[Tuple[str, str], float] = {}


def _is_vision_cooling_down(cfg: Dict[str, str]) -> bool:
    key = (cfg.get("base_url", ""), cfg.get("model", ""))
    with _VISION_COOLDOWN_LOCK:
        exp = _VISION_COOLDOWNS.get(key)
        if exp is None:
            return False
        if time.time() < exp:
            return True
        del _VISION_COOLDOWNS[key]
        return False


def _mark_vision_cooldown(cfg: Dict[str, str], status_code: Optional[int], err_text: str) -> None:
    key = (cfg.get("base_url", ""), cfg.get("model", ""))
    if status_code in (401, 402, 403, 404, 410):
        dur = 3600.0
    elif status_code in (429, 500, 502, 503, 504):
        dur = 180.0
    else:
        dur = 60.0
    with _VISION_COOLDOWN_LOCK:
        already = _VISION_COOLDOWNS.get(key, 0.0) > time.time()
        _VISION_COOLDOWNS[key] = time.time() + dur
    if not already:
        print(
            f"[OCR Cooldown] Pausing {cfg.get('provider', 'vision')} ({cfg.get('model')}) "
            f"for {int(dur)}s ({err_text[:120]}); trying next provider...",
            file=sys.stderr,
            flush=True,
        )


def _format_mineru_auth_error(api_key: str, base_url: str, detail: str = "") -> str:
    jwt_hint = ""
    if api_key.count(".") != 2 or len(api_key) < 80:
        jwt_hint = (
            f" (token hiện tại dài {len(api_key)} ký tự, {api_key.count('.')} dấu chấm — "
            f"MinerU Cloud API v4 yêu cầu JWT token dạng `eyJ...` gồm 3 đoạn lấy tại https://mineru.net/apiManage/token)."
        )
    extra = f" Chi tiết: {detail}" if detail else ""
    return (
        f"Xác thực MinerU Cloud thất bại tại {base_url}: PDF_MINERU_CLOUD_API_KEY trong .env "
        f"không hợp lệ hoặc đã hết hạn{jwt_hint}.{extra}"
    )


def check_mineru_cloud_auth(
    api_key: str,
    base_url: str,
    timeout: float = 8.0,
) -> Tuple[bool, str]:
    """Lightweight read-only auth probe against MinerU Cloud API without uploading files."""
    import httpx
    try:
        resp = httpx.get(
            f"{base_url.rstrip('/')}/extract/task/preflight-auth-probe",
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=timeout,
        )
    except Exception:
        # Don't block if offline/slow proxy; actual upload/submit will report network error.
        return True, ""

    body = (resp.text or "")[:300]
    if resp.status_code in (401, 403) or '"A0202"' in body or '"A0201"' in body:
        return False, _format_mineru_auth_error(api_key, base_url, f"HTTP {resp.status_code}: {body}")
    return True, ""


def _ocr_single_page_vision_llm(
    page_path: Path,
    page_num: int,
    configs: List[Dict[str, str]],
    request_timeout: float = 60.0,
) -> str:
    import httpx
    if str(SCRIPTS_DIR) not in sys.path:
        sys.path.insert(0, str(SCRIPTS_DIR))
    from math_normalize import normalize_latex_math

    img_bytes = page_path.read_bytes()
    b64 = base64.b64encode(img_bytes).decode("ascii")
    data_uri = f"data:image/png;base64,{b64}"

    prompt_text = (
        "Transcribe ALL text, headings, lists, tables, and mathematical formulas on this scanned book page "
        "faithfully into clean Markdown.\n"
        "Rules:\n"
        "- Do NOT translate — transcribe in the page's original language.\n"
        "- Convert ALL mathematical symbols, fractions, exponents, matrices, sums, integrals, Greek letters, "
        "and equations into standard Pandoc-compatible LaTeX (`$...$` inline, `$$...$$` display).\n"
        "- Omit top/bottom running headers and standalone page numbers.\n"
        "- Output ONLY the transcribed Markdown (no commentary or code fences around the whole page)."
    )

    active_configs = [c for c in configs if not _is_vision_cooling_down(c)]
    if not active_configs:
        active_configs = list(configs)

    last_err = ""
    for cfg in active_configs:
        base_url = _normalize_gemini_openai_url(cfg["base_url"])
        url = base_url if base_url.endswith("/chat/completions") else f"{base_url}/chat/completions"
        headers = {"Content-Type": "application/json"}
        if cfg.get("api_key"):
            headers["Authorization"] = f"Bearer {cfg['api_key']}"
        payload: Dict[str, Any] = {
            "model": cfg["model"],
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt_text},
                        {"type": "image_url", "image_url": {"url": data_uri}},
                    ],
                }
            ],
            "temperature": 0.1,
            "max_tokens": 4096,
        }
        if "nvidia" in base_url.lower() and "qwen" in cfg["model"].lower():
            payload["chat_template_kwargs"] = {"enable_thinking": False}
        try:
            with httpx.Client(timeout=request_timeout) as client:
                resp = client.post(url, headers=headers, json=payload)
            if resp.status_code == 200:
                data = resp.json()
                content = (
                    (data.get("choices") or [{}])[0]
                    .get("message", {})
                    .get("content", "")
                    .strip()
                )
                if content:
                    content = re.sub(r"^```(?:markdown|md)?\s*|\s*```$", "", content, flags=re.DOTALL).strip()
                    return normalize_latex_math(content)
                last_err = f"{cfg['model']} returned empty content"
            else:
                last_err = f"{cfg['model']} HTTP {resp.status_code}: {resp.text[:160]}"
                if resp.status_code in (401, 402, 403, 404, 410, 429, 500, 502, 503, 504):
                    _mark_vision_cooldown(cfg, resp.status_code, last_err)
        except Exception as exc:
            last_err = f"{cfg['model']}: {str(exc)[:160]}"
            _mark_vision_cooldown(cfg, None, last_err)

    raise RuntimeError(f"Vision LLM OCR failed on page {page_num}: {last_err}")


def _assemble_pages_markdown(page_texts: Sequence[str], title_hint: Optional[str] = None) -> str:
    blocks: List[str] = []
    if title_hint:
        blocks.append(f"# {title_hint}\n")
    for idx, text in enumerate(page_texts, start=1):
        clean = (text or "").strip()
        if not clean:
            continue
        blocks.append(f"<!-- page {idx} -->\n\n{clean}")
    return "\n\n".join(blocks).strip() + "\n"


def _split_pdf_into_parts(
    pdf_path: str,
    work_dir: str,
    max_pages: int = 180,
    total_pages: Optional[int] = None,
) -> List[Tuple[int, int, Path]]:
    """Split a PDF into <=max_pages chunks when it exceeds MinerU Cloud's 200-page limit."""
    pages = total_pages if total_pages is not None else _pdf_page_count(pdf_path)
    if pages <= 0 or pages <= max_pages:
        return [(1, max(1, pages), Path(pdf_path))]

    ranges = [(s, min(pages, s + max_pages - 1)) for s in range(1, pages + 1, max_pages)]
    os.makedirs(work_dir, exist_ok=True)
    stem = Path(pdf_path).stem
    qpdf = shutil.which("qpdf")
    pdfsep = shutil.which("pdfseparate")
    pdfunite = shutil.which("pdfunite")

    parts: List[Tuple[int, int, Path]] = []
    if qpdf:
        for idx, (s, e) in enumerate(ranges, start=1):
            part_path = Path(work_dir) / f"{stem}_part_{idx:03d}.pdf"
            res = subprocess.run(
                [qpdf, pdf_path, "--pages", ".", f"{s}-{e}", "--", str(part_path)],
                capture_output=True,
                text=True,
                timeout=120,
            )
            if res.returncode not in (0, 3) or not part_path.is_file():
                raise RuntimeError(f"qpdf split failed ({res.returncode}): {res.stderr[:240]}")
            parts.append((s, e, part_path))
        return parts

    if pdfsep and pdfunite:
        for idx, (s, e) in enumerate(ranges, start=1):
            part_dir = Path(work_dir) / f"_sep_{idx:03d}"
            part_dir.mkdir(parents=True, exist_ok=True)
            res = subprocess.run(
                [pdfsep, "-f", str(s), "-l", str(e), pdf_path, str(part_dir / "p-%05d.pdf")],
                capture_output=True,
                text=True,
                timeout=180,
            )
            single_pages = sorted(part_dir.glob("p-*.pdf"))
            if res.returncode != 0 or not single_pages:
                raise RuntimeError(f"pdfseparate failed ({res.returncode}): {res.stderr[:240]}")
            part_path = Path(work_dir) / f"{stem}_part_{idx:03d}.pdf"
            ures = subprocess.run(
                [pdfunite, *[str(p) for p in single_pages], str(part_path)],
                capture_output=True,
                text=True,
                timeout=180,
            )
            if ures.returncode != 0 or not part_path.is_file():
                raise RuntimeError(f"pdfunite failed ({ures.returncode}): {ures.stderr[:240]}")
            parts.append((s, e, part_path))
        return parts

    try:
        import pypdf
        reader = pypdf.PdfReader(pdf_path)
        for idx, (s, e) in enumerate(ranges, start=1):
            writer = pypdf.PdfWriter()
            for p_idx in range(s - 1, e):
                writer.add_page(reader.pages[p_idx])
            part_path = Path(work_dir) / f"{stem}_part_{idx:03d}.pdf"
            with open(part_path, "wb") as f:
                writer.write(f)
            parts.append((s, e, part_path))
        return parts
    except ImportError:
        raise RuntimeError(
            f"PDF has {pages} pages (exceeds MinerU Cloud 200-page limit) and no PDF splitter "
            f"(qpdf, pdfseparate+pdfunite, or pypdf) was found."
        )


def _rewrite_relative_md_assets(md_text: str, prefix: str) -> str:
    """Prefix relative image URLs inside extracted part Markdown so merged book.md resolves assets cleanly."""
    clean_prefix = prefix.strip("/")
    if not clean_prefix or clean_prefix == ".":
        return md_text

    def _join_rel(raw_url: str) -> str:
        u = raw_url.strip()
        low = u.lower()
        if not u or u.startswith(("/", "#")) or low.startswith(("http://", "https://", "data:", "mailto:")):
            return raw_url
        if u.startswith("./"):
            u = u[2:]
        return f"{clean_prefix}/{u}"

    out = re.sub(
        r"(!\[[^\]]*\]\()([^)\s]+)((?:\s+\"[^\"]*\")?\))",
        lambda m: f"{m.group(1)}{_join_rel(m.group(2))}{m.group(3)}",
        md_text,
    )
    out = re.sub(
        r"(<img\b[^>]*\bsrc\s*=\s*([\"']))([^\"']+)(\2[^>]*>)",
        lambda m: f"{m.group(1)}{_join_rel(m.group(3))}{m.group(4)}",
        out,
        flags=re.IGNORECASE,
    )
    return out


def _extract_mineru_zip_bytes(zip_bytes: bytes, target_dir: str, normalize_fn) -> Tuple[Path, str]:
    os.makedirs(target_dir, exist_ok=True)
    out_root = os.path.realpath(target_dir)
    md_candidates: List[Path] = []
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zf:
        for info in zf.infolist():
            if info.is_dir():
                continue
            rel_name = info.filename.replace("\\", "/").lstrip("/")
            if not rel_name or rel_name.startswith("__MACOSX/"):
                continue
            dest = os.path.realpath(os.path.join(out_root, rel_name))
            if not (dest == out_root or dest.startswith(out_root + os.sep)):
                continue
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            with zf.open(info) as src, open(dest, "wb") as dst:
                dst.write(src.read())
            if dest.lower().endswith((".md", ".markdown")):
                md_candidates.append(Path(dest))

    if not md_candidates:
        raise RuntimeError("MinerU Cloud ZIP archive did not contain any Markdown (.md) file.")

    chosen = next((p for p in md_candidates if p.name.lower() == "full.md"), None) or md_candidates[0]
    raw_md = chosen.read_text(encoding="utf-8", errors="replace")
    norm_md = normalize_fn(raw_md)
    chosen.write_text(norm_md, encoding="utf-8")
    for extra in md_candidates:
        if extra != chosen and extra.exists():
            extra.unlink()
    return chosen, norm_md


def _upload_and_fetch_mineru_zip(
    pdf_path: str,
    cfg: Dict[str, Any],
    is_ocr: bool,
    part_label: str = "",
) -> bytes:
    import httpx

    api_key = cfg["api_key"]
    base_url = cfg["base_url"]
    file_size = os.path.getsize(pdf_path)
    filename = os.path.basename(pdf_path)
    payload: Dict[str, Any] = {
        "files": [{"name": filename, "is_ocr": bool(is_ocr)}],
        "enable_formula": True,
        "enable_table": True,
        "model_version": cfg["model_version"],
        "language": cfg["language"],
    }
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    prefix = f"[MinerU Cloud{part_label}]"
    print(
        f"{prefix} Submitting '{filename}' ({file_size / (1024 * 1024):.2f} MB) "
        f"to {base_url} (model={cfg['model_version']}, lang={cfg['language']}, is_ocr={is_ocr})...",
        flush=True,
    )

    with httpx.Client(timeout=120.0) as client:
        res = client.post(f"{base_url}/file-urls/batch", json=payload, headers=headers)
        if res.status_code in (401, 403):
            raise RuntimeError(_format_mineru_auth_error(api_key, base_url, f"HTTP {res.status_code}: {res.text[:220]}"))
        if res.status_code >= 400:
            raise RuntimeError(f"MinerU Cloud /file-urls/batch HTTP {res.status_code}: {res.text[:300]}")
        res_data = res.json()
        if str(res_data.get("msgCode") or "") in ("A0201", "A0202"):
            raise RuntimeError(_format_mineru_auth_error(api_key, base_url, json.dumps(res_data, ensure_ascii=False)[:220]))
        if res_data.get("code") != 0 or not res_data.get("data"):
            raise RuntimeError(f"MinerU Cloud rejected batch request: {res_data}")

        data = res_data["data"]
        batch_id = data.get("batch_id")
        upload_urls = data.get("file_urls") or data.get("files") or []
        if not batch_id or not upload_urls:
            raise RuntimeError(f"MinerU Cloud response missing batch_id/upload_url: {res_data}")

        upload_url = upload_urls[0] if isinstance(upload_urls[0], str) else upload_urls[0].get("url", "")
        if not upload_url:
            raise RuntimeError(f"MinerU Cloud invalid upload URL entry: {upload_urls[0]!r}")

        with open(pdf_path, "rb") as f:
            pdf_bytes = f.read()
        put_res = client.put(upload_url, content=pdf_bytes, timeout=300.0)
        if put_res.status_code >= 400:
            raise RuntimeError(f"MinerU Cloud file upload HTTP {put_res.status_code}: {put_res.text[:300]}")
        print(f"{prefix} Uploaded batch_id={batch_id}. Waiting for extraction...", flush=True)

        deadline = time.monotonic() + cfg["timeout_sec"]
        last_status = ""
        poll_headers = {"Authorization": f"Bearer {api_key}"}
        zip_url: Optional[str] = None

        while time.monotonic() < deadline:
            time.sleep(3.0)
            poll_res = client.get(f"{base_url}/extract-results/batch/{batch_id}", headers=poll_headers, timeout=60.0)
            if poll_res.status_code >= 400:
                print(f"{prefix} Poll warning HTTP {poll_res.status_code}: {poll_res.text[:160]}", flush=True)
                continue
            poll_data = poll_res.json()
            extract_result = (poll_data.get("data") or {}).get("extract_result")
            rows = extract_result if isinstance(extract_result, list) else ([extract_result] if extract_result else [])
            if not rows:
                continue
            row = rows[0] or {}
            state = str(row.get("state") or "")
            prog = row.get("extract_progress") or {}
            prog_txt = ""
            if isinstance(prog, dict) and prog.get("total_pages"):
                prog_txt = f" ({prog.get('extracted_pages', 0)}/{prog.get('total_pages')} pages)"
            status_line = f"{state}{prog_txt}"
            if status_line != last_status:
                last_status = status_line
                print(f"{prefix} batch={batch_id} state={status_line}", flush=True)

            if state == "failed":
                err_msg = row.get("err_msg") or "Unknown MinerU Cloud error"
                raise RuntimeError(f"MinerU Cloud extraction failed (batch={batch_id}): {err_msg}")
            if state == "done":
                zip_url = row.get("full_zip_url")
                if not zip_url:
                    raise RuntimeError(f"MinerU Cloud done without full_zip_url (batch={batch_id})")
                break

        if not zip_url:
            raise RuntimeError(f"MinerU Cloud timed out after {cfg['timeout_sec']}s (batch={batch_id}).")

        print(f"{prefix} Downloading result archive...", flush=True)
        zip_res = client.get(zip_url, timeout=300.0)
        if zip_res.status_code >= 400:
            raise RuntimeError(f"MinerU Cloud ZIP download HTTP {zip_res.status_code}: {zip_res.text[:200]}")
        return zip_res.content


def parse_pdf_with_mineru_cloud(
    pdf_path: str,
    out_dir: str,
    env_map: Optional[Dict[str, str]] = None,
    lang_hint: Optional[str] = None,
    cache_dir: Optional[str] = None,
) -> Path:
    """Upload PDF (auto-splitting >max_pages_per_part) to MinerU Cloud API v4, return Markdown Path."""
    if str(SCRIPTS_DIR) not in sys.path:
        sys.path.insert(0, str(SCRIPTS_DIR))
    from math_normalize import normalize_latex_math

    cfg = resolve_mineru_cloud_config(env_map=env_map, lang_hint=lang_hint)
    api_key = cfg["api_key"]
    if not api_key:
        raise RuntimeError(
            "Thiếu PDF_MINERU_CLOUD_API_KEY (hoặc MINERU_API_KEY) trong .env để dùng mineru-cloud."
        )
    if not os.path.isfile(pdf_path):
        raise FileNotFoundError(f"PDF not found: {pdf_path}")

    file_size = os.path.getsize(pdf_path)
    if file_size > 200 * 1024 * 1024:
        raise RuntimeError(
            f"PDF size ({file_size / (1024 * 1024):.1f} MB) exceeds MinerU Cloud 200 MB limit; use gemini-ocr or vision-ocr."
        )

    ocr_mode = cfg["ocr_mode"]
    if ocr_mode in ("1", "true", "yes"):
        is_ocr = True
    elif ocr_mode in ("0", "false", "no"):
        is_ocr = False
    else:
        is_ocr = is_scanned_pdf_via_pdftotext(pdf_path)

    total_pages = _pdf_page_count(pdf_path)
    max_pages = cfg["max_pages_per_part"]
    cache_root = Path(cache_dir) if cache_dir else None
    if cache_root is not None:
        cache_root.mkdir(parents=True, exist_ok=True)

    file_hash = hashlib.sha256(Path(pdf_path).read_bytes()).hexdigest()[:12]

    with tempfile.TemporaryDirectory(prefix="tb_mineru_split_") as split_tmp:
        parts = _split_pdf_into_parts(pdf_path, split_tmp, max_pages=max_pages, total_pages=total_pages)
        if len(parts) > 1:
            print(
                f"[MinerU Cloud] PDF has {total_pages} pages (> {max_pages} limit per request); "
                f"auto-split into {len(parts)} parts...",
                flush=True,
            )

        if len(parts) == 1:
            s_p, e_p, part_pdf = parts[0]
            cache_zip: Optional[Path] = None
            if cache_root is not None:
                tag = hashlib.sha256(
                    f"{file_hash}:{s_p}-{e_p}:{cfg['model_version']}:{cfg['language']}:{is_ocr}".encode("utf-8")
                ).hexdigest()[:12]
                cache_zip = cache_root / f"part_001_{tag}.zip"
            if cache_zip is not None and cache_zip.is_file():
                print(f"[MinerU Cloud] Reusing cached ZIP ({cache_zip.name})...", flush=True)
                zip_bytes = cache_zip.read_bytes()
            else:
                zip_bytes = _upload_and_fetch_mineru_zip(str(part_pdf), cfg, is_ocr=is_ocr)
                if cache_zip is not None:
                    tmp_z = cache_zip.with_name(f".{cache_zip.name}.tmp.{os.getpid()}")
                    tmp_z.write_bytes(zip_bytes)
                    os.replace(tmp_z, cache_zip)
            chosen, norm_md = _extract_mineru_zip_bytes(zip_bytes, out_dir, normalize_latex_math)
            print(f"[MinerU Cloud] Extracted Markdown: {chosen} ({len(norm_md)} chars).", flush=True)
            return chosen

        os.makedirs(out_dir, exist_ok=True)
        out_root = Path(out_dir)
        merged_sections: List[str] = []
        for idx, (s_p, e_p, part_pdf) in enumerate(parts, start=1):
            label = f" part {idx}/{len(parts)} p.{s_p}-{e_p}"
            cache_zip = None
            if cache_root is not None:
                tag = hashlib.sha256(
                    f"{file_hash}:{s_p}-{e_p}:{cfg['model_version']}:{cfg['language']}:{is_ocr}".encode("utf-8")
                ).hexdigest()[:12]
                cache_zip = cache_root / f"part_{idx:03d}_{tag}.zip"
            if cache_zip is not None and cache_zip.is_file():
                print(f"[MinerU Cloud{label}] Reusing cached ZIP ({cache_zip.name})...", flush=True)
                zip_bytes = cache_zip.read_bytes()
            else:
                zip_bytes = _upload_and_fetch_mineru_zip(str(part_pdf), cfg, is_ocr=is_ocr, part_label=label)
                if cache_zip is not None:
                    tmp_z = cache_zip.with_name(f".{cache_zip.name}.tmp.{os.getpid()}")
                    tmp_z.write_bytes(zip_bytes)
                    os.replace(tmp_z, cache_zip)

            part_out = out_root / f"part_{idx:03d}"
            chosen_part, part_md = _extract_mineru_zip_bytes(zip_bytes, str(part_out), normalize_latex_math)
            asset_rel = chosen_part.parent.relative_to(out_root).as_posix()
            rewritten = _rewrite_relative_md_assets(part_md, asset_rel)
            if chosen_part.exists():
                chosen_part.unlink()
            merged_sections.append(rewritten.strip())

        merged_path = out_root / "book.md"
        merged_text = normalize_latex_math("\n\n".join(s for s in merged_sections if s).strip() + "\n")
        merged_path.write_text(merged_text, encoding="utf-8")
        print(
            f"[MinerU Cloud] Merged {len(parts)} parts into {merged_path} ({len(merged_text)} chars).",
            flush=True,
        )
        return merged_path


def ocr_pdf_to_markdown(
    pdf_path: str,
    engine: str = "apple-vision",
    dpi: int = 180,
    first_page: Optional[int] = None,
    last_page: Optional[int] = None,
    max_workers: Optional[int] = None,
    cache_dir: Optional[str] = None,
    env_map: Optional[Dict[str, str]] = None,
) -> str:
    """OCR a PDF into clean Markdown using `apple-vision`, `gemini-ocr`, or `vision-ocr` (multimodal LLM)."""
    env = env_map if env_map is not None else load_ocr_env_map()
    if max_workers is None:
        try:
            max_workers = max(1, int(env.get("OCR_MAX_WORKERS") or "6"))
        except ValueError:
            max_workers = 6
    title_hint = Path(pdf_path).stem.replace("_", " ").strip()
    with tempfile.TemporaryDirectory(prefix="tb_ocr_") as tmp_dir:
        try:
            env_dpi = int(env.get("OCR_DPI") or ("160" if engine in ("vision-ocr", "gemini-ocr") else str(dpi)))
        except ValueError:
            env_dpi = 160 if engine in ("vision-ocr", "gemini-ocr") else dpi
        render_dpi = env_dpi if engine in ("vision-ocr", "gemini-ocr") else dpi
        pages = render_pdf_pages_png(pdf_path, tmp_dir, dpi=render_dpi, first_page=first_page, last_page=last_page)
        if not pages:
            raise RuntimeError(f"No pages rendered from PDF: {pdf_path}")

        print(f"OCR ({engine}): rendered {len(pages)} page(s) at {render_dpi} DPI...", flush=True)
        t0 = time.monotonic()

        if engine in ("vision-ocr", "gemini-ocr"):
            configs = resolve_vision_ocr_configs(engine=engine, env_map=env)
            if not configs:
                if sys.platform == "darwin":
                    print("Warning: no Vision LLM configs found; falling back to Apple Vision OCR.", flush=True)
                    texts = ocr_images_with_apple_vision(pages)
                    return _assemble_pages_markdown(texts, title_hint=title_hint)
                raise RuntimeError(
                    f"No Vision LLM configs found in .env for '{engine}'. Configure GEMINI_API_KEY / GEMINI_OCR_MODEL or OCR_API_KEY / OCR_API_MODEL / OCR_API_URL."
                )

            provider_summary = ", ".join(f"{c['provider']}:{c['model']}@{c['base_url']}" for c in configs[:3])
            print(f"OCR ({engine}) provider order: {provider_summary}", flush=True)

            cache_root: Optional[Path] = None
            cache_tag = hashlib.sha256(f"{engine}:{configs[0]['model']}:{render_dpi}".encode("utf-8")).hexdigest()[:10]
            if cache_dir:
                cache_root = Path(cache_dir)
                cache_root.mkdir(parents=True, exist_ok=True)

            results: List[str] = [""] * len(pages)
            todo: List[Tuple[int, Path]] = []
            for i, p in enumerate(pages):
                if cache_root is not None:
                    cp = cache_root / f"{cache_tag}_p{i + 1:04d}.md"
                    if cp.is_file():
                        cached_txt = cp.read_text(encoding="utf-8", errors="replace").strip()
                        if cached_txt:
                            results[i] = cached_txt
                            continue
                todo.append((i, p))

            if len(todo) < len(pages):
                print(f"OCR ({engine}): loaded {len(pages) - len(todo)}/{len(pages)} cached page(s).", flush=True)

            fallback_indices: List[int] = []
            last_llm_err = ""

            def _job(idx_path: Tuple[int, Path]):
                i, p = idx_path
                try:
                    txt = _ocr_single_page_vision_llm(p, i + 1, configs)
                    if cache_root is not None and txt.strip():
                        tmp_cp = cache_root / f".{cache_tag}_p{i + 1:04d}.tmp.{os.getpid()}"
                        tmp_cp.write_text(txt, encoding="utf-8")
                        os.replace(tmp_cp, cache_root / f"{cache_tag}_p{i + 1:04d}.md")
                    return i, txt, True, ""
                except Exception as exc:
                    err_s = str(exc)
                    print(f"Warning: {engine} page {i + 1} fell back to Apple Vision ({err_s})", file=sys.stderr, flush=True)
                    return i, "", False, err_s

            if todo:
                done_count = len(pages) - len(todo)
                with concurrent.futures.ThreadPoolExecutor(max_workers=min(max_workers, len(todo))) as ex:
                    for i, txt, ok, err_s in ex.map(_job, todo):
                        done_count += 1
                        if ok:
                            results[i] = txt
                        else:
                            fallback_indices.append(i)
                            if err_s:
                                last_llm_err = err_s
                        if done_count % 15 == 0 or done_count == len(pages):
                            print(f"OCR ({engine}): {done_count}/{len(pages)} pages processed...", flush=True)

            if fallback_indices:
                if todo and len(fallback_indices) == len(todo):
                    raise RuntimeError(
                        f"{engine} failed on all {len(todo)} attempted page(s). Last error: {last_llm_err}"
                    )
                if sys.platform == "darwin":
                    fb_texts = ocr_images_with_apple_vision([pages[i] for i in fallback_indices])
                    for i, fb_txt in zip(fallback_indices, fb_texts):
                        results[i] = fb_txt
                else:
                    raise RuntimeError(
                        f"{engine} failed on {len(fallback_indices)} page(s) and Apple Vision fallback is only available on macOS."
                    )

            print(f"{engine} finished {len(pages)} pages in {time.monotonic() - t0:.1f}s.", flush=True)
            return _assemble_pages_markdown(results, title_hint=title_hint)

        texts = ocr_images_with_apple_vision(pages)
        print(f"Apple Vision OCR finished {len(pages)} pages in {time.monotonic() - t0:.1f}s.", flush=True)
        return _assemble_pages_markdown(texts, title_hint=title_hint)
