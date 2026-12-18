import { LinearGradient } from "expo-linear-gradient";
import { router, useFocusEffect, useLocalSearchParams } from "expo-router";
import { useCallback, useRef, useState } from "react";
import {
  Alert,
  FlatList,
  KeyboardAvoidingView,
  Platform,
  Pressable,
  StyleSheet,
  Text,
  TextInput,
  View,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";

import { useI18n } from "../../i18n";
import { api, messageOf } from "../../lib/api";
import { setActiveConversation } from "../../lib/push";
import type { ChatMessage } from "../../lib/types";
import { Avatar } from "../../ui/Avatar";
import { personaGradient } from "../../ui/gradients";
import { colors, fonts } from "../../ui/theme";
import { Txt } from "../../ui/Txt";
import { useToast } from "../../ui/useToast";

const POLL_MS = 4000;

export default function ChatScreen() {
  const { t } = useI18n();
  const params = useLocalSearchParams<{ id: string; name?: string; emoji?: string; color?: string }>();
  const conversationId = Number(params.id);
  const name = params.name ?? "";
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [text, setText] = useState("");
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const lastId = useRef(0);
  const listRef = useRef<FlatList<ChatMessage>>(null);
  const toast = useToast();

  const poll = useCallback(async () => {
    try {
      const fresh = await api.messages(conversationId, lastId.current || undefined);
      if (fresh.length) {
        lastId.current = Math.max(lastId.current, fresh[fresh.length - 1].id);
        setMessages((prev) => {
          const seen = new Set(prev.map((m) => m.id));
          return [...prev, ...fresh.filter((m) => !seen.has(m.id))];
        });
      }
      setError(null);
    } catch (err) {
      setError(messageOf(err));
    }
  }, [conversationId]);

  // Screen khuli ho tab har 4 second me naye messages.
  useFocusEffect(
    useCallback(() => {
      void poll();
      setActiveConversation(conversationId);
      const timer = setInterval(() => void poll(), POLL_MS);
      return () => {
        clearInterval(timer);
        setActiveConversation(null);
      };
    }, [poll, conversationId]),
  );

  async function send() {
    const body = text.trim();
    if (!body || sending) return;
    setSending(true);
    try {
      const message = await api.sendMessage(conversationId, body);
      setText("");
      lastId.current = Math.max(lastId.current, message.id);
      setMessages((prev) => (prev.some((m) => m.id === message.id) ? prev : [...prev, message]));
    } catch (err) {
      toast.show(messageOf(err));
    } finally {
      setSending(false);
    }
  }

  async function report(message: ChatMessage, reason: "harmful" | "spam") {
    try {
      toast.show((await api.reportMessage(message.id, reason)).detail);
    } catch (err) {
      toast.show(messageOf(err));
    }
  }

  function askReport(message: ChatMessage) {
    if (message.from_me) return;
    Alert.alert(t("reportMessage"), message.text, [
      { text: t("reasonHarmful"), onPress: () => void report(message, "harmful") },
      { text: t("reasonSpam"), onPress: () => void report(message, "spam") },
      { text: t("cancel"), style: "cancel" },
    ]);
  }

  async function block() {
    try {
      toast.show((await api.block(name)).detail);
      router.back();
    } catch (err) {
      toast.show(messageOf(err));
    }
  }

  function openMenu() {
    Alert.alert(t("chatOptions"), undefined, [
      {
        text: t("blockUser", { name }),
        style: "destructive",
        onPress: () =>
          Alert.alert(t("blockTitle", { name }), t("blockBody"), [
            { text: t("cancel"), style: "cancel" },
            { text: t("blockYes"), style: "destructive", onPress: () => void block() },
          ]),
      },
      { text: t("cancel"), style: "cancel" },
    ]);
  }

  return (
    <SafeAreaView edges={["top", "bottom"]} style={styles.safe}>
      <LinearGradient colors={personaGradient(params.color)} start={{ x: 0, y: 0 }} end={{ x: 1, y: 1 }} style={styles.header}>
        <Pressable onPress={() => router.back()} hitSlop={12} accessibilityRole="button" accessibilityLabel={t("back")}>
          <Text style={styles.back}>‹</Text>
        </Pressable>
        <Avatar emoji={params.emoji ?? "🙂"} color={params.color} size={38} />
        <Txt variant="heading" style={styles.headerName} numberOfLines={1}>
          {name}
        </Txt>
        <Pressable onPress={openMenu} hitSlop={12} accessibilityRole="button" accessibilityLabel={t("chatOptions")}>
          <Text style={styles.menu}>⋯</Text>
        </Pressable>
      </LinearGradient>

      <KeyboardAvoidingView style={styles.flex} behavior={Platform.OS === "ios" ? "padding" : undefined}>
        <FlatList
          ref={listRef}
          data={messages}
          keyExtractor={(message) => String(message.id)}
          contentContainerStyle={styles.list}
          onContentSizeChange={() => listRef.current?.scrollToEnd({ animated: true })}
          ListHeaderComponent={
            <View style={styles.notice}>
              <Txt variant="small" style={styles.noticeText}>
                {t("chatSafety")}
              </Txt>
              {error ? <Txt variant="hand">{error}</Txt> : null}
            </View>
          }
          renderItem={({ item }) => (
            <Pressable
              onLongPress={() => askReport(item)}
              delayLongPress={350}
              style={[styles.bubble, item.from_me ? styles.mine : styles.theirs]}
            >
              <Text style={[styles.bubbleText, item.from_me && styles.mineText]}>{item.text}</Text>
            </Pressable>
          )}
        />
        <View style={styles.inputBar}>
          <TextInput
            value={text}
            onChangeText={setText}
            placeholder={t("messagePlaceholder")}
            placeholderTextColor={colors.pencil}
            maxLength={500}
            multiline
            style={styles.input}
            accessibilityLabel={t("messagePlaceholder")}
          />
          <Pressable
            onPress={send}
            disabled={!text.trim() || sending}
            accessibilityRole="button"
            style={({ pressed }) => [styles.send, (!text.trim() || sending) && styles.sendOff, pressed && styles.pressed]}
          >
            <Text style={styles.sendText}>{t("send")}</Text>
          </Pressable>
        </View>
      </KeyboardAvoidingView>
      {toast.node}
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: colors.paper },
  flex: { flex: 1 },
  header: { flexDirection: "row", alignItems: "center", gap: 12, paddingHorizontal: 16, paddingVertical: 12 },
  back: { fontSize: 34, lineHeight: 36, color: "#FFFFFF" },
  headerName: { flex: 1, color: "#FFFFFF" },
  menu: { fontSize: 26, color: "#FFFFFF" },
  list: { padding: 16, gap: 8 },
  notice: { alignItems: "center", marginBottom: 8, gap: 4 },
  noticeText: { textAlign: "center" },
  bubble: { maxWidth: "80%", paddingVertical: 10, paddingHorizontal: 14, borderRadius: 18 },
  mine: { alignSelf: "flex-end", backgroundColor: colors.ink, borderBottomRightRadius: 6 },
  theirs: { alignSelf: "flex-start", backgroundColor: colors.white, borderWidth: 1, borderColor: colors.rule, borderBottomLeftRadius: 6 },
  bubbleText: { fontFamily: fonts.body, fontSize: 16, lineHeight: 22, color: colors.ink },
  mineText: { color: "#FFFFFF" },
  inputBar: {
    flexDirection: "row",
    alignItems: "flex-end",
    gap: 10,
    padding: 12,
    borderTopWidth: 1,
    borderTopColor: colors.rule,
    backgroundColor: colors.paper,
  },
  input: {
    flex: 1,
    maxHeight: 120,
    minHeight: 44,
    paddingHorizontal: 14,
    paddingVertical: 10,
    borderRadius: 22,
    borderWidth: 1.5,
    borderColor: colors.rule,
    backgroundColor: colors.white,
    fontFamily: fonts.body,
    fontSize: 16,
    color: colors.ink,
  },
  send: { height: 44, paddingHorizontal: 18, borderRadius: 22, backgroundColor: colors.ink, justifyContent: "center" },
  sendOff: { opacity: 0.4 },
  pressed: { opacity: 0.75 },
  sendText: { fontFamily: fonts.bodyBold, fontSize: 15, color: "#FFFFFF" },
});
