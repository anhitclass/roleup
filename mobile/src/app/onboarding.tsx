import { useEffect, useMemo, useState, type ReactNode } from "react";
import { ActivityIndicator, Pressable, ScrollView, StyleSheet, TextInput, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";

import { useI18n } from "../i18n";
import { api, messageOf } from "../lib/api";
import { useAuth } from "../lib/auth";
import { groupPersonas } from "../lib/personas";
import { clock12, sleepHours } from "../lib/time";
import type { Intensity, OnboardingPayload, Persona } from "../lib/types";
import { Button } from "../ui/Button";
import { Choice, type Option } from "../ui/Choice";
import { ProgressBar } from "../ui/ProgressBar";
import { colors, fonts } from "../ui/theme";
import { Txt } from "../ui/Txt";

const BUSY_RANGES: [string, string][] = [
  ["08:00", "14:00"],
  ["09:00", "16:00"],
  ["09:00", "17:00"],
  ["10:00", "18:00"],
  ["10:00", "19:00"],
];
const WAKE = ["05:00", "05:30", "06:00", "06:30", "07:00", "07:30", "08:00", "08:30"];
const SLEEP = ["21:30", "22:00", "22:30", "23:00", "23:30", "00:00", "00:30"];

type Answers = {
  persona?: string;
  occupation?: string;
  busy?: string;
  wake?: string;
  sleep?: string;
  free?: number;
  fitness?: string;
  goal?: string;
  intensity?: Intensity;
  health: string;
};

const STEPS = 5;

export default function OnboardingScreen() {
  const { t, lang } = useI18n();
  const { setProfile } = useAuth();
  const [step, setStep] = useState(0);
  const [answers, setAnswers] = useState<Answers>({ health: "" });
  const [personas, setPersonas] = useState<Persona[] | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  const set = <K extends keyof Answers>(key: K, value: Answers[K]) => setAnswers((prev) => ({ ...prev, [key]: value }));

  useEffect(() => {
    api
      .personas()
      .then(setPersonas)
      .catch((error) => setLoadError(messageOf(error)));
  }, [lang]);

  const options = useMemo(
    () => ({
      occupations: [
        { value: "student", label: t("occStudent") },
        { value: "job", label: t("occJob") },
        { value: "business", label: t("occBusiness") },
        { value: "other", label: t("occOther") },
      ] as Option<string>[],
      busy: [
        ...BUSY_RANGES.map(([from, to]) => ({
          value: `${from}-${to}`,
          label: t("timeRange", { from: clock12(from), to: clock12(to) }),
        })),
        { value: "none", label: t("noFixedTime") },
      ] as Option<string>[],
      wake: WAKE.map((value) => ({ value, label: clock12(value) })) as Option<string>[],
      sleep: SLEEP.map((value) => ({ value, label: clock12(value) })) as Option<string>[],
      free: [
        { value: 30, label: t("free30") },
        { value: 60, label: t("free60") },
        { value: 90, label: t("free90") },
        { value: 120, label: t("free120") },
        { value: 180, label: t("free180") },
      ] as Option<number>[],
      fitness: [
        { value: "beginner", label: t("fitBeginner"), hint: t("fitBeginnerHint") },
        { value: "active", label: t("fitActive"), hint: t("fitActiveHint") },
        { value: "regular", label: t("fitRegular"), hint: t("fitRegularHint") },
      ] as Option<string>[],
      goals: [
        { value: "fitness", label: t("goalFitness") },
        { value: "exam", label: t("goalExam") },
        { value: "discipline", label: t("goalDiscipline") },
        { value: "career", label: t("goalCareer") },
      ] as Option<string>[],
      intensity: [
        { value: "easy", label: t("intEasy"), hint: t("intEasyHint") },
        { value: "normal", label: t("intNormal"), hint: t("intNormalHint") },
        { value: "pro", label: t("intPro"), hint: t("intProHint") },
      ] as Option<Intensity>[],
    }),
    [t],
  );

  const hours = answers.wake && answers.sleep ? sleepHours(answers.wake, answers.sleep) : null;
  const persona = useMemo(() => personas?.find((item) => item.slug === answers.persona), [personas, answers.persona]);

  const ready = [
    Boolean(answers.persona),
    Boolean(answers.occupation && answers.busy),
    Boolean(answers.wake && answers.sleep),
    Boolean(answers.free && answers.fitness),
    Boolean(answers.goal && answers.intensity),
  ][step];

  async function finish() {
    const [busyStart, busyEnd] = answers.busy && answers.busy !== "none" ? answers.busy.split("-") : [null, null];
    const payload: OnboardingPayload = {
      language: lang ?? "hinglish",
      persona_slug: answers.persona ?? "",
      occupation: answers.occupation ?? "other",
      busy_start: busyStart,
      busy_end: busyEnd,
      wake_time: answers.wake ?? "06:30",
      sleep_time: answers.sleep ?? "22:30",
      free_minutes: answers.free ?? 60,
      fitness_level: answers.fitness ?? "beginner",
      goal: answers.goal ?? "discipline",
      intensity: answers.intensity ?? "normal",
      health_notes: answers.health.trim(),
    };
    setSaving(true);
    setSubmitError(null);
    try {
      setProfile(await api.onboarding(payload));
    } catch (error) {
      setSubmitError(messageOf(error));
      setSaving(false);
    }
  }

  return (
    <SafeAreaView style={styles.safe}>
      <View style={styles.top}>
        <Txt variant="small">{t("questionOf", { n: step + 1, total: STEPS })}</Txt>
        <ProgressBar value={(step + 1) / STEPS} />
      </View>

      <ScrollView contentContainerStyle={styles.body} keyboardShouldPersistTaps="handled">
        {step === 0 ? (
          <Section title={t("personaTitle")} note={t("personaNote")}>
            {loadError ? <Txt variant="hand">{loadError}</Txt> : null}
            {!personas && !loadError ? <ActivityIndicator color={colors.ink} /> : null}
            {groupPersonas(personas ?? []).map((section) => (
              <View key={section.key} style={styles.personaSection}>
                <Txt variant="heading" style={styles.sectionTitle}>
                  {t(section.title)}
                </Txt>
                <Txt variant="small" style={styles.sectionNote}>
                  {t(section.note)}
                </Txt>
                <View style={styles.grid}>
                  {section.items.map((item) => {
                    const selected = answers.persona === item.slug;
                    return (
                      <Pressable
                        key={item.slug}
                        onPress={() => set("persona", item.slug)}
                        accessibilityRole="radio"
                        accessibilityState={{ selected }}
                        accessibilityLabel={`${item.name}. ${item.tagline}`}
                        style={[styles.card, { borderLeftColor: item.color }, selected && styles.cardOn]}
                      >
                        <Txt style={styles.cardEmoji}>{item.emoji}</Txt>
                        <Txt variant="heading">{item.name}</Txt>
                        <Txt variant="small">{item.tagline}</Txt>
                        {item.creator_name ? (
                          <Txt variant="small" style={styles.creator}>
                            {t("creatorBy", { name: item.creator_name })}
                          </Txt>
                        ) : null}
                        {selected ? <Txt variant="marks" style={styles.cardTick}>✓</Txt> : null}
                      </Pressable>
                    );
                  })}
                </View>
              </View>
            ))}
          </Section>
        ) : null}

        {step === 1 ? (
          <>
            <Section title={t("occupationTitle")}>
              <Choice
                options={options.occupations}
                value={answers.occupation}
                onChange={(value) => {
                  set("occupation", value);
                  if (value === "other" && !answers.busy) set("busy", "none");
                }}
              />
            </Section>
            <Section title={t("busyTitle")} note={t("busyNote")}>
              <Choice options={options.busy} value={answers.busy} onChange={(value) => set("busy", value)} />
            </Section>
          </>
        ) : null}

        {step === 2 ? (
          <>
            <Section title={t("wakeTitle")}>
              <Choice options={options.wake} value={answers.wake} onChange={(value) => set("wake", value)} />
            </Section>
            <Section title={t("sleepTitle")}>
              <Choice options={options.sleep} value={answers.sleep} onChange={(value) => set("sleep", value)} />
            </Section>
            {hours !== null ? (
              <Txt variant="hand" style={hours < 7 ? styles.warn : styles.ok}>
                {hours < 7 ? t("sleepShort", { hours }) : t("sleepGood", { hours })}
              </Txt>
            ) : null}
          </>
        ) : null}

        {step === 3 ? (
          <>
            <Section title={t("freeTitle")}>
              <Choice options={options.free} value={answers.free} onChange={(value) => set("free", value)} />
            </Section>
            <Section title={t("fitnessTitle")}>
              <Choice options={options.fitness} value={answers.fitness} onChange={(value) => set("fitness", value)} />
            </Section>
          </>
        ) : null}

        {step === 4 ? (
          <>
            <Section title={t("goalTitle")}>
              <Choice options={options.goals} value={answers.goal} onChange={(value) => set("goal", value)} />
            </Section>
            <Section title={t("intensityTitle")}>
              <Choice options={options.intensity} value={answers.intensity} onChange={(value) => set("intensity", value)} />
            </Section>
            <Section title={t("healthTitle")} note={t("healthNote")}>
              <TextInput
                value={answers.health}
                onChangeText={(value) => set("health", value)}
                placeholder={t("healthPlaceholder")}
                placeholderTextColor={colors.pencil}
                maxLength={300}
                style={styles.input}
                accessibilityLabel={t("healthLabel")}
              />
            </Section>
            <Txt variant="small" style={styles.disclaimer}>
              {t("healthDisclaimer")}
            </Txt>
            {persona ? (
              <Txt variant="hand" style={styles.summary}>
                {t("coachReady", { emoji: persona.emoji, coach: persona.coach_name, persona: persona.name })}
              </Txt>
            ) : null}
            {submitError ? <Txt variant="hand">{submitError}</Txt> : null}
          </>
        ) : null}
      </ScrollView>

      <View style={styles.footer}>
        {step > 0 ? (
          <View style={styles.back}>
            <Button label={t("back")} kind="outline" onPress={() => setStep((value) => value - 1)} />
          </View>
        ) : null}
        <View style={styles.next}>
          {step < STEPS - 1 ? (
            <Button label={t("next")} onPress={() => setStep((value) => value + 1)} disabled={!ready} />
          ) : (
            <Button label={t("makePlan")} onPress={finish} disabled={!ready} loading={saving} />
          )}
        </View>
      </View>
    </SafeAreaView>
  );
}

function Section({ title, note, children }: { title: string; note?: string; children: ReactNode }) {
  return (
    <View style={styles.section}>
      <Txt variant="heading">{title}</Txt>
      {note ? <Txt variant="small" style={styles.note}>{note}</Txt> : null}
      <View style={styles.sectionBody}>{children}</View>
    </View>
  );
}

const styles = StyleSheet.create({
  creator: { color: "#6A4FE0" },
  safe: { flex: 1, backgroundColor: colors.paper },
  top: { paddingHorizontal: 24, paddingTop: 12, gap: 6 },
  body: { padding: 24, paddingBottom: 32 },
  section: { marginBottom: 28 },
  note: { marginTop: 2 },
  sectionBody: { marginTop: 14 },
  personaSection: { marginBottom: 22 },
  sectionTitle: { fontSize: 19 },
  sectionNote: { marginBottom: 10 },
  grid: { flexDirection: "row", flexWrap: "wrap", gap: 12 },
  card: {
    width: "47%",
    flexGrow: 1,
    minHeight: 150,
    padding: 14,
    borderRadius: 14,
    borderWidth: 1.5,
    borderLeftWidth: 6,
    borderColor: colors.rule,
    backgroundColor: colors.white,
    gap: 2,
  },
  cardOn: { borderColor: colors.ink, backgroundColor: colors.paperDeep },
  cardEmoji: { fontSize: 36, lineHeight: 44 },
  cardTick: { position: "absolute", top: 8, right: 12 },
  warn: { marginTop: -8 },
  ok: { marginTop: -8, color: colors.tick },
  input: {
    fontFamily: fonts.hand,
    fontSize: 19,
    color: colors.ink,
    paddingVertical: 8,
    borderBottomWidth: 1.5,
    borderBottomColor: colors.ink,
  },
  summary: { color: colors.ink },
  disclaimer: { marginTop: -12, marginBottom: 20 },
  footer: {
    flexDirection: "row",
    gap: 12,
    paddingHorizontal: 24,
    paddingVertical: 12,
    borderTopWidth: 1,
    borderTopColor: colors.rule,
    backgroundColor: colors.paper,
  },
  back: { flex: 1 },
  next: { flex: 2 },
});
