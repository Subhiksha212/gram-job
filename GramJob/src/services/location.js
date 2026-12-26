// Location service for GramJob.
// Keeps all location detection, distance sorting, nearest district lookup,
// and optional saved-area storage in one place so the backend can plug in later.

import statesAndDistricts from '../data/locations.js';
import { calculateDistanceKm } from '../utils/distance.js';

const SAVED_AREA_KEY = 'gramjob_saved_area';

// Ask the browser for the user's location ONCE (no continuous tracking).
// Wrapped in try/catch so GPS errors never crash the app.
// Returns { ok: true, coords } or { ok: false, reason: 'denied' | 'unavailable' | 'timeout' }.
export function requestBrowserLocation() {
  return new Promise((resolve) => {
    try {
      if (
        typeof navigator === 'undefined' ||
        !('geolocation' in navigator) ||
        typeof navigator.geolocation.getCurrentPosition !== 'function'
      ) {
        resolve({ ok: false, reason: 'unavailable' });
        return;
      }

      navigator.geolocation.getCurrentPosition(
        (position) => {
          const { latitude, longitude } = position?.coords || {};
          if (!Number.isFinite(latitude) || !Number.isFinite(longitude)) {
            resolve({ ok: false, reason: 'unavailable' });
            return;
          }
          resolve({
            ok: true,
            coords: { lat: latitude, lng: longitude },
          });
        },
        (error) => {
          // Error codes: 1 = PERMISSION_DENIED, 2 = POSITION_UNAVAILABLE, 3 = TIMEOUT
          if (error && error.code === 1) {
            resolve({ ok: false, reason: 'denied' });
            return;
          }
          if (error && error.code === 3) {
            resolve({ ok: false, reason: 'timeout' });
            return;
          }
          resolve({ ok: false, reason: 'unavailable' });
        },
        {
          enableHighAccuracy: false,
          timeout: 10000,
          maximumAge: 300000,
        }
      );
    } catch {
      resolve({ ok: false, reason: 'unavailable' });
    }
  });
}

// Find the closest State and District from src/data/locations.js for given coordinates.
export function findNearestDistrict(lat, lng) {
  let closest = null;

  for (const state of statesAndDistricts) {
    for (const district of state.districts) {
      const distanceKm = calculateDistanceKm(lat, lng, district.lat, district.lng);
      if (distanceKm === null) continue;

      if (!closest || distanceKm < closest.distanceKm) {
        closest = { state, district, distanceKm };
      }
    }
  }

  return closest;
}

// Attach distanceKm to every job, sort nearest-first, and filter within radiusKm.
// Later, this can call the backend API, e.g.: fetch('/api/jobs?lat=...&lng=...&radius=...')
export function sortAndFilterJobsByLocation(jobsList, coords, radiusKm) {
  if (!coords || !Number.isFinite(coords.lat) || !Number.isFinite(coords.lng)) {
    return { allSortedJobs: jobsList, nearbyJobs: jobsList };
  }

  const allSortedJobs = jobsList
    .map((job) => ({
      ...job,
      distanceKm: calculateDistanceKm(coords.lat, coords.lng, job.lat, job.lng),
    }))
    .sort((a, b) => {
      if (a.distanceKm === null) return 1;
      if (b.distanceKm === null) return -1;
      return a.distanceKm - b.distanceKm;
    });

  if (!Number.isFinite(radiusKm)) {
    return { allSortedJobs, nearbyJobs: allSortedJobs };
  }

  const nearbyJobs = allSortedJobs.filter(
    (job) => job.distanceKm !== null && job.distanceKm <= radiusKm
  );

  return { allSortedJobs, nearbyJobs };
}

// Read the user's saved area (stateId and districtId only — never raw GPS coordinates).
export function getSavedArea() {
  try {
    const raw = localStorage.getItem(SAVED_AREA_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw);
    if (!parsed || !parsed.stateId || !parsed.districtId) return null;

    const state = statesAndDistricts.find((item) => item.id === parsed.stateId);
    if (!state) return null;
    const district = state.districts.find((item) => item.id === parsed.districtId);
    if (!district) return null;

    return { state, district };
  } catch {
    return null;
  }
}

// Save only the user's selected State and District when they explicitly choose to save their area.
export function saveUserArea(stateId, districtId) {
  try {
    localStorage.setItem(SAVED_AREA_KEY, JSON.stringify({ stateId, districtId }));
    return true;
  } catch {
    return false;
  }
}

export function clearSavedArea() {
  try {
    localStorage.removeItem(SAVED_AREA_KEY);
  } catch {
    // Ignore storage errors
  }
}
