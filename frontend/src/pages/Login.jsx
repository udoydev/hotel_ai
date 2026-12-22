import { useState } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import Notice from "../components/Notice";
import { useAuth } from "../context/AuthContext";

export default function Login() {
  const { user, login } = useAuth();
  const nav = useNavigate();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  if (user) return <Navigate to="/" replace />;

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true); setError("");
    try { await login(username, password); nav("/"); }
    catch (err) { setError(err.response?.status === 401 ? "Username or password is incorrect." : "Cannot reach the server. Is the backend running?"); }
    finally { setBusy(false); }
  };

  return (
    <div className="auth">
      <h1>HotelAI</h1>
      <p className="muted">Sign in to book rooms or manage the hotel.</p>
      <form onSubmit={submit} className="stack">
        <label>Username<input value={username} onChange={(e) => setUsername(e.target.value)} autoComplete="username" required /></label>
        <label>Password<input type="password" value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="current-password" required /></label>
        <Notice>{error}</Notice>
        <button disabled={busy}>{busy ? "Signing in…" : "Sign in"}</button>
      </form>
      <p className="muted">New guest? <Link to="/register">Create an account</Link></p>
    </div>
  );
}
