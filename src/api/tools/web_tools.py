"""Web search and content extraction tools for the Agent OS agent."""

import ipaddress
import json
import logging
import re
import socket
import urllib.request
import urllib.parse
import urllib.error
import xml.etree.ElementTree as ET
from typing import Any, Tuple
from langchain.tools import tool
from src.agents.tool_result_guard import guard_tool_output

logger = logging.getLogger(__name__)

_BLOCKED_HOSTNAMES = {"localhost", "localhost.localdomain", "metadata.google.internal"}


def _validate_public_url(url: str) -> Tuple[bool, str]:
    """Validate that URL is public http/https and does not resolve to private/loopback/link-local IPs."""
    if not url or not isinstance(url, str):
        return False, "Empty or invalid URL"
    try:
        parsed = urllib.parse.urlparse(url.strip())
    except Exception as e:
        return False, f"Malformed URL: {e}"

    if parsed.scheme.lower() not in ("http", "https"):
        return False, f"Blocked URL scheme '{parsed.scheme}': only http/https allowed"

    hostname = (parsed.hostname or "").strip().lower()
    if not hostname:
        return False, "URL missing hostname"

    if hostname in _BLOCKED_HOSTNAMES or hostname.endswith((".local", ".internal")):
        return False, f"Blocked internal hostname '{hostname}'"

    # Check literal IP first
    try:
        ip_obj = ipaddress.ip_address(hostname)
        if (
            ip_obj.is_private
            or ip_obj.is_loopback
            or ip_obj.is_link_local
            or ip_obj.is_multicast
            or ip_obj.is_reserved
            or ip_obj.is_unspecified
        ):
            return False, f"Blocked non-public IP '{ip_obj}'"
        return True, ""
    except ValueError:
        pass

    # Resolve DNS and verify all returned addresses are public
    try:
        addr_infos = socket.getaddrinfo(hostname, None)
    except socket.gaierror as e:
        return False, f"DNS resolution failed for '{hostname}': {e}"

    for info in addr_infos:
        ip_str = info[4][0]
        # Strip IPv6 zone index if present
        ip_str = ip_str.split("%")[0]
        try:
            ip_obj = ipaddress.ip_address(ip_str)
            if (
                ip_obj.is_private
                or ip_obj.is_loopback
                or ip_obj.is_link_local
                or ip_obj.is_multicast
                or ip_obj.is_reserved
                or ip_obj.is_unspecified
            ):
                return False, f"Blocked resolved non-public IP '{ip_obj}' for '{hostname}'"
        except ValueError:
            return False, f"Invalid resolved IP '{ip_str}'"

    return True, ""


class _SafeRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Prevent SSRF via HTTP redirects to internal/private addresses."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        allowed, reason = _validate_public_url(newurl)
        if not allowed:
            raise urllib.error.URLError(f"Redirect blocked by SSRF policy: {reason}")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


@tool
def web_search(query: str) -> str:
    """Searches the web for the given query and returns a summary of matches and links.
    IMPORTANT: Keep queries very short and simple (max 3-4 keywords). DO NOT use complex boolean operators (AND, OR, quotes) as they cause search engines to return 0 results.
    """
    res = _execute_web_search(query)
    return guard_tool_output("web_search", res)


@tool
def web_extract(urls: Any) -> str:
    """Extracts high-quality Markdown content from a list of URLs using Crawl4AI (with JS rendering).
    IMPORTANT: Do NOT extract massive index, search, or directory pages (like arxiv.org/list/). Only extract specific article or document URLs.
    """
    import os
    import asyncio

    if isinstance(urls, str):
        try:
            parsed = json.loads(urls)
            if isinstance(parsed, list):
                urls = parsed
            else:
                urls = [urls]
        except Exception:
            urls = [urls]
    elif not isinstance(urls, list):
        urls = [str(urls)]

    results = {}
    safe_urls = []
    for u in urls:
        allowed, reason = _validate_public_url(str(u))
        if not allowed:
            results[str(u)] = f"Blocked by SSRF policy: {reason}"
        else:
            safe_urls.append(str(u))

    if not safe_urls:
        raw_json = json.dumps(results, ensure_ascii=False, indent=2)
        return guard_tool_output("web_extract", raw_json)

    async def _crawl_urls_with_crawl4ai(target_urls: list[str]) -> dict[str, str]:
        extracted = {}
        try:
            from crawl4ai import AsyncWebCrawler, BrowserConfig, CrawlerRunConfig, CacheMode

            browser_cfg = BrowserConfig(headless=True, verbose=False)
            run_cfg = CrawlerRunConfig(
                cache_mode=CacheMode.BYPASS,
                word_count_threshold=10,
                remove_overlay_elements=True,
            )

            async with AsyncWebCrawler(config=browser_cfg) as crawler:
                for target_url in target_urls:
                    try:
                        result = await crawler.arun(url=target_url, config=run_cfg)
                        if result and result.success:
                            content = result.markdown or result.cleaned_html or result.html or ""
                            if len(content) > 8000:
                                content = content[:8000] + "\n\n...[content truncated]"
                            extracted[target_url] = content
                        else:
                            extracted[target_url] = f"Crawl4AI failed to extract: {getattr(result, 'error_message', 'Unknown error')}"
                    except Exception as e:
                        extracted[target_url] = f"Crawl4AI extraction error: {str(e)}"
        except ImportError:
            logger.warning("crawl4ai module not imported, skipping to fallback")
        except Exception as e:
            logger.warning(f"AsyncWebCrawler failed: {str(e)}")
        return extracted

    # Try Crawl4AI async execution first
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            # If inside an active event loop, run in thread pool to prevent loop collision
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor() as pool:
                crawled_results = pool.submit(lambda: asyncio.run(_crawl_urls_with_crawl4ai(safe_urls))).result(timeout=45)
        else:
            crawled_results = asyncio.run(_crawl_urls_with_crawl4ai(safe_urls))
        results.update(crawled_results)
    except Exception as e:
        logger.warning(f"Crawl4AI execution wrapper failed: {str(e)}")

    # Fallback to standard urllib + regex extraction for any missing/failed URLs
    safe_opener = urllib.request.build_opener(_SafeRedirectHandler())
    for url in safe_urls:
        if url not in results or results[url].startswith("Crawl4AI extraction error") or results[url].startswith("Crawl4AI failed"):
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)"})
                with safe_opener.open(req, timeout=10) as response:
                    content_type = response.headers.get("Content-Type", "")
                    if "pdf" in content_type.lower():
                        results[url] = f"PDF file detected at {url}. Use 'read_skill(skill_name=\"ocr-and-documents\")' or 'pymupdf' for local PDF parsing."
                        continue
                    html = response.read().decode("utf-8", errors="ignore")

                html = re.sub(r"<script[^>]*>.*?</script>", "", html, flags=re.DOTALL | re.IGNORECASE)
                html = re.sub(r"<style[^>]*>.*?</style>", "", html, flags=re.DOTALL | re.IGNORECASE)
                text = re.sub(r"<[^>]+>", " ", html)
                text = re.sub(r"\s+", " ", text).strip()
                results[url] = text[:4000] + "..." if len(text) > 4000 else text
            except Exception as e:
                results[url] = f"Error extracting content: {str(e)}"

    raw_json = json.dumps(results, ensure_ascii=False, indent=2)
    return guard_tool_output("web_extract", raw_json)


import abc
import os

class WebSearchProvider(abc.ABC):
    @abc.abstractmethod
    def search(self, query: str) -> dict:
        pass

class SearXNGProvider(WebSearchProvider):
    def search(self, query: str) -> dict:
        searxng_url = os.getenv("SEARXNG_URL")
        if not searxng_url:
            return {"success": False, "error": "SEARXNG_URL not set"}
        results = []
        try:
            base_url = searxng_url.rstrip("/")
            req_url = f"{base_url}/search?q={urllib.parse.quote(query)}&format=json"
            req = urllib.request.Request(req_url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=5) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                for res in data.get("results", []):
                    results.append({
                        "title": res.get("title", ""),
                        "url": res.get("url", ""),
                        "snippet": res.get("content", ""),
                        "source": f"SearXNG ({res.get('engine', 'Unknown')})"
                    })
            if results:
                return {"success": True, "data": results}
            return {"success": False, "error": "No results"}
        except Exception as e:
            logger.warning(f"SearXNG failed: {e}")
            return {"success": False, "error": str(e)}

class TavilyProvider(WebSearchProvider):
    def search(self, query: str) -> dict:
        key = os.getenv("TAVILY_API_KEY")
        if not key:
            return {"success": False, "error": "TAVILY_API_KEY not set"}
        results = []
        try:
            req_url = "https://api.tavily.com/search"
            req_data = json.dumps({"api_key": key, "query": query, "search_depth": "basic", "include_answer": False, "max_results": 5}).encode("utf-8")
            req = urllib.request.Request(req_url, data=req_data, headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=5) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                for res in data.get("results", []):
                    results.append({"title": res.get("title", ""), "url": res.get("url", ""), "snippet": res.get("content", ""), "source": "Tavily Search"})
            if results:
                return {"success": True, "data": results}
            return {"success": False, "error": "No results"}
        except Exception as e:
            logger.warning(f"Tavily failed: {e}")
            return {"success": False, "error": str(e)}

class SerperProvider(WebSearchProvider):
    def search(self, query: str) -> dict:
        key = os.getenv("SERPER_API_KEY")
        if not key:
            return {"success": False, "error": "SERPER_API_KEY not set"}
        results = []
        try:
            req_url = "https://google.serper.dev/search"
            req_data = json.dumps({"q": query, "num": 5}).encode("utf-8")
            req = urllib.request.Request(req_url, data=req_data, headers={"X-API-KEY": key, "Content-Type": "application/json", "User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=5) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                for res in data.get("organic", []):
                    results.append({"title": res.get("title", ""), "url": res.get("link", ""), "snippet": res.get("snippet", ""), "source": "Serper Google"})
            if results:
                return {"success": True, "data": results}
            return {"success": False, "error": "No results"}
        except Exception as e:
            logger.warning(f"Serper failed: {e}")
            return {"success": False, "error": str(e)}

class GoogleCSEProvider(WebSearchProvider):
    def search(self, query: str) -> dict:
        api_key = os.getenv("GOOGLE_SEARCH_API_KEY")
        cx = os.getenv("GOOGLE_SEARCH_CX")
        if not api_key or not cx:
            return {"success": False, "error": "GOOGLE_SEARCH config not set"}
        results = []
        try:
            req_url = f"https://www.googleapis.com/customsearch/v1?key={api_key}&cx={cx}&q={urllib.parse.quote(query)}"
            req = urllib.request.Request(req_url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=5) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                for res in data.get("items", []):
                    results.append({"title": res.get("title", ""), "url": res.get("link", ""), "snippet": res.get("snippet", ""), "source": "Google Custom Search"})
            if results:
                return {"success": True, "data": results}
            return {"success": False, "error": "No results"}
        except Exception as e:
            logger.warning(f"Google CSE failed: {e}")
            return {"success": False, "error": str(e)}

class WikipediaProvider(WebSearchProvider):
    def search(self, query: str) -> dict:
        results = []
        try:
            req_url = f"https://en.wikipedia.org/w/api.php?action=opensearch&search={urllib.parse.quote(query)}&limit=5&namespace=0&format=json"
            req = urllib.request.Request(req_url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=5) as resp:
                data = json.loads(resp.read().decode())
                titles, descs, links = data[1], data[2], data[3]
                for i in range(len(titles)):
                    results.append({"title": titles[i], "url": links[i], "snippet": descs[i] if descs[i] else "Wikipedia article.", "source": "Wikipedia"})
            if results:
                return {"success": True, "data": results}
            return {"success": False, "error": "No results"}
        except Exception as e:
            logger.warning(f"Wikipedia failed: {e}")
            return {"success": False, "error": str(e)}


def _execute_web_search(query: str) -> str:
    """Run a cascading web search across configured providers using Provider architecture."""
    query_normalized = re.sub(r"\bfrom:\s*[\"']?([a-zA-Z0-9_]+)[\"']?", r"site:x.com/\1", query)
    query_normalized = query_normalized.replace("site:twitter.com", "site:x.com")

    providers = [
        SearXNGProvider(),
        TavilyProvider(),
        SerperProvider(),
        GoogleCSEProvider(),
        WikipediaProvider()
    ]

    all_results = []
    seen_urls = set()

    for provider in providers:
        res = provider.search(query_normalized)
        if res.get("success") and res.get("data"):
            for item in res["data"]:
                if item["url"] not in seen_urls:
                    seen_urls.add(item["url"])
                    all_results.append(item)
            
            # Stop if we found enough results from any provider
            if len(all_results) >= 3:
                break

    if not all_results:
        return json.dumps({
            "success": False,
            "error": "No search results found. CRITICAL: Your query was likely too complex. REMOVE all boolean operators (OR, AND, quotes) and use a very short, simple natural language query."
        }, ensure_ascii=False, indent=2)

    return json.dumps({
        "success": True,
        "data": all_results[:10]
    }, ensure_ascii=False, indent=2)


def extract_query_from_args(args_str: str) -> str:
    """Extract the natural-language query from a skill argument string."""
    import shlex

    try:
        tokens = shlex.split(args_str)
    except Exception:
        tokens = args_str.split()

    query_tokens = []
    skip = False
    for i, token in enumerate(tokens):
        if skip:
            skip = False
            continue
        if token in ("-n", "--limit", "-l", "-limit") or token.startswith("-"):
            if not token.startswith("--") and len(token) > 1 and "=" in token:
                pass
            elif token.startswith("--") and "=" in token:
                pass
            else:
                if i + 1 < len(tokens) and not tokens[i + 1].startswith("-"):
                    skip = True
                continue
        query_tokens.append(token)

    query = " ".join(query_tokens).strip()
    return query.strip("'\"")
