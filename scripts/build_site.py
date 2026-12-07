#!/usr/bin/env python3
"""Generate both portfolio deployments from the canonical root homepage."""
from pathlib import Path
import re
import shutil

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "dist"


def replace_one(text, pattern, replacement, label):
    result, count = re.subn(pattern, replacement, text, count=1, flags=re.S)
    if count != 1:
        raise RuntimeError(f"Expected one {label}; found {count}")
    return result


def main():
    source = (ROOT / "index.html").read_text(encoding="utf-8")
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    shutil.copy2(ROOT / "index.html", OUT / "index.html")
    for name in ("css", "js", "samples", "assets"):
        path = ROOT / name
        if path.is_dir():
            shutil.copytree(path, OUT / name)

    page = replace_one(
        source,
        r'<div style="margin-top:28px;">\s*<a href="#contact" class="btn btn-primary" style="display:inline-flex;">.*?</a>\s*</div>',
        '<p class="platform-contact-note">To discuss a project, please contact me through the platform where you found this portfolio.</p>',
        "About contact CTA",
    )
    page = replace_one(page, r'\s*<li><a href="#contact" class="nav-cta" data-nav>.*?</a></li>', "", "navigation contact link")
    marker = "<!-- ── Contact ── -->"
    start = page.find(marker)
    end = page.find("</section>", start)
    if start < 0 or end < 0:
        raise RuntimeError("Could not isolate the contact section")
    page = page[:start] + page[end + len("</section>"):]
    page = replace_one(page, r"<footer>.*?</footer>",
        '<footer><div class="container"><p>Tim Javanshir · Instructional Designer &amp; L&amp;D Specialist</p></div></footer>', "footer")
    page = re.sub(r'\s*<div class="toast" id="toast"></div>', "", page)
    page = re.sub(r'(?P<a>\b(?:href|src)=["\'])(?P<p>(?:css|js|samples|assets)/)', r'\g<a>../\g<p>', page, flags=re.I)
    script_path = Path("js/freelancer.js")
    page = replace_one(
        page, r'<script src="\.\./js/main\.js[^"]*"></script>',
        f'<script src="{script_path.as_posix()}"></script>', "shared interactions script",
    )

    js = (ROOT / "js" / "main.js").read_text(encoding="utf-8")
    js, count = re.subn(r"""document\.getElementById\(['\"]contactForm['\"]\)\?\..*?(?=\nfunction showToast)""", "", js, count=1, flags=re.S)
    if count != 1:
        raise RuntimeError("Could not remove the contact form handler")
    js = re.sub(r"\nfunction showToast\(msg\).*", "", js, flags=re.S)
    forbidden = [r"mailto:", r"""type=["']email""", r"contactForm", r"script\.google\.com/macros/s/", r"t\.javanshir@gmail\.com", r"""href=["']#contact""", r"<form\b"]
    for pattern in forbidden:
        if re.search(pattern, page + js, flags=re.I):
            raise RuntimeError(f"Contact detail remains in alternate output: {pattern}")

    alt = OUT / "freelancer"
    script_file = alt / script_path
    script_file.parent.mkdir(parents=True)
    (alt / "index.html").write_text(page, encoding="utf-8")
    script_file.write_text(js, encoding="utf-8")
    (OUT / ".nojekyll").write_text("", encoding="utf-8")
    print("Built the full portfolio and platform-neutral version from the same homepage.")


if __name__ == "__main__":
    main()
