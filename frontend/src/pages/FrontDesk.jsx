import { useCallback, useEffect, useState } from "react";
import Notice from "../components/Notice";
import { useAuth } from "../context/AuthContext";
import api, { errorText, money } from "../services/api";

export default function FrontDesk() {
  const { user } = useAuth();
  const canAct = ["ADMIN", "RECEPTIONIST"].includes(user.role);
  const [rows, setRows] = useState([]);
  const [status, setStatus] = useState("");
  const [sel, setSel] = useState(null);
  const [invoice, setInvoice] = useState(null);
  const [amount, setAmount] = useState("");
  const [method, setMethod] = useState("CASH");
  const [reference, setReference] = useState("");
  const [error, setError] = useState("");
  const [ok, setOk] = useState("");
  const [busy, setBusy] = useState(false);

  const load = useCallback(() =>
    api.get("/reservations/", { params: status ? { status } : {} }).then((r) => setRows(r.data)).catch((e) => setError(errorText(e))), [status]);
  useEffect(() => { load(); }, [load]);

  const act = async (id, path, msg) => {
    setError(""); setOk(""); setBusy(true);
    try { await api.post(`/reservations/${id}/${path}/`); setOk(msg); load(); if (sel === id) openInvoice(id, { keepOk: true }); }
    catch (e) { setError(errorText(e)); }
    finally { setBusy(false); }
  };
  const openInvoice = async (id, { keepOk = false } = {}) => {
    if (sel !== id) { setAmount(""); setReference(""); setMethod("CASH"); }
    setSel(id); setError(""); if (!keepOk) setOk("");
    try { const { data } = await api.get(`/reservations/${id}/invoice/`); setInvoice(data); }
    catch (e) { setInvoice(null); if (e.response?.status !== 404) setError(errorText(e)); }
  };
  const makeInvoice = async () => {
    setError(""); setOk(""); setBusy(true);
    try { const { data } = await api.post(`/reservations/${sel}/invoice/`); setInvoice(data); setOk("Invoice generated."); }
    catch (e) { setError(errorText(e)); }
    finally { setBusy(false); }
  };
  const pay = async (e) => {
    e.preventDefault(); setError(""); setOk(""); setBusy(true);
    try {
      await api.post("/payments/", { reservation: sel, amount, method, reference: method === "CASH" ? "" : reference });
      setAmount(""); setReference(""); setOk("Payment recorded.");
      await openInvoice(sel, { keepOk: true });
    }
    catch (err) { setError(errorText(err)); }
    finally { setBusy(false); }
  };

  return (
    <div>
      <h1>Front desk</h1>
      {!canAct && <Notice kind="warn">Managers can view reservations. Check-in, payments and invoices are done by reception.</Notice>}
      <label className="inline">Show
        <select value={status} onChange={(e) => setStatus(e.target.value)}>
          <option value="">All reservations</option><option value="CONFIRMED">Confirmed</option>
          <option value="CHECKED_IN">Checked in</option><option value="CHECKED_OUT">Checked out</option><option value="CANCELLED">Cancelled</option>
        </select>
      </label>
      <Notice>{error}</Notice><Notice kind="success">{ok}</Notice>
      <div className="table-wrap"><table>
        <thead><tr><th>#</th><th>Guest</th><th>Room</th><th>Dates</th><th>Total</th><th>Status</th><th></th></tr></thead>
        <tbody>{rows.map((r) => (
          <tr key={r.id} className={sel === r.id ? "selected" : ""}>
            <td>{r.id}</td><td>{r.customer_name}</td><td>{r.room_number}</td><td>{r.check_in} → {r.check_out}</td>
            <td>{money(r.total_price)}</td><td><span className={`tag ${r.status}`}>{r.status.replace("_", " ").toLowerCase()}</span></td>
            <td className="actions">
              {canAct && r.status === "CONFIRMED" && <button className="ghost" disabled={busy} onClick={() => act(r.id, "check-in", "Guest checked in.")}>Check in</button>}
              {canAct && r.status === "CHECKED_IN" && <button className="ghost" disabled={busy} onClick={() => act(r.id, "check-out", "Guest checked out.")}>Check out</button>}
              {r.status === "CONFIRMED" && <button className="ghost" disabled={busy} onClick={() => act(r.id, "cancel", "Reservation cancelled.")}>Cancel</button>}
              <button className="ghost" onClick={() => openInvoice(r.id)}>Billing</button>
            </td>
          </tr>))}
        </tbody>
      </table></div>

      {sel && (
        <section className="panel">
          <h2>Billing for reservation #{sel}</h2>
          {invoice ? (
            <>
              <p>Invoice {invoice.number}: room {money(invoice.subtotal)} + tax {money(invoice.tax)} = <b>{money(invoice.total)}</b></p>
              <p>Paid {money(invoice.balance.paid)} · Due {money(invoice.balance.due)} · <span className={`tag ${invoice.balance.payment_status}`}>{invoice.balance.payment_status.toLowerCase()}</span></p>
              {canAct && Number(invoice.balance.due) > 0 && (
                <form className="row" onSubmit={pay}>
                  <input type="number" step="0.01" min="0.01" value={amount} onChange={(e) => setAmount(e.target.value)} placeholder="Amount" required aria-label="Amount" />
                  <select value={method} onChange={(e) => setMethod(e.target.value)} aria-label="Method">
                    <option value="CASH">Cash</option><option value="BKASH">bKash</option><option value="NAGAD">Nagad</option>
                    <option value="ROCKET">Rocket</option><option value="BANK">Bank transfer</option>
                    <option value="CARD">Card (POS slip)</option><option value="MOBILE">Other mobile banking</option>
                  </select>
                  {method !== "CASH" && (
                    <input value={reference} onChange={(e) => setReference(e.target.value)} minLength={4} placeholder={method === "CARD" ? "Slip number (not card number)" : "Transaction ID"} required aria-label="Transaction reference" />
                  )}
                  <button disabled={busy}>{busy ? "Saving…" : "Record payment"}</button>
                </form>
              )}
              <p className="muted">Payments are recorded manually from the guest's receipt or transaction ID. No real gateway is connected and no card numbers are stored.</p>
            </>
          ) : (
            <>{canAct ? <button disabled={busy} onClick={makeInvoice}>{busy ? "Generating…" : "Generate invoice"}</button> : <p className="muted">No invoice yet.</p>}</>
          )}
        </section>
      )}
    </div>
  );
}
