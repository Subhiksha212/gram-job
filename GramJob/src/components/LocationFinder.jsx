// Location search panel for Home and Job Listings pages.
// Provides the "Use my location" GPS button, always-visible State & District backup dropdowns,
// and 10 km / 50 km / All distance controls.

import { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useLocationSearch } from '../context/LocationContext.jsx';
import statesAndDistricts from '../data/locations.js';
import { getLocalizedField } from '../data/jobs.js';
import { formatNumber } from '../utils/formatters.js';
import GpsLocationPrompt from './GpsLocationPrompt.jsx';
import StateDistrictFields from './StateDistrictFields.jsx';

function LocationFinder({ embedded = false }) {
  const { t, i18n } = useTranslation();
  const language = i18n.language;

  const {
    activeCoords,
    selectedState,
    selectedDistrict,
    radiusKm,
    isAreaSaved,
    applyGpsCoordinates,
    selectManualDistrict,
    setRadiusKm,
    toggleSaveArea,
    clearLocationFilter,
  } = useLocationSearch();

  const [searchParams, setSearchParams] = useSearchParams();
  const [stateId, setStateId] = useState(selectedState?.id || '');
  const [districtId, setDistrictId] = useState(selectedDistrict?.id || '');
  const [village, setVillage] = useState(searchParams.get('village') || '');
  const [jobType, setJobType] = useState(searchParams.get('type') || '');
  const [category, setCategory] = useState(searchParams.get('category') || '');
  const [resolvedLine, setResolvedLine] = useState('');

  const handleGpsFound = async ({ coords }) => {
    applyGpsCoordinates(coords);
    if (!coords || !Number.isFinite(coords.lat) || !Number.isFinite(coords.lng)) return;
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 3500);
    try {
      const res = await fetch(
        `https://nominatim.openstreetmap.org/reverse?format=jsonv2&lat=${coords.lat}&lon=${coords.lng}&accept-language=en`,
        { signal: controller.signal }
      );
      clearTimeout(timer);
      if (!res.ok) return;
      const data = await res.json();
      const addr = data?.address || {};
      const foundVillage =
        addr.village ||
        addr.hamlet ||
        addr.suburb ||
        addr.town ||
        addr.neighbourhood ||
        addr.city_district ||
        '';
      const foundTaluk = addr.county || addr.subdistrict || addr.tehsil || '';
      const foundDistrict = addr.state_district || addr.district || '';
      const foundState = addr.state || '';

      if (foundVillage) {
        setVillage(foundVillage);
      }

      const parts = [foundVillage, foundTaluk, foundDistrict, foundState].filter(Boolean);
      if (parts.length > 0) {
        setResolvedLine(parts.join(', '));
      }
    } catch {
      clearTimeout(timer);
      // Graceful offline fallback to existing locations.js result
    }
  };

  // Keep dropdowns synced when GPS detects nearest district or area is cleared
  useEffect(() => {
    setStateId(selectedState?.id || '');
    setDistrictId(selectedDistrict?.id || '');
  }, [selectedState, selectedDistrict]);

  const handleApplyManualArea = (event) => {
    event.preventDefault();
    if (stateId && districtId) {
      selectManualDistrict(stateId, districtId, isAreaSaved);
    }
    const trimmed = village.trim();
    const next = new URLSearchParams(searchParams);
    if (trimmed) {
      next.set('village', trimmed);
    } else {
      next.delete('village');
    }
    if (jobType) {
      next.set('type', jobType);
    } else {
      next.delete('type');
    }
    if (category) {
      next.set('category', category);
    } else {
      next.delete('category');
    }
    setSearchParams(next, { replace: true });
  };

  const activeStateName = selectedState
    ? getLocalizedField(selectedState.name, language)
    : '';
  const activeDistrictName = selectedDistrict
    ? getLocalizedField(selectedDistrict.name, language)
    : '';

  if (embedded) {
    return (
      <div aria-label={t('location.useMyLocation')}>
        <div className="mb-2 d-flex flex-wrap align-items-center gap-3">
          <GpsLocationPrompt
            onLocationFound={handleGpsFound}
            hideFoundSummary={Boolean(resolvedLine)}
          />
          {resolvedLine && (
            <span className="small fw-semibold text-success bg-success-subtle border border-success-subtle rounded-3 px-2 py-1">
              <i className="bi bi-geo-alt-fill me-1" aria-hidden="true" />
              {t('location.gpsFound', 'Location found')}: {resolvedLine}
            </span>
          )}
        </div>

        <form
          onSubmit={handleApplyManualArea}
          className="row g-2 align-items-center"
          aria-label={t('location.backupHeading')}
        >
          <div className="col-6 col-md-4 col-lg-2">
            <select
              className="form-select form-select-sm py-2"
              aria-label={t('location.stateLabel', 'State / UT')}
              value={stateId}
              onChange={(e) => {
                setStateId(e.target.value);
                setDistrictId('');
                setVillage('');
              }}
            >
              <option value="">Choose State / UT</option>
              {statesAndDistricts.map((s) => (
                <option key={s.id} value={s.id}>
                  {getLocalizedField(s.name, language)}
                </option>
              ))}
            </select>
          </div>

          <div className="col-6 col-md-4 col-lg-2">
            <select
              className="form-select form-select-sm py-2"
              aria-label={t('location.districtLabel', 'District')}
              value={districtId}
              disabled={!stateId}
              onChange={(e) => {
                setDistrictId(e.target.value);
                setVillage('');
              }}
            >
              <option value="">Choose District</option>
              {(statesAndDistricts.find((s) => s.id === stateId)?.districts || []).map((d) => (
                <option key={d.id} value={d.id}>
                  {getLocalizedField(d.name, language)}
                </option>
              ))}
            </select>
          </div>

          <div className="col-12 col-md-4 col-lg-2">
            <input
              type="text"
              className="form-control form-control-sm py-2 rounded-3"
              placeholder={t('location.villagePlaceholder', 'Village / Town')}
              aria-label={t('location.villagePlaceholder', 'Village / Town')}
              value={village}
              onChange={(e) => setVillage(e.target.value)}
            />
          </div>

          <div className="col-6 col-md-4 col-lg-2">
            <select
              className="form-select form-select-sm py-2"
              aria-label={t('location.jobTypeLabel', 'Job Type')}
              value={jobType}
              onChange={(e) => {
                const val = e.target.value;
                setJobType(val);
                const next = new URLSearchParams(searchParams);
                if (val) next.set('type', val);
                else next.delete('type');
                setSearchParams(next, { replace: true });
              }}
            >
              <option value="">All Job Types</option>
              <option value="full time">Full-time</option>
              <option value="part time">Part-time</option>
              <option value="daily wage">Daily wage</option>
              <option value="contract">Contract</option>
              <option value="seasonal">Seasonal</option>
            </select>
          </div>

          <div className="col-6 col-md-4 col-lg-2">
            <select
              className="form-select form-select-sm py-2"
              aria-label={t('location.categoryLabel', 'Category')}
              value={category}
              onChange={(e) => {
                const val = e.target.value;
                setCategory(val);
                const next = new URLSearchParams(searchParams);
                if (val) next.set('category', val);
                else next.delete('category');
                setSearchParams(next, { replace: true });
              }}
            >
              <option value="">All Categories</option>
              <option value="farm">Farming / Agriculture</option>
              <option value="hotel">Hotel &amp; Catering</option>
              <option value="house">Household Work</option>
              <option value="factory">Factory</option>
              <option value="construct">Construction / Mason</option>
              <option value="driv">Driving &amp; Delivery</option>
              <option value="tailor">Tailoring</option>
              <option value="retail">Retail &amp; Sales</option>
              <option value="office">Office &amp; Admin</option>
              <option value="it">IT &amp; Software</option>
              <option value="health">Healthcare</option>
            </select>
          </div>

          <div className="col-12 col-md-4 col-lg-2">
            <button
              type="submit"
              disabled={!stateId && !districtId && !village.trim() && !jobType && !category}
              className="btn btn-sm rounded-3 px-3 py-2 fw-semibold w-100 text-nowrap text-white border-0"
              style={{ backgroundColor: '#16A34A' }}
            >
              <i className="bi bi-search me-1" aria-hidden="true" />
              <span>{t('location.showNearbyJobs')}</span>
            </button>
          </div>
        </form>
      </div>
    );
  }

  return (
    <section
      className="gj-section-box p-3 mb-3"
      aria-label={t('location.useMyLocation')}
    >
      {/* One-time GPS location button & consent flow */}
      <GpsLocationPrompt
        onLocationFound={({ coords }) => applyGpsCoordinates(coords)}
      />

      {/* Always-visible State and District dropdown backup */}
      <form
        onSubmit={handleApplyManualArea}
        className="mt-3 pt-2 border-top"
        aria-label={t('location.backupHeading')}
      >
        <p className="fw-bold small mb-2">{t('location.backupHeading')}</p>

        <div className="row g-2 align-items-end">
          <StateDistrictFields
            idPrefix="gj-finder"
            stateId={stateId}
            districtId={districtId}
            onStateChange={(newStateId) => {
              setStateId(newStateId);
              setDistrictId('');
            }}
            onDistrictChange={setDistrictId}
            colClass="col-12 col-md-4"
            labelWeightClass="fw-semibold"
          />

          <div className="col-12 col-md-4">
            <button
              type="submit"
              disabled={!stateId || !districtId}
              className="btn btn-sm rounded-3 px-3 py-2 fw-semibold w-100 text-nowrap text-white border-0"
              style={{ backgroundColor: '#16A34A' }}
            >
              <i className="bi bi-search me-1" aria-hidden="true" />
              <span>{t('location.showNearbyJobs')}</span>
            </button>
          </div>
        </div>
      </form>

      {/* Active distance filter summary and 10 km / 50 km controls */}
      {activeCoords && (
        <div className="bg-white border rounded-3 p-3 mt-3">
          <div className="d-flex flex-wrap align-items-center justify-content-between gap-2 mb-2">
            <div className="fw-bold small d-flex align-items-center gap-2">
              <i className="bi bi-pin-map-fill text-primary" aria-hidden="true" />
              <span>
                {t('location.activeArea', {
                  district: activeDistrictName,
                  state: activeStateName,
                })}
              </span>
            </div>

            <span className="gj-match-badge small py-1 px-2">
              {Number.isFinite(radiusKm)
                ? t('location.withinRadius', { km: formatNumber(radiusKm, language) })
                : t('location.showAllAreas')}
            </span>
          </div>

          <div className="d-flex flex-wrap gap-2 align-items-center">
            {radiusKm !== 10 && (
              <button
                type="button"
                onClick={() => setRadiusKm(10)}
                className="btn btn-outline-primary btn-sm rounded-pill px-3 py-1 fw-semibold text-nowrap"
              >
                <i className="bi bi-arrows-angle-contract me-1" aria-hidden="true" />
                <span>
                  {t('location.showWithin10', { km: formatNumber(10, language) })}
                </span>
              </button>
            )}

            {radiusKm !== 50 && (
              <button
                type="button"
                onClick={() => setRadiusKm(50)}
                className="btn btn-sm rounded-pill px-3 py-1 fw-semibold text-nowrap text-white border-0"
                style={{ backgroundColor: '#16A34A' }}
              >
                <i className="bi bi-arrows-angle-expand me-1" aria-hidden="true" />
                <span>
                  {t('location.widenTo50', { km: formatNumber(50, language) })}
                </span>
              </button>
            )}

            {Number.isFinite(radiusKm) && (
              <button
                type="button"
                onClick={() => setRadiusKm(Infinity)}
                className="btn btn-outline-primary btn-sm rounded-pill px-3 py-1 fw-semibold text-nowrap"
              >
                <i className="bi bi-globe2 me-1" aria-hidden="true" />
                <span>{t('location.showAllAreas')}</span>
              </button>
            )}

            <button
              type="button"
              onClick={toggleSaveArea}
              className={`btn ${isAreaSaved ? 'btn-primary' : 'btn-outline-secondary'} btn-sm rounded-pill px-3 py-1 fw-semibold text-nowrap`}
              aria-pressed={isAreaSaved}
            >
              <i
                className={`bi ${isAreaSaved ? 'bi-bookmark-fill' : 'bi-bookmark'} me-1`}
                aria-hidden="true"
              />
              <span>
                {isAreaSaved
                  ? t('location.savedAreaLabel')
                  : t('location.saveAreaCheckbox')}
              </span>
            </button>

            <button
              type="button"
              onClick={clearLocationFilter}
              className="btn btn-outline-secondary btn-sm rounded-pill px-3 py-1 fw-semibold text-nowrap"
            >
              <i className="bi bi-x-lg me-1" aria-hidden="true" />
              <span>{t('location.clearLocation')}</span>
            </button>
          </div>
        </div>
      )}
    </section>
  );
}

export default LocationFinder;
