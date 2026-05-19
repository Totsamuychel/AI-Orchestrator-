import { useEffect, useState } from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import { getMe } from "./api/client";
import { ToastProvider } from "./components/Toast";
import Dashboard from "./pages/Dashboard";
import Login from "./pages/Login";
import ServiceDetail from "./pages/ServiceDetail";

export default function App() {
  const [authed, setAuthed] = useState<boolean | null>(null);

  useEffect(() => {
    getMe()
      .then(() => setAuthed(true))
      .catch(() => setAuthed(false));
  }, []);

  if (authed === null) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-bg text-slate-400">
        Loading…
      </div>
    );
  }

  if (!authed) {
    return (
      <ToastProvider>
        <Login onSuccess={() => setAuthed(true)} />
      </ToastProvider>
    );
  }

  return (
    <ToastProvider>
      <Routes>
        <Route
          path="/"
          element={<Dashboard onLogout={() => setAuthed(false)} />}
        />
        <Route path="/service/:id" element={<ServiceDetail />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </ToastProvider>
  );
}
