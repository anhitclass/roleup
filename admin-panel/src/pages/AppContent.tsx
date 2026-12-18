import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

import { DataTable } from "../components/DataTable";
import { Button, Field, Loading, Modal, PageHeader, Pill, Select, TextArea, TextInput, Toggle, useConfirm } from "../components/ui";
import { api, del, get, messageOf, patch, post } from "../lib/api";
import { useAuth } from "../lib/auth";
import { ago, day, num } from "../lib/format";
import { refreshCounts, useFetch } from "../lib/hooks";
import { useMeta } from "../lib/meta";
import { useToast } from "../lib/toast";
import type { ChallengeEntryRow, ChallengeRow, ChallengeTexts, OrgRow, Page, ProgramRow } from "../lib/types";

const LANGS: { key: string; label: string }[] = [
  { key: "hinglish", label: "Hinglish" },
  { key: "hi", label: "Hindi" },
  { key: "en", label: "English" },
];

// ---------------- Challenges ----------------

type ChallengeDraft = Omit<ChallengeRow, "participants" | "completed">;

const NEW_CHALLENGE: ChallengeDraft = { id: 0, slug: "", emoji: "🎯", days: 21, texts: { hinglish: {}, hi: {}, en: {} }, order: 99, is_active: true };

function challengeTitle(texts: ChallengeTexts, slug: string) {
  return texts.hinglish?.title || texts.en?.title || texts.hi?.title || slug;
}

export function Challenges() {
  const toast = useToast();
  const confirm = useConfirm();
  const { me } = useAuth();
  const [editing, setEditing] = useState<ChallengeDraft | null>(null);
  const [entriesFor, setEntriesFor] = useState<ChallengeRow | null>(null);
  const [reloadKey, setReloadKey] = useState(0);

  return (
    <>
      <PageHeader
        title="21-day challenges"
        note="Arena challenges: one small task a day, and a badge for checking in every day. Give texts in all three languages; Hinglish is required."
        actions={
          <Button kind="primary" onClick={() => setEditing(structuredClone(NEW_CHALLENGE))}>
            New challenge
          </Button>
        }
      />
      <DataTable<ChallengeRow>
        endpoint="/admin/challenges/"
        reloadKey={reloadKey}
        searchPlaceholder="Slug"
        onRowClick={(row) => setEditing(structuredClone({ ...row }))}
        margin={(row) => <span className="margin-num">{row.order + 1}</span>}
        filters={[{ param: "is_active", label: "Shown and hidden", options: [{ value: "true", label: "Shown only" }, { value: "false", label: "Hidden only" }] }]}
        columns={[
          {
            key: "title",
            header: "Challenge",
            render: (c) => (
              <span>
                <span aria-hidden>{c.emoji}</span> <span className="strong">{challengeTitle(c.texts, c.slug)}</span>
                <p className="meta-line">{c.texts.hinglish?.task || c.texts.en?.task}</p>
              </span>
            ),
          },
          { key: "days", header: "Days", align: "right", render: (c) => c.days },
          { key: "joined", header: "Joined", align: "right", render: (c) => num(c.participants) },
          { key: "done", header: "Completed", align: "right", render: (c) => (c.participants ? `${num(c.completed)} (${Math.round((c.completed / c.participants) * 100)}%)` : "0") },
          { key: "active", header: "Status", render: (c) => (c.is_active ? <Pill tone="good">Shown in app</Pill> : <Pill tone="muted">Hidden</Pill>) },
        ]}
        actions={(c, reload) => (
          <>
            <Button onClick={() => setEntriesFor(c)}>Participants</Button>
            {me?.is_superuser ? (
              <Button
                kind="ghost"
                onClick={async () => {
                  if (!(await confirm({ title: `Delete ${challengeTitle(c.texts, c.slug)}?`, body: `The progress of ${num(c.participants)} participants will be deleted too. Turning off “Show in app” is usually better.`, confirmLabel: "Delete anyway", tone: "danger" }))) return;
                  try {
                    await del(`/admin/challenges/${c.id}/`);
                    toast.show("Challenge deleted.");
                    reload();
                  } catch (err) {
                    toast.show(messageOf(err), "error");
                  }
                }}
              >
                Delete
              </Button>
            ) : null}
          </>
        )}
      />
      <ChallengeEditor draft={editing} onClose={() => setEditing(null)} onSaved={() => setReloadKey((k) => k + 1)} />
      <ChallengeEntries challenge={entriesFor} onClose={() => setEntriesFor(null)} />
    </>
  );
}

function ChallengeEditor({ draft, onClose, onSaved }: { draft: ChallengeDraft | null; onClose: () => void; onSaved: () => void }) {
  const toast = useToast();
  const [value, setValue] = useState<ChallengeDraft | null>(draft);
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);
  useEffect(() => {
    setValue(draft);
    setProblem(null);
  }, [draft]);

  const update = (patchValue: Partial<ChallengeDraft>) => setValue((current) => (current ? { ...current, ...patchValue } : current));
  const setText = (lang: string, field: "title" | "description" | "task", text: string) =>
    setValue((current) => (current ? { ...current, texts: { ...current.texts, [lang]: { ...(current.texts[lang] ?? {}), [field]: text } } } : current));

  async function save() {
    if (!value) return;
    setBusy(true);
    setProblem(null);
    // Jis bhasha ka title khaali hai use mat bhejo, warna app me khaali title dikhega (Hinglish fallback nahi chalega)
    const texts: ChallengeTexts = {};
    for (const { key } of LANGS) {
      const entry = value.texts[key];
      if (entry?.title?.trim()) texts[key] = { title: entry.title.trim(), description: (entry.description ?? "").trim(), task: (entry.task ?? "").trim() };
    }
    const body = { slug: value.slug, emoji: value.emoji, days: value.days, order: value.order, is_active: value.is_active, texts };
    try {
      await api(value.id ? `/admin/challenges/${value.id}/` : "/admin/challenges/", { method: value.id ? "PATCH" : "POST", body });
      toast.show(value.id ? "Challenge saved." : "Challenge created.");
      onSaved();
      onClose();
    } catch (err) {
      setProblem(messageOf(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <Modal
      open={value !== null}
      wide
      title={value?.id ? `${value.emoji} ${challengeTitle(value.texts, value.slug)}` : "New challenge"}
      onClose={onClose}
      footer={
        <>
          <Button kind="ghost" onClick={onClose}>
            Cancel
          </Button>
          <Button kind="primary" onClick={save} busy={busy} disabled={!value?.slug || !value?.texts.hinglish?.title?.trim()}>
            {value?.id ? "Save changes" : "Create challenge"}
          </Button>
        </>
      }
    >
      {value ? (
        <>
          <div className="form-grid">
            <Field label="Slug" hint="Lowercase letters and -, like no-sugar-21. Don't change it later.">
              {(fid) => <TextInput id={fid} value={value.slug} onChange={(e) => update({ slug: e.target.value.toLowerCase().replace(/[^a-z0-9-]/g, "-") })} />}
            </Field>
            <Field label="Emoji">{(fid) => <TextInput id={fid} value={value.emoji} maxLength={8} onChange={(e) => update({ emoji: e.target.value })} />}</Field>
            <Field label="Days (3-90)">{(fid) => <TextInput id={fid} type="number" min={3} max={90} value={value.days} onChange={(e) => update({ days: Number(e.target.value) })} />}</Field>
            <Field label="Order">{(fid) => <TextInput id={fid} type="number" value={value.order} onChange={(e) => update({ order: Number(e.target.value) })} />}</Field>
          </div>
          <p className="modal-note">Hinglish is required. If Hindi or English is left empty, those users see the Hinglish text.</p>
          <div className="lang-columns">
            {LANGS.map(({ key, label }) => (
              <fieldset key={key} className="list-editor">
                <legend>{label}</legend>
                <Field label="Title">{(fid) => <TextInput id={fid} value={value.texts[key]?.title ?? ""} maxLength={80} onChange={(e) => setText(key, "title", e.target.value)} />}</Field>
                <Field label="Daily task">{(fid) => <TextInput id={fid} value={value.texts[key]?.task ?? ""} maxLength={140} onChange={(e) => setText(key, "task", e.target.value)} />}</Field>
                <Field label="Description">
                  {(fid) => <TextArea id={fid} rows={3} value={value.texts[key]?.description ?? ""} onChange={(e) => setText(key, "description", e.target.value)} />}
                </Field>
              </fieldset>
            ))}
          </div>
          <Toggle label="Show in app" checked={value.is_active} onChange={(is_active) => update({ is_active })} />
          {problem ? (
            <p className="field-error" role="alert">
              {problem}
            </p>
          ) : null}
        </>
      ) : null}
    </Modal>
  );
}

function ChallengeEntries({ challenge, onClose }: { challenge: ChallengeRow | null; onClose: () => void }) {
  const { data, loading } = useFetch<ChallengeEntryRow[]>(challenge ? `/admin/challenges/${challenge.id}/entries/` : null);
  return (
    <Modal open={challenge !== null} wide title={challenge ? `${challenge.emoji} ${challengeTitle(challenge.texts, challenge.slug)}: participants` : ""} onClose={onClose}>
      {loading && !data ? <Loading /> : null}
      {data && data.length === 0 ? <p className="empty">Nobody has joined yet.</p> : null}
      {data && data.length ? (
        <div className="sheet sheet--ruled">
          <table className="register">
            <thead>
              <tr>
                <th className="margin-cell">#</th>
                <th>User</th>
                <th className="align-right">Check-ins</th>
                <th className="align-right">Joined</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {data.map((entry, index) => (
                <tr key={entry.id}>
                  <td className="margin-cell">
                    <span className="margin-num">{index + 1}</span>
                  </td>
                  <td>
                    <Link to={`/users/${entry.user.id}`}>
                      {entry.user.persona_emoji} {entry.user.username}
                    </Link>
                  </td>
                  <td className="align-right">
                    {entry.check_in_count}/{challenge?.days}
                  </td>
                  <td className="align-right">{day(entry.joined_on)}</td>
                  <td>{entry.completed_on ? <Pill tone="good">Completed {day(entry.completed_on)}</Pill> : <Pill tone="muted">Last check-in {day(entry.last_check_in)}</Pill>}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}
    </Modal>
  );
}

// ---------------- Programs ----------------

export function Programs() {
  const meta = useMeta();
  const toast = useToast();
  const confirm = useConfirm();

  async function setStatus(program: ProgramRow, action: "approve" | "reject", reload: () => void) {
    if (action === "reject") {
      const ok = await confirm({
        title: `Reject “${program.title}”?`,
        body: "The creator is notified that the program wasn't approved. People who already joined keep their journey.",
        confirmLabel: "Reject",
        tone: "danger",
      });
      if (!ok) return;
    }
    try {
      await post(`/admin/programs/${program.id}/${action}/`);
      toast.show(action === "approve" ? "Approved. The creator has been notified." : "Rejected.");
      reload();
      refreshCounts();
    } catch (err) {
      toast.show(messageOf(err), "error");
    }
  }

  return (
    <>
      <PageHeader
        title="Creator programs"
        note="90-day programs made by users. Others can only pick them after approval. Reject programs that make medical, diet or money claims."
      />
      <DataTable<ProgramRow>
        endpoint="/admin/programs/"
        initialFilters={{ status: "pending" }}
        searchPlaceholder="Title or creator"
        filters={[
          { param: "status", label: "All statuses", options: [{ value: "pending", label: "Awaiting review" }, { value: "approved", label: "Approved" }, { value: "rejected", label: "Rejected" }] },
          { param: "persona", label: "All role models", options: (meta?.personas ?? []).map((p) => ({ value: p.slug, label: `${p.emoji} ${p.name}` })) },
        ]}
        emptyText="No programs to review."
        columns={[
          {
            key: "program",
            header: "Program",
            render: (p) => (
              <div className="report-content">
                <p className="strong">{p.title}</p>
                {p.description ? <p className="quote">{p.description}</p> : null}
                {p.objectives.length ? (
                  <ol className="objective-list">
                    {p.objectives.map((objective, index) => (
                      <li key={index}>{objective}</li>
                    ))}
                  </ol>
                ) : null}
                <p className="meta-line">
                  <Link to={`/users/${p.creator.id}`}>{p.creator.username}</Link>, {p.persona ? `${p.persona.emoji} ${p.persona.name}` : "no role model"}, {ago(p.created_at)}
                </p>
              </div>
            ),
          },
          { key: "enrolled", header: "Enrolled", align: "right", render: (p) => num(p.enrolled) },
          {
            key: "status",
            header: "Status",
            render: (p) => (p.status === "approved" ? <Pill tone="good">Approved</Pill> : p.status === "rejected" ? <Pill tone="bad">Rejected</Pill> : <Pill tone="warn">Awaiting review</Pill>),
          },
        ]}
        actions={(p, reload) => (
          <>
            {p.status !== "approved" ? (
              <Button kind="approve" onClick={() => setStatus(p, "approve", reload)}>
                ✓ Approve
              </Button>
            ) : null}
            {p.status !== "rejected" ? (
              <Button kind="danger" onClick={() => setStatus(p, "reject", reload)}>
                Reject
              </Button>
            ) : null}
          </>
        )}
      />
    </>
  );
}

// ---------------- Organizations ----------------

export function Organizations() {
  const toast = useToast();
  const confirm = useConfirm();
  const [editing, setEditing] = useState<OrgRow | null>(null);
  const [merging, setMerging] = useState<OrgRow | null>(null);
  const [reloadKey, setReloadKey] = useState(0);
  const refresh = () => setReloadKey((k) => k + 1);

  async function toggleVerified(org: OrgRow, reload: () => void) {
    try {
      await patch(`/admin/organizations/${org.id}/`, { verified: !org.verified });
      toast.show(org.verified ? "Marked as not verified." : "Marked as verified.");
      reload();
    } catch (err) {
      toast.show(messageOf(err), "error");
    }
  }

  return (
    <>
      <PageHeader
        title="Colleges & companies"
        note="Users type their college or company during onboarding. If one place shows up under two names (like “IIT Delhi” and “iit delhi”), merge them."
      />
      <DataTable<OrgRow>
        endpoint="/admin/organizations/"
        reloadKey={reloadKey}
        searchPlaceholder="Name or city"
        filters={[
          { param: "kind", label: "Colleges and companies", options: [{ value: "college", label: "College" }, { value: "company", label: "Company" }] },
          { param: "verified", label: "Verified and not", options: [{ value: "true", label: "Verified only" }, { value: "false", label: "Not verified" }] },
        ]}
        sortOptions={[
          { value: "name", label: "Name (A-Z)" },
          { value: "-member_count", label: "Most members" },
          { value: "-created_at", label: "Newest first" },
        ]}
        columns={[
          { key: "name", header: "Name", render: (o) => <span className="strong">{o.name}</span> },
          { key: "kind", header: "Type", render: (o) => (o.kind === "college" ? "🎓 College" : "💼 Company") },
          { key: "city", header: "City", hideOnMobile: true, render: (o) => o.city || "-" },
          { key: "members", header: "Members", align: "right", render: (o) => num(o.members) },
          { key: "verified", header: "Status", render: (o) => (o.verified ? <Pill tone="good">Verified</Pill> : <Pill tone="muted">Not verified</Pill>) },
        ]}
        actions={(o, reload) => (
          <>
            <Button onClick={() => toggleVerified(o, reload)}>{o.verified ? "Unverify" : "✓ Verify"}</Button>
            <Button onClick={() => setEditing({ ...o })}>Edit</Button>
            <Button onClick={() => setMerging(o)}>Merge</Button>
            <Button
              kind="ghost"
              onClick={async () => {
                if (!(await confirm({ title: `Delete ${o.name}?`, body: `${num(o.members)} users will be left without a college or company. If it's a duplicate, Merge is better.`, confirmLabel: "Delete", tone: "danger" }))) return;
                try {
                  await del(`/admin/organizations/${o.id}/`);
                  toast.show("Deleted.");
                  reload();
                } catch (err) {
                  toast.show(messageOf(err), "error");
                }
              }}
            >
              Delete
            </Button>
          </>
        )}
      />
      <OrgEditor org={editing} onClose={() => setEditing(null)} onSaved={refresh} />
      <OrgMerge org={merging} onClose={() => setMerging(null)} onMerged={refresh} />
    </>
  );
}

function OrgEditor({ org, onClose, onSaved }: { org: OrgRow | null; onClose: () => void; onSaved: () => void }) {
  const toast = useToast();
  const [value, setValue] = useState<OrgRow | null>(org);
  const [busy, setBusy] = useState(false);
  useEffect(() => setValue(org), [org]);

  async function save() {
    if (!value) return;
    setBusy(true);
    try {
      await patch(`/admin/organizations/${value.id}/`, { name: value.name.trim(), city: value.city.trim(), kind: value.kind });
      toast.show("Saved.");
      onSaved();
      onClose();
    } catch (err) {
      toast.show(messageOf(err), "error");
    } finally {
      setBusy(false);
    }
  }

  return (
    <Modal
      open={value !== null}
      title="Edit college or company"
      onClose={onClose}
      footer={
        <>
          <Button kind="ghost" onClick={onClose}>
            Cancel
          </Button>
          <Button kind="primary" onClick={save} busy={busy} disabled={!value?.name.trim()}>
            Save
          </Button>
        </>
      }
    >
      {value ? (
        <>
          <Field label="Name">{(fid) => <TextInput id={fid} value={value.name} maxLength={80} onChange={(e) => setValue({ ...value, name: e.target.value })} />}</Field>
          <Field label="City">{(fid) => <TextInput id={fid} value={value.city} maxLength={60} onChange={(e) => setValue({ ...value, city: e.target.value })} />}</Field>
          <Field label="Type">
            {(fid) => (
              <Select
                id={fid}
                value={value.kind}
                onChange={(e) => setValue({ ...value, kind: e.target.value as OrgRow["kind"] })}
                options={[
                  { value: "college", label: "College" },
                  { value: "company", label: "Company" },
                ]}
              />
            )}
          </Field>
        </>
      ) : null}
    </Modal>
  );
}

function OrgMerge({ org, onClose, onMerged }: { org: OrgRow | null; onClose: () => void; onMerged: () => void }) {
  const toast = useToast();
  const confirm = useConfirm();
  const [search, setSearch] = useState("");
  const [results, setResults] = useState<OrgRow[]>([]);

  useEffect(() => {
    if (!org) return;
    setSearch(org.name.split(" ")[0] ?? "");
  }, [org]);

  useEffect(() => {
    if (!org) return undefined;
    const timer = window.setTimeout(async () => {
      try {
        const page = await get<Page<OrgRow>>("/admin/organizations/", { search, page_size: 10, ordering: "-member_count" });
        setResults(page.results.filter((row) => row.id !== org.id));
      } catch {
        setResults([]);
      }
    }, 250);
    return () => window.clearTimeout(timer);
  }, [search, org]);

  async function merge(target: OrgRow) {
    if (!org) return;
    const ok = await confirm({
      title: `Merge ${org.name} into ${target.name}?`,
      body: `${num(org.members)} users move to ${target.name}, and “${org.name}” is deleted.`,
      confirmLabel: "Merge",
    });
    if (!ok) return;
    try {
      const { moved } = await post<{ moved: number }>(`/admin/organizations/${org.id}/merge/`, { into: target.id });
      toast.show(`${num(moved)} users moved to ${target.name}.`);
      onMerged();
      onClose();
    } catch (err) {
      toast.show(messageOf(err), "error");
    }
  }

  return (
    <Modal open={org !== null} title={org ? `Merge ${org.name} into…` : ""} onClose={onClose}>
      <Field label="Find the correct entry">{(fid) => <TextInput id={fid} type="search" value={search} onChange={(e) => setSearch(e.target.value)} autoFocus />}</Field>
      <ul className="pick-list">
        {results.map((row) => (
          <li key={row.id}>
            <button type="button" onClick={() => merge(row)}>
              <span className="strong">{row.name}</span>
              <small>
                {row.city || "no city"}, {num(row.members)} members{row.verified ? ", verified" : ""}
              </small>
            </button>
          </li>
        ))}
        {!results.length ? <li className="empty">No matches. Try another name.</li> : null}
      </ul>
    </Modal>
  );
}
