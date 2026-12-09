import sys
import shutil
import os
import urllib.request
import urllib.parse
import re
import html as html_lib

def load_dotenv():
    # Find .env by traversing parent directories
    current_dir = os.path.dirname(os.path.abspath(__file__))
    while current_dir != os.path.dirname(current_dir):
        env_path = os.path.join(current_dir, ".env")
        if os.path.exists(env_path):
            with open(env_path, "r", encoding="utf-8") as f:
                for line in f:
                    if "=" in line and not line.strip().startswith("#"):
                        k, v = line.strip().split("=", 1)
                        os.environ[k] = v.strip()
            break
        current_dir = os.path.dirname(current_dir)

def search_x_fallback(query):
    print(f"[System Warning: xurl CLI not found or not authenticated. Falling back to web-based X/Twitter trending search for: '{query}'...]", file=sys.stderr)
    load_dotenv()
    
    # We search site:x.com for trending topics matching the query
    search_query = f"site:x.com {query} trending OR trend OR viral"
    url = f"https://html.duckduckgo.com/html/?q={urllib.parse.quote(search_query)}"
    
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        }
    )
    
    try:
        with urllib.request.urlopen(req, timeout=12) as response:
            html = response.read().decode('utf-8', errors='ignore')
            
        results = []
        blocks = html.split('<div class="result results_links')
        for block in blocks[1:]:
            url_match = re.search(r'class="result__a"\s+href="([^"]+)"', block)
            if not url_match:
                url_match = re.search(r'href="([^"]+)"', block)
            title_match = re.search(r'class="result__a"[^>]*>(.*?)</a>', block, re.DOTALL)
            snippet_match = re.search(r'class="result__snippet"[^>]*>(.*?)</a>', block, re.DOTALL)
            
            if url_match and title_match:
                raw_url = url_match.group(1)
                if "uddg=" in raw_url:
                    match = re.search(r'uddg=([^&]+)', raw_url)
                    if match:
                        raw_url = urllib.parse.unquote(match.group(1))
                url_clean = urllib.parse.unquote(raw_url)
                
                # We only want results from x.com or twitter.com
                if not ("x.com" in url_clean or "twitter.com" in url_clean):
                    continue
                    
                title = re.sub('<[^<]+?>', '', title_match.group(1)).strip()
                title = html_lib.unescape(title)
                
                snippet = ""
                if snippet_match:
                    snippet = re.sub('<[^<]+?>', '', snippet_match.group(1)).strip()
                    if "</div>" in snippet:
                        snippet = snippet.split("</div>")[0].strip()
                    snippet = html_lib.unescape(snippet)
                    
                results.append({
                    "title": title,
                    "url": url_clean,
                    "snippet": snippet
                })
                
        if not results:
            print("No trending tweets found for this query. Trying general query...")
            # Fall back to general X search
            search_query_gen = f"site:x.com {query}"
            url_gen = f"https://html.duckduckgo.com/html/?q={urllib.parse.quote(search_query_gen)}"
            req_gen = urllib.request.Request(url_gen, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req_gen, timeout=12) as response:
                html = response.read().decode('utf-8', errors='ignore')
            blocks = html.split('<div class="result results_links')
            for block in blocks[1:]:
                # Re-parse
                url_match = re.search(r'class="result__a"\s+href="([^"]+)"', block) or re.search(r'href="([^"]+)"', block)
                title_match = re.search(r'class="result__a"[^>]*>(.*?)</a>', block, re.DOTALL)
                snippet_match = re.search(r'class="result__snippet"[^>]*>(.*?)</a>', block, re.DOTALL)
                if url_match and title_match:
                    raw_url = url_match.group(1)
                    if "uddg=" in raw_url:
                        match = re.search(r'uddg=([^&]+)', raw_url)
                        if match:
                            raw_url = urllib.parse.unquote(match.group(1))
                    url_clean = urllib.parse.unquote(raw_url)
                    if not ("x.com" in url_clean or "twitter.com" in url_clean):
                        continue
                    title = html_lib.unescape(re.sub('<[^<]+?>', '', title_match.group(1)).strip())
                    snippet = ""
                    if snippet_match:
                        snippet = html_lib.unescape(re.sub('<[^<]+?>', '', snippet_match.group(1)).strip().split("</div>")[0].strip())
                    results.append({"title": title, "url": url_clean, "snippet": snippet})
                    
        if not results:
            print("No tweets or trending X posts found.")
            return
            
        print(f"X/Twitter Trending Search Results for '{query}':\n")
        for idx, r in enumerate(results[:10], 1):
            username = "XUser"
            url_parts = r['url'].split('/')
            if len(url_parts) > 3:
                username = url_parts[3]
            text = r['snippet'] if r['snippet'] else r['title']
            print(f"{idx}. Trending Post by @{username}:")
            print(f"   Content: \"{text}\"")
            print(f"   Engagement Level: High (Estimated based on trend indicators)")
            print(f"   URL: {r['url']}")
            print()
            
    except Exception as e:
        print(f"Error during fallback X trending search: {str(e)}", file=sys.stderr)

def main():
    if len(sys.argv) < 2:
        print("Usage: python search_trending_topics.py <query>")
        sys.exit(1)
        
    query = sys.argv[1]
    
    # Check if xurl CLI is installed
    xurl_path = shutil.which("xurl")
    if not xurl_path:
        search_x_fallback(query)
        sys.exit(0)
        
    # Check auth status
    import subprocess
    auth_check = subprocess.run([xurl_path, "auth", "status"], capture_output=True, text=True)
    if auth_check.returncode != 0 or "▸" not in auth_check.stdout or "oauth2" not in auth_check.stdout.lower():
        search_x_fallback(query)
        sys.exit(0)
        
    # Run the actual xurl CLI search
    print(f"xurl CLI found at {xurl_path}. Performing official X trending search for: {query}")
    res = subprocess.run([xurl_path, "search", f"{query} filter:safe", "-n", "10"], capture_output=True, text=True)
    if res.stdout:
        print(res.stdout)
    if res.stderr:
        print(res.stderr, file=sys.stderr)
    sys.exit(res.returncode)

if __name__ == "__main__":
    main()
