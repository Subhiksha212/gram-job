// Accessible password input with a Show/Hide password icon button.

import { useState } from 'react';
import { useTranslation } from 'react-i18next';

function PasswordInput({
  id,
  label,
  placeholder,
  value,
  onChange,
  onBlur,
  error,
  inputMode,
  maxLength,
  pattern,
}) {
  const { t } = useTranslation();
  const [showPassword, setShowPassword] = useState(false);

  return (
    <div>
      <label htmlFor={id} className="form-label fw-bold">
        {label}
      </label>

      <div className="input-group">
        <input
          id={id}
          type={showPassword ? 'text' : 'password'}
          inputMode={inputMode}
          maxLength={maxLength}
          pattern={pattern}
          className={`form-control gj-input ${error ? 'is-invalid' : ''}`}
          placeholder={placeholder}
          value={value}
          onChange={onChange}
          onBlur={onBlur}
          aria-invalid={Boolean(error)}
          aria-describedby={error ? `${id}-error` : undefined}
        />

        <button
          type="button"
          className="btn btn-outline-secondary gj-btn"
          onClick={() => setShowPassword((prev) => !prev)}
          aria-pressed={showPassword}
        >
          <i
            className={`bi ${showPassword ? 'bi-eye-slash-fill' : 'bi-eye-fill'}`}
            aria-hidden="true"
          />
          <span>
            {showPassword ? t('auth.hidePassword') : t('auth.showPassword')}
          </span>
        </button>
      </div>

      {error && (
        <div id={`${id}-error`} className="text-danger fw-semibold small mt-2" role="alert">
          <i className="bi bi-exclamation-circle-fill me-1" aria-hidden="true" />
          <span>{error}</span>
        </div>
      )}
    </div>
  );
}

export default PasswordInput;
