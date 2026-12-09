#!/usr/bin/env python3
"""Search arXiv and display results in a clean format.

Usage:
    python search_arxiv.py "GRPO reinforcement learning"
    python search_arxiv.py "GRPO reinforcement learning" --max 10
    python search_arxiv.py "GRPO reinforcement learning" --sort date
    python search_arxiv.py --author "Yann LeCun" --max 5
    python search_arxiv.py --category cs.AI --sort date --max 10
    python search_arxiv.py --id 2402.03300
    python search_arxiv.py --id 2402.03300,2401.12345
"""
import sys
import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET

NS = {'a': 'http://www.w3.org/2005/Atom'}

def search(query=None, author=None, category=None, ids=None, max_results=5, sort="relevance", date_from=None, date_to=None):
    params = {}
    
    if ids:
        params['id_list'] = ids
    else:
        parts = []
        if query:
            parts.append(f'all:{urllib.parse.quote(query)}')
        if author:
            parts.append(f'au:{urllib.parse.quote(author)}')
        if category:
            parts.append(f'cat:{category}')
        if not parts:
            print("Error: provide a query, --author, --category, or --id")
            sys.exit(1)
        params['search_query'] = '+AND+'.join(parts)
    
    # If we filter by date, fetch more results from API to ensure we have enough matches after filtering
    api_max_results = max(max_results * 5, 100) if (date_from or date_to) else max_results
    params['max_results'] = str(api_max_results)
    
    sort_map = {
        "relevance": "relevance", 
        "date": "submittedDate", 
        "submitteddate": "submittedDate", 
        "submittedDate": "submittedDate",
        "updated": "lastUpdatedDate", 
        "lastupdateddate": "lastUpdatedDate"
    }
    params['sortBy'] = sort_map.get(sort, sort)
    params['sortOrder'] = 'descending'
    
    url = "https://export.arxiv.org/api/query?" + "&".join(f"{k}={v}" for k, v in params.items())
    
    req = urllib.request.Request(url, headers={'User-Agent': 'AgentOS/1.0'})
    with urllib.request.urlopen(req, timeout=15) as resp:
        data = resp.read()
    
    root = ET.fromstring(data)
    entries = root.findall('a:entry', NS)
    
    if not entries:
        print("No results found.")
        return
    
    # Filter entries by date client-side if requested
    filtered_entries = []
    for entry in entries:
        published = entry.find('a:published', NS).text[:10]
        if date_from and published < date_from:
            continue
        if date_to and published > date_to:
            continue
        filtered_entries.append(entry)
        if len(filtered_entries) >= max_results:
            break
            
    if not filtered_entries:
        print("No results found matching date criteria.")
        return
        
    print(f"Found {len(filtered_entries)} matching results (out of {len(entries)} fetched)\n")
    
    for i, entry in enumerate(filtered_entries):
        title = entry.find('a:title', NS).text.strip().replace('\n', ' ')
        raw_id = entry.find('a:id', NS).text.strip()
        full_id = raw_id.split('/abs/')[-1] if '/abs/' in raw_id else raw_id
        arxiv_id = full_id.split('v')[0]  # base ID for links
        published = entry.find('a:published', NS).text[:10]
        updated = entry.find('a:updated', NS).text[:10]
        authors = ', '.join(a.find('a:name', NS).text for a in entry.findall('a:author', NS))
        summary = entry.find('a:summary', NS).text.strip().replace('\n', ' ')
        cats = ', '.join(c.get('term') for c in entry.findall('a:category', NS))
        
        version = full_id[len(arxiv_id):] if full_id != arxiv_id else ""
        print(f"{i+1}. {title}")
        print(f"   ID: {arxiv_id}{version} | Published: {published} | Updated: {updated}")
        print(f"   Authors: {authors}")
        print(f"   Categories: {cats}")
        print(f"   Abstract: {summary[:300]}{'...' if len(summary) > 300 else ''}")
        print(f"   Links: https://arxiv.org/abs/{arxiv_id} | https://arxiv.org/pdf/{arxiv_id}")
        print()


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args or args[0] in {"-h", "--help"}:
        print(__doc__)
        sys.exit(0)
    
    query = None
    author = None
    category = None
    ids = None
    max_results = 5
    sort = "relevance"
    date_from = None
    date_to = None
    
    i = 0
    positional = []
    while i < len(args):
        arg = args[i]
        if arg in {"--max", "--max-results", "--max_results"} and i + 1 < len(args):
            max_results = int(args[i + 1]); i += 2
        elif arg in {"--sort", "--sort-by", "--sort_by"} and i + 1 < len(args):
            sort = args[i + 1]; i += 2
        elif arg == "--author" and i + 1 < len(args):
            author = args[i + 1]; i += 2
        elif arg == "--category" and i + 1 < len(args):
            category = args[i + 1]; i += 2
        elif arg == "--id" and i + 1 < len(args):
            ids = args[i + 1]; i += 2
        elif arg in {"--query", "-q"} and i + 1 < len(args):
            query = args[i + 1]; i += 2
        elif arg in {"--date-from", "--date_from"} and i + 1 < len(args):
            date_from = args[i + 1]; i += 2
        elif arg in {"--date-to", "--date_to"} and i + 1 < len(args):
            date_to = args[i + 1]; i += 2
        elif arg in {"--sort-order", "--sort_order"} and i + 1 < len(args):
            # We enforce descending order default, skip sort-order parameter value
            i += 2
        else:
            positional.append(arg); i += 1
            
    if positional:
        if query:
            query = f"{query} " + " ".join(positional)
        else:
            query = " ".join(positional)
            
    search(query=query, author=author, category=category, ids=ids, max_results=max_results, sort=sort, date_from=date_from, date_to=date_to)
