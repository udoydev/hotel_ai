import { useEffect, useRef, useState } from "react";
import Notice from "../components/Notice";
import api, { errorText, money } from "../services/api";

const iso = (d) => new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
const plusDays = (n) => { const d = new Date(); d.setDate(d.getDate() + n); return iso(d); };

export default function Assistant() {
  const sampleIn = plusDays(1);
  const sampleOut = plusDays(3);
  const [messages, setMessages] = useState([
    { role: "assistant", content: `Hello! Ask me about room availability, prices, check-in times or cancellation. Include dates like ${sampleIn} so I can check the live system.` },
  ]);
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [confirming, setConfirming] = useState(false);
  const [proposal, setProposal] = useState(null);
  const [mode, setMode] = useState("");
  const [error, setError] = useState("");
  const [booked, setBooked] = useState("");
  const end = useRef(null);
  useEffect(() => { end.current?.scrollIntoView({ behavior: "smooth" }); }, [messages, proposal]);

  const send = async (e) => {
    e.preventDefault();
    const msg = text.trim();
    if (!msg) return;
    const history = messages.filter((m) => m.role).slice(-8);
    setMessages((m) => [...m, { role: "user", content: msg }]);
    setText(""); setBusy(true); setError(""); setBooked("");
    try {
      const { data } = await api.post("/ai/chat/", { message: msg, history });
      setMessages((m) => [...m, { role: "assistant", content: data.reply }]);
      setProposal(data.proposal || null);
      setMode(data.mode);
    } catch (err) {
      setError(err.response?.status === 429 ? "You are sending messages too quickly. Wait a moment." : errorText(err));
    } finally { setBusy(false); }
  };

  const confirm = async () => {
    if (!proposal || confirming) return;
    setConfirming(true);
    try {
      const { data } = await api.post("/reservations/", {
        room: proposal.room_id, check_in: proposal.check_in, check_out: proposal.check_out, guests: proposal.guests });
      setBooked(`Booking #${data.id} confirmed for room ${data.room_number}.`);
      setProposal(null);
    } catch (err) { setError(errorText(err)); setProposal(null); }
    finally { setConfirming(false); }
  };

  return (
    <div className="chat">
      <h1>Assistant</h1>
      <p className="muted">Answers about rooms and prices come from the live booking system. Mode: {mode || "ready"}.</p>
      <div className="log" aria-live="polite">
        {messages.map((m, i) => <div key={i} className={`bubble ${m.role}`}>{m.content}</div>)}
        {proposal && (
          <div className="proposal">
            <b>Ready to book?</b>
            <p>Room {proposal.room_number} ({proposal.category}), {proposal.check_in} → {proposal.check_out}, {proposal.guests} guest(s), {money(proposal.total_price)} total.</p>
            <p className="muted">Nothing is booked until you confirm.</p>
            <div className="row"><button disabled={confirming} onClick={confirm}>{confirming ? "Booking…" : "Confirm booking"}</button><button className="ghost" disabled={confirming} onClick={() => setProposal(null)}>Not now</button></div>
          </div>
        )}
        <div ref={end} />
      </div>
      <Notice>{error}</Notice>
      <Notice kind="success">{booked}</Notice>
      <form onSubmit={send} className="composer">
        <input value={text} onChange={(e) => setText(e.target.value)} maxLength={500} placeholder={`Is a deluxe room free from ${sampleIn} to ${sampleOut} for 2 guests?`} aria-label="Message" />
        <button disabled={busy}>{busy ? "…" : "Send"}</button>
      </form>
    </div>
  );
}
