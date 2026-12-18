import { router, useFocusEffect } from "expo-router";
import { useCallback, useRef, useState } from "react";
import { ActivityIndicator, FlatList, Pressable, RefreshControl, StyleSheet, Text, View } from "react-native";

import { useI18n } from "../i18n";
import { api, messageOf } from "../lib/api";
import { useNotifications } from "../lib/notifications";
import { urlFromData } from "../lib/push";
import { timeAgo } from "../lib/time";
import type { NotificationItem } from "../lib/types";
import { Button } from "../ui/Button";
import { gradients } from "../ui/gradients";
import { StackScreen } from "../ui/StackScreen";
import { colors, fonts } from "../ui/theme";
import { Txt } from "../ui/Txt";
import { useToast } from "../ui/useToast";

const CATEGORY_EMOJI: Record<string, string> = {
  daily: "☀️",
  tasks: "⏰",
  streak: "🔥",
  league: "🏆",
  duels: "⚔️",
  chat: "💬",
  social: "👏",
  squad: "👥",
  challenges: "🎯",
  goals: "🧭",
  rewards: "🏅",
  announcements: "📣",
};

/** Saare notifications ek jagah: naye upar, bina padhe wale highlight. */
export default function NotificationsScreen() {
  const { t } = useI18n();
  const toast = useToast();
  const show = toast.show;
  const { setUnread } = useNotifications();
  const [items, setItems] = useState<NotificationItem[] | null>(null);
  const [nextBefore, setNextBefore] = useState<number | null>(null);
  const [refreshing, setRefreshing] = useState(false);
  const loadingMore = useRef(false);

  const load = useCallback(async () => {
    try {
      const page = await api.notifications();
      setItems(page.items);
      setNextBefore(page.next_before);
      setUnread(page.unread);
    } catch (err) {
      show(messageOf(err));
      setItems((current) => current ?? []);
    }
  }, [setUnread, show]);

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

  async function loadMore() {
    if (!nextBefore || loadingMore.current) return;
    loadingMore.current = true;
    try {
      const page = await api.notifications(nextBefore);
      setItems((current) => [...(current ?? []), ...page.items.filter((item) => !current?.some((c) => c.id === item.id))]);
      setNextBefore(page.next_before);
    } catch {
      // Agli scroll par dobara
    } finally {
      loadingMore.current = false;
    }
  }

  function open(item: NotificationItem) {
    if (!item.read) {
      setItems((current) => current?.map((c) => (c.id === item.id ? { ...c, read: true } : c)) ?? current);
      api
        .markRead([item.id])
        .then((result) => setUnread(result.unread))
        .catch(() => undefined);
    }
    const url = urlFromData({ url: item.url });
    if (url && url !== "/notifications") router.push(url as never);
  }

  async function markAll() {
    try {
      const result = await api.markRead();
      setUnread(result.unread);
      setItems((current) => current?.map((c) => ({ ...c, read: true })) ?? current);
    } catch (err) {
      show(messageOf(err));
    }
  }

  const hasUnread = items?.some((item) => !item.read) ?? false;

  return (
    <StackScreen title={t("notifTitle")} emoji="🔔" colors={gradients.chat} scroll={false} overlay={toast.node}>
      <FlatList
        data={items ?? []}
        keyExtractor={(item) => String(item.id)}
        contentContainerStyle={styles.list}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={refresh} tintColor={colors.ink} />}
        onEndReached={() => void loadMore()}
        onEndReachedThreshold={0.4}
        ListHeaderComponent={
          <View style={styles.actions}>
            <View style={styles.flex}>
              <Button label={t("notifMarkAll")} kind="outline" onPress={markAll} disabled={!hasUnread} />
            </View>
            <View style={styles.flex}>
              <Button label={t("notifSettings")} kind="quiet" onPress={() => router.push("/notification-settings")} />
            </View>
          </View>
        }
        ListEmptyComponent={
          items === null ? (
            <ActivityIndicator color={colors.ink} />
          ) : (
            <Txt variant="hand" style={styles.empty}>
              {t("notifEmpty")}
            </Txt>
          )
        }
        ItemSeparatorComponent={() => <View style={styles.separator} />}
        renderItem={({ item }) => (
          <Pressable
            onPress={() => open(item)}
            accessibilityRole="button"
            accessibilityLabel={`${item.title}. ${item.body}`}
            style={({ pressed }) => [styles.row, !item.read && styles.unreadRow, pressed && styles.pressed]}
          >
            <View style={styles.iconWrap}>
              <Text style={styles.icon}>{CATEGORY_EMOJI[item.category] ?? "🔔"}</Text>
            </View>
            <View style={styles.flex}>
              <Txt variant="bodyMedium" numberOfLines={2}>
                {item.title}
              </Txt>
              {item.body ? (
                <Txt variant="small" numberOfLines={3}>
                  {item.body}
                </Txt>
              ) : null}
              <Txt variant="small" style={styles.time}>
                {timeAgo(item.created_at, t)}
              </Txt>
            </View>
            {!item.read ? <View style={styles.dot} accessibilityElementsHidden /> : null}
          </Pressable>
        )}
      />
    </StackScreen>
  );
}

const styles = StyleSheet.create({
  list: { padding: 16, paddingBottom: 48 },
  actions: { flexDirection: "row", gap: 10, marginBottom: 14 },
  flex: { flex: 1 },
  empty: { textAlign: "center", color: colors.ink, marginTop: 32 },
  separator: { height: 10 },
  row: {
    flexDirection: "row",
    alignItems: "flex-start",
    gap: 12,
    padding: 14,
    borderRadius: 16,
    backgroundColor: colors.white,
    borderWidth: 1,
    borderColor: colors.rule,
  },
  unreadRow: { borderColor: colors.ink, backgroundColor: "#FFFDF0" },
  pressed: { opacity: 0.8 },
  iconWrap: {
    width: 40,
    height: 40,
    borderRadius: 20,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: colors.paperDeep,
  },
  icon: { fontSize: 20 },
  time: { marginTop: 2, color: colors.pencil, fontFamily: fonts.body },
  dot: { width: 10, height: 10, borderRadius: 5, backgroundColor: colors.margin, marginTop: 6 },
});
