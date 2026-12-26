// Automated tests for GPS/location flows, login/registration validation,
// mock auth service, and 10-language translation completeness.
// Run with: node --test tests/appChecks.test.mjs

import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';

import { calculateDistanceKm } from '../src/utils/distance.js';
import {
  findNearestDistrict,
  getSavedArea,
  requestBrowserLocation,
  saveUserArea,
  clearSavedArea,
  sortAndFilterJobsByLocation,
} from '../src/services/location.js';
import {
  isValidAge,
  isValidMobile,
  isValidPassword,
  getLoginErrors,
  getJobSeekerRegisterErrors,
  getEmployerRegisterErrors,
} from '../src/utils/validation.js';
import {
  loginWithRole,
  registerJobSeeker,
  registerEmployer,
  getStoredAuthUser,
  clearStoredAuthUser,
} from '../src/services/authService.js';
import jobs from '../src/data/jobs.js';
import locations from '../src/data/locations.js';
import i18n, { SUPPORTED_LANGUAGES } from '../src/i18n.js';

function installStorageMock() {
  const store = new Map();
  globalThis.localStorage = {
    getItem: (key) => (store.has(key) ? store.get(key) : null),
    setItem: (key, val) => store.set(key, String(val)),
    removeItem: (key) => store.delete(key),
    clear: () => store.clear(),
  };
  return store;
}

function setNavigatorGeolocation(mockGeo) {
  Object.defineProperty(globalThis, 'navigator', {
    value: mockGeo ? { geolocation: mockGeo } : {},
    configurable: true,
    writable: true,
  });
}

function flattenKeys(obj, prefix = '') {
  const out = {};
  for (const [k, v] of Object.entries(obj)) {
    const key = prefix ? `${prefix}.${k}` : k;
    if (v && typeof v === 'object' && !Array.isArray(v)) {
      Object.assign(out, flattenKeys(v, key));
    } else {
      out[key] = v;
    }
  }
  return out;
}

test('Haversine distance calculates accurately and handles invalid input', () => {
  const dist = calculateDistanceKm(11.0168, 76.9558, 10.976, 76.908);
  assert.ok(dist > 6.5 && dist < 7.5, `Expected ~6.9 km, got ${dist}`);
  assert.equal(calculateDistanceKm(11.0, 76.9, 11.0, 76.9), 0);
  assert.equal(calculateDistanceKm(null, 76.9, 11.0, 76.9), null);
});

test('GPS Flow 1: Allowed GPS finds nearest district and sorts within 10 km and 50 km', async () => {
  const store = installStorageMock();
  setNavigatorGeolocation({
    getCurrentPosition: (success) =>
      success({ coords: { latitude: 11.0168, longitude: 76.9558 } }),
  });

  const result = await requestBrowserLocation();
  assert.equal(result.ok, true);
  assert.deepEqual(result.coords, { lat: 11.0168, lng: 76.9558 });
  assert.equal(store.size, 0); // Does not save exact coordinates

  const nearest = findNearestDistrict(result.coords.lat, result.coords.lng);
  assert.equal(nearest.state.id, 'TN');
  assert.equal(nearest.district.id, 'tn-cbe');

  const within10 = sortAndFilterJobsByLocation(jobs, result.coords, 10);
  assert.equal(within10.nearbyJobs.length, 3);
  assert.ok(within10.nearbyJobs[0].distanceKm <= within10.nearbyJobs[1].distanceKm);

  const within50 = sortAndFilterJobsByLocation(jobs, result.coords, 50);
  assert.equal(within50.nearbyJobs.length, 6);
});

test('GPS Flow 2: Permission denied returns denied reason', async () => {
  setNavigatorGeolocation({
    getCurrentPosition: (_success, error) => error({ code: 1 }),
  });
  const result = await requestBrowserLocation();
  assert.deepEqual(result, { ok: false, reason: 'denied' });
});

test('GPS Flow 3 & 4: Unavailable, thrown exception, and timeout are handled safely', async () => {
  setNavigatorGeolocation(null);
  assert.deepEqual(await requestBrowserLocation(), { ok: false, reason: 'unavailable' });

  setNavigatorGeolocation({
    getCurrentPosition: (_success, error) => error({ code: 2 }),
  });
  assert.deepEqual(await requestBrowserLocation(), { ok: false, reason: 'unavailable' });

  setNavigatorGeolocation({
    getCurrentPosition: (_success, error) => error({ code: 3 }),
  });
  assert.deepEqual(await requestBrowserLocation(), { ok: false, reason: 'timeout' });

  // Thrown error inside getCurrentPosition must be caught by try/catch
  setNavigatorGeolocation({
    getCurrentPosition: () => {
      throw new Error('Unexpected GPS crash');
    },
  });
  assert.deepEqual(await requestBrowserLocation(), { ok: false, reason: 'unavailable' });
});

test('Saving user area stores only stateId and districtId when opted in', () => {
  const store = installStorageMock();
  assert.equal(getSavedArea(), null);

  saveUserArea('TN', 'tn-cbe');
  const saved = getSavedArea();
  assert.equal(saved.state.id, 'TN');
  assert.equal(saved.district.id, 'tn-cbe');
  assert.equal(store.get('gramjob_saved_area'), '{"stateId":"TN","districtId":"tn-cbe"}');

  clearSavedArea();
  assert.equal(getSavedArea(), null);
});

test('Validation rules for mobile, password, age, Job Seeker, and Employer registration', () => {
  // Mobile numbers
  assert.equal(isValidMobile('9876543210'), true);
  assert.equal(isValidMobile('6000000001'), true);
  assert.equal(isValidMobile('5876543210'), false); // Must start with 6-9
  assert.equal(isValidMobile('987654321'), false);  // Must be 10 digits
  assert.equal(isValidMobile('98765abcde'), false);

  // Password
  assert.equal(isValidPassword('12345'), false);
  assert.equal(isValidPassword('123456'), true);

  // Age
  assert.equal(isValidAge('15'), false);
  assert.equal(isValidAge('81'), false);
  assert.equal(isValidAge('16'), true);
  assert.equal(isValidAge('80'), true);

  // Login errors
  assert.deepEqual(getLoginErrors({ mobile: '123', password: '12' }), {
    mobile: 'validation.invalidMobile',
    password: 'validation.invalidPassword',
  });
  assert.deepEqual(getLoginErrors({ mobile: '9876543210', password: '123456' }), {});

  // Job Seeker validation including operator switch, skills/preferences, and consent
  const baseSeeker = {
    byOperator: true,
    operatorId: '',
    fullName: 'Anitha K',
    age: '24',
    village: 'Perur',
    stateId: 'TN',
    districtId: 'tn-cbe',
    mobile: '9876543210',
    password: '123456',
    confirmPassword: '123457',
    education: '10th',
    skills: ['other'],
    otherSkill: '',
    experience: '1to3',
    jobPreferences: ['shop'],
    otherPreference: '',
    preferredLanguage: 'ta',
    consent: false,
  };
  const seekerErrors = getJobSeekerRegisterErrors(baseSeeker);
  assert.equal(seekerErrors.operatorId, 'validation.requiredOperatorId');
  assert.equal(seekerErrors.confirmPassword, 'validation.passwordMismatch');
  assert.equal(seekerErrors.skills, 'validation.requiredOtherSkill');
  assert.equal(seekerErrors.consent, 'validation.requiredConsent');

  const validSeeker = {
    ...baseSeeker,
    operatorId: 'OP-101',
    confirmPassword: '123456',
    otherSkill: 'Pottery',
    consent: true,
  };
  assert.deepEqual(getJobSeekerRegisterErrors(validSeeker), {});

  // Employer validation
  const employerErrors = getEmployerRegisterErrors({
    companyName: '',
    contactPerson: '',
    mobile: '12345',
    password: '123',
    confirmPassword: '456',
    village: '',
    stateId: '',
    districtId: '',
    consent: false,
  });
  assert.ok(employerErrors.companyName);
  assert.ok(employerErrors.contactPerson);
  assert.ok(employerErrors.mobile);
  assert.ok(employerErrors.password);
  assert.ok(employerErrors.confirmPassword);
  assert.ok(employerErrors.village);
  assert.ok(employerErrors.stateId);
  assert.ok(employerErrors.districtId);
  assert.ok(employerErrors.consent);
});

test('Mock login works per role, blocks wrong credentials/roles, and supports newly registered users', async () => {
  installStorageMock();

  // Wrong password fails
  const badPass = await loginWithRole({
    role: 'jobseeker',
    mobile: '9876543210',
    password: 'wrongpassword',
  });
  assert.equal(badPass.ok, false);
  assert.equal(badPass.errorKey, 'auth.invalidCredentials');

  // Job Seeker mobile cannot log in on Employer login page
  const wrongRole = await loginWithRole({
    role: 'employer',
    mobile: '9876543210',
    password: '123456',
  });
  assert.equal(wrongRole.ok, false);

  // Valid logins per role
  for (const [role, mobile] of [
    ['jobseeker', '9876543210'],
    ['employer', '9876543211'],
    ['admin', '9876543212'],
  ]) {
    const res = await loginWithRole({ role, mobile, password: '123456' });
    assert.equal(res.ok, true);
    assert.equal(res.user.role, role);
    assert.equal(getStoredAuthUser().role, role);
    clearStoredAuthUser();
    assert.equal(getStoredAuthUser(), null);
  }

  // Register new Job Seeker (1s mock delay) and log in with it
  const regSeeker = await registerJobSeeker({
    byOperator: true,
    operatorId: 'OP-202',
    fullName: 'Meena R',
    age: '26',
    village: 'Sulur',
    stateId: 'TN',
    districtId: 'tn-cbe',
    mobile: '9123456780',
    password: 'secret1',
    confirmPassword: 'secret1',
    education: '12th',
    skills: ['tailoring'],
    otherSkill: '',
    experience: '1to3',
    jobPreferences: ['shop'],
    otherPreference: '',
    preferredLanguage: 'ta',
    consent: true,
  });
  assert.equal(regSeeker.ok, true);

  const loginNewSeeker = await loginWithRole({
    role: 'jobseeker',
    mobile: '9123456780',
    password: 'secret1',
  });
  assert.equal(loginNewSeeker.ok, true);
  assert.equal(loginNewSeeker.user.fullName, 'Meena R');

  // Register new Employer and log in with it
  const regEmp = await registerEmployer({
    companyName: 'Nila Bakery',
    contactPerson: 'Surya K',
    mobile: '9123456781',
    password: 'secret2',
    confirmPassword: 'secret2',
    village: 'Perur',
    stateId: 'TN',
    districtId: 'tn-cbe',
    consent: true,
  });
  assert.equal(regEmp.ok, true);

  const loginNewEmp = await loginWithRole({
    role: 'employer',
    mobile: '9123456781',
    password: 'secret2',
  });
  assert.equal(loginNewEmp.ok, true);
  assert.equal(loginNewEmp.user.companyName, 'Nila Bakery');
});

test('All 10 translation files have zero missing keys and zero Latin leftovers in non-English locales', async () => {
  assert.equal(locations.length, 36);
  assert.deepEqual(
    SUPPORTED_LANGUAGES.map((l) => l.code),
    ['ta', 'en', 'hi', 'te', 'kn', 'ml', 'mr', 'bn', 'gu', 'pa']
  );

  const enFlat = flattenKeys(
    JSON.parse(fs.readFileSync('src/locales/en/translation.json', 'utf8'))
  );
  const enKeys = Object.keys(enFlat);

  for (const lang of SUPPORTED_LANGUAGES) {
    if (lang.code === 'en') continue;
    const flat = flattenKeys(
      JSON.parse(fs.readFileSync(`src/locales/${lang.code}/translation.json`, 'utf8'))
    );
    for (const key of enKeys) {
      assert.ok(flat[key], `Missing key "${key}" in locale "${lang.code}"`);
      const cleaned = String(flat[key]).replace(/\{\{[^}]+\}\}/g, '');
      assert.equal(
        /[A-Za-z]/.test(cleaned),
        false,
        `Unexpected Latin text in "${lang.code}" key "${key}": ${flat[key]}`
      );
    }
  }

  // Missing key logs console.warn
  await i18n.changeLanguage('hi');
  const warnings = [];
  const origWarn = console.warn;
  console.warn = (...args) => warnings.push(args.join(' '));
  try {
    i18n.t('missing.test.key');
    assert.ok(warnings.some((w) => w.includes('missing.test.key')));
  } finally {
    console.warn = origWarn;
  }
});
