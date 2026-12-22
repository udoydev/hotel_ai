import { useCallback, useEffect, useState } from "react";
import Notice from "../components/Notice";
import api, { errorText, money } from "../services/api";

const ROLES = ["CUSTOMER", "RECEPTIONIST", "MANAGER", "ADMIN"];

export default function Admin() {
  const [users, setUsers] = useState([]);
  const [cats, setCats] = useState([]);
  const [rooms, setRooms] = useState([]);
  const [error, setError] = useState("");
  const [ok, setOk] = useState("");
  const [nu, setNu] = useState({ username: "", email: "", password: "", role: "RECEPTIONIST" });
  const [nc, setNc] = useState({ name: "", base_price: "", capacity: 2, facilities: "" });
  const [nr, setNr] = useState({ number: "", category: "", floor: 1 });

  const load = useCallback(() => {
    api.get("/users/").then((r) => setUsers(r.data)).catch((e) => setError(errorText(e)));
    api.get("/room-categories/").then((r) => setCats(r.data)).catch((e) => setError(errorText(e)));
    api.get("/rooms/").then((r) => setRooms(r.data)).catch((e) => setError(errorText(e)));
  }, []);
  useEffect(() => { load(); }, [load]);

  const run = async (fn, msg, onSuccess) => {
    setError(""); setOk("");
    try { await fn(); setOk(msg); if (onSuccess) onSuccess(); load(); }
    catch (e) { setError(errorText(e)); }
  };

  return (
    <div>
      <h1>Administration</h1>
      <Notice>{error}</Notice><Notice kind="success">{ok}</Notice>

      <section className="panel">
        <h2>Users</h2>
        <div className="table-wrap"><table>
          <thead><tr><th>Username</th><th>Email</th><th>Role</th><th>Active</th></tr></thead>
          <tbody>{users.map((u) => (
            <tr key={u.id}><td>{u.username}</td><td>{u.email}</td>
              <td><select value={u.role} onChange={(e) => run(() => api.patch(`/users/${u.id}/`, { role: e.target.value }), "Role updated.")}>{ROLES.map((r) => <option key={r}>{r}</option>)}</select></td>
              <td><input type="checkbox" checked={u.is_active} onChange={(e) => run(() => api.patch(`/users/${u.id}/`, { is_active: e.target.checked }), "User updated.")} aria-label={`${u.username} active`} /></td></tr>))}
          </tbody>
        </table></div>
        <form className="row wrap" onSubmit={(e) => { e.preventDefault(); run(() => api.post("/users/", nu), "User created.", () => setNu({ username: "", email: "", password: "", role: "RECEPTIONIST" })); }}>
          <input placeholder="Username" value={nu.username} onChange={(e) => setNu({ ...nu, username: e.target.value })} required />
          <input placeholder="Email" type="email" value={nu.email} onChange={(e) => setNu({ ...nu, email: e.target.value })} />
          <input placeholder="Password (8+ chars)" type="password" minLength={8} value={nu.password} onChange={(e) => setNu({ ...nu, password: e.target.value })} required />
          <select value={nu.role} onChange={(e) => setNu({ ...nu, role: e.target.value })}>{ROLES.map((r) => <option key={r}>{r}</option>)}</select>
          <button>Add user</button>
        </form>
      </section>

      <section className="panel">
        <h2>Room categories</h2>
        <ul className="plain">{cats.map((c) => <li key={c.id}><b>{c.name}</b> · {money(c.base_price)} · up to {c.capacity} · {c.facilities.join(", ")}</li>)}</ul>
        <form className="row wrap" onSubmit={(e) => { e.preventDefault(); run(() => api.post("/room-categories/", { ...nc, facilities: nc.facilities.split(",").map((x) => x.trim()).filter(Boolean) }), "Category added.", () => setNc({ name: "", base_price: "", capacity: 2, facilities: "" })); }}>
          <input placeholder="Name" value={nc.name} onChange={(e) => setNc({ ...nc, name: e.target.value })} required />
          <input placeholder="Price / night" type="number" min="0" value={nc.base_price} onChange={(e) => setNc({ ...nc, base_price: e.target.value })} required />
          <input placeholder="Capacity" type="number" min="1" value={nc.capacity} onChange={(e) => setNc({ ...nc, capacity: e.target.value })} required />
          <input placeholder="Facilities: wifi, ac" value={nc.facilities} onChange={(e) => setNc({ ...nc, facilities: e.target.value })} />
          <button>Add category</button>
        </form>
      </section>

      <section className="panel">
        <h2>Rooms ({rooms.length})</h2>
        <div className="table-wrap"><table>
          <thead><tr><th>Room</th><th>Category</th><th>Floor</th><th>Status</th></tr></thead>
          <tbody>{rooms.map((r) => (
            <tr key={r.id}><td>{r.number}</td><td>{r.category_name}</td><td>{r.floor}</td>
              <td><select value={r.status} onChange={(e) => run(() => api.patch(`/rooms/${r.id}/`, { status: e.target.value }), "Room updated.")}><option value="AVAILABLE">In service</option><option value="MAINTENANCE">Under maintenance</option></select></td></tr>))}
          </tbody>
        </table></div>
        <form className="row wrap" onSubmit={(e) => { e.preventDefault(); run(() => api.post("/rooms/", { ...nr, floor: nr.floor === "" ? 1 : Number(nr.floor) }), "Room added.", () => setNr({ number: "", category: "", floor: 1 })); }}>
          <input placeholder="Room number" value={nr.number} onChange={(e) => setNr({ ...nr, number: e.target.value })} required />
          <select value={nr.category} onChange={(e) => setNr({ ...nr, category: e.target.value })} required><option value="">Category…</option>{cats.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}</select>
          <input placeholder="Floor" type="number" min="0" value={nr.floor} onChange={(e) => setNr({ ...nr, floor: e.target.value })} />
          <button>Add room</button>
        </form>
      </section>
    </div>
  );
}
