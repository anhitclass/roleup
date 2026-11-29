import { router, useFocusEffect } from "expo-router";
import { useCallback, useEffect, useState } from "react";
import { ActivityIndicator, Pressable, RefreshControl, ScrollView, StyleSheet, Text, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";

import { useI18n } from "../../i18n";
import { api, messageOf } from "../../lib/api";
import type { ChatStatus, Conversation, MemberRow } from "../../lib/types";
import { Avatar } from "../../ui/Avatar";
import { Button } from "../../ui/Button";
import { HeroCard } from "../../ui/HeroCard";
import { PaperBackground } from "../../ui/PaperBackground";
import { ProgressBar } from "../../ui/ProgressBar";
import { gradients } from "../../ui/gradients";
import { colors, fonts } from "../../ui/theme";
import { Txt } from "../../ui/Txt";
import { useToast } from "../../ui/useToast";

function openConversation(conversation: Conversation) {
  router.push({
    pathname: "/chat/[id]",
    params: {
      id: String(conversation.id),
      name: conversation.other.username,
      emoji: conversation.other.persona_emoji,
      color: conversation.other.persona_color,
    },
  });
}

/** Competitor chat: 7 din streak ya 1000 XP ke baad khulti hai. */
export default function ChatTab() {
  const { t, lang } = useI18n();
  const [status, setStatus] = useState<ChatStatus | null>(null);
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [competitors, setCompetitors] = useState<MemberRow[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState(false);
  const [starting, setStarting] = useState<string | null>(null);
  const toast = useToast();

  const load = useCallback(async () => {
    setError(null);
    try {
      const [chatStatus, chats, league] = await Promise.all([
        api.chatStatus(),
        api.conversations(),
        api.league().catch(() => null),
      ]);
      setStatus(chatStatus);
      setConversations(chats);
      const already = new Set(chats.map((chat) => chat.other.username));
      setCompetitors((league?.members ?? []).filter((member) => member.can_chat && !already.has(member.username)));
    } catch (err) {
      setError(messageOf(err));
    }
  }, []);

  useFocusEffect(
    useCallback(() => {
      void load();
    }, [load]),
  );

  useEffect(() => {
    void load();
  }, [lang, load]);

  async function refresh() {
    setRefreshing(true);
    await load();
    setRefreshing(false);
  }

  async function start(member: MemberRow) {
    setStarting(member.username);
    try {
      openConversation(await api.startChat(member.username));
    } catch (err) {
      toast.show(messageOf(err));
    } finally {
      setStarting(null);
    }
  }

  return (
    <SafeAreaView edges={["top"]} style={styles.safe}>
      <PaperBackground />
      <ScrollView
        contentContainerStyle={styles.scroll}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={refresh} tintColor={colors.ink} />}
      >
        <Txt variant="title">{t("chatTitle")}</Txt>
        {error ? (
          <View style={styles.block}>
            <Txt variant="hand">{error}</Txt>
            <Button label={t("retry")} kind="outline" onPress={() => void load()} />
          </View>
        ) : null}
        {!status && !error ? <ActivityIndicator color={colors.ink} /> : null}

        {status && !status.unlocked ? (
          <HeroCard colors={gradients.chat} sticker="🔒">
            <Txt variant="heading" style={styles.white}>
              {t("chatLockedTitle")}
            </Txt>
            <Txt style={styles.whiteSoft}>{t("chatLockedBody", { streak: status.need_streak, xp: status.need_xp })}</Txt>
            <View style={styles.progress}>
              <Txt variant="small" style={styles.white}>
                {t("chatStreakProgress", { n: status.streak, need: status.need_streak })}
              </Txt>
              <ProgressBar value={status.streak / status.need_streak} color="#FFFFFF" trackColor="rgba(255,255,255,0.25)" />
              <Txt variant="small" style={styles.white}>
                {t("chatXpProgress", { n: status.xp, need: status.need_xp })}
              </Txt>
              <ProgressBar value={status.xp / status.need_xp} color="#FFE873" trackColor="rgba(255,255,255,0.25)" />
            </View>
          </HeroCard>
        ) : null}

        {status?.unlocked ? (
          <>
            <HeroCard colors={gradients.chat} sticker="💬">
              <Txt variant="heading" style={styles.white}>
                {t("chatUnlockedTitle")}
              </Txt>
              <Txt style={styles.whiteSoft}>{t("chatUnlockedBody")}</Txt>
            </HeroCard>

            <Txt variant="heading" style={styles.section}>
              {t("myChats")}
            </Txt>
            {conversations.length === 0 ? <Txt variant="small">{t("noChats")}</Txt> : null}
            {conversations.map((chat) => (
              <Pressable
                key={chat.id}
                onPress={() => openConversation(chat)}
                accessibilityRole="button"
                accessibilityLabel={t("chatWith", { name: chat.other.username })}
                style={({ pressed }) => [styles.row, pressed && styles.pressed]}
              >
                <Avatar emoji={chat.other.persona_emoji} color={chat.other.persona_color} />
                <View style={styles.flex}>
                  <Txt variant="bodyMedium">{chat.other.username}</Txt>
                  <Txt variant="small" numberOfLines={1}>
                    {chat.last_message
                      ? `${chat.last_message.from_me ? t("youPrefix") : ""}${chat.last_message.text}`
                      : chat.other.level_name}
                  </Txt>
                </View>
                {chat.unread > 0 ? (
                  <View style={styles.unread}>
                    <Text style={styles.unreadText}>{chat.unread}</Text>
                  </View>
                ) : null}
              </Pressable>
            ))}

            <Txt variant="heading" style={styles.section}>
              {t("competitors")}
            </Txt>
            {competitors.length === 0 ? <Txt variant="small">{t("noCompetitors")}</Txt> : null}
            {competitors.map((member) => (
              <Pressable
                key={member.username}
                onPress={() => void start(member)}
                disabled={starting !== null}
                accessibilityRole="button"
                accessibilityLabel={t("chatWith", { name: member.username })}
                style={({ pressed }) => [styles.row, pressed && styles.pressed]}
              >
                <Avatar emoji={member.persona_emoji} color={member.persona_color} />
                <View style={styles.flex}>
                  <Txt variant="bodyMedium">{member.username}</Txt>
                  <Txt variant="small">
                    #{member.rank}, {member.level_name}
                  </Txt>
                </View>
                {starting === member.username ? <ActivityIndicator color={colors.ink} /> : <Text style={styles.chatIcon}>💬</Text>}
              </Pressable>
            ))}
          </>
        ) : null}
      </ScrollView>
      {toast.node}
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: colors.paper },
  scroll: { padding: 16, paddingBottom: 96, gap: 12 },
  white: { color: "#FFFFFF" },
  whiteSoft: { color: "rgba(255,255,255,0.88)" },
  progress: { gap: 6, marginTop: 8 },
  block: { gap: 8 },
  section: { marginTop: 10 },
  row: {
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
    padding: 12,
    borderRadius: 16,
    backgroundColor: colors.white,
    borderWidth: 1,
    borderColor: colors.rule,
  },
  pressed: { opacity: 0.75 },
  flex: { flex: 1 },
  unread: { minWidth: 24, height: 24, borderRadius: 12, paddingHorizontal: 6, backgroundColor: colors.margin, alignItems: "center", justifyContent: "center" },
  unreadText: { fontFamily: fonts.bodyBold, fontSize: 13, color: "#FFFFFF" },
  chatIcon: { fontSize: 24 },
});
