import { useEffect, useState } from "react";
import Notice from "../components/Notice";
import { useAuth } from "../context/AuthContext";
import api, { errorText, money } from "../services/api";

const iso = (d) => new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
const plusDays = (n) => { const d = new Date(); d.setDate(d.getDate() + n); return iso(d); };

export default function Rooms() {
  const { isStaff } = useAuth();
  const [form, setForm] = useState({ check_in: plusDays(1), check_out: plusDays(3), guests: 2, budget: "", room_type: "", facilities: "" });
  const [categories, setCategories] = useState([]);
  const [customers, setCustomers] = useState([]);
  const [customer, setCustomer] = useState("");
  const [results, setResults] = useState(null);
  const [searched, setSearched] = useState(null);
  const [bookingId, setBookingId] = useState(null);
  const [error, setError] = useState("");
  const [done, setDone] = useState("");
  const [busy, setBusy] = useState(false);
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  useEffect(() => { api.get("/room-categories/").then((r) => setCategories(r.data)).catch((e) => setError(errorText(e))); }, []);
  useEffect(() => { if (isStaff) api.get("/customers/").then((r) => setCustomers(r.data)).catch((e) => setError(errorText(e))); }, [isStaff]);

  const runSearch = async (params, { keepDone = false } = {}) => {
    setError(""); if (!keepDone) setDone(""); setBusy(true);
    try {
      const { data } = await api.post("/ai/recommend/", params);
      setResults(data.results);
      setSearched({ check_in: params.check_in, check_out: params.check_out, guests: Number(params.guests) });
    } catch (err) { setError(errorText(err)); setResults(null); setSearched(null); }
    finally { setBusy(false); }
  };

  const search = (e) => {
    e.preventDefault();
    runSearch({ ...form, facilities: form.facilities });
  };

  const book = async (room) => {
    setError(""); setDone("");
    if (isStaff && !customer) { setError("Choose the customer you are booking for."); return; }
    const dates = searched || { check_in: form.check_in, check_out: form.check_out, guests: Number(form.guests) };
    setBookingId(room.room_id);
    try {
      const body = { room: room.room_id, check_in: dates.check_in, check_out: dates.check_out, guests: dates.guests };
      if (isStaff) body.customer = Number(customer);
      const { data } = await api.post("/reservations/", body);
      setDone(`Booking #${data.id} confirmed: room ${data.room_number}, ${data.check_in} to ${data.check_out}, ${money(data.total_price)}.`);
      await runSearch({ ...form, ...dates, facilities: form.facilities }, { keepDone: true });
    } catch (err) { setError(errorText(err)); }
    finally { setBookingId(null); }
  };

  return (
    <div>
      <h1>Find a room</h1>
      <form className="panel grid" onSubmit={search}>
        <label>Check-in<input type="date" value={form.check_in} onChange={set("check_in")} required /></label>
        <label>Check-out<input type="date" value={form.check_out} onChange={set("check_out")} required /></label>
        <label>Guests<input type="number" min="1" max="10" value={form.guests} onChange={set("guests")} required /></label>
        <label>Budget per night (৳)<input type="number" min="1" value={form.budget} onChange={set("budget")} placeholder="Optional" /></label>
        <label>Room type
          <select value={form.room_type} onChange={set("room_type")}>
            <option value="">Any</option>
            {categories.map((c) => <option key={c.id}>{c.name}</option>)}
          </select>
        </label>
        <label>Facilities<input value={form.facilities} onChange={set("facilities")} placeholder="wifi, ac, balcony" /></label>
        {isStaff && (
          <label>Book for customer
            <select value={customer} onChange={(e) => setCustomer(e.target.value)}>
              <option value="">Select…</option>
              {customers.map((c) => <option key={c.id} value={c.id}>{c.username}{c.name ? ` (${c.name})` : ""}</option>)}
            </select>
          </label>
        )}
        <button disabled={busy}>{busy ? "Searching…" : "Show best matches"}</button>
      </form>

      <Notice>{error}</Notice>
      <Notice kind="success">{done}</Notice>

      {results && results.length === 0 && <p className="muted">No rooms are free for those dates and guest count. Try other dates.</p>}
      <div className="cards">
        {results?.map((r) => (
          <article key={r.room_id} className="card">
            <header>
              <h2>{r.category}</h2>
              <span className="price">{money(r.price_per_night)}<small> / night</small></span>
            </header>
            <p className="muted">Up to {r.capacity} guests · {r.rooms_available_in_category} free · {r.facilities.join(", ")}</p>
            <div className="score" title="Match score. Weights are design assumptions, not tuned values.">
              <div className="bar"><span style={{ width: `${r.score}%` }} /></div>
              <b>{r.score}</b><small>/100 match</small>
            </div>
            {r.reasons.length > 0 && <ul className="reasons">{r.reasons.map((x) => <li key={x}>{x}</li>)}</ul>}
            <button disabled={bookingId !== null} onClick={() => book(r)}>
              {bookingId === r.room_id ? "Booking…" : `Book room ${r.room_number}`}
            </button>
          </article>
        ))}
      </div>
    </div>
  );
}
