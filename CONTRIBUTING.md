# Contributing to BioFigure Studio

Thank you for your interest in contributing to **BioFigure Studio**! Whether you are fixing a bug, proposing a new figure preset, or adding a new language translation, your help is greatly appreciated.

## Development Setup

```bash
git clone https://github.com/AlanChang-2002/BioFigure_Studio.git
cd BioFigure_Studio
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

## Adding a New Language Translation

BioFigure Studio uses a lightweight, zero-dependency translation table in `biofigure_studio/i18n.py`.

1. Open `biofigure_studio/i18n.py`.
2. Add your language code and native display name to `LANGUAGES`, for example:
   ```python
   ("de", "Deutsch"),
   ```
3. Copy the `"en"` dictionary inside `TRANSLATIONS`, add your language key (e.g. `"de": { ... }`), and translate all values while preserving `{placeholder}` variables such as `{version}`, `{name}`, `{count}`, `{n}`, `{ts}`, `{path}`, `{err}`, `{title}`, and `{lang_name}`.
4. Optionally add locale auto-detection in `detect_system_language()`.
5. Verify translation key and placeholder parity:
   ```bash
   python -c '
   import string
   from biofigure_studio.i18n import LANGUAGES, TRANSLATIONS
   en = TRANSLATIONS["en"]
   fmt = string.Formatter()
   for code, _ in LANGUAGES:
       cur = TRANSLATIONS[code]
       assert set(cur) == set(en), f"Key mismatch in {code}"
       for k in en:
           p1 = {f for _, f, _, _ in fmt.parse(en[k]) if f is not None}
           p2 = {f for _, f, _, _ in fmt.parse(cur[k]) if f is not None}
           assert p1 == p2, f"Placeholder mismatch in {code}.{k}"
   print("All translations verified!")
   '
   ```

## Submitting Pull Requests

- Keep changes focused and well-tested across both **Fluorescence Grid** and **Flow Cytometry** modes.
- Verify that `.pptx` export remains zero-dependency (no `python-pptx` required) and opens cleanly in PowerPoint / Keynote / LibreOffice Impress.
- Follow standard Python typing and PEP 8 formatting.
