// Reusable State/UT and District dropdown pair using src/data/locations.js.

import { useTranslation } from 'react-i18next';
import statesAndDistricts from '../data/locations.js';
import { getLocalizedField } from '../data/jobs.js';

function StateDistrictFields({
  idPrefix = 'gj',
  stateId,
  districtId,
  onStateChange,
  onDistrictChange,
  stateError = '',
  districtError = '',
  colClass = 'col-12 col-md-6',
  labelWeightClass = 'fw-bold',
}) {
  const { t, i18n } = useTranslation();
  const language = i18n.language;

  const selectedStateObj = statesAndDistricts.find((item) => item.id === stateId);
  const availableDistricts = selectedStateObj ? selectedStateObj.districts : [];

  return (
    <>
      <div className={colClass}>
        <label
          htmlFor={`${idPrefix}-state-select`}
          className={`form-label ${labelWeightClass}`}
        >
          {t('location.stateLabel')}
        </label>
        <select
          id={`${idPrefix}-state-select`}
          className={`form-select gj-select ${stateError ? 'is-invalid' : ''}`}
          value={stateId}
          onChange={(event) => onStateChange(event.target.value)}
          aria-invalid={Boolean(stateError)}
        >
          <option value="">{t('location.statePlaceholder')}</option>
          {statesAndDistricts.map((stateItem) => (
            <option key={stateItem.id} value={stateItem.id}>
              {getLocalizedField(stateItem.name, language)}
            </option>
          ))}
        </select>
        {stateError && (
          <div className="text-danger fw-semibold small mt-2" role="alert">
            <i className="bi bi-exclamation-circle-fill me-1" aria-hidden="true" />
            <span>{stateError}</span>
          </div>
        )}
      </div>

      <div className={colClass}>
        <label
          htmlFor={`${idPrefix}-district-select`}
          className={`form-label ${labelWeightClass}`}
        >
          {t('location.districtLabel')}
        </label>
        <select
          id={`${idPrefix}-district-select`}
          className={`form-select gj-select ${districtError ? 'is-invalid' : ''}`}
          value={districtId}
          onChange={(event) => onDistrictChange(event.target.value)}
          disabled={!stateId}
          aria-invalid={Boolean(districtError)}
        >
          <option value="">{t('location.districtPlaceholder')}</option>
          {availableDistricts.map((distItem) => (
            <option key={distItem.id} value={distItem.id}>
              {getLocalizedField(distItem.name, language)}
            </option>
          ))}
        </select>
        {districtError && (
          <div className="text-danger fw-semibold small mt-2" role="alert">
            <i className="bi bi-exclamation-circle-fill me-1" aria-hidden="true" />
            <span>{districtError}</span>
          </div>
        )}
      </div>
    </>
  );
}

export default StateDistrictFields;
