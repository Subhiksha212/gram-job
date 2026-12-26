// Shared form validation helpers for Login and Registration pages.

// Mobile number must be exactly 10 digits and start with 6, 7, 8, or 9.
export function isValidMobile(mobile) {
  return /^[6-9]\d{9}$/.test(String(mobile || '').trim());
}

// PIN must be exactly 4 digits.
export function isValidPassword(password) {
  return /^\d{4}$/.test(String(password || '').trim());
}

// Age must be a whole number from 16 to 80.
export function isValidAge(age) {
  const raw = String(age ?? '').trim();
  if (!/^\d+$/.test(raw)) return false;
  const num = Number(raw);
  return num >= 16 && num <= 80;
}

export function getLoginErrors(values) {
  const errors = {};
  if (!isValidMobile(values.mobile)) {
    errors.mobile = 'validation.invalidMobile';
  }
  if (!isValidPassword(values.password)) {
    errors.password = 'validation.invalidPassword';
  }
  return errors;
}

export function getJobSeekerRegisterErrors(values) {
  const errors = {};

  if (!String(values.fullName || '').trim()) {
    errors.fullName = 'validation.requiredName';
  }
  if (!isValidAge(values.age)) {
    errors.age = 'validation.invalidAge';
  }
  if (!String(values.village || '').trim()) {
    errors.village = 'validation.requiredVillage';
  }
  if (!values.stateId) {
    errors.stateId = 'validation.requiredState';
  }
  if (!values.districtId) {
    errors.districtId = 'validation.requiredDistrict';
  }
  if (!isValidMobile(values.mobile)) {
    errors.mobile = 'validation.invalidMobile';
  }
  if (!isValidPassword(values.password)) {
    errors.password = 'validation.invalidPassword';
  }
  if (
    !values.confirmPassword ||
    values.confirmPassword !== values.password
  ) {
    errors.confirmPassword = 'validation.passwordMismatch';
  }
  if (!values.education) {
    errors.education = 'validation.requiredEducation';
  }
  const hasOtherSkill = values.skills.includes('other');
  if (
    values.skills.length === 0 ||
    (hasOtherSkill && !String(values.otherSkill || '').trim())
  ) {
    errors.skills =
      hasOtherSkill && !String(values.otherSkill || '').trim()
        ? 'validation.requiredOtherSkill'
        : 'validation.requiredSkills';
  }
  if (!values.experience) {
    errors.experience = 'validation.requiredExperience';
  }
  const hasOtherPreference = values.jobPreferences.includes('other');
  if (
    values.jobPreferences.length === 0 ||
    (hasOtherPreference && !String(values.otherPreference || '').trim())
  ) {
    errors.jobPreferences =
      hasOtherPreference && !String(values.otherPreference || '').trim()
        ? 'validation.requiredOtherPreference'
        : 'validation.requiredPreferences';
  }
  if (!values.preferredLanguage) {
    errors.preferredLanguage = 'validation.requiredLanguage';
  }
  if (values.byOperator && !String(values.operatorId || '').trim()) {
    errors.operatorId = 'validation.requiredOperatorId';
  }
  if (!values.consent) {
    errors.consent = 'validation.requiredConsent';
  }

  return errors;
}

export function getEmployerRegisterErrors(values) {
  const errors = {};

  if (!String(values.companyName || '').trim()) {
    errors.companyName = 'validation.requiredCompany';
  }
  if (!String(values.contactPerson || '').trim()) {
    errors.contactPerson = 'validation.requiredContactPerson';
  }
  if (!isValidMobile(values.mobile)) {
    errors.mobile = 'validation.invalidMobile';
  }
  if (!isValidPassword(values.password)) {
    errors.password = 'validation.invalidPassword';
  }
  if (
    !values.confirmPassword ||
    values.confirmPassword !== values.password
  ) {
    errors.confirmPassword = 'validation.passwordMismatch';
  }
  if (!String(values.village || '').trim()) {
    errors.village = 'validation.requiredVillage';
  }
  if (!values.stateId) {
    errors.stateId = 'validation.requiredState';
  }
  if (!values.districtId) {
    errors.districtId = 'validation.requiredDistrict';
  }
  if (!values.consent) {
    errors.consent = 'validation.requiredConsent';
  }

  return errors;
}
