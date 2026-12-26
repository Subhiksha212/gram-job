// Redesigned village-friendly Employer Dashboard (/dashboard/employer).
// Uses real backend APIs for vacancies, AI candidate matching, and voice draft extraction.

import { useCallback, useEffect, useMemo, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useAuth } from '../context/AuthContext.jsx';
import { useLocationSearch } from '../context/LocationContext.jsx';
import { apiRequest } from '../services/apiClient.js';
import {
  extractVacancyFromVoice,
  fetchJobMatches,
  postJobVacancy,
} from '../services/jobService.js';
import { getLocalizedField } from '../data/jobs.js';
import { getSpeechLang } from '../data/translations.js';
import RoleBadge from '../components/RoleBadge.jsx';
import './Dashboards.css';

const CATEGORIES = [
  'Agriculture and farming',
  'Hotel and catering',
  'Household and domestic work',
  'Factory and manufacturing',
  'Construction and daily-wage work',
  'Driving and delivery',
  'Tailoring and handicrafts',
  'Retail and sales',
  'Office and administration',
  'IT and software',
  'Healthcare and support services',
];

function EmployerDashboardPage() {
  const { t, i18n } = useTranslation();
  const language = (i18n.language || 'en').split('-')[0];
  const speechLang = getSpeechLang(language);
  const navigate = useNavigate();
  const { user, logout } = useAuth();
  const { refreshJobs } = useLocationSearch();

  const [searchParams] = useSearchParams();
  const [tab, setTab] = useState('home'); // home | post | candidates | profile

  useEffect(() => {
    const q = searchParams.get('tab');
    if (!q || q === 'dashboard' || q === 'home' || q === 'vacancies') {
      setTab('home');
    } else if (q === 'post') {
      setTab('post');
    } else if (q === 'applications' || q === 'candidates') {
      setTab('candidates');
    } else if (q === 'profile') {
      setTab('profile');
    }
  }, [searchParams]);
  const [jobsList, setJobsList] = useState([]);
  const [jobsStatus, setJobsStatus] = useState('loading');
  const [voiceDraft, setVoiceDraft] = useState('');
  const [isListening, setIsListening] = useState(false);
  const [reviewMode, setReviewMode] = useState(false);
  const [isEditingProfile, setIsEditingProfile] = useState(false);
  const [profileForm, setProfileForm] = useState({
    companyName: user?.companyName || '',
    contactPerson: user?.contactPerson || user?.fullName || '',
    businessCategory: user?.businessCategory || '',
    mobile: user?.mobile || '',
    village: user?.village || '',
  });
  const [savedProfile, setSavedProfile] = useState(null);

  const displayUser = savedProfile ? { ...user, ...savedProfile } : user;

  const handleSaveEmployerProfile = (e) => {
    e.preventDefault();
    const updated = {
      ...displayUser,
      companyName: profileForm.companyName.trim(),
      contactPerson: profileForm.contactPerson.trim(),
      businessCategory: profileForm.businessCategory,
      mobile: profileForm.mobile.trim(),
      village: profileForm.village.trim(),
    };
    try {
      localStorage.setItem('gramjob_current_user', JSON.stringify(updated));
    } catch {
      // Ignore storage quota errors
    }
    setSavedProfile(updated);
    setIsEditingProfile(false);
    setStatusMsg('Profile updated successfully!');
  };
  const [posting, setPosting] = useState(false);
  const [statusMsg, setStatusMsg] = useState('');

  const [selectedJobId, setSelectedJobId] = useState(null);
  const [matchedCandidates, setMatchedCandidates] = useState([]);
  const [matchLoading, setMatchLoading] = useState(false);

  const [form, setForm] = useState({
    title: '',
    category: 'Agriculture and farming',
    requiredSkills: '',
    village: user?.village || '',
    state: 'Tamil Nadu',
    employmentType: 'daily_wage',
    dailyWage: '',
    salaryMonthly: '',
    numVacancies: '1',
    workingHours: '',
    description: '',
  });

  useEffect(() => {
    document.title = `Employer Dashboard - ${t('brand.name')}`;
  }, [t]);

  const loadJobs = useCallback(async () => {
    setJobsStatus('loading');
    try {
      const query = user?.id
        ? `/api/jobs?employer_id=${encodeURIComponent(user.id)}`
        : '/api/jobs';
      const data = await apiRequest(query);
      const list = Array.isArray(data?.jobs) ? data.jobs : [];
      setJobsList(list);
      setJobsStatus(list.length > 0 ? 'ok' : 'empty');
    } catch {
      setJobsList([]);
      setJobsStatus('offline');
    }
  }, []);

  useEffect(() => {
    loadJobs();
  }, [loadJobs]);

  const stats = useMemo(() => {
    const active = jobsList.filter((j) => j.status !== 'closed' && j.status !== 'expired').length;
    const closed = jobsList.filter((j) => j.status === 'closed' || j.status === 'expired').length;
    const apps = jobsList.reduce((sum, j) => sum + (Number(j.application_count) || 0), 0);
    return { active, closed, apps };
  }, [jobsList]);

  const handleVoiceDraft = () => {
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SR) {
      setStatusMsg('Voice typing is not supported in this browser. Type your job details instead.');
      return;
    }
    const rec = new SR();
    rec.lang = speechLang;
    rec.interimResults = false;
    setIsListening(true);
    rec.onresult = (e) => {
      const txt = e.results?.[0]?.[0]?.transcript || '';
      if (txt) setVoiceDraft((prev) => (prev ? `${prev} ${txt.trim()}` : txt.trim()));
    };
    rec.onend = () => setIsListening(false);
    rec.start();
  };

  const handleExtractDraft = async () => {
    if (!voiceDraft.trim()) return;
    setStatusMsg('');
    try {
      const ext = await extractVacancyFromVoice(voiceDraft.trim(), language);
      setForm((prev) => ({
        ...prev,
        title: ext.title || prev.title,
        category: ext.category || prev.category,
        requiredSkills: Array.isArray(ext.required_skills)
          ? ext.required_skills.join(', ')
          : prev.requiredSkills,
        village: ext.village_or_city || prev.village,
        state: ext.state || prev.state,
        employmentType: ext.employment_type || prev.employmentType,
        dailyWage: ext.daily_wage_inr ? String(ext.daily_wage_inr) : prev.dailyWage,
        salaryMonthly: ext.salary_monthly_inr ? String(ext.salary_monthly_inr) : prev.salaryMonthly,
        numVacancies: ext.num_vacancies ? String(ext.num_vacancies) : prev.numVacancies,
        description: ext.raw_transcript || voiceDraft.trim(),
      }));
      setStatusMsg('Draft filled from voice! Please review and confirm before posting.');
    } catch (err) {
      setStatusMsg(err.message || 'Could not extract draft from voice text.');
    }
  };

  const handlePublish = async () => {
    if (!form.title.trim()) return;
    setPosting(true);
    setStatusMsg('');
    try {
      const payload = {
        title: form.title.trim(),
        category: form.category,
        required_skills: form.requiredSkills
          .split(',')
          .map((s) => s.trim())
          .filter(Boolean),
        employer_name: user?.companyName || user?.contactPerson || 'Local Employer',
        employer_verified: false,
        village_or_city: form.village.trim() || null,
        state: form.state.trim() || 'Tamil Nadu',
        employment_type: form.employmentType,
        daily_wage_inr: form.dailyWage ? Number(form.dailyWage) : null,
        salary_monthly_inr: form.salaryMonthly ? Number(form.salaryMonthly) : null,
        num_vacancies: Number(form.numVacancies) || 1,
        description: form.description.trim() || form.title.trim(),
        posted_via_voice: Boolean(voiceDraft.trim()),
      };
      const res = await postJobVacancy(payload);
      if (res?.ok) {
        setStatusMsg(`Job posted successfully (${res.job_id}).`);
        setReviewMode(false);
        setVoiceDraft('');
        setForm({
          title: '',
          category: 'Agriculture and farming',
          requiredSkills: '',
          village: user?.village || '',
          state: 'Tamil Nadu',
          employmentType: 'daily_wage',
          dailyWage: '',
          salaryMonthly: '',
          numVacancies: '1',
          workingHours: '',
          description: '',
        });
        await loadJobs();
        if (refreshJobs) await refreshJobs();
        setTab('home');
      }
    } catch (err) {
      setStatusMsg(err.message || 'Could not post job. Make sure the backend is running.');
    } finally {
      setPosting(false);
    }
  };

  const handleFindCandidates = async (jobId) => {
    setSelectedJobId(jobId);
    setMatchedCandidates([]);
    setMatchLoading(true);
    setTab('candidates');
    try {
      const data = await fetchJobMatches(jobId, 6);
      setMatchedCandidates(Array.isArray(data?.recommendations) ? data.recommendations : []);
    } catch {
      setMatchedCandidates([]);
    } finally {
      setMatchLoading(false);
    }
  };

  return (
    <div className="gjd-shell">
      <div className="container py-3 py-md-4">
        {/* Compact Greeting Strip */}
        <section className="gjd-card py-3 px-3 px-md-4 mb-3">
          <div className="d-flex flex-wrap justify-content-between align-items-center gap-2">
            <div className="d-flex flex-wrap align-items-center gap-2">
              <h1 className="h5 gjd-title mb-0">
                Welcome, {displayUser?.companyName || displayUser?.contactPerson || 'Employer'}
              </h1>
              <RoleBadge role="employer" />
            </div>
            <div className="d-flex flex-wrap align-items-center gap-2">
              <button
                type="button"
                className="btn btn-sm rounded-pill px-3 py-2 fw-semibold text-white border-0"
                style={{ backgroundColor: '#16A34A' }}
                onClick={() => {
                  setReviewMode(false);
                  setTab('post');
                }}
              >
                <i className="bi bi-plus-circle-fill me-1" />+ Post a Job
              </button>
            </div>
          </div>
        </section>

        {statusMsg && (
          <div className="alert alert-success rounded-4 py-2 px-3 d-flex justify-content-between align-items-center mb-3" role="status">
            <span className="fw-semibold">{statusMsg}</span>
            <button type="button" className="btn-close" onClick={() => setStatusMsg('')} aria-label="Close" />
          </div>
        )}

        {/* HOME TAB */}
        {tab === 'home' && (
          <>
            {/* Real DB Statistics */}
            <div className="row g-3 mb-4">
              <div className="col-6 col-md-3">
                <div className="gjd-stat-card">
                  <div className="gjd-stat-value">{jobsStatus === 'loading' ? '—' : stats.active}</div>
                  <div className="gjd-stat-label">Active Vacancies</div>
                </div>
              </div>
              <div className="col-6 col-md-3">
                <div className="gjd-stat-card">
                  <div className="gjd-stat-value">{jobsStatus === 'loading' ? '—' : stats.apps}</div>
                  <div className="gjd-stat-label">Applications Received</div>
                </div>
              </div>
              <div className="col-6 col-md-3">
                <div className="gjd-stat-card">
                  <div className="gjd-stat-value">{jobsStatus === 'loading' ? '—' : matchedCandidates.length}</div>
                  <div className="gjd-stat-label">AI Matched</div>
                </div>
              </div>
              <div className="col-6 col-md-3">
                <div className="gjd-stat-card">
                  <div className="gjd-stat-value">{jobsStatus === 'loading' ? '—' : stats.closed}</div>
                  <div className="gjd-stat-label">Closed Vacancies</div>
                </div>
              </div>
            </div>

            {/* Manage Vacancies */}
            <section className="mb-4">
              <h2 className="h5 fw-bold mb-3 text-dark">Manage Vacancies</h2>
              {jobsStatus === 'loading' && <div className="gjd-empty">Loading vacancies...</div>}
              {jobsStatus === 'offline' && (
                <div className="gjd-empty">Start the GramJob backend server to load live vacancies and statistics.</div>
              )}
              {jobsStatus === 'empty' && (
                <div className="gjd-empty">
                  No vacancies posted yet. Tap <strong>Post a Job</strong> above to create your first listing.
                </div>
              )}
              {jobsList.length > 0 && (
                <div className="row g-3">
                  {jobsList.map((job) => {
                    const title = getLocalizedField(job.title, language) || job.id;
                    const loc = getLocalizedField(job.location, language) || 'Local area';
                    const salary =
                      job.salary ||
                      (job.daily_wage_inr ? `₹${job.daily_wage_inr}/day` : job.salary_monthly_inr ? `₹${job.salary_monthly_inr}/mo` : 'Negotiable');
                    return (
                      <div key={job.id} className="col-12 col-md-6">
                        <div className="gjd-card h-100 d-flex flex-column justify-content-between gap-3">
                          <div>
                            <div className="d-flex justify-content-between align-items-start gap-2 mb-1">
                              <h3 className="h5 fw-bold mb-0">{title}</h3>
                              <span className="badge bg-success-subtle text-success border rounded-pill">
                                {job.status === 'closed' ? 'Closed' : 'Active'}
                              </span>
                            </div>
                            <div className="small text-secondary d-flex flex-wrap gap-3">
                              <span><i className="bi bi-geo-alt-fill text-success me-1" />{loc}</span>
                              <span><i className="bi bi-cash-stack text-success me-1" />{salary}</span>
                            </div>
                          </div>
                          <div className="d-flex flex-wrap gap-2 pt-2 border-top">
                            <button
                              type="button"
                              className="btn btn-primary gjd-touch-btn flex-grow-1"
                              onClick={() => handleFindCandidates(job.id)}
                            >
                              <i className="bi bi-stars me-1" />Find AI Candidates
                            </button>
                          </div>
                        </div>
                      </div>
                    );
                  })}
                </div>
              )}
            </section>
          </>
        )}

        {/* POST A JOB TAB */}
        {tab === 'post' && (
          <section className="gjd-card">
            <h2 className="h4 fw-bold mb-3">
              <i className="bi bi-plus-circle-fill text-success me-2" />
              {reviewMode ? 'Review & Confirm Vacancy' : 'Post a New Job'}
            </h2>

            {!reviewMode ? (
              <>
                <div className="p-3 rounded-4 border bg-light mb-3">
                  <label className="form-label fw-bold small mb-2">
                    <i className="bi bi-mic-fill text-success me-1" />
                    Speak or type a quick job draft (Voice AI)
                  </label>
                  <div className="d-flex gap-2">
                    <input
                      type="text"
                      className="form-control rounded-3"
                      placeholder="e.g. Need 3 farm helpers in Pollachi, 700 per day"
                      value={voiceDraft}
                      onChange={(e) => setVoiceDraft(e.target.value)}
                    />
                    <button
                      type="button"
                      className={`btn rounded-3 px-3 ${isListening ? 'btn-danger' : 'btn-outline-success'}`}
                      onClick={handleVoiceDraft}
                      title="Speak draft"
                    >
                      <i className="bi bi-mic-fill" />
                    </button>
                    <button
                      type="button"
                      className="btn btn-success rounded-3 px-3 fw-semibold"
                      onClick={handleExtractDraft}
                    >
                      Fill
                    </button>
                  </div>
                </div>

                <div className="row g-3">
                  <div className="col-12 col-md-6">
                    <label className="form-label fw-bold">Job Title *</label>
                    <input
                      type="text"
                      className="form-control gj-input"
                      value={form.title}
                      onChange={(e) => setForm({ ...form, title: e.target.value })}
                      placeholder="e.g. Tractor Driver"
                    />
                  </div>
                  <div className="col-12 col-md-6">
                    <label className="form-label fw-bold">Category</label>
                    <select
                      className="form-select gj-select"
                      value={form.category}
                      onChange={(e) => setForm({ ...form, category: e.target.value })}
                    >
                      {CATEGORIES.map((c) => <option key={c} value={c}>{c}</option>)}
                    </select>
                  </div>
                  <div className="col-12 col-md-6">
                    <label className="form-label fw-bold">Required Skills (comma-separated)</label>
                    <input
                      type="text"
                      className="form-control gj-input"
                      value={form.requiredSkills}
                      onChange={(e) => setForm({ ...form, requiredSkills: e.target.value })}
                      placeholder="e.g. driving, harvesting"
                    />
                  </div>
                  <div className="col-12 col-md-6">
                    <label className="form-label fw-bold">Work Location</label>
                    <input
                      type="text"
                      className="form-control gj-input"
                      value={form.village}
                      onChange={(e) => setForm({ ...form, village: e.target.value })}
                      placeholder="Village, town, or area"
                    />
                  </div>
                  <div className="col-6 col-md-4">
                    <label className="form-label fw-bold">Daily Wage (₹)</label>
                    <input
                      type="number"
                      className="form-control gj-input"
                      value={form.dailyWage}
                      onChange={(e) => setForm({ ...form, dailyWage: e.target.value })}
                    />
                  </div>
                  <div className="col-6 col-md-4">
                    <label className="form-label fw-bold">Monthly Salary (₹)</label>
                    <input
                      type="number"
                      className="form-control gj-input"
                      value={form.salaryMonthly}
                      onChange={(e) => setForm({ ...form, salaryMonthly: e.target.value })}
                    />
                  </div>
                  <div className="col-12 col-md-4">
                    <label className="form-label fw-bold">Vacancies</label>
                    <input
                      type="number"
                      min={1}
                      className="form-control gj-input"
                      value={form.numVacancies}
                      onChange={(e) => setForm({ ...form, numVacancies: e.target.value })}
                    />
                  </div>
                  <div className="col-12">
                    <label className="form-label fw-bold">Description</label>
                    <textarea
                      rows={3}
                      className="form-control rounded-3"
                      value={form.description}
                      onChange={(e) => setForm({ ...form, description: e.target.value })}
                      placeholder="Short work details and timing..."
                    />
                  </div>
                </div>

                <div className="d-flex justify-content-end gap-2 mt-4">
                  <button
                    type="button"
                    className="btn btn-primary gjd-touch-btn px-4"
                    disabled={!form.title.trim()}
                    onClick={() => setReviewMode(true)}
                  >
                    Review Details →
                  </button>
                </div>
              </>
            ) : (
              <div>
                <div className="p-3 rounded-4 border bg-light mb-3 d-grid gap-2 small">
                  <div><strong>Title:</strong> {form.title}</div>
                  <div><strong>Category:</strong> {form.category}</div>
                  <div><strong>Skills:</strong> {form.requiredSkills || 'Not specified'}</div>
                  <div><strong>Location:</strong> {form.village || form.state}</div>
                  <div><strong>Pay:</strong> {form.dailyWage ? `₹${form.dailyWage}/day` : form.salaryMonthly ? `₹${form.salaryMonthly}/mo` : 'Negotiable'}</div>
                  <div><strong>Vacancies:</strong> {form.numVacancies}</div>
                  <div><strong>Description:</strong> {form.description || form.title}</div>
                </div>
                <div className="d-flex justify-content-between gap-2">
                  <button type="button" className="btn btn-outline-secondary gjd-touch-btn px-4" onClick={() => setReviewMode(false)}>
                    ← Edit Details
                  </button>
                  <button type="button" className="btn btn-primary gjd-touch-btn px-4" disabled={posting} onClick={handlePublish}>
                    {posting ? 'Publishing...' : 'Confirm & Publish Job ✓'}
                  </button>
                </div>
              </div>
            )}
          </section>
        )}

        {/* AI CANDIDATES TAB */}
        {tab === 'candidates' && (
          <section className="mb-4">
            <h2 className="h5 fw-bold mb-3 text-dark">
              <i className="bi bi-stars text-success me-2" />
              AI-Recommended Candidates {selectedJobId ? `(${selectedJobId})` : ''}
            </h2>
            {matchLoading && <div className="gjd-empty">Finding best matching candidates...</div>}
            {!matchLoading && matchedCandidates.length === 0 && (
              <div className="gjd-empty">
                Select a vacancy on the Home tab and tap <strong>Find AI Candidates</strong> to load matching workers.
              </div>
            )}
            {matchedCandidates.length > 0 && (
              <div className="row g-3">
                {matchedCandidates.map((rec, idx) => {
                  const cand = rec.candidate || {};
                  return (
                    <div key={cand.candidate_id || idx} className="col-12 col-md-6">
                      <div className="gjd-card h-100">
                        <div className="d-flex justify-content-between align-items-start gap-2 mb-2">
                          <div className="fw-bold text-dark">Candidate #{idx + 1}</div>
                          {typeof rec.matching_score === 'number' && (
                            <span className="gjd-match-pill">{Math.round(rec.matching_score)}% Match</span>
                          )}
                        </div>
                        <div className="small text-secondary mb-2">
                          <i className="bi bi-geo-alt-fill text-success me-1" />
                          {cand.village_or_city || cand.district || cand.state || 'Location available on request'}
                          {typeof cand.years_of_experience === 'number' && ` • ${cand.years_of_experience} yrs exp`}
                        </div>
                        {Array.isArray(rec.matched_skills) && rec.matched_skills.length > 0 && (
                          <div className="d-flex flex-wrap gap-1 mb-2">
                            {rec.matched_skills.map((s) => (
                              <span key={s} className="gjd-skill-chip matched">✓ {s}</span>
                            ))}
                          </div>
                        )}
                        {rec.explanation && (
                          <div className="small text-secondary">{rec.explanation}</div>
                        )}
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </section>
        )}

        {/* PROFILE TAB */}
        {tab === 'profile' && (
          <div className="gjd-card">
            <div className="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-3">
              <h2 className="h5 fw-bold mb-0 text-dark">Employer Profile</h2>
              {!isEditingProfile && (
                <button
                  type="button"
                  className="btn btn-sm btn-outline-success rounded-pill px-3 fw-semibold"
                  onClick={() => {
                    setProfileForm({
                      companyName: displayUser?.companyName || '',
                      contactPerson: displayUser?.contactPerson || displayUser?.fullName || '',
                      businessCategory: displayUser?.businessCategory || '',
                      mobile: displayUser?.mobile || '',
                      village: displayUser?.village || '',
                    });
                    setIsEditingProfile(true);
                  }}
                >
                  <i className="bi bi-pencil-square me-1" aria-hidden="true" />
                  Edit Profile
                </button>
              )}
            </div>

            {isEditingProfile ? (
              <form onSubmit={handleSaveEmployerProfile} className="row g-3">
                <div className="col-12 col-md-6">
                  <label className="form-label small fw-bold">Employer / Farm / Shop Name</label>
                  <input
                    type="text"
                    className="form-control form-control-sm py-2"
                    value={profileForm.companyName}
                    onChange={(e) => setProfileForm({ ...profileForm, companyName: e.target.value })}
                  />
                </div>
                <div className="col-12 col-md-6">
                  <label className="form-label small fw-bold">Contact Person</label>
                  <input
                    type="text"
                    className="form-control form-control-sm py-2"
                    value={profileForm.contactPerson}
                    onChange={(e) => setProfileForm({ ...profileForm, contactPerson: e.target.value })}
                  />
                </div>
                <div className="col-12 col-md-6">
                  <label className="form-label small fw-bold">Category</label>
                  <select
                    className="form-select form-select-sm py-2"
                    value={profileForm.businessCategory}
                    onChange={(e) => setProfileForm({ ...profileForm, businessCategory: e.target.value })}
                  >
                    <option value="">Select Category</option>
                    <option value="Agriculture">Agriculture</option>
                    <option value="Dairy">Dairy</option>
                    <option value="Shop / Retail">Shop / Retail</option>
                    <option value="Construction">Construction</option>
                    <option value="Hotel & Catering">Hotel &amp; Catering</option>
                    <option value="Household">Household</option>
                    <option value="Tailoring">Tailoring</option>
                    <option value="Driving & Delivery">Driving &amp; Delivery</option>
                    <option value="Factory">Factory</option>
                    <option value="Healthcare">Healthcare</option>
                    <option value="Other">Other</option>
                  </select>
                </div>
                <div className="col-12 col-md-6">
                  <label className="form-label small fw-bold">Mobile Number</label>
                  <input
                    type="tel"
                    className="form-control form-control-sm py-2"
                    value={profileForm.mobile}
                    onChange={(e) => setProfileForm({ ...profileForm, mobile: e.target.value })}
                  />
                </div>
                <div className="col-12">
                  <label className="form-label small fw-bold">Location (Village / Town / District)</label>
                  <input
                    type="text"
                    className="form-control form-control-sm py-2"
                    value={profileForm.village}
                    onChange={(e) => setProfileForm({ ...profileForm, village: e.target.value })}
                  />
                </div>
                <div className="col-12 d-flex gap-2 pt-1">
                  <button
                    type="submit"
                    className="btn btn-sm rounded-3 px-4 py-2 fw-semibold text-white border-0"
                    style={{ backgroundColor: '#16A34A' }}
                  >
                    <i className="bi bi-check-circle-fill me-1" aria-hidden="true" />
                    Save Changes
                  </button>
                  <button
                    type="button"
                    className="btn btn-sm btn-outline-secondary rounded-3 px-3 py-2 fw-semibold"
                    onClick={() => setIsEditingProfile(false)}
                  >
                    Cancel
                  </button>
                </div>
              </form>
            ) : (
              <div className="d-grid gap-2 small">
                <div><strong>Employer / Farm / Shop Name:</strong> {displayUser?.companyName || '-'}</div>
                <div><strong>Contact Person:</strong> {displayUser?.contactPerson || displayUser?.fullName || '-'}</div>
                <div><strong>Category:</strong> {displayUser?.businessCategory || '-'}</div>
                <div><strong>Mobile:</strong> +91 {displayUser?.mobile || '-'}</div>
                <div><strong>Location:</strong> {displayUser?.village || '-'}</div>
              </div>
            )}
          </div>
        )}
      </div>

    </div>
  );
}

export default EmployerDashboardPage;
