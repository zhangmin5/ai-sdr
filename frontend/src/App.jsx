import { BrowserRouter, Routes, Route } from 'react-router-dom';
import { AuthProvider } from './contexts/AuthContext';
import { ProtectedRoute, PublicRoute } from './components/AuthGuard';
import Layout from './components/Layout';
import Login from './pages/Login';
import Register from './pages/Register';
import Dashboard from './pages/Dashboard';
import Leads from './pages/Leads';
import LeadDetail from './pages/LeadDetail';
import Campaigns from './pages/Campaigns';
import Outreach from './pages/Outreach';
import Meetings from './pages/Meetings';
import ABTests from './pages/ABTests';
import Templates from './pages/Templates';
import Automations from './pages/Automations';
import Settings from './pages/Settings';
import LandingPages from './pages/LandingPages';
import Teams from './pages/Teams';
import Webhooks from './pages/Webhooks';

function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          {/* Public routes */}
          <Route path="/login" element={<PublicRoute><Login /></PublicRoute>} />
          <Route path="/register" element={<PublicRoute><Register /></PublicRoute>} />

          {/* Protected routes */}
          <Route path="/" element={<ProtectedRoute><Layout /></ProtectedRoute>}>
            <Route index element={<Dashboard />} />
            <Route path="leads" element={<Leads />} />
            <Route path="leads/:id" element={<LeadDetail />} />
            <Route path="campaigns" element={<Campaigns />} />
            <Route path="outreach" element={<Outreach />} />
            <Route path="meetings" element={<Meetings />} />
            <Route path="ab-tests" element={<ABTests />} />
            <Route path="templates" element={<Templates />} />
            <Route path="automations" element={<Automations />} />
            <Route path="landing-pages" element={<LandingPages />} />
            <Route path="teams" element={<Teams />} />
            <Route path="webhooks" element={<Webhooks />} />
            <Route path="settings" element={<Settings />} />
          </Route>
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  );
}

export default App;
