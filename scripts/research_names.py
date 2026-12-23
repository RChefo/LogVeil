"""Explicit, public metadata checks only. Run separately from builds and tests."""

import json
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

root = Path("docs/phase2")
names = (root / "names.txt").read_text().split()
providers = {
    "github": (
        "https://api.github.com/search/repositories?q={}+in:name&per_page=100",
        7,
    ),
    "npm": ("https://registry.npmjs.org/{}", 1),
    "pypi": ("https://pypi.org/pypi/{}/json", 1),
    "crates": ("https://crates.io/api/v1/crates/{}", 1.2),
    "com": ("https://rdap.verisign.com/com/v1/domain/{}.com", 1.5),
    "dev": ("https://pubapi.registry.google/rdap/domain/{}.dev", 1.5),
}


def check(item):
    service, (template, delay) = item
    file = root / f"checks-{service}.jsonl"
    existing = (
        {
            json.loads(line)["name"]: json.loads(line)
            for line in file.read_text().splitlines()
        }
        if file.exists()
        else {}
    )
    for name in names:
        if existing.get(name, {}).get("status") in (200, 404):
            continue
        url = template.format(name.lower())
        record = {
            "name": name,
            "url": url,
            "utc": datetime.now(UTC).isoformat(timespec="seconds"),
        }
        try:
            request = Request(
                url, headers={"User-Agent": "LogVeil-public-registry-checks/2.0"}
            )
            with urlopen(request, timeout=15) as r:
                data = json.load(r)
                record.update(status=r.status)
                if service == "github":
                    items = data["items"]
                    exact = [
                        i["full_name"]
                        for i in items
                        if i["name"].lower() == name.lower()
                    ]
                    record.update(
                        hits=data["total_count"],
                        exact=exact,
                        incomplete=data["incomplete_results"]
                        or len(items) < data["total_count"],
                        examples=[i["full_name"] for i in items[:3]],
                    )
                if service in ("npm", "pypi", "crates"):
                    info = data.get("info") or data.get("crate") or data
                    record["title"] = str(
                        info.get("summary") or info.get("description") or ""
                    )[:140]
                if service in ("com", "dev"):
                    record["domain"] = data.get("ldhName")
        except HTTPError as e:
            record.update(status=e.code)
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
            record.update(status=type(e).__name__)
        existing[name] = record
        file.write_text(
            "".join(json.dumps(v, ensure_ascii=True) + "\n" for v in existing.values()),
            encoding="ascii",
        )
        time.sleep(delay)


if __name__ == "__main__":
    with ThreadPoolExecutor(6) as pool:
        list(pool.map(check, providers.items()))
