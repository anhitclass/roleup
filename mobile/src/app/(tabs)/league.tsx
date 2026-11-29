import { LinearGradient } from "expo-linear-gradient";
import { router, useFocusEffect } from "expo-router";
import { useCallback, useState } from "react";
import { ActivityIndicator, Pressable, RefreshControl, ScrollView, StyleSheet, Text, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";

import { useI18n, type StringKey } from "../../i18n";
import { api, messageOf } from "../../lib/api";
import { useAuth } from "../../lib/auth";
import { weekRange } from "../../lib/time";
import type { LeagueResponse, MemberRow, PersonaBoard } from "../../lib/types";
import { Avatar } from "../../ui/Avatar";
import { Button } from "../../ui/Button";
import { PaperBackground } from "../../ui/PaperBackground";
import { gradients, type Gradient } from "../../ui/gradients";
import { useToast } from "../../ui/useToast";
import { colors, fonts, tierMedal } from "../../ui/theme";
import { Txt } from "../../ui/Txt";

type Board = "league" | "persona";
type Zone = "up" | "down" | null;

const LAST_RESULT: Record<string, StringKey> = {
  promoted: "resultPromoted",
  demoted: "resultDemoted",
  stayed: "resultStayed",
};

export default function LeagueScreen() {
  const { t, lang } = useI18n();
  const { profile, setProfile } = useAuth();
  const [board, setBoard] = useState<Board>("league");
  const [league, setLeague] = useState<LeagueResponse | null>(null);
  const [personaBoard, setPersonaBoard] = useState<PersonaBoard | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState(false);
  const [rejoining, setRejoining] = useState(false);
  const personaSlug = profile?.persona?.slug;
  const toast = useToast();

  const load = useCallback(async () => {
    setError(null);
    try {
      const [leagueData, boardData] = await Promise.all([
        api.league(),
        personaSlug ? api.personaBoard(personaSlug) : Promise.resolve(null),
      ]);
      setLeague(leagueData);
      setPersonaBoard(boardData);
    } catch (err) {
      setError(messageOf(err));
    }
  }, [personaSlug, lang]);

  useFocusEffect(
    useCallback(() => {
      void load();
    }, [load]),
  );

  async function refresh() {
    setRefreshing(true);
    await load();
    setRefreshing(false);
  }

  async function rejoin() {
    setRejoining(true);
    try {
      setProfile(await api.updateMe({ solo_mode: false }));
      await load();
    } catch (err) {
      setError(messageOf(err));
    } finally {
      setRejoining(false);
    }
  }

  async function startChat(row: MemberRow) {
    try {
      const chat = await api.startChat(row.username);
      router.push({
        pathname: "/chat/[id]",
        params: { id: String(chat.id), name: chat.other.username, emoji: chat.other.persona_emoji, color: chat.other.persona_color },
      });
    } catch (err) {
      toast.show(messageOf(err));
    }
  }

  async function startDuel(row: MemberRow) {
    try {
      const result = await api.createDuel(row.username);
      toast.show(result.detail);
      router.push("/duels");
    } catch (err) {
      toast.show(messageOf(err));
    }
  }

  if (!league) {
    return (
      <SafeAreaView style={styles.center}>
        {error ? (
          <>
            <Txt variant="heading">{t("leagueLoadFailed")}</Txt>
            <Txt style={styles.centerText}>{error}</Txt>
            <View style={styles.full}>
              <Button label={t("retry")} onPress={() => void load()} />
            </View>
          </>
        ) : (
          <ActivityIndicator color={colors.ink} />
        )}
      </SafeAreaView>
    );
  }

  const info = league.league;
  const tabs: { key: Board; label: string }[] = [
    { key: "league", label: t("myLeague") },
    { key: "persona", label: t("topPersona", { persona: profile?.persona?.name ?? "" }) },
  ];
  const rows = board === "league" ? league.members ?? [] : personaBoard?.members ?? [];
  const promote = board === "league" && info ? info.promote_count : 0;
  const demote = board === "league" && info ? info.demote_count : 0;

  const zoneOf = (row: MemberRow): Zone => {
    if (row.rank <= promote && row.weekly_points > 0) return "up";
    if (demote > 0 && row.rank > rows.length - demote) return "down";
    return null;
  };

  return (
    <SafeAreaView edges={["top"]} style={styles.safe}>
      <PaperBackground />
      <ScrollView
        contentContainerStyle={styles.scroll}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={refresh} tintColor={colors.ink} />}
      >
        <Txt variant="title">{t("meritList")}</Txt>
        {league.last_week ? (
          <Txt variant="hand">
            {t("lastWeek", {
              rank: league.last_week.rank ?? "-",
              result: LAST_RESULT[league.last_week.result] ? t(LAST_RESULT[league.last_week.result]) : "",
            })}
          </Txt>
        ) : null}
        {error ? <Txt variant="hand">{error}</Txt> : null}

        {league.solo ? (
          <View style={styles.soloBox}>
            <Txt variant="heading">{t("soloOn")}</Txt>
            <Txt>{t("soloBody")}</Txt>
            <View style={styles.full}>
              <Button label={t("rejoin")} onPress={rejoin} loading={rejoining} />
            </View>
          </View>
        ) : info ? (
          <>
            <View style={styles.tierRow}>
              <Txt style={styles.medal}>{tierMedal[info.tier] ?? "🏅"}</Txt>
              <View style={styles.flex}>
                <Txt variant="heading">{info.tier_name}</Txt>
                {info.track_name ? <Txt variant="small">{t("leagueTrack", { track: info.track_name })}</Txt> : null}
                <Txt variant="small">
                  {t("weekInfo", { range: weekRange(info.week_start, info.week_end, lang ?? "hinglish") })}
                </Txt>
              </View>
            </View>

            {!league.chat_unlocked ? (
              <Txt variant="small" style={styles.chatHint}>
                {t("chatHintLocked", { streak: 7, xp: 1000 })}
              </Txt>
            ) : null}

            {rows.length > 0 ? (
              <>
                <Txt variant="label" style={styles.podiumTitle}>
                  {t("podiumTitle")}
                </Txt>
                <Podium rows={rows.slice(0, 3)} />
              </>
            ) : null}

            <View style={styles.switcher} accessibilityRole="tablist">
              {tabs.map((tab) => (
                <Pressable
                  key={tab.key}
                  onPress={() => setBoard(tab.key)}
                  accessibilityRole="tab"
                  accessibilityState={{ selected: board === tab.key }}
                  style={[styles.switchItem, board === tab.key && styles.switchItemOn]}
                >
                  <Txt variant="bodyMedium" style={board === tab.key ? styles.switchTextOn : undefined}>
                    {tab.label}
                  </Txt>
                </Pressable>
              ))}
            </View>

            {rows.length === 0 ? (
              <Txt style={styles.empty}>{t("emptyBoard")}</Txt>
            ) : (
              <View style={styles.list}>
                {rows.map((row) => (
                  <Row
                    key={`${row.rank}-${row.username}`}
                    row={row}
                    zone={zoneOf(row)}
                    onChat={row.can_chat ? () => void startChat(row) : undefined}
                    onDuel={row.is_me ? undefined : () => void startDuel(row)}
                  />
                ))}
              </View>
            )}

            {promote > 0 || demote > 0 ? (
              <Txt variant="small" style={styles.legend}>
                {promote > 0 ? `${t("promoteLegend", { n: promote })} ` : ""}
                {demote > 0 ? t("demoteLegend", { n: demote }) : ""}
              </Txt>
            ) : null}
          </>
        ) : null}
      </ScrollView>
      {toast.node}
    </SafeAreaView>
  );
}

const PODIUM_HEIGHT: Record<number, number> = { 1: 92, 2: 70, 3: 54 };
const PODIUM_MEDAL: Record<number, string> = { 1: "🥇", 2: "🥈", 3: "🥉" };
const PODIUM_COLORS: Record<number, Gradient> = { 1: gradients.gold, 2: gradients.silver, 3: gradients.bronze };

/** Top 3 ka podium: beech me #1, left #2, right #3. */
function Podium({ rows }: { rows: MemberRow[] }) {
  const slots = [rows[1], rows[0], rows[2]];
  return (
    <View style={styles.podium}>
      {slots.map((row, index) =>
        row ? (
          <View key={row.username} style={styles.podiumCol}>
            <Avatar emoji={row.persona_emoji} color={row.persona_color} size={row.rank === 1 ? 58 : 46} />
            <Txt variant="small" numberOfLines={1} style={styles.podiumName}>
              {row.username}
            </Txt>
            <LinearGradient
              colors={PODIUM_COLORS[row.rank] ?? gradients.silver}
              style={[styles.pedestal, { height: PODIUM_HEIGHT[row.rank] ?? 50 }]}
            >
              <Text style={styles.podiumMedal}>{PODIUM_MEDAL[row.rank] ?? ""}</Text>
              <Text style={styles.podiumPoints}>{row.weekly_points}</Text>
            </LinearGradient>
          </View>
        ) : (
          <View key={`empty-${index}`} style={styles.podiumCol} />
        ),
      )}
    </View>
  );
}

function Row({ row, zone, onChat, onDuel }: { row: MemberRow; zone: Zone; onChat?: () => void; onDuel?: () => void }) {
  const { t } = useI18n();
  const name = row.is_me ? `${row.username} (${t("you")})` : row.username;
  const zoneStyle = zone === "up" ? styles.up : zone === "down" ? styles.down : undefined;
  return (
    <View
      style={[styles.row, row.is_me && styles.rowMe]}
      accessibilityLabel={t("rowA11y", { rank: row.rank, name, points: row.weekly_points })}
    >
      <Txt style={[styles.rank, zoneStyle]}>{row.rank}</Txt>
      <Avatar emoji={row.persona_emoji} color={row.persona_color} size={36} />
      <View style={styles.flex}>
        <Txt variant="bodyMedium" numberOfLines={1}>
          {name}
        </Txt>
        <Txt variant="small" numberOfLines={1}>
          {row.level_name}
        </Txt>
      </View>
      {zone ? <Txt style={[styles.arrow, zoneStyle]}>{zone === "up" ? "▲" : "▼"}</Txt> : null}
      {onDuel ? (
        <Pressable onPress={onDuel} hitSlop={8} accessibilityRole="button" accessibilityLabel={t("duelChallengeA11y", { name: row.username })}>
          <Text style={styles.chatButton}>⚔️</Text>
        </Pressable>
      ) : null}
      {onChat ? (
        <Pressable onPress={onChat} hitSlop={8} accessibilityRole="button" accessibilityLabel={t("chatWith", { name: row.username })}>
          <Text style={styles.chatButton}>💬</Text>
        </Pressable>
      ) : null}
      <Txt variant="marks" style={styles.points}>
        {row.weekly_points}
      </Txt>
    </View>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: colors.paper },
  center: { flex: 1, alignItems: "center", justifyContent: "center", padding: 32, gap: 12, backgroundColor: colors.paper },
  centerText: { textAlign: "center" },
  full: { alignSelf: "stretch", marginTop: 8 },
  scroll: { padding: 20, paddingBottom: 48 },
  flex: { flex: 1 },
  soloBox: {
    marginTop: 20,
    padding: 18,
    gap: 6,
    borderRadius: 14,
    backgroundColor: colors.white,
    borderWidth: 1,
    borderColor: colors.rule,
  },
  tierRow: { flexDirection: "row", alignItems: "center", gap: 12, marginTop: 16 },
  medal: { fontSize: 40, lineHeight: 48 },
  switcher: { flexDirection: "row", gap: 8, marginTop: 18, marginBottom: 8 },
  switchItem: { paddingVertical: 8, paddingHorizontal: 14, borderRadius: 18, borderWidth: 1.5, borderColor: colors.rule },
  switchItemOn: { backgroundColor: colors.ink, borderColor: colors.ink },
  switchTextOn: { color: colors.paper },
  empty: { marginTop: 16, color: colors.pencil },
  list: { marginTop: 4, borderTopWidth: 1, borderTopColor: colors.rule },
  row: {
    flexDirection: "row",
    alignItems: "center",
    gap: 10,
    minHeight: 60,
    paddingVertical: 8,
    paddingHorizontal: 6,
    borderBottomWidth: 1,
    borderBottomColor: colors.rule,
  },
  rowMe: { backgroundColor: colors.highlight },
  rank: { width: 34, textAlign: "center", fontFamily: fonts.handBold, fontSize: 22, lineHeight: 28 },
  avatar: { fontSize: 24, lineHeight: 30 },
  arrow: { fontSize: 13 },
  up: { color: colors.tick },
  down: { color: colors.margin },
  points: { color: colors.ink, minWidth: 44, textAlign: "right" },
  legend: { marginTop: 12 },
  chatHint: { marginTop: 10 },
  podiumTitle: { marginTop: 18 },
  podium: { flexDirection: "row", alignItems: "flex-end", gap: 10, marginTop: 8 },
  podiumCol: { flex: 1, alignItems: "center", gap: 4 },
  podiumName: { maxWidth: "100%" },
  pedestal: { alignSelf: "stretch", borderTopLeftRadius: 14, borderTopRightRadius: 14, alignItems: "center", justifyContent: "center", gap: 2 },
  podiumMedal: { fontSize: 24 },
  podiumPoints: { fontFamily: fonts.handBold, fontSize: 18, color: "#FFFFFF" },
  chatButton: { fontSize: 22, paddingHorizontal: 4 },
});
