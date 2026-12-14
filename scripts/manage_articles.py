"""Validate and mutate the static portfolio's article catalog."""
import argparse
import json
import os
from pathlib import Path
import re
import sys
from datetime import date
from tempfile import NamedTemporaryFile
from unicodedata import normalize
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from uuid import uuid4

PLATFORMS = ("LinkedIn", "Medium", "Hashnode", "DEV", "Other")
TEXT_LIMITS = {"title": 160, "description": 400, "category": 60}
FIELDS = ("title", "url", "description", "published", "platform",
          "thumbnail", "tags", "featured", "category")


def url_key(value):
    if not isinstance(value, str) or len(value) > 2048 or re.search(r"[\s\\\x00-\x1f\x7f]", value):
        raise ValueError("Enter a valid HTTP or HTTPS URL without spaces.")
    parts = urlsplit(value)
    hostname = parts.hostname or ""
    if (parts.scheme not in {"http", "https"} or "." not in hostname
            or parts.username is not None or parts.password is not None
            or not re.fullmatch(r"[a-z0-9.-]+", hostname.encode("idna").decode("ascii"), re.I)):
        raise ValueError("Enter a public HTTP or HTTPS URL without credentials.")
    port = parts.port
    host = hostname.encode("idna").decode("ascii").lower().removeprefix("www.")
    if port is not None and (parts.scheme, port) not in {("https", 443), ("http", 80)}:
        host += f":{port}"
    query = sorted((k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True)
                   if not k.lower().startswith("utm_") and k.lower() not in {"fbclid", "gclid"})
    return urlunsplit(("", host, parts.path.rstrip("/") or "/", urlencode(query), ""))


def validate(article):
    for field, limit in TEXT_LIMITS.items():
        value = article.get(field, "")
        if not isinstance(value, str) or len(value) > limit or (field != "category" and not value.strip()):
            raise ValueError(f"{field} must be within {limit} characters, with title and description required.")
    url_key(article.get("url"))
    if article.get("thumbnail"):
        url_key(article["thumbnail"])
    published = article.get("published", "")
    if not isinstance(published, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", published):
        raise ValueError("Use YYYY-MM-DD for the publication date.")
    date.fromisoformat(published)
    if article.get("platform") not in PLATFORMS:
        raise ValueError("Choose LinkedIn, Medium, Hashnode, DEV or Other.")
    if type(article.get("featured")) is not bool:
        raise ValueError("Featured must be true or false.")
    tags = article.get("tags")
    if (not isinstance(tags, list) or len(tags) > 12
            or any(not isinstance(tag, str) or not tag.strip() or len(tag) > 40 for tag in tags)):
        raise ValueError("Use at most 12 comma-separated tags of up to 40 characters each.")


def catalog_check(articles):
    if not isinstance(articles, list):
        raise ValueError("The catalog must be a JSON array.")
    seen_ids, seen_slugs, seen_urls = set(), set(), set()
    for article in articles:
        if not isinstance(article, dict):
            raise ValueError("Each article must be a JSON object.")
        validate(article)
        ident, slug, url = article.get("id"), article.get("slug"), url_key(article["url"])
        if not isinstance(ident, str) or not re.fullmatch(r"[a-zA-Z0-9-]+", ident):
            raise ValueError("Invalid article ID.")
        if not isinstance(slug, str) or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug):
            raise ValueError("Invalid article slug.")
        if ident in seen_ids or slug in seen_slugs or url in seen_urls:
            raise ValueError("Duplicate article ID, slug or URL.")
        seen_ids.add(ident)
        seen_slugs.add(slug)
        seen_urls.add(url)


def read_catalog(path):
    articles = json.loads(path.read_text(encoding="utf-8"))
    catalog_check(articles)
    return articles


def apply_changes(article, operation, values):
    for field in FIELDS:
        value = values.get(field, "").strip()
        if operation == "edit" and not value:
            continue
        if operation == "edit" and value == "!clear" and field in {"category", "thumbnail", "tags"}:
            value = ""
        if field == "tags":
            unique = {}
            for tag in value.split(","):
                if tag.strip():
                    unique.setdefault(tag.strip().casefold(), tag.strip())
            article[field] = list(unique.values())
        elif field == "featured":
            if value.lower() not in {"true", "false"}:
                raise ValueError("Featured must be true or false.")
            article[field] = value.lower() == "true"
        else:
            article[field] = value


def manage(articles, operation, values, identifier=""):
    updated = [article.copy() for article in articles]
    if operation == "publish":
        article = {"id": uuid4().hex}
        apply_changes(article, operation, values)
        base = normalize("NFKD", article["title"]).encode("ascii", "ignore").decode().lower()
        base = re.sub(r"[^a-z0-9]+", "-", base).strip("-")[:80].rstrip("-") or "article"
        slugs = {item["slug"] for item in updated}
        slug = base
        suffix = 2
        while slug in slugs:
            slug = f"{base}-{suffix}"
            suffix += 1
        article["slug"] = slug
        updated.append(article)
    else:
        matches = [item for item in updated if identifier in (item["id"], item["slug"])]
        if len(matches) != 1:
            raise ValueError("Find the exact article slug or ID in articles.json and try again.")
        article = matches[0]
        if operation == "edit":
            apply_changes(article, operation, values)
        else:
            updated.remove(article)
    catalog_check(updated)
    updated.sort(key=lambda item: (item["published"], item["slug"]), reverse=True)
    return updated, article["id"]


def save_catalog(path, articles):
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as handle:
        temp = Path(handle.name)
        try:
            json.dump(articles, handle, ensure_ascii=False, indent=2, allow_nan=False)
            handle.write("\n")
            handle.close()
            temp.replace(path)
        finally:
            temp.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("operation", choices=("publish", "edit", "delete", "check"))
    parser.add_argument("--file", type=Path, default=Path("articles.json"))
    args = parser.parse_args()
    try:
        articles = read_catalog(args.file)
        if args.operation == "check":
            print(f"Catalog validated. Articles: {len(articles)}.")
            return 0
        values = {field: os.getenv(f"ARTICLE_{field.upper()}", "") for field in FIELDS}
        if args.operation == "publish":
            values["featured"] = values["featured"] or "false"
        updated, ident = manage(articles, args.operation, values, os.getenv("ARTICLE_IDENTIFIER", "").strip())
        if updated != articles:
            save_catalog(args.file, updated)
        print(f"Validated {args.operation} for article {ident}. Catalog size: {len(updated)}.")
    except (ValueError, OSError) as exc:
        print(f"Article operation failed: {str(exc)!r}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
