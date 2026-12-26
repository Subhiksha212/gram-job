// Authentication and registration service connected to FastAPI (Oracle/SQLite backend).
// Keeps local mock data as a graceful fallback only if the backend server is unreachable.

import mockUsers from '../data/users.js';
import { apiRequest, setAuthToken } from './apiClient.js';

const AUTH_USER_KEY = 'gramjob_auth_user';
const REGISTERED_USERS_KEY = 'gramjob_registered_users';

function getRegisteredUsers() {
  try {
    const raw = localStorage.getItem(REGISTERED_USERS_KEY);
    const parsed = raw ? JSON.parse(raw) : [];
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}

function saveRegisteredUser(newUser) {
  try {
    const existing = getRegisteredUsers().filter(
      (u) => !(u.mobile === newUser.mobile && u.role === newUser.role)
    );
    existing.push(newUser);
    localStorage.setItem(REGISTERED_USERS_KEY, JSON.stringify(existing));
  } catch {
    // Ignore storage errors
  }
}

export function getAllMockUsers() {
  return [...mockUsers, ...getRegisteredUsers()];
}

export function getStoredAuthUser() {
  try {
    const raw = localStorage.getItem(AUTH_USER_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

export function storeAuthUser(user) {
  try {
    localStorage.setItem(AUTH_USER_KEY, JSON.stringify(user));
  } catch {
    // Ignore storage errors
  }
}

export function clearStoredAuthUser() {
  try {
    localStorage.removeItem(AUTH_USER_KEY);
    setAuthToken('');
  } catch {
    // Ignore storage errors
  }
}

// Verify login via FastAPI backend (/api/auth/login), with offline mock fallback.
// If `role` is omitted, the backend/fallback detects the user's registered role automatically.
export async function loginWithRole({ role, mobile, password }) {
  const cleanMobile = String(mobile || '').trim();
  const body = role
    ? { role, mobile: cleanMobile, password }
    : { mobile: cleanMobile, password };
  try {
    const data = await apiRequest('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify(body),
    });
    if (data?.ok && data?.user) {
      setAuthToken(data.token || '');
      storeAuthUser(data.user);
      return { ok: true, user: data.user };
    }
    return { ok: false, errorKey: 'auth.invalidCredentials' };
  } catch (err) {
    // If backend actively rejected credentials (401/400), do not bypass with mock users
    if (err.status === 401 || err.status === 400 || err.status === 422) {
      return { ok: false, errorKey: 'auth.invalidCredentials' };
    }
    // Network/offline fallback (accepts either 4-digit PIN or 2-picture PIN)
    const matched = getAllMockUsers().find(
      (user) =>
        (!role || user.role === role) &&
        user.mobile === cleanMobile &&
        (user.password === password ||
          (user.picturePin && user.picturePin === password))
    );
    if (!matched) {
      return { ok: false, errorKey: 'auth.invalidCredentials' };
    }
    const { password: _ignored, ...safeUser } = matched;
    storeAuthUser(safeUser);
    return { ok: true, user: safeUser, offlineFallback: true };
  }
}

// Register a Job Seeker via FastAPI (/api/auth/register/jobseeker).
export async function registerJobSeeker(formValues) {
  const payload = {
    fullName: formValues.fullName.trim(),
    age: Number(formValues.age),
    dateOfBirth: formValues.dateOfBirth || '',
    gender: formValues.gender || '', // optional; NEVER used in AI ranking
    village: (formValues.village || '').trim(),
    stateId: formValues.stateId || 'TN',
    districtId: formValues.districtId || '',
    pincode: (formValues.pincode || '').trim(),
    travelDistance: formValues.travelDistance || 'within_25_km',
    mobile: formValues.mobile.trim(),
    password: formValues.password,
    picturePin: formValues.picturePin || null,
    education: formValues.education || 'none',
    skills: formValues.skills || [],
    otherSkill: (formValues.otherSkill || '').trim(),
    hasExperience: Boolean(formValues.hasExperience),
    previousWork: (formValues.previousWork || '').trim(),
    experience: formValues.experience || 'fresher',
    certificates: (formValues.certificates || '').trim(),
    preferredCategories: formValues.preferredCategories || [],
    expectedSalary:
      formValues.expectedSalary === '' || formValues.expectedSalary == null
        ? null
        : Number(formValues.expectedSalary),
    payBasis: formValues.payBasis || 'monthly',
    jobPreferences: formValues.jobPreferences || [],
    otherPreference: (formValues.otherPreference || '').trim(),
    startWhen: formValues.startWhen || 'immediately',
    relocate: formValues.relocate || 'no',
    crossDistrictOrState: formValues.crossDistrictOrState || 'no',
    preferredLanguage: formValues.preferredLanguage || 'en',
    jobInfoLanguage: formValues.jobInfoLanguage || formValues.preferredLanguage || 'en',
    prefersVoice: Boolean(formValues.prefersVoice),
    wantsReadAloud: Boolean(formValues.wantsReadAloud),
    notificationChannels: formValues.notificationChannels || [],
    notificationConsent: Boolean(formValues.notificationConsent),
    notificationConsentAt: formValues.notificationConsentAt || '',
    byOperator: Boolean(formValues.byOperator),
    operatorId: formValues.byOperator ? (formValues.operatorId || '').trim() : '',
  };

  try {
    const data = await apiRequest('/api/auth/register/jobseeker', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
    if (data?.ok && data?.user) {
      setAuthToken(data.token || '');
      storeAuthUser(data.user);
      return { ok: true, user: data.user };
    }
    return { ok: false, error: 'Registration failed' };
  } catch {
    const newUser = {
      id: `user-seeker-${Date.now()}`,
      role: 'jobseeker',
      ...payload,
    };
    saveRegisteredUser(newUser);
    return { ok: true, user: newUser, offlineFallback: true };
  }
}

// Register an Employer via FastAPI (/api/auth/register/employer).
export async function registerEmployer(formValues) {
  const payload = {
    companyName: formValues.companyName.trim(),
    contactPerson: formValues.contactPerson.trim(),
    mobile: formValues.mobile.trim(),
    password: formValues.password,
    picturePin: formValues.picturePin || null,
    businessCategory: formValues.businessCategory || '',
    village: (formValues.village || '').trim(),
    stateId: formValues.stateId || 'TN',
    districtId: formValues.districtId || '',
    pincode: (formValues.pincode || '').trim(),
    workerTypes: (formValues.workerTypes || '').trim(),
    requiredSkills: formValues.requiredSkills || [],
    workerCount:
      formValues.workerCount === '' || formValues.workerCount == null
        ? null
        : Number(formValues.workerCount),
    offeredWage: (formValues.offeredWage || '').trim(),
    employmentTypes: formValues.employmentTypes || [],
    workingHours: (formValues.workingHours || '').trim(),
    hiringTimeline: formValues.hiringTimeline || '',
    requiredLanguages: formValues.requiredLanguages || [],
    prefersVoicePosting: Boolean(formValues.prefersVoicePosting),
    autoRecommendCandidates: formValues.autoRecommendCandidates !== false,
    verificationNote: (formValues.verificationNote || '').trim(),
  };

  try {
    const data = await apiRequest('/api/auth/register/employer', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
    if (data?.ok && data?.user) {
      setAuthToken(data.token || '');
      storeAuthUser(data.user);
      return { ok: true, user: data.user };
    }
    return { ok: false, error: 'Registration failed' };
  } catch {
    const newUser = {
      id: `user-employer-${Date.now()}`,
      role: 'employer',
      ...payload,
    };
    saveRegisteredUser(newUser);
    return { ok: true, user: newUser, offlineFallback: true };
  }
}
