import { Navigate, Route, Routes } from "react-router-dom";
import Login from "./pages/Login";
import Dashboard from "./pages/Dashboard";
import DashboardLayout from "./layouts/DashboardLayout";
import Tickets from "./pages/Tickets";
import CreateTicket from "./pages/CreateTicket";
import TicketDetail from "./pages/TicketDetail";
import AiAssistant from "./pages/AiAssistant";
import Analytics from "./pages/Analytics";
import Settings from "./pages/Settings";
import Notifications from "./pages/Notifications";
import Assignments from "./pages/Assignments";

/** Safe read of the cached session user (never throws on corrupt data). */
function readStoredUser() {
  try {
    return JSON.parse(sessionStorage.getItem("user") || "{}") || {};
  } catch {
    return {};
  }
}

function ProtectedRoute({ children }) {
  const token = sessionStorage.getItem("access_token");
  return token ? children : <Navigate to="/" replace />;
}

function AdminRoute({ children }) {
  const user = readStoredUser();
  return user.role === "admin" ? children : <Navigate to="/dashboard" replace />;
}

function SupportOrAdminRoute({ children }) {
  const user = readStoredUser();
  return (user.role === "admin" || user.role === "support") ? children : <Navigate to="/dashboard" replace />;
}

function EmployeeOnlyRoute({ children }) {
  const user = readStoredUser();
  return user.role === "employee" ? children : <Navigate to="/dashboard/tickets" replace />;
}

function App() {
  const token = sessionStorage.getItem("access_token");

  return (
    <Routes>
      <Route
        path="/"
        element={token ? <Navigate to="/dashboard" replace /> : <Login />}
      />

      <Route
        path="/dashboard"
        element={
          <ProtectedRoute>
            <DashboardLayout />
          </ProtectedRoute>
        }
      >
        <Route index element={<Dashboard />} />
        <Route path="tickets" element={<Tickets />} />
        <Route path="my-tickets" element={<EmployeeOnlyRoute><Tickets /></EmployeeOnlyRoute>} />
        <Route path="tickets/:id" element={<TicketDetail />} />
        <Route path="create-ticket" element={<CreateTicket />} />
        <Route path="ai-assistant" element={<AiAssistant />} />
        <Route path="analytics" element={<AdminRoute><Analytics /></AdminRoute>} />
        <Route path="settings" element={<Settings />} />
        <Route path="notifications" element={<Notifications />} />
        <Route path="assignments" element={<SupportOrAdminRoute><Assignments /></SupportOrAdminRoute>} />
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

export default App;
