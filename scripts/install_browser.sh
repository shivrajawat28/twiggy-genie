#!/usr/bin/env bash
# Always install and actually launch Chromium. Avoid unnecessary slow apt upgrades
# on GitHub runners that already have the required browser shared libraries.
set -euo pipefail
playwright install chromium
probe() {
  python - <<'PY'
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    browser = p.chromium.launch(headless=True, args=["--no-sandbox", "--disable-dev-shm-usage"])
    page = browser.new_page()
    page.set_content("<title>Twiggy browser readiness</title>")
    assert page.title() == "Twiggy browser readiness"
    browser.close()
print("Real Chromium launch probe passed")
PY
}
if ! probe; then
  echo "Chromium launch failed; installing required OS dependencies"
  playwright install-deps chromium
  probe
fi
