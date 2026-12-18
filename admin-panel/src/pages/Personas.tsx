import { useEffect, useMemo, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";

import { DataTable } from "../components/DataTable";
import { Button, ErrorBox, Field, Loading, PageHeader, Pill, Section, Select, Tabs, TextArea, TextInput, Toggle, useConfirm } from "../components/ui";
import { api, del, messageOf, post } from "../lib/api";
import { useAuth } from "../lib/auth";
import { num } from "../lib/format";
import { useFetch } from "../lib/hooks";
import { useToast } from "../lib/toast";
import type { LibraryTask, Persona, PersonaTranslation } from "../lib/types";

const PILLARS = ["body", "mind", "skill", "discipline"];
const PILLAR_LABEL: Record<string, string> = { body: "Body", mind: "Mind", skill: "Skill", discipline: "Discipline" };
const SLOTS = [
  { value: "morning", label: "Morning" },
  { value: "evening", label: "Evening" },
  { value: "night", label: "Night" },
  { value: "any", label: "Any time" },
];
const PROOFS = [
  { value: "none", label: "None" },
  { value: "note", label: "Note" },
  { value: "photo", label: "Photo" },
  { value: "steps", label: "Steps" },
];

export function Personas() {
  const navigate = useNavigate();
  const { me } = useAuth();
  const toast = useToast();
  const confirm = useConfirm();
  const [reloadKey, setReloadKey] = useState(0);

  async function reseed() {
    const ok = await confirm({
      title: "Restore default texts?",
      body: "The texts from backend/personas/seed_data.py are put back on every built-in role model, replacing text edits made here. Role models you created are not affected.",
      confirmLabel: "Restore defaults",
      tone: "danger",
    });
    if (!ok) return;
    try {
      toast.show((await post<{ detail: string }>("/admin/personas/reseed/")).detail);
      setReloadKey((k) => k + 1);
    } catch (err) {
      toast.show(messageOf(err), "error");
    }
  }

  return (
    <>
      <PageHeader
        title="Role models"
        note="The role models users pick in onboarding and under “Change role model”. Government job role models use the “govt” section."
        actions={
          <>
            {me?.is_superuser ? <Button onClick={reseed}>Restore default texts</Button> : null}
            <Button kind="primary" onClick={() => navigate("/personas/new")}>
              New role model
            </Button>
          </>
        }
      />
      <DataTable<Persona>
        endpoint="/admin/personas/"
        reloadKey={reloadKey}
        searchPlaceholder="Name or slug"
        onRowClick={(row) => navigate(`/personas/${row.id}`)}
        margin={(row) => <span className="margin-num">{row.order + 1}</span>}
        filters={[
          { param: "category", label: "Both sections", options: [{ value: "general", label: "Role models" }, { value: "govt", label: "Government jobs" }] },
          { param: "is_active", label: "Shown and hidden", options: [{ value: "true", label: "Shown only" }, { value: "false", label: "Hidden only" }] },
        ]}
        sortOptions={[
          { value: "order", label: "App order" },
          { value: "-users", label: "Most users" },
          { value: "name", label: "Name" },
        ]}
        columns={[
          {
            key: "name",
            header: "Role model",
            render: (p) => (
              <span className="persona-cell">
                <span className="swatch" style={{ background: p.color }} aria-hidden />
                <span aria-hidden>{p.emoji}</span> <span className="strong">{p.name}</span>
                {p.creator_name ? <span className="tag">✨ {p.creator_name}</span> : null}
              </span>
            ),
          },
          { key: "slug", header: "Slug", hideOnMobile: true, render: (p) => <code>{p.slug}</code> },
          { key: "category", header: "Section", render: (p) => (p.category === "govt" ? "🏛️ Government jobs" : "Role models") },
          { key: "tasks", header: "Tasks", align: "right", render: (p) => p.task_library.length },
          { key: "users", header: "Users", align: "right", render: (p) => num(p.users) },
          { key: "active", header: "Status", render: (p) => (p.is_active ? <Pill tone="good">Shown in app</Pill> : <Pill tone="muted">Hidden</Pill>) },
        ]}
      />
    </>
  );
}

const EMPTY_PERSONA: Persona = {
  id: 0,
  slug: "",
  category: "govt",
  name: "",
  emoji: "🎯",
  color: "#1D2B64",
  tagline: "",
  description: "",
  coach_name: "",
  coach_lines: ["", "", ""],
  pillar_focus: { mind: 0.4, skill: 0.3, discipline: 0.2, body: 0.1 },
  level_names: ["Aspirant", "", "", "", "Legend"],
  task_library: [],
  ai_brief: "",
  translations: { en: { tasks: {} }, hi: { tasks: {} } },
  creator_name: "",
  creator_bio: "",
  order: 99,
  is_active: true,
  users: 0,
};

function blankTask(index: number): LibraryTask {
  return { key: `task_${index + 1}`, title: "", why: "", pillar: "mind", duration: 20, points: 15, slot: "any", proof: "none" };
}

type Lang = "en" | "hi";

export function PersonaEditor() {
  const { id } = useParams();
  const isNew = id === "new";
  const navigate = useNavigate();
  const toast = useToast();
  const confirm = useConfirm();
  const { me } = useAuth();
  const { data, error, reload } = useFetch<Persona>(isNew ? null : `/admin/personas/${id}/`);
  const [draft, setDraft] = useState<Persona | null>(isNew ? structuredClone(EMPTY_PERSONA) : null);
  const [tab, setTab] = useState<"basics" | "tasks" | "en" | "hi" | "ai">("basics");
  const [saving, setSaving] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);

  useEffect(() => {
    if (data) setDraft(structuredClone(data));
  }, [data]);

  const dirty = useMemo(() => (isNew ? true : JSON.stringify(draft) !== JSON.stringify(data)), [draft, data, isNew]);

  if (error && !draft) return <ErrorBox message={error} onRetry={reload} />;
  if (!draft) return <Loading />;

  const update = (patch: Partial<Persona>) => setDraft((current) => (current ? { ...current, ...patch } : current));
  const updateTask = (index: number, patch: Partial<LibraryTask>) =>
    update({ task_library: draft.task_library.map((task, i) => (i === index ? { ...task, ...patch } : task)) });
  const updateLang = (lang: Lang, patch: Partial<PersonaTranslation>) =>
    update({ translations: { ...draft.translations, [lang]: { ...(draft.translations[lang] ?? {}), ...patch } } });

  async function save() {
    if (!draft) return;
    setSaving(true);
    setProblem(null);
    const { id: _id, users: _users, ...rest } = draft;
    void _id;
    void _users;
    const body = { ...rest, coach_lines: rest.coach_lines.filter((line) => line.trim()), translations: cleanTranslations(draft) };
    try {
      const saved = await api<Persona>(isNew ? "/admin/personas/" : `/admin/personas/${draft.id}/`, { method: isNew ? "POST" : "PATCH", body });
      toast.show(`${saved.name} saved.`);
      if (isNew) navigate(`/personas/${saved.id}`, { replace: true });
      else void reload();
    } catch (err) {
      setProblem(messageOf(err));
    } finally {
      setSaving(false);
    }
  }

  async function remove() {
    if (!draft) return;
    const ok = await confirm({
      title: `Delete ${draft.name}?`,
      body: `${num(draft.users)} users will be left without a role model, and creator programs for this role model will be deleted too. Turning off “Show in app” is usually better.`,
      confirmLabel: "Delete anyway",
      tone: "danger",
    });
    if (!ok) return;
    try {
      await del(`/admin/personas/${draft.id}/`);
      toast.show("Role model deleted.");
      navigate("/personas");
    } catch (err) {
      toast.show(messageOf(err), "error");
    }
  }

  const keys = draft.task_library.map((task) => task.key);

  return (
    <>
      <PageHeader
        title={isNew ? "New role model" : `${draft.emoji} ${draft.name || "Role model"}`}
        note={isNew ? "Fill in the basics, add at least 3 tasks, then save." : `${num(draft.users)} users have this role model.`}
        actions={
          !isNew && me?.is_superuser ? (
            <Button kind="danger" onClick={remove}>
              Delete
            </Button>
          ) : undefined
        }
      />

      <div className="editor-layout">
        <div>
          <Tabs
            value={tab}
            onChange={setTab}
            tabs={[
              { key: "basics", label: "Basics" },
              { key: "tasks", label: "Tasks", count: draft.task_library.length },
              { key: "en", label: "English" },
              { key: "hi", label: "Hindi" },
              { key: "ai", label: "AI brief" },
            ]}
          />

          {tab === "basics" ? (
            <Section note="Base texts are in Hinglish, the app's default language. English and Hindi have their own tabs.">
              <div className="form-grid">
                <Field label="Name">{(fid) => <TextInput id={fid} value={draft.name} maxLength={60} onChange={(e) => update({ name: e.target.value })} />}</Field>
                <Field label="Slug" hint="Used in URLs and code: lowercase letters and -, like state-psc. Don't change it later.">
                  {(fid) => <TextInput id={fid} value={draft.slug} onChange={(e) => update({ slug: e.target.value.toLowerCase().replace(/[^a-z0-9-]/g, "-") })} />}
                </Field>
                <Field label="Section">
                  {(fid) => (
                    <Select
                      id={fid}
                      value={draft.category}
                      onChange={(e) => update({ category: e.target.value as Persona["category"] })}
                      options={[
                        { value: "general", label: "Role models" },
                        { value: "govt", label: "🏛️ Government jobs" },
                      ]}
                    />
                  )}
                </Field>
                <Field label="Emoji">{(fid) => <TextInput id={fid} value={draft.emoji} maxLength={8} onChange={(e) => update({ emoji: e.target.value })} />}</Field>
                <Field label="Colour" hint="Used for the card and header in the app">
                  {(fid) => (
                    <span className="color-field">
                      <input type="color" aria-label="Pick a colour" value={draft.color} onChange={(e) => update({ color: e.target.value.toUpperCase() })} />
                      <TextInput id={fid} value={draft.color} maxLength={7} onChange={(e) => update({ color: e.target.value })} />
                    </span>
                  )}
                </Field>
                <Field label="Order" hint="Position within its section">
                  {(fid) => <TextInput id={fid} type="number" value={draft.order} onChange={(e) => update({ order: Number(e.target.value) })} />}
                </Field>
                <Field label="Tagline" wide>{(fid) => <TextInput id={fid} value={draft.tagline} maxLength={140} onChange={(e) => update({ tagline: e.target.value })} />}</Field>
                <Field label="Description" wide>{(fid) => <TextArea id={fid} rows={2} value={draft.description} onChange={(e) => update({ description: e.target.value })} />}</Field>
                <Field label="Coach name">{(fid) => <TextInput id={fid} value={draft.coach_name} maxLength={60} onChange={(e) => update({ coach_name: e.target.value })} />}</Field>
              </div>
              <ListEditor label="Coach lines (one is shown each day)" values={draft.coach_lines} onChange={(coach_lines) => update({ coach_lines })} />
              <LevelEditor values={draft.level_names} onChange={(level_names) => update({ level_names })} />
              <PillarEditor value={draft.pillar_focus} onChange={(pillar_focus) => update({ pillar_focus })} />
              <div className="form-grid">
                <Field label="Creator name" hint="Only with the creator's written permission. The app shows “✨ name's routine”.">
                  {(fid) => <TextInput id={fid} value={draft.creator_name} maxLength={80} onChange={(e) => update({ creator_name: e.target.value })} />}
                </Field>
                <Field label="Creator bio">{(fid) => <TextInput id={fid} value={draft.creator_bio} maxLength={200} onChange={(e) => update({ creator_bio: e.target.value })} />}</Field>
              </div>
              <Toggle label="Show in app" hint="When off, new users can't pick it; existing users keep it" checked={draft.is_active} onChange={(is_active) => update({ is_active })} />
            </Section>
          ) : null}

          {tab === "tasks" ? (
            <Section note="Without an AI key (or when AI fails), plans are made from these tasks. Words like diet, fasting and supplements are not allowed.">
              <div className="task-editor">
                {draft.task_library.map((task, index) => (
                  <fieldset key={index} className="task-card">
                    <legend>
                      <span className="margin-num">{index + 1}</span> {task.title || "New task"}
                    </legend>
                    <div className="form-grid form-grid--tight">
                      <Field label="Key" hint="Translations are linked by this key">
                        {(fid) => <TextInput id={fid} value={task.key} onChange={(e) => updateTask(index, { key: e.target.value.toLowerCase().replace(/[^a-z0-9_]/g, "_") })} />}
                      </Field>
                      <Field label="Pillar">
                        {(fid) => <Select id={fid} value={task.pillar} onChange={(e) => updateTask(index, { pillar: e.target.value })} options={PILLARS.map((p) => ({ value: p, label: PILLAR_LABEL[p] }))} />}
                      </Field>
                      <Field label="When">{(fid) => <Select id={fid} value={task.slot} onChange={(e) => updateTask(index, { slot: e.target.value })} options={SLOTS} />}</Field>
                      <Field label="Proof">{(fid) => <Select id={fid} value={task.proof} onChange={(e) => updateTask(index, { proof: e.target.value })} options={PROOFS} />}</Field>
                      <Field label="Minutes (5-120)">
                        {(fid) => <TextInput id={fid} type="number" min={5} max={120} value={task.duration} onChange={(e) => updateTask(index, { duration: Number(e.target.value) })} />}
                      </Field>
                      <Field label="Points (5-30)">
                        {(fid) => <TextInput id={fid} type="number" min={5} max={30} value={task.points} onChange={(e) => updateTask(index, { points: Number(e.target.value) })} />}
                      </Field>
                      <Field label="Title (Hinglish)" wide>{(fid) => <TextInput id={fid} value={task.title} maxLength={140} onChange={(e) => updateTask(index, { title: e.target.value })} />}</Field>
                      <Field label="Why (one line)" wide>{(fid) => <TextInput id={fid} value={task.why} maxLength={240} onChange={(e) => updateTask(index, { why: e.target.value })} />}</Field>
                    </div>
                    <Button kind="ghost" onClick={() => update({ task_library: draft.task_library.filter((_, i) => i !== index) })}>
                      Remove task
                    </Button>
                  </fieldset>
                ))}
              </div>
              <Button onClick={() => update({ task_library: [...draft.task_library, blankTask(draft.task_library.length)] })}>Add task</Button>
            </Section>
          ) : null}

          {tab === "en" || tab === "hi" ? <TranslationEditor lang={tab} draft={draft} keys={keys} onChange={(patch) => updateLang(tab, patch)} /> : null}

          {tab === "ai" ? (
            <Section note="This English brief is sent to Claude when it writes a plan. Describe the archetype's routine, not a real person.">
              <Field label="AI brief (English)" wide>
                {(fid) => <TextArea id={fid} rows={8} value={draft.ai_brief} onChange={(e) => update({ ai_brief: e.target.value })} />}
              </Field>
            </Section>
          ) : null}

          {problem ? (
            <div className="error-box" role="alert">
              <p>{problem}</p>
            </div>
          ) : null}
          <div className="save-bar">
            <span>{dirty ? "Unsaved changes" : "All changes saved"}</span>
            {!isNew ? (
              <Button kind="ghost" disabled={!dirty} onClick={() => data && setDraft(structuredClone(data))}>
                Discard changes
              </Button>
            ) : null}
            <Button kind="primary" onClick={save} busy={saving} disabled={!dirty}>
              {isNew ? "Create role model" : "Save changes"}
            </Button>
          </div>
        </div>

        <aside className="phone-preview" aria-label="Preview in the app">
          <p className="preview-label">How the card looks in the app</p>
          <div className="persona-card" style={{ borderLeftColor: draft.color }}>
            <span className="persona-card-emoji" aria-hidden>
              {draft.emoji}
            </span>
            <strong>{draft.name || "Name"}</strong>
            <span>{draft.tagline || "Tagline"}</span>
            {draft.creator_name ? <small>✨ {draft.creator_name}'s routine</small> : null}
          </div>
          <p className="preview-label">Section: {draft.category === "govt" ? "🏛️ Government jobs" : "Role models"}</p>
        </aside>
      </div>
    </>
  );
}

/**
 * Khaali translation fields hatao: khaali text app me khaali dikhta, isliye wahan Hinglish fallback chahiye.
 * Coach lines/levels tabhi bhejo jab sab bhare hon; library se hata hua task bhi translations se hatao.
 */
function cleanTranslations(draft: Persona): Persona["translations"] {
  const keys = new Set(draft.task_library.map((task) => task.key));
  const result: Persona["translations"] = {};
  for (const lang of ["en", "hi"] as Lang[]) {
    const data = draft.translations[lang];
    if (!data) continue;
    const clean: PersonaTranslation = {};
    for (const field of ["name", "tagline", "description", "coach_name"] as const) {
      if (data[field]?.trim()) clean[field] = data[field]!.trim();
    }
    const lines = (data.coach_lines ?? []).slice(0, draft.coach_lines.length);
    if (lines.length && lines.length === draft.coach_lines.filter((l) => l.trim()).length && lines.every((l) => l.trim())) clean.coach_lines = lines;
    if ((data.level_names ?? []).length === 5 && data.level_names!.every((l) => l.trim())) clean.level_names = data.level_names;
    const tasks: Record<string, [string, string]> = {};
    for (const [key, pair] of Object.entries(data.tasks ?? {})) {
      if (keys.has(key) && pair[0]?.trim()) tasks[key] = [pair[0].trim(), (pair[1] ?? "").trim()];
    }
    clean.tasks = tasks;
    result[lang] = clean;
  }
  return result;
}

function ListEditor({ label, values, onChange }: { label: string; values: string[]; onChange: (values: string[]) => void }) {
  return (
    <fieldset className="list-editor">
      <legend>{label}</legend>
      {values.map((value, index) => (
        <div key={index} className="list-row">
          <TextInput aria-label={`${label} ${index + 1}`} value={value} onChange={(e) => onChange(values.map((v, i) => (i === index ? e.target.value : v)))} />
          <Button kind="ghost" aria-label="Remove line" onClick={() => onChange(values.filter((_, i) => i !== index))}>
            Remove
          </Button>
        </div>
      ))}
      <Button kind="ghost" onClick={() => onChange([...values, ""])}>
        Add line
      </Button>
    </fieldset>
  );
}

function LevelEditor({ values, onChange }: { values: string[]; onChange: (values: string[]) => void }) {
  const five = [0, 1, 2, 3, 4].map((i) => values[i] ?? "");
  const xp = ["0", "1,000", "3,000", "7,000", "15,000"];
  return (
    <fieldset className="list-editor">
      <legend>Names of the 5 levels (by XP)</legend>
      <div className="level-grid">
        {five.map((value, index) => (
          <Field key={index} label={`Level ${index + 1} (${xp[index]} XP)`}>
            {(fid) => <TextInput id={fid} value={value} onChange={(e) => onChange(five.map((v, i) => (i === index ? e.target.value : v)))} />}
          </Field>
        ))}
      </div>
    </fieldset>
  );
}

function PillarEditor({ value, onChange }: { value: Record<string, number>; onChange: (value: Record<string, number>) => void }) {
  const total = PILLARS.reduce((sum, p) => sum + (value[p] ?? 0), 0);
  return (
    <fieldset className="list-editor">
      <legend>Weight of each pillar (plans pick tasks by this)</legend>
      <div className="level-grid">
        {PILLARS.map((pillar) => (
          <Field key={pillar} label={`${PILLAR_LABEL[pillar]} ${total ? Math.round(((value[pillar] ?? 0) / total) * 100) : 0}%`}>
            {(fid) => (
              <TextInput id={fid} type="number" step={0.05} min={0} max={1} value={value[pillar] ?? 0} onChange={(e) => onChange({ ...value, [pillar]: Number(e.target.value) })} />
            )}
          </Field>
        ))}
      </div>
    </fieldset>
  );
}

function TranslationEditor({ lang, draft, keys, onChange }: { lang: Lang; draft: Persona; keys: string[]; onChange: (patch: Partial<PersonaTranslation>) => void }) {
  const data = draft.translations[lang] ?? {};
  const tasks = data.tasks ?? {};
  const label = lang === "en" ? "English" : "Hindi";
  const lines = draft.coach_lines.map((_, i) => data.coach_lines?.[i] ?? "");
  const levels = [0, 1, 2, 3, 4].map((i) => data.level_names?.[i] ?? "");
  const missing = keys.filter((key) => !tasks[key]?.[0]);
  return (
    <Section note={`Users who use the app in ${label} see these texts. Empty fields fall back to the Hinglish text.${missing.length ? ` ${missing.length} ${missing.length === 1 ? "task still needs" : "tasks still need"} ${label} text.` : ""}`}>
      <div className="form-grid">
        <Field label={`Name (${label})`}>{(fid) => <TextInput id={fid} value={data.name ?? ""} placeholder={draft.name} onChange={(e) => onChange({ name: e.target.value })} />}</Field>
        <Field label="Coach name">{(fid) => <TextInput id={fid} value={data.coach_name ?? ""} placeholder={draft.coach_name} onChange={(e) => onChange({ coach_name: e.target.value })} />}</Field>
        <Field label="Tagline" wide>{(fid) => <TextInput id={fid} value={data.tagline ?? ""} placeholder={draft.tagline} onChange={(e) => onChange({ tagline: e.target.value })} />}</Field>
        <Field label="Description" wide>{(fid) => <TextArea id={fid} rows={2} value={data.description ?? ""} placeholder={draft.description} onChange={(e) => onChange({ description: e.target.value })} />}</Field>
      </div>
      <fieldset className="list-editor">
        <legend>Coach lines</legend>
        {lines.map((value, index) => (
          <TextInput key={index} aria-label={`Coach line ${index + 1}`} value={value} placeholder={draft.coach_lines[index]} onChange={(e) => onChange({ coach_lines: lines.map((v, i) => (i === index ? e.target.value : v)) })} />
        ))}
      </fieldset>
      <fieldset className="list-editor">
        <legend>Levels</legend>
        <div className="level-grid">
          {levels.map((value, index) => (
            <TextInput key={index} aria-label={`Level ${index + 1}`} value={value} placeholder={draft.level_names[index]} onChange={(e) => onChange({ level_names: levels.map((v, i) => (i === index ? e.target.value : v)) })} />
          ))}
        </div>
      </fieldset>
      <fieldset className="list-editor">
        <legend>Tasks</legend>
        {draft.task_library.map((task) => {
          const pair = tasks[task.key] ?? ["", ""];
          const setPair = (next: [string, string]) => onChange({ tasks: { ...tasks, [task.key]: next } });
          return (
            <div key={task.key} className="translation-row">
              <p className="translation-source">
                <code>{task.key}</code> {task.title}
              </p>
              <TextInput aria-label={`${task.key} title`} value={pair[0]} placeholder="Title" onChange={(e) => setPair([e.target.value, pair[1]])} />
              <TextInput aria-label={`${task.key} why`} value={pair[1]} placeholder="Why" onChange={(e) => setPair([pair[0], e.target.value])} />
            </div>
          );
        })}
      </fieldset>
    </Section>
  );
}
