// Shared location state for Home, Job Listings, and Job Seeker Registration pages.
// Keeps exact GPS coordinates in memory only unless the user chooses to save their area.

import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import { fetchJobsFromApi, getJobs } from '../services/jobService';
import {
  clearSavedArea,
  findNearestDistrict,
  getSavedArea,
  saveUserArea,
  sortAndFilterJobsByLocation,
} from '../services/location.js';
import statesAndDistricts from '../data/locations.js';

const LocationContext = createContext(null);

export function LocationProvider({ children }) {
  const savedArea = getSavedArea();

  const [activeCoords, setActiveCoords] = useState(
    savedArea
      ? { lat: savedArea.district.lat, lng: savedArea.district.lng }
      : null
  );
  const [selectedState, setSelectedState] = useState(
    savedArea ? savedArea.state : null
  );
  const [selectedDistrict, setSelectedDistrict] = useState(
    savedArea ? savedArea.district : null
  );
  const [radiusKm, setRadiusKm] = useState(10); // 10, 50, or Infinity (all jobs)
  const [isAreaSaved, setIsAreaSaved] = useState(Boolean(savedArea));

  const [allJobs, setAllJobs] = useState(() => getJobs());
  const [jobsSource, setJobsSource] = useState('mock');

  const refreshJobs = useCallback(async () => {
    const res = await fetchJobsFromApi();
    if (Array.isArray(res?.jobs) && res.jobs.length > 0) {
      setAllJobs(res.jobs);
      setJobsSource(res.source || 'mock');
    }
  }, []);

  useEffect(() => {
    refreshJobs();
  }, [refreshJobs]);

  const { nearbyJobs } = useMemo(() => {
    if (!activeCoords) {
      return { nearbyJobs: allJobs };
    }
    return sortAndFilterJobsByLocation(allJobs, activeCoords, radiusKm);
  }, [allJobs, activeCoords, radiusKm]);

  // Called when GPS succeeds via GpsLocationPrompt
  const applyGpsCoordinates = (coords) => {
    const nearest = findNearestDistrict(coords.lat, coords.lng);
    setActiveCoords(coords);
    setSelectedState(nearest ? nearest.state : null);
    setSelectedDistrict(nearest ? nearest.district : null);
    setRadiusKm(10);

    // Do not save exact GPS coordinates; only update saved district if opted in
    if (isAreaSaved && nearest) {
      saveUserArea(nearest.state.id, nearest.district.id);
    }

    return nearest;
  };

  // Called when user chooses State & District from the always-available backup dropdown
  const selectManualDistrict = (stateId, districtId, shouldSave = isAreaSaved) => {
    const state = statesAndDistricts.find((item) => item.id === stateId);
    const district = state?.districts.find((item) => item.id === districtId);
    if (!state || !district) return;

    setSelectedState(state);
    setSelectedDistrict(district);
    setActiveCoords({ lat: district.lat, lng: district.lng });
    setRadiusKm(10);

    if (shouldSave) {
      saveUserArea(state.id, district.id);
      setIsAreaSaved(true);
    }
  };

  const toggleSaveArea = () => {
    if (!selectedState || !selectedDistrict) return;
    if (isAreaSaved) {
      clearSavedArea();
      setIsAreaSaved(false);
    } else {
      saveUserArea(selectedState.id, selectedDistrict.id);
      setIsAreaSaved(true);
    }
  };

  const clearLocationFilter = () => {
    setActiveCoords(null);
    setSelectedState(null);
    setSelectedDistrict(null);
    setRadiusKm(10);
    clearSavedArea();
    setIsAreaSaved(false);
  };

  const value = {
    activeCoords,
    selectedState,
    selectedDistrict,
    radiusKm,
    isAreaSaved,
    jobsSource,
    displayedJobs: nearbyJobs,
    totalJobCount: allJobs.length,
    refreshJobs,
    applyGpsCoordinates,
    selectManualDistrict,
    setRadiusKm,
    toggleSaveArea,
    clearLocationFilter,
  };

  return (
    <LocationContext.Provider value={value}>{children}</LocationContext.Provider>
  );
}

export function useLocationSearch() {
  const context = useContext(LocationContext);
  if (!context) {
    throw new Error('useLocationSearch must be used inside LocationProvider');
  }
  return context;
}
