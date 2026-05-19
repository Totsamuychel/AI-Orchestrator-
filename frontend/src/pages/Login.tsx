import { useState } from "react";
import { login } from "../api/client";

export default function Login({ onSuccess }: { onSuccess: () => void }) {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      await login(username, password);
      onSuccess();
    } catch {
      setError("Invalid username or password");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-bg px-4">
      <form
        onSubmit={submit}
        className="w-full max-w-sm animate-fade-in rounded-2xl border border-border bg-card p-8"
      >
        <h1 className="mb-1 text-2xl font-bold text-slate-100">
          OrchestratorHub
        </h1>
        <p className="mb-6 text-sm text-slate-400">
          Sign in to manage your services
        </p>

        <label className="mb-1 block text-xs text-slate-400">Username</label>
        <input
          className="mb-4 w-full rounded-lg border border-border bg-bg px-3 py-2 text-sm text-slate-100 outline-none focus:border-sky-500"
          value={username}
          onChange={(e) => setUsername(e.target.value)}
          autoFocus
        />

        <label className="mb-1 block text-xs text-slate-400">Password</label>
        <input
          type="password"
          className="mb-4 w-full rounded-lg border border-border bg-bg px-3 py-2 text-sm text-slate-100 outline-none focus:border-sky-500"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
        />

        {error && (
          <p className="mb-4 text-sm text-red-400">{error}</p>
        )}

        <button
          type="submit"
          disabled={busy}
          className="w-full rounded-lg bg-sky-600 py-2 text-sm font-medium text-white hover:bg-sky-500 disabled:opacity-50"
        >
          {busy ? "Signing in…" : "Sign in"}
        </button>
      </form>
    </div>
  );
}
