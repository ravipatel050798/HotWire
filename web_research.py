"""
HotWire — Live Web Research 🌐
Fetch and read real web pages to answer questions with current information.

Detects when a question needs live/current data (news, prices, weather,
docs, latest versions, etc.) and automatically searches the web.

USAGE:
    hey ai, what's the latest news on AI?
    hey gemini, what's the current price of Bitcoin?
    hey ai, search for python asyncio best practices
    hey claude, look up the latest React version
"""

import re
import urllib.request
import urllib.parse
import json
from typing import Optional, List, Tuple


# Triggers that indicate the user wants live/current information
LIVE_TRIGGERS = [
    r"latest\b", r"current\b", r"today\b", r"now\b", r"right now\b",
    r"newest\b", r"recent\b", r"this week\b", r"this month\b",
    r"breaking\b", r"live\b", r"real[- ]?time\b",
    r"\bnews\b", r"update[sd]?\b", r"what happened\b",
    r"price of\b", r"weather\b", r"stock\b", r"score\b",
    r"search for\b", r"look up\b", r"find me\b", r"google\b",
    r"browse\b", r"web search\b", r"research\b",
    r"/search\b", r"/web\b", r"/research\b",
    r"documentation\b", r"docs for\b", r"how to install\b",
]

LIVE_RE = re.compile("|".join(LIVE_TRIGGERS), re.IGNORECASE)


def needs_web_research(text: str) -> bool:
    """Check if a query needs live web data."""
    return bool(LIVE_RE.search(text))


def extract_search_query(text: str) -> str:
    """Extract a clean search query from natural language."""
    # Remove trigger words and AI prefixes
    query = re.sub(r"(?:hey\s+\w+\s*,?\s*)?", "", text, flags=re.IGNORECASE).strip()
    query = re.sub(r"^(?:search for|look up|find me|google|browse|research)\s+", "", query, flags=re.IGNORECASE).strip()
    query = re.sub(r"^(?:/search|/web|/research)\s*", "", query, flags=re.IGNORECASE).strip()

    # Remove filler
    query = re.sub(r"^(?:what is|what are|what's|tell me about|show me)\s+", "", query, flags=re.IGNORECASE).strip()

    return query if len(query) > 2 else text


async def web_search(query: str, num_results: int = 5) -> List[dict]:
    """
    Search the web using DuckDuckGo (no API key needed).

    Returns list of dicts with: title, url, snippet
    """
    results = []

    try:
        # DuckDuckGo HTML search (no API key required)
        encoded_query = urllib.parse.quote_plus(query)
        url = f"https://html.duckduckgo.com/html/?q={encoded_query}"

        req = urllib.request.Request(url, headers={
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) HotWire/1.0",
        })

        with urllib.request.urlopen(req, timeout=10) as resp:
            html = resp.read().decode("utf-8", errors="replace")

        # Parse results from DuckDuckGo HTML
        # Each result is in a <div class="result">
        result_blocks = re.findall(
            r'<a rel="nofollow" class="result__a" href="([^"]+)"[^>]*>(.*?)</a>.*?'
            r'<a class="result__snippet"[^>]*>(.*?)</a>',
            html, re.DOTALL
        )

        for href, title, snippet in result_blocks[:num_results]:
            # Clean HTML tags
            clean_title = re.sub(r'<[^>]+>', '', title).strip()
            clean_snippet = re.sub(r'<[^>]+>', '', snippet).strip()

            # Decode DuckDuckGo redirect URL
            actual_url = href
            if "uddg=" in href:
                url_match = re.search(r'uddg=([^&]+)', href)
                if url_match:
                    actual_url = urllib.parse.unquote(url_match.group(1))

            if clean_title and clean_snippet:
                results.append({
                    "title": clean_title,
                    "url": actual_url,
                    "snippet": clean_snippet,
                })

    except Exception as e:
        print(f"  🌐 Web search error: {e}")

    return results


async def fetch_page_content(url: str, max_chars: int = 3000) -> str:
    """
    Fetch and extract readable text from a web page.

    Returns cleaned text content.
    """
    try:
        req = urllib.request.Request(url, headers={
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) HotWire/1.0",
        })

        with urllib.request.urlopen(req, timeout=10) as resp:
            html = resp.read().decode("utf-8", errors="replace")

        # Remove script and style tags
        text = re.sub(r'<script[^>]*>[\s\S]*?</script>', '', html, flags=re.I)
        text = re.sub(r'<style[^>]*>[\s\S]*?</style>', '', text, flags=re.I)
        text = re.sub(r'<nav[^>]*>[\s\S]*?</nav>', '', text, flags=re.I)
        text = re.sub(r'<footer[^>]*>[\s\S]*?</footer>', '', text, flags=re.I)

        # Convert common HTML elements
        text = re.sub(r'<br\s*/?\s*>', '\n', text)
        text = re.sub(r'<p[^>]*>', '\n', text)
        text = re.sub(r'<h[1-6][^>]*>', '\n## ', text)
        text = re.sub(r'<li[^>]*>', '\n- ', text)

        # Strip all remaining tags
        text = re.sub(r'<[^>]+>', ' ', text)

        # Decode HTML entities
        text = text.replace('&amp;', '&').replace('&lt;', '<').replace('&gt;', '>')
        text = text.replace('&quot;', '"').replace('&#39;', "'").replace('&nbsp;', ' ')

        # Clean whitespace
        text = re.sub(r'\n\s*\n', '\n\n', text)
        text = re.sub(r' +', ' ', text)
        text = text.strip()

        return text[:max_chars]

    except Exception as e:
        return f"Could not fetch page: {str(e)[:100]}"


async def research(query: str) -> str:
    """
    Full web research pipeline:
    1. Search the web for results
    2. Fetch top result page content
    3. Combine into context for AI

    Returns formatted research context string.
    """
    import rich_notify

    search_query = extract_search_query(query)
    rich_notify.notify("HotWire", f"🌐 Searching: {search_query[:40]}...", "thinking")

    # Search
    results = await web_search(search_query, num_results=5)

    if not results:
        return ""

    # Build context from search results
    context_parts = [f"🌐 WEB RESEARCH RESULTS for: \"{search_query}\"", ""]

    for i, r in enumerate(results[:5]):
        context_parts.append(f"{i+1}. **{r['title']}**")
        context_parts.append(f"   {r['snippet']}")
        context_parts.append(f"   Source: {r['url']}")
        context_parts.append("")

    # Fetch the top result's full content for deeper context
    if results:
        top_url = results[0]["url"]
        print(f"  🌐 Fetching top result: {top_url[:60]}...")
        page_content = await fetch_page_content(top_url, max_chars=2000)
        if page_content and len(page_content) > 100:
            context_parts.append("─── Detailed Content from Top Result ───")
            context_parts.append(page_content[:2000])

    rich_notify.notify("HotWire", f"🌐 Found {len(results)} results!", "success")
    return "\n".join(context_parts)
