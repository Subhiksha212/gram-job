// Service layer connecting GramJob frontend to the FastAPI + Oracle/SQLite AI backend.

import mockJobs from '../data/jobs.js';
import { apiRequest } from './apiClient.js';

// Synchronous fallback getter for existing components.
export function getJobs() {
  return mockJobs;
}

// Fetch live jobs from FastAPI backend (falls back to mock jobs if offline).
export async function fetchJobsFromApi() {
  try {
    const data = await apiRequest('/api/jobs');
    if (Array.isArray(data?.jobs) && data.jobs.length > 0) {
      return { ok: true, jobs: data.jobs, source: 'api' };
    }
    return { ok: true, jobs: mockJobs, source: 'mock' };
  } catch {
    return { ok: false, jobs: mockJobs, source: 'mock' };
  }
}

// Create a new employer job vacancy in the backend DB.
export async function postJobVacancy(payload) {
  return apiRequest('/api/jobs', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

// Get Top-K AI matched jobs for a registered job seeker (with optional live location overrides).
export async function fetchCandidateMatches(candidateId, topK = 5, locationOverrides = {}) {
  const params = new URLSearchParams({ top_k: String(topK) });
  for (const key of ['district', 'state', 'village', 'lat', 'lng', 'radius_km']) {
    const val = locationOverrides[key];
    if (val !== undefined && val !== null && String(val).trim() !== '') {
      params.set(key, String(val));
    }
  }
  return apiRequest(
    `/api/matches/candidate/${encodeURIComponent(candidateId)}?${params.toString()}`
  );
}

// Get Top-K AI matched candidates for a posted vacancy (reverse matching).
export async function fetchJobMatches(jobId, topK = 5) {
  return apiRequest(`/api/matches/job/${encodeURIComponent(jobId)}?top_k=${topK}`);
}

// Submit an application for a job.
export async function applyToJob(jobId, candidateId) {
  return apiRequest(`/api/jobs/${encodeURIComponent(jobId)}/apply`, {
    method: 'POST',
    body: JSON.stringify({ candidate_id: candidateId }),
  });
}

// Fetch admin stats and active database backend name.
export async function fetchAdminStats() {
  return apiRequest('/api/admin/stats');
}

// Extract structured vacancy draft from a spoken transcript using Phase 8 Voice AI.
export async function extractVacancyFromVoice(transcript, language = 'en') {
  return apiRequest('/api/voice/extract-vacancy', {
    method: 'POST',
    body: JSON.stringify({ transcript, language }),
  });
}
