#!/usr/bin/env python3
"""Render an offline, read-only view against the same policy and card assets."""
import argparse
import json
from pathlib import Path

from module_selection import review


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--language", choices=("en", "tr"), default="tr")
    args = parser.parse_args()
    tr = args.language == "tr"
    here = Path(__file__).resolve().parent
    data = review([])
    css = (here / "guided.css").read_text(encoding="utf-8")
    js = (here / "module-cards.js").read_text(encoding="utf-8")
    count = len(data["required"])
    status = f"0 / {count} sağlıklı" if tr else f"0 / {count} healthy"
    print(f"""<!doctype html>
<html lang="{args.language}">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>NextSetup · {'Tasarım önizlemesi' if tr else 'Design preview'}</title>
<style>{css}</style>
<main class="module-preview">
<header><strong>NEXTLIFE · NEXTSETUP</strong><span>{'Önizleme' if tr else 'Preview'}</span></header>
<h1>{'Kurulum modülleri' if tr else 'Installation modules'}</h1>
<p class="preview-banner">{'Bu bir tasarım önizlemesidir. Doğrulanmış 20 modüllü kurulum paketi yok; hiçbir servis başlatılmadı.' if tr else 'Design preview. No 20-module runtime is verified and no services have started.'}</p>
<section id="module-selection" aria-labelledby="required-title">
<h2 id="required-title">{'Zorunlu modüller' if tr else 'Required modules'}</h2>
<p class="module-summary">{status}</p>
<div id="module-required"></div>
</section>
<p>{'İsteğe bağlı modüller: Henüz doğrulanmış kurulum paketi yok.' if tr else 'Optional modules: no installation package has been verified yet.'}</p>
</main>
<script>{js}
nextSetupModuleCards.render(document.getElementById("module-required"),{json.dumps(data["progress"])},{json.dumps(args.language)});
</script>
</html>""")


if __name__ == "__main__":
    main()
