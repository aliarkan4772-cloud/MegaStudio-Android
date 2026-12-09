import hashlib
import re
import xml.etree.ElementTree as ET
from typing import List, Dict, Any, Optional
import httpx
from bs4 import BeautifulSoup

PRICE_RE = re.compile(r"(\d[\d,\.]*)")


def parse_price(val: Any) -> Optional[float]:
    if val is None:
        return None
    if isinstance(val, (int, float)):
        return float(val)
    m = PRICE_RE.search(str(val).replace(",", ""))
    if not m:
        return None
    try:
        return float(m.group(1))
    except ValueError:
        return None


def make_id(text: str) -> str:
    return hashlib.sha1(text.encode("utf-8", errors="ignore")).hexdigest()[:16]


async def fetch_source(source_type: str, source_url: str, keyword: str, timeout: float = 15.0) -> List[Dict[str, Any]]:
    headers = {"User-Agent": "MegaStudio-MarketIntelligence/1.0"}
    async with httpx.AsyncClient(timeout=timeout, follow_redirects=True, headers=headers) as client:
        resp = await client.get(source_url)
        resp.raise_for_status()

    st = (source_type or "json_api").lower().strip()
    if st == "json_api":
        return _parse_json(resp.json(), source_url)
    elif st == "rss":
        return _parse_rss(resp.text, source_url)
    elif st == "html":
        return _parse_html(resp.text, source_url)
    raise ValueError(f"Unsupported source_type: {source_type}")


def _parse_json(data: Any, source_url: str) -> List[Dict[str, Any]]:
    rows = data
    if isinstance(data, dict):
        for key in ("products", "items", "results", "data", "entries", "hits"):
            if isinstance(data.get(key), list):
                rows = data[key]
                break
        else:
            rows = [data]
    if not isinstance(rows, list):
        return []

    out = []
    for r in rows[:100]:
        if not isinstance(r, dict):
            continue
        title = str(r.get("title") or r.get("name") or r.get("headline") or "").strip()
        if not title:
            continue
        price = parse_price(r.get("price") or r.get("cost") or r.get("amount"))
        url = str(r.get("url") or r.get("link") or source_url)
        ext_id = str(r.get("id") or make_id(f"{title}|{url}"))
        summary = str(r.get("description") or r.get("category") or "")[:300]
        out.append({
            "external_id": ext_id,
            "title": title,
            "price": price,
            "currency": str(r.get("currency") or "USD"),
            "url": url,
            "source": "json_api",
            "summary": summary,
        })
    return out


def _parse_rss(xml_text: str, source_url: str) -> List[Dict[str, Any]]:
    root = ET.fromstring(xml_text)
    items = root.findall(".//item") or root.findall(".//{http://www.w3.org/2005/Atom}entry")
    out = []
    for el in items[:100]:
        title = (el.findtext("title") or el.findtext("{http://www.w3.org/2005/Atom}title") or "").strip()
        if not title:
            continue
        link = el.findtext("link") or ""
        if not link:
            link_el = el.find("{http://www.w3.org/2005/Atom}link")
            if link_el is not None:
                link = link_el.attrib.get("href", source_url)
        desc = (el.findtext("description") or el.findtext("{http://www.w3.org/2005/Atom}summary") or "").strip()
        price = parse_price(title) or parse_price(desc)
        out.append({
            "external_id": make_id(f"{title}|{link}"),
            "title": title,
            "price": price,
            "currency": "USD",
            "url": link or source_url,
            "source": "rss",
            "summary": BeautifulSoup(desc, "html.parser").get_text(" ", strip=True)[:300],
        })
    return out


def _parse_html(html_text: str, source_url: str) -> List[Dict[str, Any]]:
    soup = BeautifulSoup(html_text, "html.parser")
    out = []
    seen = set()
    for a in soup.find_all(["a", "h2", "h3", "article"], limit=150):
        title = a.get_text(" ", strip=True)
        if len(title) < 4 or title in seen:
            continue
        seen.add(title)
        href = a.get("href") if a.name == "a" else ""
        if href and href.startswith("/"):
            from urllib.parse import urljoin
            href = urljoin(source_url, href)
        price = parse_price(title)
        out.append({
            "external_id": make_id(f"{title}|{href or source_url}"),
            "title": title[:180],
            "price": price,
            "currency": "USD",
            "url": href or source_url,
            "source": "html",
            "summary": "",
        })
    return out
