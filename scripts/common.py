"""Shared helpers. Standard library only, so that it runs on a plain Python 3.9+ install."""
import html, json, pathlib, re, time, unicodedata, urllib.error, urllib.parse, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
SITE = ROOT / "docs"
CONFIG = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
JAPANESE = re.compile(r"[\u3040-\u30ff\u3400-\u9fff\uf900-\ufaff]")


def read_json(path, default=None):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def write_json(path, obj, indent=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    sep = None if indent else (",", ":")
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=indent, separators=sep) + "\n", encoding="utf-8", newline="\n")


def read_jsonl(path):
    if not path.exists():
        return []
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def write_lines(path, rows):
    """One JSON value per line: keeps yearly git diffs readable."""
    path.write_text("".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n" for r in rows), encoding="utf-8", newline="\n")


def http(url, accept="*/*", data=None, tries=4):
    """GET (or POST when data is given) with simple backoff. Returns text, or None on 404 and 409 (locked ORCID record)."""
    err = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, data=data, headers={"Accept": accept, "User-Agent": "game-labs-directory"})
            return urllib.request.urlopen(req, timeout=60).read().decode("utf-8")
        except urllib.error.HTTPError as e:
            if e.code in (404, 409):
                return None
            err = e
        except OSError as e:
            err = e
        time.sleep(2 * (i + 1))
    raise RuntimeError(f"request failed: {url[:120]} ({err})")


def name_key(name):
    """Accent-, case- and punctuation-insensitive key of a Latin-script name."""
    n = unicodedata.normalize("NFKD", re.sub(r"\s\d{4}$", "", name)).lower()
    n = "".join(c for c in n if not unicodedata.combining(c))
    for a, b in {"ø": "o", "ł": "l", "ı": "i", "ß": "ss", "æ": "ae", "đ": "d", "'": "", "’": "", "-": " "}.items():
        n = n.replace(a, b)
    return " ".join(re.sub(r"[^a-z0-9 ]", " ", n).split())


def short_key(name):
    """name_key without middle initials."""
    t = name_key(name).split()
    return " ".join(x for i, x in enumerate(t) if len(x) > 1 or i == 0) if len(t) > 2 else " ".join(t)


_KANJI = str.maketrans({"﨑": "崎", "髙": "高", "齋": "斎", "齊": "斉", "邉": "辺", "邊": "辺", "濵": "浜", "濱": "浜", "澤": "沢",
                        "廣": "広", "櫻": "桜", "國": "国", "眞": "真", "惠": "恵", "德": "徳", "嶋": "島", "槇": "槙", "黑": "黒",
                        "龍": "竜", "瀨": "瀬", "禮": "礼"})


def ja_key(name):
    """Key of a Japanese-script name: no spaces, old kanji variants unified."""
    return "j:" + unicodedata.normalize("NFKC", re.sub(r"[\s,，　*＊・]", "", name)).translate(_KANJI)


def title_key(title):
    t = unicodedata.normalize("NFKC", html.unescape(re.sub("<[^>]+>", "", title))).lower()
    return re.sub(r"[\W_]", "", t)[:80]


def flip(name):
    """'Last, First' -> 'First Last'."""
    name = re.sub(r"\s+", " ", name).strip()
    return " ".join(reversed([p.strip() for p in name.split(",", 1)])) if "," in name else name
