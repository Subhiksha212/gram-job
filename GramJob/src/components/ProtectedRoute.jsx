// Protects dashboard pages so only logged-in users with the matching role can open them.

import { Navigate } from 'react-router-dom';
import { DASHBOARD_ROUTE_BY_ROLE, useAuth } from '../context/AuthContext.jsx';

function ProtectedRoute({ allowedRole, children }) {
  const { user, justLoggedOut } = useAuth();

  // Not logged in (including after logout) -> send to Login page
  if (!user || justLoggedOut) {
    return <Navigate to="/login" replace />;
  }

  // Logged in with a different role -> keep inside their own dashboard
  if (allowedRole && user.role !== allowedRole) {
    const ownDashboard = DASHBOARD_ROUTE_BY_ROLE[user.role] || '/login';
    return <Navigate to={ownDashboard} replace />;
  }

  return children;
}

export default ProtectedRoute;
