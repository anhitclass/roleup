import { router, useFocusEffect } from "expo-router";
import { useCallback, useEffect, useRef, useState } from "react";
import { ActivityIndicator, Alert, FlatList, Pressable, RefreshControl, StyleSheet, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";

import { useI18n } from "../../i18n";
import { api, messageOf } from "../../lib/api";
import { useAuth } from "../../lib/auth";
import type { FeedPost } from "../../lib/types";
import { Bell } from "../../ui/Bell";
import { Button } from "../../ui/Button";
import { Composer } from "../../ui/Composer";
import { FeedCard } from "../../ui/FeedCard";
import { HeroCard, HeroChip } from "../../ui/HeroCard";
import { PaperBackground } from "../../ui/PaperBackground";
import { personaGradient } from "../../ui/gradients";
import { colors } from "../../ui/theme";
import { Txt } from "../../ui/Txt";
import { useToast } from "../../ui/useToast";

/** Home: community feed, jisme log apni jeet share karte hain aur achievements apne aap aati hain. */
export default function HomeScreen() {
  const { t, lang } = useI18n();
  const { profile } = useAuth();
  const [posts, setPosts] = useState<FeedPost[]>([]);
  const [nextBefore, setNextBefore] = useState<number | null>(null);
  const [loaded, setLoaded] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState(false);
  const [composerOpen, setComposerOpen] = useState(false);
  const loadingMore = useRef(false);
  const toast = useToast();
  const showToast = toast.show;

  const load = useCallback(async () => {
    setError(null);
    try {
      const page = await api.feed();
      setPosts(page.posts);
      setNextBefore(page.next_before);
    } catch (err) {
      setError(messageOf(err));
    } finally {
      setLoaded(true);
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

  async function loadMore() {
    if (!nextBefore || loadingMore.current) return;
    loadingMore.current = true;
    try {
      const page = await api.feed(nextBefore);
      setPosts((prev) => [...prev, ...page.posts.filter((post) => !prev.some((p) => p.id === post.id))]);
      setNextBefore(page.next_before);
    } catch {
      // Agli scroll par dobara try hoga.
    } finally {
      loadingMore.current = false;
    }
  }

  async function cheer(post: FeedPost) {
    setPosts((prev) =>
      prev.map((p) => (p.id === post.id ? { ...p, cheered: !p.cheered, cheers: p.cheers + (p.cheered ? -1 : 1) } : p)),
    );
    try {
      const result = await api.cheer(post.id);
      setPosts((prev) => prev.map((p) => (p.id === post.id ? { ...p, ...result } : p)));
    } catch (err) {
      showToast(messageOf(err));
      void load();
    }
  }

  async function sendReport(post: FeedPost, reason: "harmful" | "spam") {
    try {
      showToast((await api.reportPost(post.id, reason)).detail);
    } catch (err) {
      showToast(messageOf(err));
    }
  }

  async function block(username: string) {
    try {
      showToast((await api.block(username)).detail);
      setPosts((prev) => prev.filter((p) => p.username !== username));
    } catch (err) {
      showToast(messageOf(err));
    }
  }

  async function remove(post: FeedPost) {
    try {
      await api.deletePost(post.id);
      setPosts((prev) => prev.filter((p) => p.id !== post.id));
    } catch (err) {
      showToast(messageOf(err));
    }
  }

  function openMenu(post: FeedPost) {
    if (post.is_mine) {
      Alert.alert(t("postOptions"), undefined, [
        { text: t("deletePost"), style: "destructive", onPress: () => void remove(post) },
        { text: t("cancel"), style: "cancel" },
      ]);
      return;
    }
    Alert.alert(post.username, undefined, [
      {
        text: t("reportPost"),
        onPress: () =>
          Alert.alert(t("reportTitle"), t("reportBody"), [
            { text: t("reasonHarmful"), onPress: () => void sendReport(post, "harmful") },
            { text: t("reasonSpam"), onPress: () => void sendReport(post, "spam") },
            { text: t("cancel"), style: "cancel" },
          ]),
      },
      {
        text: t("blockUser", { name: post.username }),
        style: "destructive",
        onPress: () =>
          Alert.alert(t("blockTitle", { name: post.username }), t("blockBody"), [
            { text: t("cancel"), style: "cancel" },
            { text: t("blockYes"), style: "destructive", onPress: () => void block(post.username) },
          ]),
      },
      { text: t("cancel"), style: "cancel" },
    ]);
  }

  const header = (
    <View style={styles.header}>
      <View style={styles.topRow}>
        <Txt variant="title" style={styles.brand}>
          RoleUp
        </Txt>
        <Bell />
      </View>
      <HeroCard colors={personaGradient(profile?.persona?.color)} sticker={profile?.persona?.emoji ?? "⭐"}>
        <Txt variant="title" style={styles.white}>
          {t("homeGreeting", { name: profile?.username ?? "" })}
        </Txt>
        <Txt style={styles.whiteSoft}>{t("homeSub")}</Txt>
        <View style={styles.chips}>
          <HeroChip label={`🔥 ${profile?.streak ?? 0} ${t("streakLabel")}`} />
          {profile ? <HeroChip label={`⭐ ${profile.level.name}`} /> : null}
        </View>
        <Pressable
          onPress={() => setComposerOpen(true)}
          accessibilityRole="button"
          style={({ pressed }) => [styles.share, pressed && styles.pressed]}
        >
          <Txt variant="bodyMedium" style={styles.shareText}>
            {t("shareWin")}
          </Txt>
        </Pressable>
      </HeroCard>
      <Button label="My 90-Day Journey" kind="outline" onPress={() => router.push("/journey")} />
      <Txt variant="heading" style={styles.sectionTitle}>
        {t("feedTitle")}
      </Txt>
      {error ? (
        <View style={styles.errorBox}>
          <Txt variant="hand">{error}</Txt>
          <Button label={t("retry")} kind="outline" onPress={() => void load()} />
        </View>
      ) : null}
    </View>
  );

  return (
    <SafeAreaView edges={["top"]} style={styles.safe}>
      <PaperBackground />
      <FlatList
        data={posts}
        keyExtractor={(post) => String(post.id)}
        renderItem={({ item }) => <FeedCard post={item} onCheer={() => void cheer(item)} onMenu={() => openMenu(item)} />}
        ListHeaderComponent={header}
        ListEmptyComponent={
          !loaded ? (
            <ActivityIndicator color={colors.ink} />
          ) : error ? undefined : (
            <Txt variant="hand" style={styles.empty}>
              {t("feedEmpty")}
            </Txt>
          )
        }
        ItemSeparatorComponent={() => <View style={styles.separator} />}
        onEndReached={() => void loadMore()}
        onEndReachedThreshold={0.4}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={refresh} tintColor={colors.ink} />}
        contentContainerStyle={styles.list}
      />
      <Composer
        visible={composerOpen}
        onClose={() => setComposerOpen(false)}
        onPosted={(post) => {
          setComposerOpen(false);
          setPosts((prev) => [post, ...prev]);
          showToast(t("posted"));
        }}
      />
      {toast.node}
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: colors.paper },
  list: { padding: 16, paddingBottom: 96 },
  header: { gap: 12, marginBottom: 14 },
  topRow: { flexDirection: "row", alignItems: "center", justifyContent: "space-between" },
  brand: { fontSize: 30, lineHeight: 38 },
  white: { color: "#FFFFFF" },
  whiteSoft: { color: "rgba(255,255,255,0.88)" },
  chips: { flexDirection: "row", flexWrap: "wrap", gap: 8, marginTop: 4 },
  share: {
    marginTop: 12,
    alignSelf: "flex-start",
    paddingVertical: 10,
    paddingHorizontal: 16,
    borderRadius: 14,
    backgroundColor: "#FFFFFF",
  },
  shareText: { color: colors.ink },
  pressed: { opacity: 0.8 },
  sectionTitle: { marginTop: 6 },
  errorBox: { gap: 8 },
  separator: { height: 14 },
  empty: { textAlign: "center", color: colors.ink, marginTop: 24 },
});
