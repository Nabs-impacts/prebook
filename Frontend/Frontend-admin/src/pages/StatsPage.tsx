import { useCallback, useEffect, useState } from "react";
import { ApiError } from "../api/client";
import {
  exportStatsCsv,
  fetchStatsEbooks,
  fetchStatsFunnel,
  fetchStatsOverview,
  fetchStatsPages,
  fetchStatsPayments,
  fetchStatsReferrers,
  fetchStatsTimeseries,
} from "../api/endpoints";
import { useAuth } from "../context/AuthContext";
import { formatPercent, formatPrice } from "../lib/format";
import type {
  StatsEbooks,
  StatsFunnel,
  StatsGranularity,
  StatsMetric,
  StatsOverview,
  StatsPages,
  StatsPayments,
  StatsReferrers,
  StatsTimeseries,
} from "../types/api";

export function StatsPage() {
  const { user } = useAuth();
  const [fromDate, setFromDate] = useState("");
  const [toDate, setToDate] = useState("");
  const [metric, setMetric] = useState<StatsMetric>("revenue");
  const [granularity, setGranularity] = useState<StatsGranularity>("day");

  const [overview, setOverview] = useState<StatsOverview | null>(null);
  const [timeseries, setTimeseries] = useState<StatsTimeseries | null>(null);
  const [ebooks, setEbooks] = useState<StatsEbooks | null>(null);
  const [pages, setPages] = useState<StatsPages | null>(null);
  const [referrers, setReferrers] = useState<StatsReferrers | null>(null);
  const [payments, setPayments] = useState<StatsPayments | null>(null);
  const [funnel, setFunnel] = useState<StatsFunnel | null>(null);

  const [loading, setLoading] = useState(true);
  const [exporting, setExporting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadAll = useCallback(
    async (signal?: AbortSignal) => {
      setLoading(true);
      setError(null);
      const from = fromDate || undefined;
      const to = toDate || undefined;

      try {
        const [ov, ts, eb, pg, rf, pm, fn] = await Promise.all([
          fetchStatsOverview(from, to, signal),
          fetchStatsTimeseries(metric, granularity, from, to, signal),
          fetchStatsEbooks(from, to, signal),
          fetchStatsPages(from, to, 10, signal),
          fetchStatsReferrers(from, to, 10, signal),
          fetchStatsPayments(from, to, signal),
          fetchStatsFunnel(from, to, signal),
        ]);
        setOverview(ov);
        setTimeseries(ts);
        setEbooks(eb);
        setPages(pg);
        setReferrers(rf);
        setPayments(pm);
        setFunnel(fn);
      } catch (err) {
        if (err instanceof DOMException && err.name === "AbortError") {
          return;
        }
        if (err instanceof ApiError) {
          setError(err.message);
        } else {
          setError("Impossible de charger les statistiques.");
        }
      } finally {
        setLoading(false);
      }
    },
    [fromDate, toDate, metric, granularity],
  );

  useEffect(() => {
    const controller = new AbortController();
    void loadAll(controller.signal);
    return () => controller.abort();
  }, [loadAll]);

  async function handleExportCsv() {
    setExporting(true);
    setError(null);
    try {
      const { blob, filename } = await exportStatsCsv(
        fromDate || undefined,
        toDate || undefined,
      );
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = filename;
      document.body.appendChild(anchor);
      anchor.click();
      anchor.remove();
      URL.revokeObjectURL(url);
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.message);
      } else {
        setError("Export CSV impossible.");
      }
    } finally {
      setExporting(false);
    }
  }

  return (
    <div className="stack">
      <div className="page-header">
        <div>
          <h1 className="page-title">Statistiques</h1>
          {overview && (
            <div className="muted">
              Période : {overview.from} au {overview.to}
            </div>
          )}
        </div>

        <div className="row">
          <input
            type="date"
            className="input"
            style={{ width: "auto" }}
            value={fromDate}
            onChange={(e) => setFromDate(e.target.value)}
            aria-label="Date de début"
          />
          <input
            type="date"
            className="input"
            style={{ width: "auto" }}
            value={toDate}
            onChange={(e) => setToDate(e.target.value)}
            aria-label="Date de fin"
          />
          <button
            type="button"
            className="btn"
            onClick={() => void loadAll()}
            disabled={loading}
          >
            Actualiser
          </button>
          {user?.role === "super_admin" && (
            <button
              type="button"
              className="btn btn-primary"
              onClick={() => void handleExportCsv()}
              disabled={exporting}
            >
              {exporting ? "Export..." : "Exporter CSV"}
            </button>
          )}
        </div>
      </div>

      {error && <div className="alert alert-error">{error}</div>}

      {overview && (
        <section className="kpi-grid">
          <div className="kpi-card">
            <div className="kpi-label">Chiffre d'affaires</div>
            <div className="kpi-value">{formatPrice(overview.revenue)}</div>
            <div className="muted">
              Précédent : {formatPrice(overview.previous.revenue)}
            </div>
          </div>
          <div className="kpi-card">
            <div className="kpi-label">Commandes payées</div>
            <div className="kpi-value">{overview.orders_paid}</div>
            <div className="muted">
              Précédent : {overview.previous.orders_paid}
            </div>
          </div>
          <div className="kpi-card">
            <div className="kpi-label">Panier moyen</div>
            <div className="kpi-value">
              {formatPrice(Math.round(overview.average_order_value))}
            </div>
          </div>
          <div className="kpi-card">
            <div className="kpi-label">Pages vues</div>
            <div className="kpi-value">{overview.page_views}</div>
            <div className="muted">
              Visiteurs uniques : {overview.unique_visitors}
            </div>
          </div>
          <div className="kpi-card">
            <div className="kpi-label">Conversion</div>
            <div className="kpi-value">
              {formatPercent(overview.conversion_rate)}
            </div>
          </div>
        </section>
      )}

      {funnel && (
        <section className="card">
          <h2 style={{ marginTop: 0 }}>Entonnoir de conversion</h2>
          <div className="kpi-grid">
            <div className="kpi-card">
              <div className="kpi-label">Pages vues totales</div>
              <div className="kpi-value">{funnel.page_views}</div>
            </div>
            <div className="kpi-card">
              <div className="kpi-label">Vues pages ebook</div>
              <div className="kpi-value">{funnel.ebook_page_views}</div>
            </div>
            <div className="kpi-card">
              <div className="kpi-label">Commandes créées</div>
              <div className="kpi-value">{funnel.orders_created}</div>
            </div>
            <div className="kpi-card">
              <div className="kpi-label">Commandes payées</div>
              <div className="kpi-value">{funnel.orders_paid}</div>
            </div>
          </div>
        </section>
      )}

      <section className="card">
        <div className="page-header" style={{ marginBottom: 12 }}>
          <h2 style={{ margin: 0 }}>Série temporelle</h2>
          <div className="row">
            <select
              className="select"
              style={{ width: "auto" }}
              value={metric}
              onChange={(e) => setMetric(e.target.value as StatsMetric)}
            >
              <option value="revenue">Revenu</option>
              <option value="orders">Commandes</option>
              <option value="visits">Visites</option>
              <option value="visitors">Visiteurs</option>
            </select>
            <select
              className="select"
              style={{ width: "auto" }}
              value={granularity}
              onChange={(e) =>
                setGranularity(e.target.value as StatsGranularity)
              }
            >
              <option value="day">Jour</option>
              <option value="week">Semaine</option>
              <option value="month">Mois</option>
            </select>
          </div>
        </div>

        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Période</th>
                <th>Valeur</th>
              </tr>
            </thead>
            <tbody>
              {timeseries?.points.map((point) => (
                <tr key={point.period}>
                  <td>{point.period}</td>
                  <td>
                    {metric === "revenue"
                      ? formatPrice(point.value)
                      : point.value}
                  </td>
                </tr>
              ))}
              {timeseries && timeseries.points.length === 0 && (
                <tr>
                  <td colSpan={2} className="muted">
                    Aucune donnée sur cette période.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </section>

      <div className="grid-2">
        <section className="card">
          <h2 style={{ marginTop: 0 }}>Ventes par ebook</h2>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Ebook</th>
                  <th>Payées</th>
                  <th>Brut</th>
                  <th>Net</th>
                </tr>
              </thead>
              <tbody>
                {ebooks?.items.map((item) => (
                  <tr key={item.ebook_id}>
                    <td>{item.title}</td>
                    <td>{item.orders_paid}</td>
                    <td>{formatPrice(item.revenue)}</td>
                    <td>{formatPrice(item.net_revenue)}</td>
                  </tr>
                ))}
                {ebooks && ebooks.items.length === 0 && (
                  <tr>
                    <td colSpan={4} className="muted">
                      Aucune vente sur cette période.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </section>

        <section className="card">
          <div className="page-header" style={{ marginBottom: 8 }}>
            <h2 style={{ margin: 0 }}>Paiements</h2>
            {payments && (
              <span className="muted">
                Frais totaux : {formatPrice(payments.total_fees)}
              </span>
            )}
          </div>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Méthode</th>
                  <th>Total</th>
                  <th>Succès</th>
                  <th>Frais</th>
                </tr>
              </thead>
              <tbody>
                {payments?.items.map((item) => (
                  <tr key={item.payment_method}>
                    <td>{item.payment_method}</td>
                    <td>{item.total_orders}</td>
                    <td>{formatPercent(item.success_rate)}</td>
                    <td>{formatPrice(item.fees)}</td>
                  </tr>
                ))}
                {payments && payments.items.length === 0 && (
                  <tr>
                    <td colSpan={4} className="muted">
                      Aucune donnée de paiement.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </section>
      </div>

      <div className="grid-2">
        <section className="card">
          <h2 style={{ marginTop: 0 }}>Pages les plus vues</h2>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Chemin</th>
                  <th>Vues</th>
                </tr>
              </thead>
              <tbody>
                {pages?.items.map((item) => (
                  <tr key={item.path}>
                    <td>
                      <code>{item.path}</code>
                    </td>
                    <td>{item.page_views}</td>
                  </tr>
                ))}
                {pages && pages.items.length === 0 && (
                  <tr>
                    <td colSpan={2} className="muted">
                      Aucune visite enregistrée.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </section>

        <section className="card">
          <h2 style={{ marginTop: 0 }}>Sources (Referrers)</h2>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Domaine</th>
                  <th>Vues</th>
                </tr>
              </thead>
              <tbody>
                {referrers?.items.map((item) => (
                  <tr key={item.referrer}>
                    <td>{item.referrer}</td>
                    <td>{item.page_views}</td>
                  </tr>
                ))}
                {referrers && referrers.items.length === 0 && (
                  <tr>
                    <td colSpan={2} className="muted">
                      Aucun referrer enregistré.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </section>
      </div>
    </div>
  );
}
