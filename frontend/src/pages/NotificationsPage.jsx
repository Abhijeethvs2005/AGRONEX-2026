import {
  AlertCircle,
  ArrowRight,
  Bell,
  CheckCheck,
  CheckCircle2,
} from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { StatusBadge } from "../components/StatusBadge";
import {
  listNotifications,
  markAllNotificationsRead,
  markNotificationRead,
} from "../services/notificationService";

const CATEGORY_TABS = [
  { id: "", label: "All" },
  { id: "activity", label: "Crop Activities" },
  { id: "weather", label: "Weather" },
  { id: "market", label: "Market" },
  { id: "system", label: "Account" },
];

export function NotificationsPage() {
  const [category, setCategory] = useState("");
  const [items, setItems] = useState([]);
  const [unreadCount, setUnreadCount] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadNotifications = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const res = await listNotifications({
        category: category || undefined,
      });
      setItems(res.items || []);
      setUnreadCount(res.unread_count || 0);
    } catch (err) {
      setError(err?.message || "Failed to load notifications.");
    } finally {
      setLoading(false);
    }
  }, [category]);

  useEffect(() => {
    loadNotifications();
  }, [loadNotifications]);

  const handleMarkRead = async (id) => {
    try {
      await markNotificationRead(id);
      await loadNotifications();
    } catch (err) {
      setError(err?.message || "Could not mark notification as read.");
    }
  };

  const handleMarkAllRead = async () => {
    try {
      await markAllNotificationsRead();
      await loadNotifications();
    } catch (err) {
      setError(err?.message || "Could not mark notifications as read.");
    }
  };

  return (
    <div className="space-y-6">
      <section className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)]">
        <div className="flex flex-wrap gap-1.5">
          {CATEGORY_TABS.map((tab) => (
            <button
              key={tab.id || "all"}
              type="button"
              onClick={() => setCategory(tab.id)}
              className={`rounded-full px-3 py-1.5 text-xs font-semibold transition ${
                category === tab.id
                  ? "bg-forest-900 text-white"
                  : "bg-surface-canvas text-slate-700 hover:bg-surface-muted"
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>

        <div className="flex items-center gap-3">
          <StatusBadge label={`${unreadCount} Unread`} tone={unreadCount > 0 ? "warning" : "success"} />
          <button
            type="button"
            onClick={handleMarkAllRead}
            className="inline-flex items-center gap-1.5 rounded-xl border border-border-subtle bg-white px-3 py-1.5 text-xs font-semibold text-forest-900 hover:bg-agri-50"
          >
            <CheckCheck className="h-3.5 w-3.5" />
            <span>Mark Account Alerts Read</span>
          </button>
        </div>
      </section>

      {error && (
        <div className="flex items-center gap-2 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs text-rose-800">
          <AlertCircle className="h-4 w-4 shrink-0 text-rose-600" />
          <span>{error}</span>
        </div>
      )}

      {loading ? (
        <div className="h-48 animate-pulse rounded-2xl bg-surface-muted" />
      ) : items.length === 0 ? (
        <div className="rounded-2xl border border-border-subtle bg-white p-10 text-center shadow-[var(--shadow-card)]">
          <Bell className="mx-auto h-10 w-10 text-agri-600" />
          <p className="mt-3 font-display text-base font-bold text-forest-950">
            You&apos;re all caught up
          </p>
          <p className="mt-1 text-xs text-slate-500">
            Upcoming Crop Planner tasks, cached weather alerts, and account
            reminders will appear here.
          </p>
        </div>
      ) : (
        <div className="space-y-3">
          {items.map((notif) => {
            const tone =
              notif.severity === "alert"
                ? "error"
                : notif.severity === "warning"
                  ? "warning"
                  : "neutral";
            return (
              <article
                key={notif.id}
                className={`flex flex-wrap items-start justify-between gap-4 rounded-2xl border p-4 shadow-[var(--shadow-card)] ${
                  notif.is_read
                    ? "border-border-subtle bg-white/80 opacity-80"
                    : "border-agri-200 bg-white"
                }`}
              >
                <div className="space-y-1.5">
                  <div className="flex flex-wrap items-center gap-2">
                    <StatusBadge label={notif.category} tone="neutral" />
                    <StatusBadge label={notif.severity} tone={tone} />
                    <span className="text-[11px] text-slate-400">
                      {new Date(notif.created_at).toLocaleString("en-IN")}
                    </span>
                  </div>
                  <h3 className="font-display text-sm font-bold text-forest-950">
                    {notif.title}
                  </h3>
                  <p className="text-xs leading-relaxed text-slate-600">
                    {notif.message}
                  </p>
                </div>

                <div className="flex shrink-0 items-center gap-2">
                  {notif.action_path && (
                    <Link
                      to={notif.action_path}
                      className="inline-flex items-center gap-1 rounded-xl bg-forest-900 px-3 py-1.5 text-xs font-semibold text-white hover:bg-forest-800"
                    >
                      <span>Open</span>
                      <ArrowRight className="h-3.5 w-3.5" />
                    </Link>
                  )}
                  {notif.source_type === "persisted" && !notif.is_read && (
                    <button
                      type="button"
                      onClick={() => handleMarkRead(notif.id)}
                      className="inline-flex items-center gap-1 rounded-xl border border-border-subtle px-3 py-1.5 text-xs font-semibold text-forest-900 hover:bg-agri-50"
                    >
                      <CheckCircle2 className="h-3.5 w-3.5 text-agri-600" />
                      <span>Mark Read</span>
                    </button>
                  )}
                </div>
              </article>
            );
          })}
        </div>
      )}
    </div>
  );
}
