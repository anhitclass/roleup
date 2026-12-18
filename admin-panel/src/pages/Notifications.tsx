import { useMemo, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";

import { BarList } from "../components/charts";
import { DataTable } from "../components/DataTable";
import { Button, ErrorBox, Field, Kpi, Loading, Mark, PageHeader, Pill, Section, Select, Tabs, TextArea, TextInput, Toggle, useConfirm } from "../components/ui";
import { del, messageOf, post } from "../lib/api";
import { useAuth } from "../lib/auth";
import { ago, dateTime, num } from "../lib/format";
import { useFetch } from "../lib/hooks";
import { APP_SCREENS, CATEGORY_LABEL, LANG_LABEL, SKIP_REASON, TIER_LABEL, useMeta } from "../lib/meta";
import { useToast } from "../lib/toast";
import type { Audience, BroadcastRow, DeviceRow, NotificationRow, NotificationStats, SystemInfo } from "../lib/types";
import { PushState } from "./Users";

type Tab = "broadcast" | "history" | "log" | "devices" | "health";
const LANGS = ["hinglish", "hi", "en"] as const;
type Lang = (typeof LANGS)[number];

export function Notifications() {
  const [params, setParams] = useSearchParams();
  const tab = (params.get("tab") as Tab) || "broadcast";
  return (
    <>
      <PageHeader
        title="Notifications"
        note="Send announcements to everyone or to chosen users, and check that pushes reach phones. Every notification also stays in the app inbox."
      />
      <Tabs
        value={tab}
        onChange={(next) => setParams({ tab: next })}
        tabs={[
          { key: "broadcast", label: "New announcement" },
          { key: "history", label: "Sent announcements" },
          { key: "log", label: "All notifications" },
          { key: "devices", label: "Phones" },
          { key: "health", label: "Push health" },
        ]}
      />
      {tab === "broadcast" ? <Broadcast onSent={() => setParams({ tab: "history" })} /> : null}
      {tab === "history" ? <History /> : null}
      {tab === "log" ? <Log /> : null}
      {tab === "devices" ? <Devices /> : null}
      {tab === "health" ? <Health /> : null}
    </>
  );
}

// ---------------- Broadcast ----------------

const ACTIVITY = [
  { value: "", label: "All users" },
  { value: "active:7", label: "Active in the last 7 days" },
  { value: "active:30", label: "Active in the last 30 days" },
  { value: "inactive:3", label: "No tasks for 3+ days" },
  { value: "inactive:7", label: "Away for 7+ days" },
  { value: "inactive:30", label: "Away for 30+ days" },
];

function toggleIn<T>(list: T[], value: T): T[] {
  return list.includes(value) ? list.filter((item) => item !== value) : [...list, value];
}

function Broadcast({ onSent }: { onSent: () => void }) {
  const meta = useMeta();
  const toast = useToast();
  const confirm = useConfirm();
  const [titles, setTitles] = useState<Record<Lang, string>>({ hinglish: "", hi: "", en: "" });
  const [bodies, setBodies] = useState<Record<Lang, string>>({ hinglish: "", hi: "", en: "" });
  const [url, setUrl] = useState("/");
  const [languages, setLanguages] = useState<string[]>([]);
  const [category, setCategory] = useState("");
  const [personas, setPersonas] = useState<string[]>([]);
  const [tiers, setTiers] = useState<number[]>([]);
  const [activity, setActivity] = useState("");
  const [withDevice, setWithDevice] = useState(false);
  const [usernames, setUsernames] = useState("");
  const [previewLang, setPreviewLang] = useState<Lang>("hinglish");
  const [reach, setReach] = useState<{ recipients: number; with_device: number; key: string } | null>(null);
  const [checking, setChecking] = useState(false);
  const [sending, setSending] = useState(false);

  const audience = useMemo<Audience>(() => {
    const value: Audience = {};
    if (languages.length) value.languages = languages;
    if (category) value.category = category;
    if (personas.length) value.personas = personas;
    if (tiers.length) value.tiers = tiers;
    if (activity) {
      const [kind, days] = activity.split(":");
      if (kind === "active") value.active_days = Number(days);
      else value.inactive_days = Number(days);
    }
    if (withDevice) value.with_device = true;
    if (usernames.trim()) value.usernames = usernames.trim();
    return value;
  }, [languages, category, personas, tiers, activity, withDevice, usernames]);
  const audienceKey = JSON.stringify(audience);
  const fresh = reach?.key === audienceKey ? reach : null;
  const hasTitle = LANGS.some((lang) => titles[lang].trim());
  const visiblePersonas = (meta?.personas ?? []).filter((p) => !category || p.category === category);

  async function check() {
    setChecking(true);
    try {
      const result = await post<{ recipients: number; with_device: number }>("/admin/notifications/broadcasts/preview/", { audience });
      setReach({ ...result, key: audienceKey });
    } catch (err) {
      toast.show(messageOf(err), "error");
    } finally {
      setChecking(false);
    }
  }

  async function send() {
    let target = fresh;
    if (!target) {
      try {
        const result = await post<{ recipients: number; with_device: number }>("/admin/notifications/broadcasts/preview/", { audience });
        target = { ...result, key: audienceKey };
        setReach(target);
      } catch (err) {
        toast.show(messageOf(err), "error");
        return;
      }
    }
    if (!target.recipients) {
      toast.show("No users match this audience. Loosen the filters.", "error");
      return;
    }
    const ok = await confirm({
      title: `Send to ${num(target.recipients)} users?`,
      body: `${num(target.with_device)} of them get a push on their phone (inbox only during their sleep hours). A sent announcement can't be taken back.`,
      confirmLabel: "Send",
    });
    if (!ok) return;
    setSending(true);
    try {
      const result = await post<BroadcastRow>("/admin/notifications/broadcasts/", { title: titles, body: bodies, url, audience });
      toast.show(`Sent to ${num(result.recipients)} users.`);
      onSent();
    } catch (err) {
      toast.show(messageOf(err), "error");
    } finally {
      setSending(false);
    }
  }

  const previewTitle = titles[previewLang] || titles.hinglish || titles.en || titles.hi || "Title";
  const previewBody = bodies[previewLang] || bodies.hinglish || bodies.en || bodies.hi || "Message";

  return (
    <div className="editor-layout">
      <div>
        <Section title="Message" note="Users whose language is left empty get the Hinglish text. Fill in both the title and the message.">
          <div className="lang-columns">
            {LANGS.map((lang) => (
              <fieldset key={lang} className="list-editor">
                <legend>{LANG_LABEL[lang]}</legend>
                <Field label="Title" hint={`${titles[lang].length}/120`}>
                  {(fid) => <TextInput id={fid} value={titles[lang]} maxLength={120} onFocus={() => setPreviewLang(lang)} onChange={(e) => setTitles({ ...titles, [lang]: e.target.value })} />}
                </Field>
                <Field label="Message" hint={`${bodies[lang].length}/300`}>
                  {(fid) => <TextArea id={fid} rows={4} value={bodies[lang]} maxLength={300} onFocus={() => setPreviewLang(lang)} onChange={(e) => setBodies({ ...bodies, [lang]: e.target.value })} />}
                </Field>
              </fieldset>
            ))}
          </div>
          <Field label="Screen to open on tap">{(fid) => <Select id={fid} value={url} onChange={(e) => setUrl(e.target.value)} options={APP_SCREENS} />}</Field>
        </Section>

        <Section title="Audience" note="With nothing picked, it goes to every active user who finished onboarding.">
          <fieldset className="check-group">
            <legend>Language</legend>
            {LANGS.map((lang) => (
              <label key={lang} className="check">
                <input type="checkbox" checked={languages.includes(lang)} onChange={() => setLanguages(toggleIn(languages, lang))} />
                {LANG_LABEL[lang]}
              </label>
            ))}
          </fieldset>
          <fieldset className="check-group">
            <legend>Section</legend>
            {[
              { value: "", label: "Both" },
              { value: "general", label: "Role models" },
              { value: "govt", label: "🏛️ Government jobs" },
            ].map((option) => (
              <label key={option.value} className="check">
                <input
                  type="radio"
                  name="category"
                  checked={category === option.value}
                  onChange={() => {
                    setCategory(option.value);
                    setPersonas([]);
                  }}
                />
                {option.label}
              </label>
            ))}
          </fieldset>
          <fieldset className="check-group">
            <legend>Role model {personas.length ? `(${personas.length} picked)` : "(all)"}</legend>
            {visiblePersonas.map((p) => (
              <label key={p.slug} className="check">
                <input type="checkbox" checked={personas.includes(p.slug)} onChange={() => setPersonas(toggleIn(personas, p.slug))} />
                {p.emoji} {p.name}
              </label>
            ))}
          </fieldset>
          <fieldset className="check-group">
            <legend>League tier</legend>
            {TIER_LABEL.map((label, value) => (
              <label key={value} className="check">
                <input type="checkbox" checked={tiers.includes(value)} onChange={() => setTiers(toggleIn(tiers, value))} />
                {label}
              </label>
            ))}
          </fieldset>
          <div className="form-grid">
            <Field label="Activity">{(fid) => <Select id={fid} value={activity} onChange={(e) => setActivity(e.target.value)} options={ACTIVITY} />}</Field>
            <Field label="Only these usernames (optional)" hint="Separate with commas or new lines. Send to your own account first to test." wide>
              {(fid) => <TextArea id={fid} rows={2} value={usernames} onChange={(e) => setUsernames(e.target.value)} />}
            </Field>
          </div>
          <Toggle label="Only users with push on their phone" checked={withDevice} onChange={setWithDevice} />
        </Section>

        <div className="save-bar">
          <span>
            {fresh ? (
              <>
                Goes to <Mark>{num(fresh.recipients)} users</Mark>, with a push to {num(fresh.with_device)} phones
              </>
            ) : (
              "Check how many users it reaches before sending"
            )}
          </span>
          <Button onClick={check} busy={checking}>
            Count users
          </Button>
          <Button kind="primary" onClick={send} busy={sending} disabled={!hasTitle}>
            Send announcement
          </Button>
        </div>
      </div>

      <aside className="phone-preview" aria-label="Phone preview">
        <p className="preview-label">On the phone ({LANG_LABEL[previewLang]})</p>
        <div className="push-card">
          <div className="push-card-head">
            <img src={`${import.meta.env.BASE_URL}favicon.png`} alt="" width={18} height={18} />
            <span>RoleUp</span>
            <span>now</span>
          </div>
          <strong>{previewTitle}</strong>
          <p>{previewBody}</p>
        </div>
        <div className="preview-langs" role="group" aria-label="Preview language">
          {LANGS.map((lang) => (
            <button key={lang} type="button" className={`tab${previewLang === lang ? " tab--on" : ""}`} onClick={() => setPreviewLang(lang)}>
              {LANG_LABEL[lang]}
            </button>
          ))}
        </div>
      </aside>
    </div>
  );
}

// ---------------- History ----------------

function describeAudience(audience: Record<string, unknown>): string {
  const parts: string[] = [];
  if (Array.isArray(audience.languages) && audience.languages.length) parts.push(audience.languages.map((l) => LANG_LABEL[String(l)] ?? l).join("/"));
  if (audience.category) parts.push(audience.category === "govt" ? "Government jobs" : "Role models");
  if (Array.isArray(audience.personas) && audience.personas.length) parts.push(`${audience.personas.length} role models`);
  if (Array.isArray(audience.tiers) && audience.tiers.length) parts.push(audience.tiers.map((t) => TIER_LABEL[Number(t)]).join("/"));
  if (audience.active_days) parts.push(`active in last ${audience.active_days} days`);
  if (audience.inactive_days) parts.push(`away ${audience.inactive_days}+ days`);
  if (audience.with_device) parts.push("push users only");
  if (audience.usernames) parts.push("chosen usernames");
  return parts.length ? parts.join(", ") : "All users";
}

function History() {
  return (
    <DataTable<BroadcastRow>
      endpoint="/admin/notifications/broadcasts/"
      searchable={false}
      emptyText="No announcements sent yet."
      columns={[
        {
          key: "title",
          header: "Announcement",
          render: (b) => (
            <div className="report-content">
              <p className="strong">{b.title.hinglish || b.title.en || b.title.hi}</p>
              <p className="quote">{b.body.hinglish || b.body.en || b.body.hi}</p>
              <p className="meta-line">
                {describeAudience(b.audience)}, sent by {b.created_by ?? "admin"} on {dateTime(b.created_at)}
              </p>
            </div>
          ),
        },
        { key: "to", header: "Recipients", align: "right", render: (b) => num(b.recipients) },
        { key: "sent", header: "Pushed", align: "right", render: (b) => num(b.sent) },
        { key: "failed", header: "Failed", align: "right", hideOnMobile: true, render: (b) => (b.failed ? <Pill tone="bad">{num(b.failed)}</Pill> : "0") },
        { key: "skipped", header: "Inbox only", align: "right", hideOnMobile: true, render: (b) => num(b.skipped) },
        { key: "read", header: "Read", align: "right", render: (b) => (b.recipients ? `${num(b.read)} (${Math.round((b.read / b.recipients) * 100)}%)` : "0") },
      ]}
    />
  );
}

// ---------------- Log ----------------

function Log() {
  const meta = useMeta();
  return (
    <DataTable<NotificationRow>
      endpoint="/admin/notifications/log/"
      searchPlaceholder="Username, title or kind"
      filters={[
        { param: "category", label: "All categories", options: (meta?.notification_categories ?? []).map((value) => ({ value, label: CATEGORY_LABEL[value] ?? value })) },
        {
          param: "push_state",
          label: "All push states",
          options: [
            { value: "sent", label: "Sent" },
            { value: "failed", label: "Failed" },
            { value: "pending", label: "Queued" },
            { value: "skipped", label: "Not pushed (inbox only)" },
          ],
        },
      ]}
      columns={[
        { key: "user", header: "User", render: (n) => <Link to={`/users/${n.user.id}`}>{n.user.username}</Link> },
        {
          key: "text",
          header: "Notification",
          render: (n) => (
            <div className="report-content">
              <p className="strong">{n.title}</p>
              {n.body ? <p className="meta-line">{n.body}</p> : null}
            </div>
          ),
        },
        { key: "category", header: "Category", hideOnMobile: true, render: (n) => CATEGORY_LABEL[n.category] ?? n.category },
        { key: "push", header: "Push", render: (n) => <PushState state={n.push_state} reason={n.push_error} /> },
        { key: "read", header: "Read", align: "center", hideOnMobile: true, render: (n) => (n.read_at ? "✓" : n.in_inbox ? "-" : "not in inbox") },
        { key: "when", header: "When", align: "right", render: (n) => ago(n.created_at) },
      ]}
    />
  );
}

// ---------------- Devices ----------------

function Devices() {
  const toast = useToast();
  const confirm = useConfirm();
  return (
    <DataTable<DeviceRow>
      endpoint="/admin/notifications/devices/"
      searchPlaceholder="Username"
      filters={[
        { param: "platform", label: "Android and iPhone", options: [{ value: "android", label: "Android" }, { value: "ios", label: "iPhone" }] },
        { param: "is_active", label: "Active and inactive", options: [{ value: "true", label: "Active only" }, { value: "false", label: "Inactive only" }] },
      ]}
      columns={[
        { key: "user", header: "User", render: (d) => <Link to={`/users/${d.user.id}`}>{d.user.username}</Link> },
        { key: "platform", header: "Phone", render: (d) => `${d.platform === "ios" ? "iPhone" : d.platform === "android" ? "Android" : d.platform || "?"}${d.app_version ? `, app v${d.app_version}` : ""}` },
        { key: "token", header: "Token", hideOnMobile: true, render: (d) => <code>{d.token_preview}</code> },
        { key: "seen", header: "Last seen", align: "right", render: (d) => ago(d.last_seen_at) },
        { key: "state", header: "Status", render: (d) => (d.is_active ? <Pill tone="good">Active</Pill> : <Pill tone="bad">{d.last_error || "Inactive"}</Pill>) },
      ]}
      actions={(d, reload) => (
        <Button
          kind="ghost"
          onClick={async () => {
            if (!(await confirm({ title: "Remove this phone?", body: "Pushes to this phone stop. It registers again on its own when the user opens the app.", confirmLabel: "Remove", tone: "danger" }))) return;
            try {
              await del(`/admin/notifications/devices/${d.id}/`);
              toast.show("Phone removed.");
              reload();
            } catch (err) {
              toast.show(messageOf(err), "error");
            }
          }}
        >
          Remove
        </Button>
      )}
    />
  );
}

// ---------------- Health ----------------

const ERROR_HELP: Record<string, string> = {
  DeviceNotRegistered: "App uninstalled or notifications turned off. The phone is removed automatically.",
  InvalidCredentials: "The Android FCM key or iPhone APNs key on Expo is missing or wrong. Upload it with `eas credentials`.",
  MessageTooBig: "The message is too long.",
  MessageRateExceeded: "Too many pushes to one phone too fast. It recovers after a while.",
  MismatchSenderId: "google-services.json belongs to a different Firebase project.",
};

function Health() {
  const { me } = useAuth();
  const toast = useToast();
  const { data: stats, error, reload } = useFetch<NotificationStats>("/admin/notifications/stats/");
  const { data: system, reload: reloadSystem } = useFetch<SystemInfo>("/admin/system/");
  const [running, setRunning] = useState(false);

  async function runTick() {
    setRunning(true);
    try {
      const result = await post<{ reminders: number; pushed: number; receipts: number }>("/admin/notifications/run-tick/");
      toast.show(`Reminders: ${result.reminders}, pushes sent: ${result.pushed}, receipts checked: ${result.receipts}`);
      void reload();
      void reloadSystem();
    } catch (err) {
      toast.show(messageOf(err), "error");
    } finally {
      setRunning(false);
    }
  }

  if (error && !stats) return <ErrorBox message={error} onRetry={reload} />;
  if (!stats) return <Loading />;

  const state = Object.fromEntries(stats.by_state.map((row) => [row.push_state, row.n]));
  const tried = (state.sent ?? 0) + (state.failed ?? 0);
  const failRate = tried ? Math.round(((state.failed ?? 0) / tried) * 100) : 0;
  const activeDevices = stats.devices.filter((d) => d.is_active).reduce((sum, d) => sum + d.n, 0);
  const problems: string[] = [];
  if (system && !system.push_enabled) problems.push("Push is turned off on the server (PUSH_ENABLED=False).");
  if (system && system.stuck_pushes > 0) problems.push(`${system.stuck_pushes} ${system.stuck_pushes === 1 ? "push is" : "pushes are"} stuck in “sending”. Is the notifications_tick cron job running?`);
  if (system && system.pending_pushes > 50) problems.push(`${system.pending_pushes} pushes are queued. Check the cron job and the background thread.`);
  if (failRate >= 10) problems.push(`${failRate}% of pushes failed in the last 7 days. See the errors below.`);
  if (!activeDevices) problems.push("No phone is registered for push. Install a new EAS build (with FCM) and sign in.");

  return (
    <>
      <Section
        title="Last 7 days"
        actions={
          me?.is_superuser ? (
            <Button onClick={runTick} busy={running}>
              Run reminders and push now
            </Button>
          ) : undefined
        }
      >
        {problems.length ? (
          <ul className="attention">
            {problems.map((problem) => (
              <li key={problem}>
                <Mark>{problem}</Mark>
              </li>
            ))}
          </ul>
        ) : (
          <p className="all-clear">✓ Push is working.</p>
        )}
        <dl className="kpis">
          <Kpi label="Delivered to phones" value={num(state.sent ?? 0)} sub={tried ? `${100 - failRate}% success` : undefined} />
          <Kpi label="Failed" value={num(state.failed ?? 0)} />
          <Kpi label="Queued" value={num((state.pending ?? 0) + (state.sending ?? 0))} />
          <Kpi label="Inbox only" value={num(state.skipped ?? 0)} sub="Reasons below" />
          <Kpi label="Active phones" value={num(activeDevices)} sub={system?.last_push_at ? `Last push ${ago(system.last_push_at)}` : "No push sent yet"} />
        </dl>
      </Section>
      <div className="two-col">
        <Section title="By category">
          {stats.by_category.length ? (
            <BarList unit="notifications" rows={stats.by_category.map((row) => ({ key: row.category, label: CATEGORY_LABEL[row.category] ?? row.category, value: row.n }))} />
          ) : (
            <p className="empty">No notifications in the last 7 days.</p>
          )}
        </Section>
        <Section title="Why no push was sent" note="These aren't errors: user settings or the phone meant they went to the inbox only.">
          {stats.skip_reasons.length ? (
            <BarList unit="notifications" rows={stats.skip_reasons.map((row) => ({ key: row.push_error || "other", label: SKIP_REASON[row.push_error] ?? (row.push_error || "Other"), value: row.n }))} />
          ) : (
            <p className="empty">Nothing was skipped.</p>
          )}
        </Section>
      </div>
      <Section title="Expo errors" note="Ticket error: Expo refused the push. Receipt error: Apple or Google could not deliver it to the phone.">
        {stats.ticket_errors.length || stats.receipt_errors.length ? (
          <ul className="plain-list">
            {stats.ticket_errors.map((e) => (
              <li key={`t-${e.error}`}>
                <span className="strong">{e.error}</span> (ticket, {num(e.n)}×) {ERROR_HELP[e.error] ? <small>{ERROR_HELP[e.error]}</small> : null}
              </li>
            ))}
            {stats.receipt_errors.map((e) => (
              <li key={`r-${e.receipt_error}`}>
                <span className="strong">{e.receipt_error}</span> (receipt, {num(e.n)}×) {ERROR_HELP[e.receipt_error] ? <small>{ERROR_HELP[e.receipt_error]}</small> : null}
              </li>
            ))}
          </ul>
        ) : (
          <p className="all-clear">✓ No errors.</p>
        )}
      </Section>
      {system ? (
        <Section title="Settings">
          <ul className="plain-list">
            <li>Push: {system.push_enabled ? <Pill tone="good">On</Pill> : <Pill tone="bad">Off</Pill>}</li>
            <li>
              Dispatch: <code>{system.push_dispatch}</code> (thread = right away in the background; cron sends anything left every 5 minutes)
            </li>
            <li>EXPO_ACCESS_TOKEN: {system.expo_access_token ? <Pill tone="good">Set</Pill> : <Pill tone="muted">Not set (optional, for enhanced security)</Pill>}</li>
            <li>
              Queued: {num(system.pending_pushes)}, stuck: {num(system.stuck_pushes)}
            </li>
          </ul>
        </Section>
      ) : null}
    </>
  );
}
