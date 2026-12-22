"""Refresh only the public WakaTime summary. Keep the last snapshot on errors."""
import json
import re
from pathlib import Path
from urllib.request import Request, urlopen
from xml.etree import ElementTree

BADGE = "https://wakatime.com/badge/user/38bc57f4-899f-46e8-a97e-7bf97f6edd4c.svg"
STATS = "https://wakatime.com/api/v1/users/ramsesi/stats"
README = Path(__file__).with_name("README.md")
START = "<!-- wakatime:start -->"
END = "<!-- wakatime:end -->"


def fetch(url):
    request = Request(url, headers={"User-Agent": "ramses-i-profile"})
    with urlopen(request, timeout=30) as response:
        return response.read()


def summary(badge, stats):
    labels = ElementTree.fromstring(badge).iterfind(".//{*}text")
    match = re.search(r"\b([\d,]+) hrs?\b", " ".join(x.text or "" for x in labels))
    if not match or stats["range"] != "last_year":
        raise ValueError("Check the public badge format and WakaTime profile range")
    hours = int(match[1].replace(",", ""))
    names = [entry["name"] for entry in stats["languages"]
             if entry["name"] not in ("Other", "Unknown")][:3]
    if hours <= 0 or len(names) != 3 or not all(
        re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 .+#/-]{0,40}", name) for name in names
    ):
        raise ValueError("Unexpected public statistics")
    return (f"**{hours:,} hours** logged since November 2019 with "
            "[WakaTime](https://wakatime.com/@ramsesi).<br>\n"
            f"Most used last year · {names[0]}, {names[1]} and {names[2]}")


def replace(text, block):
    if text.count(START) != 1 or text.count(END) != 1 or text.index(START) >= text.index(END):
        raise ValueError("Expected one ordered pair of WakaTime markers")
    return text.split(START)[0] + START + "\n\n" + block + "\n\n" + END + text.split(END)[1]


if __name__ == "__main__":
    block = summary(fetch(BADGE), json.loads(fetch(STATS))["data"])
    README.write_text(replace(README.read_text(encoding="utf-8"), block), encoding="utf-8")
