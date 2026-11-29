import { useCallback, useEffect, useMemo, useRef, useState, type ComponentRef } from "react";
import { ActivityIndicator, KeyboardAvoidingView, Platform, Pressable, ScrollView, StyleSheet, Text, TextInput, View } from "react-native";

import { useI18n } from "../i18n";
import { api, messageOf } from "../lib/api";
import { loadOptional } from "../lib/optional";
import type { CoachMsg, CoachThread } from "../lib/types";
import { StackScreen } from "../ui/StackScreen";
import { colors, fonts } from "../ui/theme";
import { Txt } from "../ui/Txt";
import { useToast } from "../ui/useToast";

const COLORS = ["#26C6DA", "#00796B"] as const;

type SpeechModule = typeof import("expo-speech");

export default function CoachScreen() {
  const { t, lang } = useI18n();
  const toast = useToast();
  const show = toast.show;
  const [thread, setThread] = useState<CoachThread | null>(null);
  const [messages, setMessages] = useState<CoachMsg[]>([]);
  const [text, setText] = useState("");
  const [sending, setSending] = useState(false);
  const scroller = useRef<ComponentRef<typeof ScrollView>>(null);
  // Awaaz wala package zaroorat par load; Expo Go me na mile toh "Suno" button chhup jaata hai
  const speech = useMemo(() => loadOptional(() => require("expo-speech") as SpeechModule), []);

  const load = useCallback(async () => {
    try {
      const result = await api.coach();
      setThread(result);
      setMessages(result.messages);
    } catch (err) {
      show(messageOf(err));
    }
  }, [show]);

  useEffect(() => {
    void load();
    return () => {
      void speech?.stop();
    };
  }, [load, speech]);

  async function send() {
    const body = text.trim();
    if (!body || sending) return;
    setSending(true);
    try {
      const result = await api.askCoach(body);
      setMessages((current) => [...current, result.question, result.answer]);
      setText("");
    } catch (err) {
      show(messageOf(err));
    } finally {
      setSending(false);
    }
  }

  async function report(id: number) {
    try {
      show((await api.reportCoach(id)).detail);
    } catch (err) {
      show(messageOf(err));
    }
  }

  function listen(message: string) {
    if (!speech) return;
    void speech.stop();
    // Roman script wali Hinglish English awaaz me behtar padhi jaati hai
    speech.speak(message, { language: lang === "hi" ? "hi-IN" : "en-IN", rate: 0.95 });
  }

  return (
    <StackScreen title={thread?.coach_name ?? t("tileCoach")} emoji="🧑‍🏫" colors={COLORS} scroll={false} overlay={toast.node}>
      <KeyboardAvoidingView style={styles.fill} behavior={Platform.OS === "ios" ? "padding" : undefined} keyboardVerticalOffset={90}>
        <ScrollView
          ref={scroller}
          contentContainerStyle={styles.list}
          onContentSizeChange={() => scroller.current?.scrollToEnd({ animated: true })}
          keyboardShouldPersistTaps="handled"
        >
          {!thread ? <ActivityIndicator color={colors.ink} /> : null}
          {thread ? <Bubble text={thread.greeting} fromCoach onListen={speech ? listen : undefined} listenLabel={t("coachListen")} /> : null}
          {messages.map((message) => (
            <Bubble
              key={message.id}
              text={message.text}
              fromCoach={message.role === "coach"}
              onListen={speech ? listen : undefined}
              listenLabel={t("coachListen")}
              onReport={message.role === "coach" ? () => void report(message.id) : undefined}
              reportLabel={t("report")}
            />
          ))}
          {sending ? (
            <Txt variant="small" style={styles.typing}>
              {t("coachThinking")}
            </Txt>
          ) : null}
        </ScrollView>
        <Txt variant="small" style={styles.note}>
          {t("coachNote")}
        </Txt>
        <View style={styles.inputRow}>
          <TextInput
            value={text}
            onChangeText={setText}
            placeholder={t("coachPh")}
            placeholderTextColor={colors.pencil}
            maxLength={500}
            multiline
            style={styles.input}
          />
          <Pressable
            onPress={() => void send()}
            disabled={!text.trim() || sending}
            accessibilityRole="button"
            accessibilityLabel={t("send")}
            style={({ pressed }) => [styles.send, (!text.trim() || sending) && styles.dim, pressed && styles.dim]}
          >
            <Text style={styles.sendText}>➤</Text>
          </Pressable>
        </View>
      </KeyboardAvoidingView>
    </StackScreen>
  );
}

type BubbleProps = {
  text: string;
  fromCoach: boolean;
  onListen?: (text: string) => void;
  listenLabel: string;
  onReport?: () => void;
  reportLabel?: string;
};

function Bubble({ text, fromCoach, onListen, listenLabel, onReport, reportLabel }: BubbleProps) {
  return (
    <View style={[styles.bubble, fromCoach ? styles.coach : styles.me]}>
      <Text style={[styles.bubbleText, !fromCoach && styles.meText]}>{text}</Text>
      {fromCoach ? (
        <View style={styles.tools}>
          {onListen ? (
            <Pressable onPress={() => onListen(text)} hitSlop={8} accessibilityRole="button" accessibilityLabel={listenLabel}>
              <Text style={styles.listen}>{listenLabel}</Text>
            </Pressable>
          ) : null}
          {onReport ? (
            <Pressable onPress={onReport} hitSlop={8} accessibilityRole="button" accessibilityLabel={reportLabel}>
              <Text style={styles.flag}>🚩 {reportLabel}</Text>
            </Pressable>
          ) : null}
        </View>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  fill: { flex: 1 },
  list: { padding: 16, gap: 10 },
  bubble: { maxWidth: "86%", borderRadius: 18, paddingHorizontal: 14, paddingVertical: 10, gap: 6 },
  coach: { alignSelf: "flex-start", backgroundColor: colors.white, borderWidth: 1, borderColor: colors.rule, borderBottomLeftRadius: 4 },
  me: { alignSelf: "flex-end", backgroundColor: "#00796B", borderBottomRightRadius: 4 },
  bubbleText: { fontFamily: fonts.body, fontSize: 16, lineHeight: 22, color: colors.ink },
  meText: { color: "#FFFFFF" },
  tools: { flexDirection: "row", gap: 16 },
  listen: { fontFamily: fonts.bodyMedium, fontSize: 13, color: "#00796B" },
  flag: { fontFamily: fonts.body, fontSize: 13, color: colors.pencil },
  typing: { alignSelf: "flex-start", fontStyle: "italic" },
  note: { textAlign: "center", paddingHorizontal: 16 },
  inputRow: { flexDirection: "row", alignItems: "flex-end", gap: 8, padding: 12 },
  input: {
    flex: 1,
    maxHeight: 120,
    backgroundColor: colors.white,
    borderRadius: 20,
    borderWidth: 1,
    borderColor: colors.rule,
    paddingHorizontal: 14,
    paddingVertical: 10,
    fontFamily: fonts.body,
    fontSize: 16,
    color: colors.ink,
  },
  send: { width: 46, height: 46, borderRadius: 23, backgroundColor: "#00796B", alignItems: "center", justifyContent: "center" },
  sendText: { color: "#FFFFFF", fontSize: 20 },
  dim: { opacity: 0.5 },
});
