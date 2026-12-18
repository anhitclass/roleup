import { useEffect, useState, type FormEvent } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";

import { DataTable } from "../components/DataTable";
import { Button, ErrorBox, Field, Loading, Modal, PageHeader, Pill, Section, Select, TextArea, TextInput, Toggle, useConfirm } from "../components/ui";
import { del, messageOf, patch, post } from "../lib/api";
import { useAuth } from "../lib/auth";
import { ago, clock, day, num } from "../lib/format";
import { useFetch } from "../lib/hooks";
import { APP_SCREENS, LANG_LABEL, SKIP_REASON, TIER_LABEL, useMeta } from "../lib/meta";
import { useToast } from "../lib/toast";
import type { UserActivity, UserDetail as UserDetailData, UserRow } from "../lib/types";

export function Users() {
  const meta = useMeta();
  const navigate = useNavigate();
  return (
    <>
      <PageHeader title="Users" note="Click a user to see or change their profile, progress and activity." />
      <DataTable<UserRow>
        endpoint="/admin/users/"
        searchPlaceholder="Username or email"
        onRowClick={(row) => navigate(`/users/${row.id}`)}
        filters={[
          { param: "persona", label: "All role models", options: (meta?.personas ?? []).map((p) => ({ value: p.slug, label: `${p.emoji} ${p.name}` })) },
          { param: "category", label: "All sections", options: [{ value: "general", label: "Role models" }, { value: "govt", label: "Government jobs" }] },
          { param: "language", label: "All languages", options: Object.entries(LANG_LABEL).map(([value, label]) => ({ value, label })) },
          { param: "is_active", label: "Active and disabled", options: [{ value: "true", label: "Active only" }, { value: "false", label: "Disabled only" }] },
          { param: "onboarding_complete", label: "Onboarding", options: [{ value: "true", label: "Finished" }, { value: "false", label: "Not finished" }] },
          { param: "is_staff", label: "Staff", options: [{ value: "true", label: "Staff only" }] },
        ]}
        sortOptions={[
          { value: "-date_joined", label: "Newest first" },
          { value: "-profile__total_xp", label: "Most XP" },
          { value: "-profile__current_streak", label: "Longest streak" },
          { value: "-last_login", label: "Recently signed in" },
          { value: "username", label: "Username (A-Z)" },
        ]}
        columns={[
          {
            key: "username",
            header: "Username",
            render: (u) => (
              <span className="strong">
                {u.username}
                {u.is_superuser ? <span className="tag">superuser</span> : u.is_staff ? <span className="tag">staff</span> : null}
              </span>
            ),
          },
          { key: "persona", header: "Role model", render: (u) => (u.persona ? `${u.persona.emoji} ${u.persona.name}` : "-") },
          { key: "xp", header: "XP", align: "right", render: (u) => num(u.total_xp) },
          { key: "streak", header: "Streak", align: "right", render: (u) => (u.streak ? `🔥 ${u.streak}` : "0") },
          { key: "tier", header: "League", hideOnMobile: true, render: (u) => (u.solo_mode ? "Solo" : TIER_LABEL[u.league_tier]) },
          { key: "lang", header: "Language", hideOnMobile: true, render: (u) => LANG_LABEL[u.language] ?? u.language },
          { key: "push", header: "Push", align: "center", hideOnMobile: true, render: (u) => (u.devices ? "🔔" : "-") },
          { key: "joined", header: "Joined", align: "right", hideOnMobile: true, render: (u) => day(u.date_joined) },
          { key: "status", header: "Status", render: (u) => (u.is_active ? (u.onboarding_complete ? <Pill tone="good">Active</Pill> : <Pill tone="warn">Onboarding pending</Pill>) : <Pill tone="bad">Disabled</Pill>) },
        ]}
      />
    </>
  );
}

type FormState = Record<string, string | number | boolean | null>;

function formFrom(user: UserDetailData): FormState {
  const p = user.profile;
  return {
    email: user.email,
    is_active: user.is_active,
    is_staff: user.is_staff,
    persona_slug: p.persona?.slug ?? "",
    language: p.language,
    occupation: p.occupation,
    goal: p.goal,
    intensity: p.intensity,
    fitness_level: p.fitness_level,
    free_minutes: p.free_minutes,
    wake_time: p.wake_time?.slice(0, 5) ?? "",
    sleep_time: p.sleep_time?.slice(0, 5) ?? "",
    busy_start: p.busy_start?.slice(0, 5) ?? "",
    busy_end: p.busy_end?.slice(0, 5) ?? "",
    health_notes: p.health_notes,
    total_xp: p.total_xp,
    current_streak: p.current_streak,
    longest_streak: p.longest_streak,
    streak_freezes: p.streak_freezes,
    league_tier: p.league_tier,
    solo_mode: p.solo_mode,
    share_achievements: p.share_achievements,
  };
}

export function UserDetail() {
  const { id } = useParams();
  const { me } = useAuth();
  const meta = useMeta();
  const toast = useToast();
  const confirm = useConfirm();
  const navigate = useNavigate();
  const { data: user, setData: setUser, error, reload } = useFetch<UserDetailData>(`/admin/users/${id}/`);
  const { data: activity, reload: reloadActivity } = useFetch<UserActivity>(`/admin/users/${id}/activity/`);
  const [form, setForm] = useState<FormState>({});
  const [saving, setSaving] = useState(false);
  const [notifyOpen, setNotifyOpen] = useState(false);
  const [passwordOpen, setPasswordOpen] = useState(false);

  useEffect(() => {
    if (user) setForm(formFrom(user));
  }, [user]);

  if (error && !user) return <ErrorBox message={error} onRetry={reload} />;
  if (!user) return <Loading />;

  const set = (key: string, value: string | number | boolean | null) => setForm((current) => ({ ...current, [key]: value }));
  const original = formFrom(user);
  const changed = Object.keys(form).filter((key) => form[key] !== original[key]);

  async function save(event: FormEvent) {
    event.preventDefault();
    if (!user || !changed.length) return;
    const body: FormState = {};
    for (const key of changed) {
      const value = form[key];
      body[key] = (key === "busy_start" || key === "busy_end" || key === "persona_slug") && value === "" ? null : value;
    }
    setSaving(true);
    try {
      setUser(await patch<UserDetailData>(`/admin/users/${user.id}/`, body));
      toast.show("Changes saved.");
      void reloadActivity();
    } catch (err) {
      toast.show(messageOf(err), "error");
    } finally {
      setSaving(false);
    }
  }

  async function resetToday() {
    if (!user) return;
    const ok = await confirm({
      title: "Remove today's plan?",
      body: "If no task has been ticked today, the plan is removed and a new one is made when the user opens the app. Plans with ticked tasks are kept.",
      confirmLabel: "Remove plan",
    });
    if (!ok) return;
    try {
      toast.show((await post<{ detail: string }>(`/admin/users/${user.id}/reset-today/`)).detail);
      void reloadActivity();
    } catch (err) {
      toast.show(messageOf(err), "error");
    }
  }

  async function remove() {
    if (!user) return;
    const ok = await confirm({
      title: `Delete ${user.username}?`,
      body: "The account and all its data (plans, points, posts, chats) will be deleted for good. This can't be undone.",
      confirmLabel: "Delete permanently",
      tone: "danger",
    });
    if (!ok) return;
    try {
      await del(`/admin/users/${user.id}/`);
      toast.show(`${user.username} deleted.`);
      navigate("/users");
    } catch (err) {
      toast.show(messageOf(err), "error");
    }
  }

  const p = user.profile;
  const personaOptions = (meta?.personas ?? []).map((x) => ({ value: x.slug, label: `${x.emoji} ${x.name}${x.category === "govt" ? " (Govt)" : ""}` }));

  return (
    <>
      <PageHeader
        title={user.username}
        note={
          <>
            {p.persona ? `${p.persona.emoji} ${p.persona.name}` : "No role model yet"}
            {", "}joined {day(user.date_joined)}, last sign-in {ago(user.last_login)}
          </>
        }
        actions={
          <>
            <Button onClick={() => setNotifyOpen(true)}>Send notification</Button>
            <Button onClick={resetToday}>Remove today's plan</Button>
            {me?.is_superuser ? <Button onClick={() => setPasswordOpen(true)}>Change password</Button> : null}
            {me?.is_superuser && user.id !== me.id ? (
              <Button kind="danger" onClick={remove}>
                Delete
              </Button>
            ) : null}
          </>
        }
      />
      <p className="status-line">
        {user.is_active ? <Pill tone="good">Active</Pill> : <Pill tone="bad">Disabled</Pill>}
        {p.onboarding_complete ? <Pill tone="good">Onboarding done</Pill> : <Pill tone="warn">Onboarding pending</Pill>}
        {p.solo_mode ? <Pill tone="muted">Solo mode</Pill> : <Pill tone="info">{TIER_LABEL[p.league_tier]} league</Pill>}
        {activity?.devices.some((d) => d.is_active) ? <Pill tone="good" icon="🔔">Push on</Pill> : <Pill tone="muted">No push</Pill>}
        {activity && activity.reports_open > 0 ? <Pill tone="bad">{activity.reports_open} open reports</Pill> : null}
      </p>

      <form onSubmit={save} className="user-form">
        <Section title="Progress">
          <div className="form-grid">
            <NumberField label="Total XP" value={form.total_xp} onChange={(v) => set("total_xp", v)} />
            <NumberField label="Current streak" value={form.current_streak} onChange={(v) => set("current_streak", v)} hint={`Shown in the app: ${user.streak}`} />
            <NumberField label="Longest streak" value={form.longest_streak} onChange={(v) => set("longest_streak", v)} />
            <NumberField label="Streak freezes" value={form.streak_freezes} onChange={(v) => set("streak_freezes", v)} hint="0 to 10" />
            <Field label="League tier">
              {(fid) => (
                <Select id={fid} value={String(form.league_tier ?? 0)} onChange={(e) => set("league_tier", Number(e.target.value))} options={TIER_LABEL.map((label, value) => ({ value, label }))} />
              )}
            </Field>
          </div>
        </Section>

        <Section title="Routine and role model">
          <div className="form-grid">
            <Field label="Role model">
              {(fid) => (
                <Select
                  id={fid}
                  value={String(form.persona_slug ?? "")}
                  onChange={(e) => set("persona_slug", e.target.value)}
                  options={personaOptions}
                  placeholder={form.persona_slug ? undefined : "No role model yet"}
                />
              )}
            </Field>
            <Field label="Language" hint="Changing it remakes today's plan (if nothing is ticked) in the new language.">
              {(fid) => <Select id={fid} value={String(form.language ?? "")} onChange={(e) => set("language", e.target.value)} options={meta?.languages ?? []} />}
            </Field>
            <Field label="Occupation">
              {(fid) => <Select id={fid} value={String(form.occupation ?? "")} onChange={(e) => set("occupation", e.target.value)} options={meta?.occupations ?? []} />}
            </Field>
            <Field label="Goal">
              {(fid) => <Select id={fid} value={String(form.goal ?? "")} onChange={(e) => set("goal", e.target.value)} options={meta?.goals ?? []} />}
            </Field>
            <Field label="Intensity">
              {(fid) => <Select id={fid} value={String(form.intensity ?? "")} onChange={(e) => set("intensity", e.target.value)} options={meta?.intensities ?? []} />}
            </Field>
            <Field label="Fitness">
              {(fid) => <Select id={fid} value={String(form.fitness_level ?? "")} onChange={(e) => set("fitness_level", e.target.value)} options={meta?.fitness_levels ?? []} />}
            </Field>
            <NumberField label="Free minutes per day" value={form.free_minutes} onChange={(v) => set("free_minutes", v)} hint="15 to 240" />
            <TimeField label="Wake-up time" value={form.wake_time} onChange={(v) => set("wake_time", v)} />
            <TimeField label="Bedtime" value={form.sleep_time} onChange={(v) => set("sleep_time", v)} />
            <TimeField label="Busy from (college/office)" value={form.busy_start} onChange={(v) => set("busy_start", v)} hint="Leave both empty for no fixed hours" />
            <TimeField label="Busy until" value={form.busy_end} onChange={(v) => set("busy_end", v)} />
            <Field label="Health notes" wide>
              {(fid) => <TextArea id={fid} rows={2} maxLength={300} value={String(form.health_notes ?? "")} onChange={(e) => set("health_notes", e.target.value)} />}
            </Field>
          </div>
          <div className="toggle-row">
            <Toggle label="Solo mode" hint="Out of leagues and chat" checked={Boolean(form.solo_mode)} onChange={(v) => set("solo_mode", v)} />
            <Toggle label="Share achievements to the feed" checked={Boolean(form.share_achievements)} onChange={(v) => set("share_achievements", v)} />
          </div>
        </Section>

        <Section title="Account">
          <div className="form-grid">
            <Field label="Email">
              {(fid) => <TextInput id={fid} type="email" value={String(form.email ?? "")} onChange={(e) => set("email", e.target.value)} />}
            </Field>
            <Field label="Date of birth">{(fid) => <TextInput id={fid} value={day(p.date_of_birth)} readOnly />}</Field>
            <Field label="Invite code">{(fid) => <TextInput id={fid} value={p.referral_code ?? "-"} readOnly />}</Field>
            <Field label="Invited by">
              {() => <p className="readonly">{p.referred_by ? <Link to={`/users/${p.referred_by.id}`}>{p.referred_by.username}</Link> : "-"}</p>}
            </Field>
            <Field label="College / company">{() => <p className="readonly">{p.organization?.name ?? "-"}</p>}</Field>
          </div>
          <div className="toggle-row">
            <Toggle
              label="Account active"
              hint="A disabled user can't sign in"
              checked={Boolean(form.is_active)}
              onChange={(v) => set("is_active", v)}
              disabled={user.id === me?.id}
            />
            <Toggle
              label="Staff (admin panel access)"
              hint={me?.is_superuser ? undefined : "Only a superuser can change this"}
              checked={Boolean(form.is_staff)}
              onChange={(v) => set("is_staff", v)}
              disabled={!me?.is_superuser || user.id === me?.id}
            />
          </div>
        </Section>

        <div className="save-bar">
          <span>{changed.length ? `${changed.length} unsaved ${changed.length === 1 ? "change" : "changes"}` : "No changes"}</span>
          <Button kind="ghost" disabled={!changed.length} onClick={() => setForm(original)}>
            Discard changes
          </Button>
          <Button kind="primary" type="submit" busy={saving} disabled={!changed.length}>
            Save changes
          </Button>
        </div>
      </form>

      {activity ? <ActivityBlock activity={activity} /> : <Loading />}

      <NotifyModal open={notifyOpen} onClose={() => setNotifyOpen(false)} userId={user.id} username={user.username} onSent={reloadActivity} />
      <PasswordModal open={passwordOpen} onClose={() => setPasswordOpen(false)} userId={user.id} username={user.username} />
    </>
  );
}

function ActivityBlock({ activity }: { activity: UserActivity }) {
  const navigate = useNavigate();
  return (
    <>
      <Section title="Plans in the last 14 days">
        {activity.plans.length ? (
          <div className="sheet sheet--ruled">
            <table className="register">
              <thead>
                <tr>
                  <th className="margin-cell">Day</th>
                  <th>Role model</th>
                  <th>Made by</th>
                  <th className="align-right">Tasks</th>
                  <th className="align-right">Points</th>
                </tr>
              </thead>
              <tbody>
                {activity.plans.map((plan) => (
                  <tr key={plan.id} className="is-clickable" tabIndex={0} onClick={() => navigate(`/plans/${plan.id}`)} onKeyDown={(e) => e.key === "Enter" && navigate(`/plans/${plan.id}`)}>
                    <td className="margin-cell">
                      <span className="margin-num">{plan.date.slice(8, 10)}</span>
                    </td>
                    <td>{plan.persona ? `${plan.persona.emoji} ${plan.persona.name}` : "-"}</td>
                    <td>{plan.source === "ai" ? <Pill tone="info">AI</Pill> : <Pill tone="muted">Template</Pill>}</td>
                    <td className="align-right">
                      {plan.done_count}/{plan.task_count}
                    </td>
                    <td className="align-right">{num(plan.points_earned)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p className="empty">No plans in the last 14 days.</p>
        )}
      </Section>
      <div className="two-col">
        <Section title="Badges">
          {activity.badges.length ? (
            <ul className="chip-list">
              {activity.badges.map((badge) => (
                <li key={badge.id} className="chip">
                  {badge.code} <small>{day(badge.awarded_at)}</small>
                </li>
              ))}
            </ul>
          ) : (
            <p className="empty">No badges yet.</p>
          )}
        </Section>
        <Section title="Phone (push)">
          {activity.devices.length ? (
            <ul className="plain-list">
              {activity.devices.map((device) => (
                <li key={device.id}>
                  {device.platform || "phone"} {device.app_version ? `v${device.app_version}` : ""}{" "}
                  {device.is_active ? <Pill tone="good">Active</Pill> : <Pill tone="bad">{device.last_error || "Off"}</Pill>} <small>{ago(device.last_seen_at)}</small>
                </li>
              ))}
            </ul>
          ) : (
            <p className="empty">No push registration (old app version or Expo Go).</p>
          )}
        </Section>
      </div>
      <Section title="Recent notifications">
        {activity.notifications.length ? (
          <ul className="plain-list">
            {activity.notifications.map((n) => (
              <li key={n.id}>
                <span className="strong">{n.title}</span> <PushState state={n.push_state} reason={n.push_error} /> <small>{ago(n.created_at)}</small>
              </li>
            ))}
          </ul>
        ) : (
          <p className="empty">No notifications.</p>
        )}
      </Section>
      {activity.journey || activity.mission ? (
        <Section title="Goals">
          <ul className="plain-list">
            {activity.mission ? (
              <li>
                Mission: <span className="strong">{activity.mission.title}</span> ({day(activity.mission.target_date)})
              </li>
            ) : null}
            {activity.journey ? (
              <li>
                Journey: <span className="strong">{activity.journey.title}</span> (started {day(activity.journey.started_on)})
              </li>
            ) : null}
          </ul>
        </Section>
      ) : null}
    </>
  );
}

export function PushState({ state, reason }: { state: string; reason?: string }) {
  if (state === "sent") return <Pill tone="good">Sent</Pill>;
  if (state === "failed") return <Pill tone="bad">Failed{reason ? `: ${reason}` : ""}</Pill>;
  if (state === "pending" || state === "sending") return <Pill tone="warn">Queued</Pill>;
  return <Pill tone="muted">Not pushed{reason ? ` (${SKIP_REASON[reason] ?? reason})` : ""}</Pill>;
}

function NumberField({ label, value, onChange, hint }: { label: string; value: FormState[string]; onChange: (value: number) => void; hint?: string }) {
  return (
    <Field label={label} hint={hint}>
      {(fid) => <TextInput id={fid} type="number" min={0} value={value === null || value === undefined ? "" : String(value)} onChange={(e) => onChange(Number(e.target.value))} />}
    </Field>
  );
}

function TimeField({ label, value, onChange, hint }: { label: string; value: FormState[string]; onChange: (value: string) => void; hint?: string }) {
  return (
    <Field label={label} hint={hint ?? (value ? clock(String(value)) : undefined)}>
      {(fid) => <TextInput id={fid} type="time" value={String(value ?? "")} onChange={(e) => onChange(e.target.value)} />}
    </Field>
  );
}

function NotifyModal({ open, onClose, userId, username, onSent }: { open: boolean; onClose: () => void; userId: number; username: string; onSent: () => void }) {
  const toast = useToast();
  const [title, setTitle] = useState("");
  const [body, setBody] = useState("");
  const [url, setUrl] = useState("/");
  const [busy, setBusy] = useState(false);
  async function send() {
    setBusy(true);
    try {
      await post(`/admin/users/${userId}/notify/`, { title, body, url });
      toast.show(`Notification sent to ${username}.`);
      setTitle("");
      setBody("");
      onSent();
      onClose();
    } catch (err) {
      toast.show(messageOf(err), "error");
    } finally {
      setBusy(false);
    }
  }
  return (
    <Modal
      open={open}
      title={`Notify ${username}`}
      onClose={onClose}
      footer={
        <>
          <Button kind="ghost" onClick={onClose}>
            Cancel
          </Button>
          <Button kind="primary" onClick={send} busy={busy} disabled={!title.trim()}>
            Send
          </Button>
        </>
      }
    >
      <p className="modal-note">It also stays in the app inbox. Write it in the user's language.</p>
      <Field label="Title">{(fid) => <TextInput id={fid} value={title} maxLength={120} onChange={(e) => setTitle(e.target.value)} />}</Field>
      <Field label="Message">{(fid) => <TextArea id={fid} rows={3} value={body} maxLength={300} onChange={(e) => setBody(e.target.value)} />}</Field>
      <Field label="Screen to open on tap">{(fid) => <Select id={fid} value={url} onChange={(e) => setUrl(e.target.value)} options={APP_SCREENS} />}</Field>
    </Modal>
  );
}

function PasswordModal({ open, onClose, userId, username }: { open: boolean; onClose: () => void; userId: number; username: string }) {
  const toast = useToast();
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  async function save() {
    setBusy(true);
    try {
      await post(`/admin/users/${userId}/set-password/`, { password });
      toast.show("Password changed. Share it with the user securely.");
      setPassword("");
      onClose();
    } catch (err) {
      toast.show(messageOf(err), "error");
    } finally {
      setBusy(false);
    }
  }
  return (
    <Modal
      open={open}
      title={`New password for ${username}`}
      onClose={onClose}
      footer={
        <>
          <Button kind="ghost" onClick={onClose}>
            Cancel
          </Button>
          <Button kind="primary" onClick={save} busy={busy} disabled={password.length < 8}>
            Set password
          </Button>
        </>
      }
    >
      <Field label="New password" hint="At least 8 characters, not only numbers.">
        {(fid) => <TextInput id={fid} type="text" autoComplete="new-password" value={password} onChange={(e) => setPassword(e.target.value)} />}
      </Field>
    </Modal>
  );
}
