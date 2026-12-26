// Helpers to format numbers, Indian Rupee currency, and distances
// according to the user's chosen language.

// Map app language codes to regional Indian locale tags for Intl.NumberFormat.
const LOCALE_BY_LANGUAGE = {
  ta: 'ta-IN',
  en: 'en-IN',
  hi: 'hi-IN',
  te: 'te-IN',
  kn: 'kn-IN',
  ml: 'ml-IN',
  mr: 'mr-IN',
  bn: 'bn-IN',
  gu: 'gu-IN',
  pa: 'pa-IN',
  or: 'or-IN',
  as: 'as-IN',
  ur: 'ur-IN',
};

export function getLocaleTag(languageCode) {
  return LOCALE_BY_LANGUAGE[languageCode] || 'en-IN';
}

export function formatNumber(value, languageCode, options = {}) {
  if (!Number.isFinite(value)) {
    return String(value ?? '');
  }
  const locale = getLocaleTag(languageCode);
  try {
    return new Intl.NumberFormat(locale, options).format(value);
  } catch {
    return new Intl.NumberFormat('en-IN', options).format(value);
  }
}

export function formatCurrency(amount, languageCode) {
  if (!Number.isFinite(amount)) {
    return String(amount ?? '');
  }
  const locale = getLocaleTag(languageCode);
  try {
    return new Intl.NumberFormat(locale, {
      style: 'currency',
      currency: 'INR',
      maximumFractionDigits: 0,
    }).format(amount);
  } catch {
    return `₹${amount.toLocaleString('en-IN')}`;
  }
}

export function formatDistance(distanceKm, languageCode) {
  if (!Number.isFinite(distanceKm)) {
    return '';
  }
  return formatNumber(distanceKm, languageCode, {
    minimumFractionDigits: 1,
    maximumFractionDigits: 1,
  });
}
