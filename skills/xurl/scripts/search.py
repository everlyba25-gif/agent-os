import sys
import shutil
import os
import subprocess

def main():
    if len(sys.argv) < 2:
        print("Usage: python search.py <query> [-n <limit>]", file=sys.stderr)
        sys.exit(1)
        
    # Parse arguments: extract limit and reconstruct the query string
    args = sys.argv[1:]
    limit = 10
    query_parts = []
    i = 0
    while i < len(args):
        arg = args[i]
        if arg in ('-n', '--limit', '-l') and i + 1 < len(args):
            try:
                limit = int(args[i+1])
            except ValueError:
                pass
            i += 2
        elif arg.startswith('-n=') or arg.startswith('--limit='):
            try:
                limit = int(arg.split('=', 1)[1])
            except ValueError:
                pass
            i += 1
        elif arg.startswith('-l='):
            try:
                limit = int(arg.split('=', 1)[1])
            except ValueError:
                pass
            i += 1
        else:
            query_parts.append(arg)
            i += 1
            
    query = " ".join(query_parts).strip()
    if not query:
        print("Error: No search query provided.", file=sys.stderr)
        sys.exit(1)

    # Check if xurl CLI is installed
    xurl_path = shutil.which("xurl")
    if not xurl_path:
        print("Error: xurl CLI tool not found in system PATH. Please install xurl to use this skill.", file=sys.stderr)
        sys.exit(127)
        
    # Check auth status
    auth_check = subprocess.run([xurl_path, "auth", "status"], capture_output=True, text=True)
    if auth_check.returncode != 0 or "▸" not in auth_check.stdout or "oauth2" not in auth_check.stdout.lower():
        print("Error: xurl CLI is not authenticated. Please run 'xurl auth oauth2' in your terminal to configure credentials.", file=sys.stderr)
        sys.exit(127)
        
    # Run the actual xurl CLI search
    print(f"Performing official X (Twitter) search for: '{query}' with limit {limit}...")
    res = subprocess.run([xurl_path, "search", query, "-n", str(limit)], capture_output=True, text=True)
    if res.stdout:
        print(res.stdout)
    if res.stderr:
        print(res.stderr, file=sys.stderr)
    sys.exit(res.returncode)

if __name__ == "__main__":
    main()
