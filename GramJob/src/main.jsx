// App entry point: loads Bootstrap, icons, translations, and the theme stylesheet.
// Language fonts are loaded on demand by src/utils/fontLoader.js.

import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';

import 'bootstrap/dist/css/bootstrap.min.css';
import 'bootstrap-icons/font/bootstrap-icons.css';

import './i18n';
import './styles/theme.css';
import App from './App';

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <App />
  </StrictMode>
);
