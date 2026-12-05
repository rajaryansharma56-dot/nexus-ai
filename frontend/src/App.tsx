
import { BrowserRouter, Routes, Route } from "react-router-dom";

import DashboardLayout from "./layouts/DashboardLayout";
import DashboardPage from "./pages/dashboard/DashboardPage";
import LoginPage from "./pages/auth/LoginPage";
import OrganizationsPage from "./pages/organizations/OrganizationsPage";
import AIAssistantPage from "./pages/assistant/AIAssistantPage";
import ProtectedRoute from "./components/ProtectedRoute";

function PlaceholderPage({ title }: { title: string }) {
  return (
    <div className="rounded-2xl border border-white/10 bg-[#111827] p-8">
      <h1 className="text-2xl font-semibold text-white">{title}</h1>
      <p className="mt-2 text-sm text-slate-400">
        This module is under development.
      </p>
    </div>
  );
}

function App() {
  return (
    <BrowserRouter>
      <Routes>
        {/* Public route */}
        <Route path="/login" element={<LoginPage />} />

        {/* Protected routes */}
        <Route element={<ProtectedRoute />}>
          <Route element={<DashboardLayout />}>
            <Route path="/" element={<DashboardPage />} />

            <Route path="/assistant" element={<AIAssistantPage />} />

            <Route
              path="/organizations"
              element={<OrganizationsPage />}
            />

            <Route
              path="/crm"
              element={<PlaceholderPage title="CRM" />}
            />

            <Route
              path="/workflows"
              element={<PlaceholderPage title="Workflows" />}
            />

            <Route
              path="/documents"
              element={<PlaceholderPage title="Documents" />}
            />
          </Route>
        </Route>
      </Routes>
    </BrowserRouter>
  );
}

export default App;


