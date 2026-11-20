"""
hve_to_md.py  —  Download any Hackviser Enterprise training to Markdown.

Saves both English and Turkish versions in separate folders automatically.
Paste a training URL (any page of it) and pick a save location — that's it.
Cookies are stored in hve_cookies.txt next to this script and reused next time.
"""

import os, sys, json, base64, time, re
from pathlib import Path
import requests
from cryptography.hazmat.primitives.asymmetric.ec import (
    generate_private_key, ECDH, SECP256R1, EllipticCurvePublicKey,
)
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from cryptography.hazmat.primitives.hashes import SHA256
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.backends import default_backend

# ── Config ────────────────────────────────────────────────────────────────────

SCRIPT_DIR  = Path(__file__).parent
COOKIE_FILE = SCRIPT_DIR / "hve_cookies.txt"
BASE        = "https://atolye.sibervatan.org"
INFO        = b"hve-envelope v1"
IV_LEN      = 12

LANGS = {
    "en": {"folder": "EN", "label": "English",  "missing_msg": "⚠  No English content — Turkish used as fallback"},
    "tr": {"folder": "TR", "label": "Turkish",   "missing_msg": "⚠  No Turkish content — English used as fallback"},
}

# ── Helpers ───────────────────────────────────────────────────────────────────

def b64u_enc(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()

def b64u_dec(s: str) -> bytes:
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))

def slug_from_url(url: str) -> str | None:
    m = re.search(r"/trainings/([^/?#]+)", url)
    return m.group(1) if m else None

def safe_filename(name: str) -> str:
    return re.sub(r'[\\/:*?"<>|]', "-", name).strip()

def pick(obj: dict, prefer: str) -> tuple[str, bool]:
    """Return (text, is_fallback). Tries `prefer` first, then the other language."""
    if not isinstance(obj, dict):
        return (str(obj) if obj else "", False)
    fallback = "tr" if prefer == "en" else "en"
    if obj.get(prefer):
        return obj[prefer], False
    if obj.get(fallback):
        return obj[fallback], True
    return "", False

def hr(): print("─" * 55)

# ── Cookie management ─────────────────────────────────────────────────────────

def load_cookie() -> str:
    if COOKIE_FILE.exists():
        return COOKIE_FILE.read_text(encoding="utf-8").strip()
    return ""

def save_cookie(cookie: str):
    COOKIE_FILE.write_text(cookie.strip(), encoding="utf-8")

def ask_for_cookie(reason: str = "") -> str:
    hr()
    if reason:
        print(f"  {reason}")
        print()
    print("  Steps to get your cookie:")
    print("    1. Open the site in your browser and log in")
    print("    2. Press F12  →  Network tab")
    print("    3. Refresh the page")
    print("    4. Click any request to atolye.sibervatan.org")
    print("    5. Copy the full  Cookie:  line from Request Headers")
    print()
    print("  Paste it here and press Enter:")
    cookie = input("  > ").strip()
    if cookie.lower().startswith("cookie:"):
        cookie = cookie[7:].strip()
    if not cookie:
        sys.exit("No cookie provided. Exiting.")
    save_cookie(cookie)
    print("  ✓ Cookie saved — won't ask again until it expires.\n")
    return cookie

# ── HVE sealed-envelope API client ───────────────────────────────────────────

class HveClient:
    """Replicates the browser's ECDH P-256 + AES-256-GCM sealed-envelope protocol."""

    def __init__(self, cookie: str):
        self.cookie = cookie
        self.s = requests.Session()
        self.s.headers.update({
            "User-Agent":     "Mozilla/5.0",
            "Origin":         BASE,
            "Sec-Fetch-Site": "same-origin",
            "Sec-Fetch-Mode": "cors",
            "Cookie":         cookie,
        })
        self._reset_key()

    def _reset_key(self):
        self._key_id    = None
        self._aes_key   = None
        self._clock_off = 0

    def _ensure_key(self, referer: str):
        if self._aes_key:
            return
        priv    = generate_private_key(SECP256R1(), default_backend())
        pub_raw = priv.public_key().public_bytes(Encoding.X962, PublicFormat.UncompressedPoint)
        resp = self.s.post(
            f"{BASE}/api/transport/keys",
            headers={"content-type": "application/json", "Referer": referer},
            json={"publicKey": b64u_enc(pub_raw)},
            timeout=15,
        )
        if resp.status_code == 401:
            raise PermissionError("cookie_expired")
        resp.raise_for_status()
        kx = resp.json()
        self._clock_off = kx["now"] - int(time.time() * 1000)
        self._key_id    = kx["id"]
        peer_pub = EllipticCurvePublicKey.from_encoded_point(SECP256R1(), b64u_dec(kx["publicKey"]))
        shared   = priv.exchange(ECDH(), peer_pub)
        hkdf     = HKDF(algorithm=SHA256(), length=32, salt=b64u_dec(kx["salt"]),
                        info=INFO, backend=default_backend())
        self._aes_key = hkdf.derive(shared)

    def _enc(self, pt: bytes, aad: str) -> bytes:
        iv = os.urandom(IV_LEN)
        return iv + AESGCM(self._aes_key).encrypt(iv, pt, aad.encode())

    def _dec(self, ct: bytes, aad: str) -> bytes:
        return AESGCM(self._aes_key).decrypt(ct[:IV_LEN], ct[IV_LEN:], aad.encode())

    def get(self, path: str, referer: str) -> dict:
        self._ensure_key(referer)
        nonce = b64u_enc(os.urandom(16))
        url   = f"/api{path}"
        t     = int(time.time() * 1000) + self._clock_off
        seal  = self._enc(json.dumps({"m": "GET", "u": url, "t": t, "n": nonce}).encode(), "seal")
        resp  = self.s.get(
            f"{BASE}{url}",
            headers={"Referer": referer, "x-hve-key": self._key_id, "x-hve-seal": b64u_enc(seal)},
            timeout=30,
        )
        if resp.status_code == 401:
            raise PermissionError("cookie_expired")
        if resp.status_code == 428:   # seal expired mid-session, re-key once
            self._reset_key()
            return self.get(path, referer)
        resp.raise_for_status()
        ct = resp.headers.get("content-type", "")
        if ct.startswith("application/x-hve-envelope"):
            return json.loads(self._dec(resp.content, f"response:{nonce}"))
        return resp.json()

# ── Markdown builder ──────────────────────────────────────────────────────────

def build_markdown(data: dict, lang: str) -> tuple[str, str, list[str]]:
    """
    Build markdown for one language.
    Returns (safe_title, markdown_text, warnings).
    """
    warnings   = []
    title, ft  = pick(data.get("title", {}), lang)
    if ft:
        warnings.append(f"Title: {LANGS[lang]['missing_msg']}")

    desc, fd = pick(data.get("description", {}), lang)
    if fd:
        warnings.append(f"Description: {LANGS[lang]['missing_msg']}")

    sections = [s for s in data.get("sections", []) if s.get("kind") != "assessment"]
    lines = [f"# {title}\n"]
    if desc:
        lines += [desc.strip(), "\n---\n"]

    for idx, section in enumerate(sections):
        sec_title, _  = pick(section.get("title", {}), lang)
        body, fb      = pick(section.get("body", {}), lang)
        if fb:
            warnings.append(f"Section {idx+1} '{sec_title}': {LANGS[lang]['missing_msg']}")

        lines.append(f"## Section {idx + 1}: {sec_title}\n")
        lines.append(body.strip() if body else "*(No content)*")

        questions = section.get("questions", [])
        if questions:
            lines.append("\n### Questions\n")
            for q in questions:
                qt, _ = pick(q.get("question", {}), lang)
                if qt:
                    lines.append(f"- {qt}")

        if idx < len(sections) - 1:
            lines.append("\n\n---\n")

    return safe_filename(title), "\n".join(lines) + "\n", warnings

# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    print()
    print("  Hackviser → Markdown  ".center(55, "─"))
    print()

    # 1. URL
    url = sys.argv[1].strip() if len(sys.argv) > 1 else ""
    if not url:
        print("  Paste the training URL (any page of it):")
        url = input("  > ").strip()
    if not url:
        sys.exit("No URL provided.")

    slug = slug_from_url(url)
    if not slug:
        sys.exit(f"Couldn't find a training slug in: {url}")

    # 2. Save location
    print(f"\n  Training ID : {slug}")
    print(f"  Default save : {SCRIPT_DIR / 'downloads'}")
    print("  Press Enter to use default, or type a folder path:")
    dest_input = input("  > ").strip()
    save_root = Path(dest_input) if dest_input else SCRIPT_DIR / "downloads"

    # 3. Cookie
    cookie = load_cookie()
    if not cookie:
        cookie = ask_for_cookie("No saved cookie found.")

    # 4. Fetch with auto-retry on expired cookie
    referer = f"{BASE}/trainings/{slug}/sections/1"
    for attempt in range(2):
        try:
            client = HveClient(cookie)
            print(f"\n  Fetching content …")
            data = client.get(f"/contents/{slug}", referer=referer)
            break
        except PermissionError:
            if attempt == 0:
                cookie = ask_for_cookie("Your session cookie has expired.")
            else:
                sys.exit("Authentication failed. Check your cookie and try again.")

    # 5. Summary
    all_sections  = data.get("sections", [])
    material      = [s for s in all_sections if s.get("kind") != "assessment"]
    exam_count    = len(all_sections) - len(material)

    print(f"\n  Found {len(all_sections)} sections "
          f"({len(material)} material" + (f", {exam_count} exam — skipped" if exam_count else "") + "):\n")
    for i, s in enumerate(all_sections):
        tag = "  [exam — skipped]" if s.get("kind") == "assessment" else ""
        en_body = (s.get("body") or {}).get("en", "")
        tr_body = (s.get("body") or {}).get("tr", "")
        lang_tag = ""
        if s.get("kind") != "assessment":
            has_en = "EN" if en_body else "  "
            has_tr = "TR" if tr_body else "  "
            lang_tag = f"  [{has_en}+{has_tr}]"
        print(f"    {i+1:2}. {(s.get('title') or {}).get('en') or (s.get('title') or {}).get('tr','?')}{lang_tag}{tag}")

    # 6. Write EN + TR
    hr()
    written = []
    for lang, cfg in LANGS.items():
        folder = save_root / f"_{cfg['folder']}"
        folder.mkdir(parents=True, exist_ok=True)
        fname, md, warns = build_markdown(data, lang)
        out = folder / f"{fname}.md"
        out.write_text(md, encoding="utf-8")
        size_kb = out.stat().st_size / 1024
        written.append((cfg["label"], out, size_kb, warns))

    print()
    for label, path, size_kb, warns in written:
        print(f"  ✓  {label:8}  →  {path.name}  ({size_kb:.1f} KB)")
        print(f"             {path}")
        for w in warns:
            print(f"             {w}")
    print()

if __name__ == "__main__":
    main()
