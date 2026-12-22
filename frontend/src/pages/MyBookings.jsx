import { useCallback, useEffect, useState } from "react";
import Notice from "../components/Notice";
import api, { errorText, money } from "../services/api";

export default function MyBookings() {
  const [rows, setRows] = useState([]);
  const [invoice, setInvoice] = useState(null);
  const [error, setError] = useState("");
  const load = useCallback(() => api.get("/reservations/").then((r) => setRows(r.data)).catch((e) => setError(errorText(e))), []);
  useEffect(() => { load(); }, [load]);

  const cancel = async (id) => {
    if (!window.confirm("Cancel this booking?")) return;
    try { await api.post(`/reservations/${id}/cancel/`); setError(""); load(); }
    catch (e) { setError(errorText(e)); }
  };
  const showInvoice = async (id) => {
    try { const { data } = await api.get(`/reservations/${id}/invoice/`); setInvoice(data); setError(""); }
    catch (e) { setInvoice(null); setError(e.response?.status === 404 ? "The invoice is created by the front desk at check-out." : errorText(e)); }
  };

  return (
    <div>
      <h1>My bookings</h1>
      <Notice>{error}</Notice>
      {rows.length === 0 ? <p className="muted">You have no bookings yet. Use “Find rooms” to book one.</p> : (
        <div className="table-wrap"><table>
          <thead><tr><th>#</th><th>Room</th><th>Dates</th><th>Guests</th><th>Total</th><th>Status</th><th></th></tr></thead>
          <tbody>{rows.map((r) => (
            <tr key={r.id}>
              <td>{r.id}</td><td>{r.room_number} · {r.category_name}</td>
              <td>{r.check_in} → {r.check_out} ({r.nights}n)</td><td>{r.guests}</td><td>{money(r.total_price)}</td>
              <td><span className={`tag ${r.status}`}>{r.status.replace("_", " ").toLowerCase()}</span></td>
              <td className="actions">
                {r.status === "CONFIRMED" && <button className="ghost" onClick={() => cancel(r.id)}>Cancel</button>}
                <button className="ghost" onClick={() => showInvoice(r.id)}>Invoice</button>
              </td>
            </tr>))}
          </tbody>
        </table></div>
      )}
      {invoice && (
        <section className="panel invoice">
          <h2>Invoice {invoice.number}</h2>
          <p>Room {invoice.room} · {invoice.check_in} → {invoice.check_out}</p>
          <dl>
            <dt>Room charges</dt><dd>{money(invoice.subtotal)}</dd>
            <dt>Tax</dt><dd>{money(invoice.tax)}</dd>
            <dt>Total</dt><dd><b>{money(invoice.total)}</b></dd>
            <dt>Paid</dt><dd>{money(invoice.balance.paid)}</dd>
            <dt>Due</dt><dd>{money(invoice.balance.due)}</dd>
          </dl>
          <button className="ghost" onClick={() => window.print()}>Print</button>
        </section>
      )}
    </div>
  );
}
