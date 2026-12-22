import { useCallback, useEffect, useState } from "react";
import Notice from "../components/Notice";
import api, { errorText } from "../services/api";

export default function Reviews() {
  const [rows, setRows] = useState([]);
  const [rating, setRating] = useState(5);
  const [text, setText] = useState("");
  const [error, setError] = useState("");
  const [ok, setOk] = useState("");
  const [busy, setBusy] = useState(false);
  const load = useCallback(() => api.get("/reviews/").then((r) => setRows(r.data)).catch((e) => setError(errorText(e))), []);
  useEffect(() => { load(); }, [load]);

  const submit = async (e) => {
    e.preventDefault(); setError(""); setOk(""); setBusy(true);
    try { await api.post("/reviews/", { rating, text }); setText(""); setOk("Thank you. Your review was saved."); load(); }
    catch (err) { setError(errorText(err)); }
    finally { setBusy(false); }
  };

  return (
    <div>
      <h1>Reviews</h1>
      <form className="panel stack" onSubmit={submit}>
        <label>Rating
          <select value={rating} onChange={(e) => setRating(Number(e.target.value))}>
            {[5, 4, 3, 2, 1].map((n) => <option key={n} value={n}>{n} / 5</option>)}
          </select>
        </label>
        <label>Your review<textarea rows="4" maxLength={2000} value={text} onChange={(e) => setText(e.target.value)} required /></label>
        <Notice>{error}</Notice><Notice kind="success">{ok}</Notice>
        <button disabled={busy}>{busy ? "Submitting…" : "Submit review"}</button>
      </form>
      <h2>Your previous reviews</h2>
      {rows.length === 0 && <p className="muted">No reviews yet.</p>}
      {rows.map((r) => (
        <article key={r.id} className="card slim">
          <p>{r.text}</p>
          <small className="muted">{r.rating}/5 · {new Date(r.created_at).toLocaleDateString()} · analysed as <b>{r.sentiment === "UNCLASSIFIED" ? "not analysed" : r.sentiment.toLowerCase()}</b></small>
        </article>
      ))}
    </div>
  );
}
