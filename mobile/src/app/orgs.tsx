import { useCallback, useEffect, useState } from "react";
import { ActivityIndicator, Pressable, StyleSheet, TextInput, View } from "react-native";

import { useI18n } from "../i18n";
import { api, messageOf } from "../lib/api";
import type { Org, OrgBoard } from "../lib/types";
import { Button } from "../ui/Button";
import { Choice } from "../ui/Choice";
import { HeroCard, HeroChip } from "../ui/HeroCard";
import { RankRow } from "../ui/RankRow";
import { StackScreen } from "../ui/StackScreen";
import { colors, fonts } from "../ui/theme";
import { Txt } from "../ui/Txt";
import { useToast } from "../ui/useToast";

const COLORS = ["#4FC3F7", "#1565C0"] as const;
type Kind = "college" | "company";

export default function OrgsScreen() {
  const { t } = useI18n();
  const toast = useToast();
  const show = toast.show;
  const [board, setBoard] = useState<OrgBoard | null>(null);
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<Org[]>([]);
  const [kind, setKind] = useState<Kind>("college");
  const [city, setCity] = useState("");
  const [busy, setBusy] = useState(false);
  const [refreshing, setRefreshing] = useState(false);

  const load = useCallback(async () => {
    try {
      setBoard(await api.orgBoard());
    } catch (err) {
      show(messageOf(err));
    }
  }, [show]);

  useEffect(() => {
    void load();
  }, [load]);

  useEffect(() => {
    const text = query.trim();
    if (text.length < 2) {
      setResults([]);
      return undefined;
    }
    const timer = setTimeout(() => {
      api.orgs(text).then(setResults).catch(() => setResults([]));
    }, 300);
    return () => clearTimeout(timer);
  }, [query]);

  async function run(task: () => Promise<{ detail: string }>) {
    setBusy(true);
    try {
      show((await task()).detail);
      setQuery("");
      setCity("");
      await load();
    } catch (err) {
      show(messageOf(err));
    } finally {
      setBusy(false);
    }
  }

  async function refresh() {
    setRefreshing(true);
    await load();
    setRefreshing(false);
  }

  const typed = query.trim();
  const exact = results.some((org) => org.name.toLowerCase() === typed.toLowerCase());
  const mine = board?.mine ?? null;

  return (
    <StackScreen title={t("tileOrgs")} emoji="🎓" colors={COLORS} refreshing={refreshing} onRefresh={refresh} overlay={toast.node}>
      {!board ? (
        <ActivityIndicator color={colors.ink} />
      ) : mine ? (
        <>
          <HeroCard colors={COLORS} sticker={mine.kind === "company" ? "💼" : "🎓"}>
            <Txt variant="heading" style={styles.white}>
              {t("orgMine", { name: mine.name })}
            </Txt>
            <View style={styles.chips}>
              <HeroChip label={t("orgRank", { rank: mine.rank ?? "-", points: mine.points ?? 0 })} />
              <HeroChip label={t("orgMembers", { n: mine.members })} />
            </View>
          </HeroCard>
          <Button label={t("orgLeave")} kind="quiet" onPress={() => void run(() => api.leaveOrg())} />
          {board.team.length ? (
            <View style={styles.card}>
              <Txt variant="heading">{t("orgTeam")}</Txt>
              {board.team.map((row) => (
                <RankRow key={row.username} rank={row.rank} user={row} value={t("pointsShort", { n: row.points })} highlight={row.is_me} />
              ))}
            </View>
          ) : null}
        </>
      ) : (
        <>
          <Txt>{t("orgsIntro")}</Txt>
          <TextInput value={query} onChangeText={setQuery} placeholder={t("orgSearchPh")} placeholderTextColor={colors.pencil} maxLength={80} style={styles.input} />
          {results.map((org) => (
            <Pressable
              key={org.id}
              onPress={() => void run(() => api.joinOrg(org.name, org.kind, ""))}
              accessibilityRole="button"
              style={({ pressed }) => [styles.result, pressed && styles.pressed]}
            >
              <Txt variant="bodyMedium">
                {org.kind === "company" ? "💼" : "🎓"} {org.name}
                {org.verified ? " ✅" : ""}
              </Txt>
              <Txt variant="small">
                {[org.city, t("orgMembers", { n: org.members })].filter(Boolean).join(" · ")}
              </Txt>
            </Pressable>
          ))}
          {typed.length >= 3 && !exact ? (
            <View style={styles.card}>
              <Txt variant="bodyMedium">{t("orgPickKind")}</Txt>
              <Choice<Kind>
                options={[
                  { value: "college", label: t("orgCollege") },
                  { value: "company", label: t("orgCompany") },
                ]}
                value={kind}
                onChange={setKind}
              />
              <TextInput value={city} onChangeText={setCity} placeholder={t("orgCityPh")} placeholderTextColor={colors.pencil} maxLength={60} style={styles.input} />
              <Button label={t("orgAdd", { name: typed })} onPress={() => void run(() => api.joinOrg(typed, kind, city.trim()))} loading={busy} />
            </View>
          ) : null}
        </>
      )}

      {board?.orgs.length ? (
        <View style={styles.card}>
          <Txt variant="heading">{t("orgBoard")}</Txt>
          {board.orgs.map((org) => (
            <RankRow
              key={org.id}
              rank={org.rank ?? undefined}
              user={{ username: org.name, persona_emoji: org.kind === "company" ? "💼" : "🎓", persona_color: "#1565C0" }}
              sub={[org.city, t("orgMembers", { n: org.members })].filter(Boolean).join(" · ")}
              value={t("pointsShort", { n: org.points ?? 0 })}
              highlight={org.id === mine?.id}
            />
          ))}
        </View>
      ) : null}
    </StackScreen>
  );
}

const styles = StyleSheet.create({
  white: { color: "#FFFFFF" },
  chips: { flexDirection: "row", flexWrap: "wrap", gap: 8, marginTop: 8 },
  card: { backgroundColor: colors.white, borderRadius: 18, padding: 14, gap: 10, borderWidth: 1, borderColor: colors.rule },
  input: {
    backgroundColor: colors.white,
    borderRadius: 14,
    borderWidth: 1,
    borderColor: colors.rule,
    paddingHorizontal: 14,
    paddingVertical: 12,
    fontFamily: fonts.body,
    fontSize: 16,
    color: colors.ink,
  },
  result: { backgroundColor: colors.white, borderRadius: 14, padding: 12, borderWidth: 1, borderColor: colors.rule, gap: 2 },
  pressed: { opacity: 0.75 },
});
