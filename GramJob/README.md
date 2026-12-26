# GramJob Frontend

A simple, accessible village job platform built with React, Vite, Bootstrap, React Router, and i18next.

## Run on Your Laptop

1. Open a terminal inside `d:\GramJob`
2. Install packages (if needed):
   ```bash
   npm install
   ```
3. Start the local server:
   ```bash
   npm run dev
   ```
4. Open the `http://localhost:5173` URL shown in the terminal.

## How to Add a New Language in Three Steps

GramJob currently includes 10 languages and is structured so more of India's 22 scheduled languages (such as Odia, Assamese, or Urdu) can be added cleanly.

1. **Create the translation file**
   Copy `src/locales/en/translation.json` to `src/locales/<language-code>/translation.json` (for example `src/locales/or/translation.json` for Odia, `src/locales/as/translation.json` for Assamese, or `src/locales/ur/translation.json` for Urdu) and translate all values into that language.

2. **Register the language in `src/i18n.js`**
   Import the new JSON file, add it to `resources`, and add an entry to `SUPPORTED_LANGUAGES` with its native label, speech code, font key, and text direction (`dir: 'ltr'` or `dir: 'rtl'` for right-to-left languages such as Urdu).

3. **Connect its Google Noto font (and mock data labels if using mock data)**
   Add the script's `fontKey` in `src/utils/fontLoader.js` (loading `@fontsource/noto-sans-*` or a `googleFontFamily` such as `Noto Sans Oriya` or `Noto Nastaliq Urdu`), and add the new language code to `src/data/jobs.js`, `src/data/locations.js`, and `src/utils/formatters.js` if you want local mock entries and numbers formatted in that language.
