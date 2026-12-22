import { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import Notice from "../components/Notice";
import { useAuth } from "../context/AuthContext";
import api, { errorText, money } from "../services/api";

const Stat = ({ label, value }) => (<div className="stat"><span>{label}</span><b>{value}</b></div>);

export default function Dashboard() {
  const { user } = useAuth();
  const canSeeAI = ["ADMIN", "MANAGER"].includes(user.role);
  const [d, setD] = useState(null);
  const [fc, setFc] = useState(null);
  const [metrics, setMetrics] = useState(null);
  const [sent, setSent] = useState(null);
  const [error, setError] = useState("");
  const [aiNote, setAiNote] = useState("");

  useEffect(() => {
    api.get("/analytics/dashboard/").then((r) => setD(r.data)).catch((e) => setError(errorText(e)));
    if (!canSeeAI) return;
    api.get("/ai/revenue/forecast/?days=14").then((r) => setFc(r.data)).catch((e) => setAiNote(errorText(e)));
    api.get("/ai/revenue/metrics/").then((r) => setMetrics(r.data)).catch(() => {});
    api.get("/ai/sentiment/summary/").then((r) => setSent(r.data)).catch(() => {});
  }, [canSeeAI]);

  if (error) return <Notice>{error}</Notice>;
  if (!d) return <p className="muted">Loading…</p>;
  const sentData = sent ? ["POSITIVE", "NEUTRAL", "NEGATIVE"].map((k) => ({ name: k.toLowerCase(), percent: sent.percentages[k] })) : [];

  return (
    <div>
      <h1>Hotel overview <small className="muted">{d.date}</small></h1>
      <div className="stats">
        <Stat label="Occupied tonight" value={`${d.rooms_occupied_today} / ${d.rooms_in_service}`} />
        <Stat label="Occupancy" value={`${Math.round(d.occupancy_rate_today * 100)}%`} />
        <Stat label="Arrivals today" value={d.arrivals_today} />
        <Stat label="Departures today" value={d.departures_today} />
        <Stat label="Payments, last 30 days" value={money(d.revenue_recorded_last_30_days)} />
      </div>

      {canSeeAI && (
        <>
          <section className="panel">
            <h2>Revenue forecast</h2>
            {fc ? (
              <>
                {fc.data_source !== "real" && <Notice kind="warn">This forecast was trained on synthetic data. It demonstrates the pipeline and is not a real prediction.</Notice>}
                <p className="muted">Model: {fc.model.replaceAll("_", " ")} · history ends {fc.history_ends} · {fc.disclaimer}</p>
                <div className="chart"><ResponsiveContainer width="100%" height={260}>
                  <LineChart data={fc.forecast}>
                    <CartesianGrid strokeDasharray="3 3" stroke="var(--line)" />
                    <XAxis dataKey="date" tickFormatter={(v) => v.slice(5)} /><YAxis width={64} />
                    <Tooltip formatter={(v) => Number(v).toLocaleString()} />
                    <Line type="monotone" dataKey="predicted_revenue" stroke="var(--sea)" strokeWidth={2} dot={false} />
                  </LineChart>
                </ResponsiveContainer></div>
              </>
            ) : <p className="muted">{aiNote || "Loading…"}</p>}
            {metrics?.test_results && (
              <div className="table-wrap"><table>
                <caption>Held-out test results ({metrics.split}; data: {metrics.data_source})</caption>
                <thead><tr><th>Model</th><th>MAE</th><th>RMSE</th><th>R²</th></tr></thead>
                <tbody>{Object.entries(metrics.test_results).map(([k, v]) => (
                  <tr key={k}><td>{k.replaceAll("_", " ")}{k === metrics.selected_model ? " (selected)" : ""}</td><td>{v.MAE}</td><td>{v.RMSE}</td><td>{v.R2}</td></tr>))}
                </tbody>
              </table></div>
            )}
          </section>

          <section className="panel">
            <h2>Guest review sentiment</h2>
            {sent && sent.total_classified > 0 ? (
              <>
                {sent.model_metrics?.data_source !== "real" && <Notice kind="warn">The sentiment model was trained on synthetic text, so its scores are not real-world performance.</Notice>}
                <div className="chart"><ResponsiveContainer width="100%" height={200}>
                  <BarChart data={sentData}><CartesianGrid strokeDasharray="3 3" stroke="var(--line)" /><XAxis dataKey="name" /><YAxis unit="%" width={48} />
                    <Tooltip /><Bar dataKey="percent" fill="var(--sea)" /></BarChart>
                </ResponsiveContainer></div>
                {sent.common_complaint_terms.length > 0 && (
                  <p>Frequent terms in negative reviews: {sent.common_complaint_terms.map((t) => `${t.term} (${t.count})`).join(", ")}</p>
                )}
              </>
            ) : <p className="muted">No analysed reviews yet.</p>}
          </section>
        </>
      )}
    </div>
  );
}
