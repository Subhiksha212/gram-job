// Shared authentication context for Login, Logout, and protected dashboards.

import { createContext, useContext, useEffect, useState } from 'react';
import { useLocation } from 'react-router-dom';
import {
  clearStoredAuthUser,
  getStoredAuthUser,
  loginWithRole,
} from '../services/authService.js';

const AuthContext = createContext(null);

export const DASHBOARD_ROUTE_BY_ROLE = {
  jobseeker: '/dashboard/job-seeker',
  employer: '/dashboard/employer',
  admin: '/dashboard/admin',
};

export function AuthProvider({ children }) {
  const location = useLocation();
  const [user, setUser] = useState(() => getStoredAuthUser());
  // Tracks an intentional logout so ProtectedRoute sends the user to Home (/)
  // instead of intercepting and redirecting to /login.
  const [justLoggedOut, setJustLoggedOut] = useState(false);

  // Clear the justLoggedOut flag once the user arrives at Home or Login
  useEffect(() => {
    if (justLoggedOut && (location.pathname === '/' || location.pathname.startsWith('/login'))) {
      setJustLoggedOut(false);
    }
  }, [justLoggedOut, location.pathname]);

  const login = async (credentials) => {
    setJustLoggedOut(false);
    const result = await loginWithRole(credentials);
    if (result.ok) {
      setUser(result.user);
    }
    return result;
  };

  const logout = () => {
    clearStoredAuthUser();
    setJustLoggedOut(true);
    setUser(null);
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        isLoggedIn: Boolean(user),
        justLoggedOut,
        login,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used inside AuthProvider');
  }
  return context;
}
