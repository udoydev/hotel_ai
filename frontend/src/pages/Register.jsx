import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import Notice from "../components/Notice";
import api, { errorText } from "../services/api";

export default function Register() {
  const nav = useNavigate();
  const [f, setF] = useState({ username: "", email: "", first_name: "", last_name: "", phone_number: "", password: "" });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });

  const submit = async (e) => {
    e.preventDefault(); setError(""); setBusy(true);
    try { await api.post("/auth/register/", f); nav("/login"); }
    catch (err) { setError(errorText(err)); }
    finally { setBusy(false); }
  };

  return (
    <div className="auth">
      <h1>Create your account</h1>
      <form onSubmit={submit} className="stack">
        <label>Username<input value={f.username} onChange={set("username")} autoComplete="username" required /></label>
        <label>Email<input type="email" value={f.email} onChange={set("email")} autoComplete="email" required /></label>
        <div className="row">
          <label>First name<input value={f.first_name} onChange={set("first_name")} autoComplete="given-name" /></label>
          <label>Last name<input value={f.last_name} onChange={set("last_name")} autoComplete="family-name" /></label>
        </div>
        <label>Phone<input value={f.phone_number} onChange={set("phone_number")} autoComplete="tel" /></label>
        <label>Password (8+ characters)<input type="password" value={f.password} onChange={set("password")} minLength={8} autoComplete="new-password" required /></label>
        <Notice>{error}</Notice>
        <button disabled={busy}>{busy ? "Creating…" : "Create account"}</button>
      </form>
      <p className="muted">Already registered? <Link to="/login">Sign in</Link></p>
    </div>
  );
}
