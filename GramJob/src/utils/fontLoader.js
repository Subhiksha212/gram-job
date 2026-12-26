// Dynamically loads ONLY the Google Noto font needed for the chosen language.
// This avoids downloading unused fonts on slow mobile connections.

const loadedFontKeys = new Set();

function setActiveNotoFont(fontFamily) {
  if (typeof document === 'undefined') return;
  document.documentElement.style.setProperty('--gj-active-noto-font', fontFamily);
}

// Helper for future languages (like Odia or Urdu) loaded via Google Fonts if not bundled locally.
function loadExternalGoogleFont(fontKey, googleFontFamily) {
  if (typeof document === 'undefined' || !googleFontFamily) return;
  const linkId = `gj-google-font-${fontKey}`;
  if (document.getElementById(linkId)) return;

  const encoded = encodeURIComponent(googleFontFamily).replace(/%20/g, '+');
  const link = document.createElement('link');
  link.id = linkId;
  link.rel = 'stylesheet';
  link.href = `https://fonts.googleapis.com/css2?family=${encoded}:wght@400;600;700&display=swap`;
  document.head.appendChild(link);
}

export async function loadLanguageFont(languageConfig) {
  if (!languageConfig) return;
  const { fontKey, fontFamily, googleFontFamily } = languageConfig;

  setActiveNotoFont(fontFamily ? `'${fontFamily}'` : 'sans-serif');

  if (!fontKey || fontKey === 'system' || loadedFontKeys.has(fontKey)) {
    return;
  }

  loadedFontKeys.add(fontKey);

  try {
    switch (fontKey) {
      case 'tamil':
        await Promise.all([
          import('@fontsource/noto-sans-tamil/400.css'),
          import('@fontsource/noto-sans-tamil/600.css'),
          import('@fontsource/noto-sans-tamil/700.css'),
        ]);
        break;
      case 'devanagari':
        await Promise.all([
          import('@fontsource/noto-sans-devanagari/400.css'),
          import('@fontsource/noto-sans-devanagari/600.css'),
          import('@fontsource/noto-sans-devanagari/700.css'),
        ]);
        break;
      case 'telugu':
        await Promise.all([
          import('@fontsource/noto-sans-telugu/400.css'),
          import('@fontsource/noto-sans-telugu/600.css'),
          import('@fontsource/noto-sans-telugu/700.css'),
        ]);
        break;
      case 'kannada':
        await Promise.all([
          import('@fontsource/noto-sans-kannada/400.css'),
          import('@fontsource/noto-sans-kannada/600.css'),
          import('@fontsource/noto-sans-kannada/700.css'),
        ]);
        break;
      case 'malayalam':
        await Promise.all([
          import('@fontsource/noto-sans-malayalam/400.css'),
          import('@fontsource/noto-sans-malayalam/600.css'),
          import('@fontsource/noto-sans-malayalam/700.css'),
        ]);
        break;
      case 'bengali':
        await Promise.all([
          import('@fontsource/noto-sans-bengali/400.css'),
          import('@fontsource/noto-sans-bengali/600.css'),
          import('@fontsource/noto-sans-bengali/700.css'),
        ]);
        break;
      case 'gujarati':
        await Promise.all([
          import('@fontsource/noto-sans-gujarati/400.css'),
          import('@fontsource/noto-sans-gujarati/600.css'),
          import('@fontsource/noto-sans-gujarati/700.css'),
        ]);
        break;
      case 'gurmukhi':
        await Promise.all([
          import('@fontsource/noto-sans-gurmukhi/400.css'),
          import('@fontsource/noto-sans-gurmukhi/600.css'),
          import('@fontsource/noto-sans-gurmukhi/700.css'),
        ]);
        break;
      default:
        // Fallback for future languages (e.g. Odia or Urdu) added later
        loadExternalGoogleFont(fontKey, googleFontFamily || fontFamily);
        break;
    }
  } catch (error) {
    loadedFontKeys.delete(fontKey);
    console.warn(`[fontLoader] Could not load font for "${fontKey}":`, error);
  }
}
