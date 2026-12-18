import Constants from "expo-constants";
import { router, useFocusEffect } from "expo-router";
import * as Updates from "expo-updates";
import { useCallback, useEffect, useRef, useState, type ReactNode } from "react";
import { ActivityIndicator, Alert, Linking, Modal, Pressable, RefreshControl, ScrollView, StyleSheet, Switch, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";

import { useI18n, type Lang } from "../../i18n";
import { api, legalUrl, messageOf } from "../../lib/api";
import { useAuth } from "../../lib/auth";
import type { Badge, Persona, Pillar, ProfilePatch, WeekStats } from "../../lib/types";
import { Button } from "../../ui/Button";
import { Choice, type Option } from "../../ui/Choice";
import { HeroCard } from "../../ui/HeroCard";
import { PaperBackground } from "../../ui/PaperBackground";
import { personaGradient } from "../../ui/gradients";
import { ProgressBar } from "../../ui/ProgressBar";
import type { StringKey } from "../../i18n";
import { colors } from "../../ui/theme";
import { Txt } from "../../ui/Txt";
import { useToast } from "../../ui/useToast";
import { useNotifications } from "../../lib/notifications";
import { forgetPushToken } from "../../lib/push";
import { disableReminders, enableReminders, remindersOn } from "../../lib/reminders";
import { groupPersonas } from "../../lib/personas";
import { shareViewAsImage } from "../../lib/share";
import { ShareCard, type CardRef } from "../../ui/ShareCard";

const PILLAR_KEY: Record<Pillar, StringKey> = {
  body: "pillarBody",
  mind: "pillarMind",
  skill: "pillarSkill",
  discipline: "pillarDiscipline",
};
const LANGUAGES: Option<Lang>[] = [
  { value: "hinglish", label: "Hinglish" },
  { value: "hi", label: "हिंदी" },
  { value: "en", label: "English" },
];
const PILLARS: Pillar[] = ["body", "mind", "skill", "discipline"];

/**
 * Report card ke sabse neeche chhoti line, jaise "Version 1.0.0, update 3f2a91cd (preview, runtime 909bedf)".
 * `eas update` ke baad yahan "update <id>" dikhe toh naya update lag chuka hai; "built-in code" dikhe toh abhi build wala code chal raha hai.
 * "runtime" ko expo.dev par build aur update ke Runtime version se milao: dono same hone chahiye.
 */
function buildInfo(): string {
  const version = `Version ${Constants.expoConfig?.version ?? "?"}`;
  if (!Updates.isEnabled) return `${version}, development`;
  const running = Updates.isEmbeddedLaunch ? "built-in code" : `update ${Updates.updateId?.slice(0, 8) ?? "?"}`;
  return `${version}, ${running} (${Updates.channel || "no channel"}, runtime ${Updates.runtimeVersion?.slice(0, 7) ?? "?"})`;
}

export default function ReportCardScreen() {
  const { t, lang, setLang } = useI18n();
  const { profile, setProfile, signOut } = useAuth();
  const { pushStatus } = useNotifications();
  const [stats, setStats] = useState<WeekStats | null>(null);
  const [badges, setBadges] = useState<Badge[]>([]);
  const [personas, setPersonas] = useState<Persona[] | null>(null);
  const [pickerOpen, setPickerOpen] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const [saving, setSaving] = useState(false);
  const toast = useToast();
  const [reminders, setReminders] = useState(false);
  const [sharing, setSharing] = useState(false);
  const card = useRef<CardRef>(null);

  useEffect(() => {
    remindersOn().then(setReminders).catch(() => undefined);
  }, []);

  async function toggleReminders(value: boolean) {
    try {
      if (value) {
        const ok = await enableReminders(
          {
            morningTitle: t("reminderMorningTitle"),
            morningBody: t("reminderMorningBody"),
            eveningTitle: t("reminderEveningTitle"),
            eveningBody: t("reminderEveningBody"),
          },
          profile?.wake_time ?? "06:30",
        );
        setReminders(ok);
        if (!ok) toast.show(t("remindersDenied"));
      } else {
        await disableReminders();
        setReminders(false);
      }
    } catch (err) {
      toast.show(messageOf(err));
    }
  }

  async function shareProgress() {
    setSharing(true);
    try {
      await shareViewAsImage(card, t("shareProgress"));
    } catch {
      toast.show(t("shareFailed"));
    } finally {
      setSharing(false);
    }
  }
  const showToast = toast.show;

  const load = useCallback(async () => {
    try {
      const [me, week, all] = await Promise.all([api.me(), api.weekStats(), api.badges()]);
      setProfile(me);
      setStats(week);
      setBadges(all);
    } catch (err) {
      showToast(messageOf(err));
    }
  }, [setProfile, showToast]);

  useFocusEffect(
    useCallback(() => {
      void load();
    }, [load]),
  );

  // Bhasha badalte hi stats aur badges nayi bhasha me.
  useEffect(() => {
    setPersonas(null);
    void load();
  }, [lang, load]);

  async function refresh() {
    setRefreshing(true);
    await load();
    setRefreshing(false);
  }

  async function update(patch: ProfilePatch, message: string) {
    setSaving(true);
    try {
      setProfile(await api.updateMe(patch));
      if (message) showToast(message);
    } catch (err) {
      showToast(messageOf(err));
    } finally {
      setSaving(false);
    }
  }

  async function openPicker() {
    setPickerOpen(true);
    if (personas) return;
    try {
      setPersonas(await api.personas());
    } catch (err) {
      setPickerOpen(false);
      showToast(messageOf(err));
    }
  }

  async function choosePersona(persona: Persona) {
    setPickerOpen(false);
    if (persona.slug === profile?.persona?.slug) return;
    setSaving(true);
    try {
      setProfile(await api.updateMe({ persona_slug: persona.slug }));
      Alert.alert(t("roleModelChanged"), t("roleModelBody", { emoji: persona.emoji, name: persona.name }));
    } catch (err) {
      showToast(messageOf(err));
    } finally {
      setSaving(false);
    }
  }

  function confirmDelete() {
    Alert.alert(
      t("deleteTitle"),
      t("deleteBody"),
      [
        { text: t("keepIt"), style: "cancel" },
        {
          text: t("deleteYes"),
          style: "destructive",
          onPress: async () => {
            try {
              await api.deleteMe();
              await forgetPushToken();
              await signOut();
            } catch (err) {
              showToast(messageOf(err));
            }
          },
        },
      ],
    );
  }

  if (!profile) {
    return (
      <SafeAreaView style={styles.center}>
        <ActivityIndicator color={colors.ink} />
      </SafeAreaView>
    );
  }

  const level = profile.level;

  return (
    <SafeAreaView edges={["top"]} style={styles.safe}>
      <PaperBackground />
      <ScrollView
        contentContainerStyle={styles.scroll}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={refresh} tintColor={colors.ink} />}
      >
        <Txt variant="title">{t("reportCard")}</Txt>

        <HeroCard colors={personaGradient(profile.persona?.color)} sticker={profile.persona?.emoji ?? "🙂"} style={styles.hero}>
          <Txt variant="title" style={styles.white}>
            {profile.username}
          </Txt>
          <Txt variant="bodyMedium" style={styles.whiteSoft}>
            {profile.persona?.name}, {level.name}
          </Txt>
          {level.next_at ? (
            <View style={styles.levelBox}>
              <Txt variant="small" style={styles.whiteSoft}>
                {t("toNextLevel", { next: level.next_name ?? "", xp: profile.total_xp, nextAt: level.next_at })}
              </Txt>
              <ProgressBar value={level.progress} color="#FFFFFF" trackColor="rgba(255,255,255,0.25)" />
            </View>
          ) : (
            <Txt variant="hand" style={styles.white}>
              {t("legendDone")}
            </Txt>
          )}
        </HeroCard>

        <View style={styles.grid}>
          <Stat label={t("totalXp")} value={profile.total_xp} />
          <Stat label={t("currentStreak")} value={`🔥 ${profile.streak}`} />
          <Stat label={t("longestStreak")} value={profile.longest_streak} />
          <Stat label={t("streakFreeze")} value={`🧊 ${profile.streak_freezes}`} />
        </View>

        <Section title={t("thisWeek")}>
          {stats ? (
            <>
              <View style={styles.chart}>
                {stats.days.map((day) => {
                  const ratio = day.total ? day.done / day.total : 0;
                  return (
                    <View
                      key={day.date}
                      style={styles.barCol}
                      accessibilityLabel={t("dayA11y", { day: day.label, done: day.done, total: day.total })}
                    >
                      <View style={styles.barTrack}>
                        <View style={[styles.barFill, { height: `${Math.round(ratio * 100)}%` }]} />
                      </View>
                      <Txt variant="small" style={styles.barLabel}>
                        {day.label}
                      </Txt>
                    </View>
                  );
                })}
              </View>
              <Txt variant="small">{t("weekPoints", { n: stats.week_points })}</Txt>
              <Txt variant="small">
                {PILLARS.map((pillar) => `${t(PILLAR_KEY[pillar])} ${stats.pillars[pillar] ?? 0}`).join("     ")}
              </Txt>
            </>
          ) : (
            <ActivityIndicator color={colors.ink} />
          )}
        </Section>

        <Section title={t("badges")}>
          <View style={styles.badges}>
            {badges.map((badge) => (
              <View
                key={badge.code}
                style={[styles.badge, !badge.earned && styles.locked]}
                accessibilityLabel={`${badge.name}, ${badge.earned ? t("badgeEarned") : t("badgeLocked")}. ${badge.description}`}
              >
                <Txt style={styles.badgeEmoji}>{badge.emoji}</Txt>
                <Txt variant="bodyMedium" style={styles.badgeText}>
                  {badge.name}
                  {badge.count && badge.count > 1 ? ` x${badge.count}` : ""}
                </Txt>
                <Txt variant="small" style={styles.badgeText}>
                  {badge.description}
                </Txt>
              </View>
            ))}
          </View>
        </Section>

        <Section title={t("shareProgress")}>
          <ShareCard
            ref={card}
            colors={personaGradient(profile.persona?.color)}
            emoji={profile.persona?.emoji ?? "🔥"}
            title={t("shareStreakTitle", { n: profile.streak })}
            subtitle={`${profile.username} · ${t("shareLevelLine", { level: profile.level.name, xp: profile.total_xp })}`}
            big={`🔥 ${profile.streak}`}
            stats={[
              { label: t("wrappedStreak"), value: String(profile.longest_streak) },
              { label: t("wrappedPoints"), value: String(profile.total_xp) },
            ]}
            footer={t("wrappedFooter")}
          />
          <Button label={t("shareCard")} onPress={() => void shareProgress()} loading={sharing} />
        </Section>

        <Section title={t("settings")}>
          <Pressable
            onPress={() => router.push("/notification-settings")}
            accessibilityRole="button"
            style={({ pressed }) => [styles.settingRow, pressed && styles.pressed]}
          >
            <View style={styles.flex}>
              <Txt variant="bodyMedium">🔔 {t("notifRowTitle")}</Txt>
              <Txt variant="small">{t("notifRowHint")}</Txt>
            </View>
            <Txt variant="heading">›</Txt>
          </Pressable>
          {pushStatus !== "registered" ? (
            // Server push na chal raha ho (jaise Expo Go) tab phone ke apne reminders
            <View style={styles.settingRow}>
              <View style={styles.flex}>
                <Txt variant="bodyMedium">{t("reminders")}</Txt>
                <Txt variant="small">{t("remindersHint")}</Txt>
              </View>
              <Switch
                value={reminders}
                onValueChange={(value) => void toggleReminders(value)}
                trackColor={{ true: colors.ink, false: colors.rule }}
                thumbColor={colors.white}
                accessibilityLabel={t("reminders")}
              />
            </View>
          ) : null}
          <View style={styles.settingRow}>
            <View style={styles.flex}>
              <Txt variant="bodyMedium">{t("soloMode")}</Txt>
              <Txt variant="small">{t("soloModeHint")}</Txt>
            </View>
            <Switch
              value={profile.solo_mode}
              disabled={saving}
              onValueChange={(value) =>
                void update({ solo_mode: value }, value ? t("soloOnToast") : t("soloOffToast"))
              }
              trackColor={{ true: colors.ink, false: colors.rule }}
              thumbColor={colors.white}
              accessibilityLabel={t("soloMode")}
            />
          </View>

          <View style={styles.settingRow}>
            <View style={styles.flex}>
              <Txt variant="bodyMedium">{t("shareAchievements")}</Txt>
              <Txt variant="small">{t("shareAchievementsHint")}</Txt>
            </View>
            <Switch
              value={profile.share_achievements}
              disabled={saving}
              onValueChange={(value) => void update({ share_achievements: value }, "")}
              trackColor={{ true: colors.ink, false: colors.rule }}
              thumbColor={colors.white}
              accessibilityLabel={t("shareAchievements")}
            />
          </View>

          <Txt variant="bodyMedium" style={styles.settingLabel}>
            {t("appLanguage")}
          </Txt>
          <Choice
            options={LANGUAGES}
            value={lang ?? profile.language}
            onChange={(value) => void setLang(value)}
          />

          <View style={styles.settingButtons}>
            <Button label={t("changeRoleModel", { name: profile.persona?.name ?? t("none") })} kind="outline" onPress={openPicker} />
            <Button label={t("privacyPolicy")} kind="quiet" onPress={() => void Linking.openURL(legalUrl("/privacy/", lang))} />
            <Button label={t("termsOfUse")} kind="quiet" onPress={() => void Linking.openURL(legalUrl("/terms/", lang))} />
            <Button label={t("logout")} kind="quiet" onPress={() => void signOut()} />
            <Button label={t("deleteAccount")} kind="danger" onPress={confirmDelete} />
          </View>
          <Txt variant="small" style={styles.disclaimer}>
            {t("healthDisclaimer")}
          </Txt>
          <Txt variant="small" style={styles.buildInfo} selectable>
            {buildInfo()}
          </Txt>
        </Section>
      </ScrollView>

      <Modal visible={pickerOpen} animationType="slide" transparent onRequestClose={() => setPickerOpen(false)}>
        <View style={styles.backdrop}>
          <View style={styles.sheet}>
            <Txt variant="heading">{t("pickRoleModel")}</Txt>
            {personas ? (
              <ScrollView style={styles.sheetList}>
                {groupPersonas(personas).map((section) => (
                  <View key={section.key}>
                    <Txt variant="label" style={styles.pickerSection}>
                      {t(section.title)}
                    </Txt>
                    {section.items.map((item) => (
                      <Pressable
                        key={item.slug}
                        onPress={() => void choosePersona(item)}
                        accessibilityRole="button"
                        style={({ pressed }) => [
                          styles.personaRow,
                          item.slug === profile.persona?.slug && styles.personaRowOn,
                          pressed && styles.pressed,
                        ]}
                      >
                        <Txt style={styles.personaEmoji}>{item.emoji}</Txt>
                        <View style={styles.flex}>
                          <Txt variant="bodyMedium">{item.name}</Txt>
                          <Txt variant="small">{item.tagline}</Txt>
                        </View>
                      </Pressable>
                    ))}
                  </View>
                ))}
              </ScrollView>
            ) : (
              <ActivityIndicator color={colors.ink} />
            )}
            <Button label={t("close")} kind="quiet" onPress={() => setPickerOpen(false)} />
          </View>
        </View>
      </Modal>
      {toast.node}
    </SafeAreaView>
  );
}

function Stat({ label, value }: { label: string; value: string | number }) {
  return (
    <View style={styles.stat}>
      <Txt variant="heading">{value}</Txt>
      <Txt variant="small">{label}</Txt>
    </View>
  );
}

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <View style={styles.section}>
      <Txt variant="heading">{title}</Txt>
      <View style={styles.sectionBody}>{children}</View>
    </View>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: colors.paper },
  center: { flex: 1, alignItems: "center", justifyContent: "center", backgroundColor: colors.paper },
  scroll: { padding: 20, paddingBottom: 96 },
  flex: { flex: 1 },
  hero: { marginTop: 12 },
  white: { color: "#FFFFFF" },
  whiteSoft: { color: "rgba(255,255,255,0.88)" },
  levelBox: { marginTop: 8, gap: 6 },
  grid: { flexDirection: "row", flexWrap: "wrap", marginTop: 20, borderTopWidth: 1, borderLeftWidth: 1, borderColor: colors.rule },
  stat: {
    width: "50%",
    paddingVertical: 12,
    paddingHorizontal: 14,
    borderRightWidth: 1,
    borderBottomWidth: 1,
    borderColor: colors.rule,
    backgroundColor: colors.white,
  },
  section: { marginTop: 28 },
  sectionBody: { marginTop: 10, gap: 6 },
  chart: { flexDirection: "row", justifyContent: "space-between", alignItems: "flex-end", marginBottom: 6 },
  barCol: { flex: 1, alignItems: "center", gap: 4 },
  barTrack: {
    width: 16,
    height: 72,
    borderRadius: 8,
    backgroundColor: colors.paperDeep,
    justifyContent: "flex-end",
    overflow: "hidden",
  },
  barFill: { width: "100%", backgroundColor: colors.ink, borderRadius: 8 },
  barLabel: { fontSize: 11 },
  badges: { flexDirection: "row", flexWrap: "wrap", gap: 10 },
  badge: {
    width: "47%",
    flexGrow: 1,
    padding: 12,
    borderRadius: 12,
    backgroundColor: colors.white,
    borderWidth: 1,
    borderColor: colors.rule,
    gap: 2,
  },
  locked: { opacity: 0.4 },
  badgeEmoji: { fontSize: 26, lineHeight: 32 },
  badgeText: { flexShrink: 1 },
  settingRow: { flexDirection: "row", alignItems: "center", gap: 12, paddingVertical: 6 },
  settingLabel: { marginTop: 14, marginBottom: 6 },
  disclaimer: { marginTop: 16 },
  buildInfo: { marginTop: 12, fontSize: 11, opacity: 0.7 },
  settingButtons: { marginTop: 18, gap: 6, alignItems: "stretch" },
  backdrop: { flex: 1, justifyContent: "flex-end", backgroundColor: "rgba(29, 43, 100, 0.35)" },
  sheet: {
    maxHeight: "80%",
    padding: 20,
    paddingBottom: 32,
    gap: 10,
    borderTopLeftRadius: 20,
    borderTopRightRadius: 20,
    backgroundColor: colors.paper,
  },
  sheetList: { flexGrow: 0 },
  pickerSection: { marginTop: 14, marginBottom: 4 },
  personaRow: {
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
    paddingVertical: 10,
    paddingHorizontal: 8,
    borderBottomWidth: 1,
    borderBottomColor: colors.rule,
  },
  personaRowOn: { backgroundColor: colors.highlight },
  pressed: { opacity: 0.7 },
  personaEmoji: { fontSize: 30, lineHeight: 36 },
});