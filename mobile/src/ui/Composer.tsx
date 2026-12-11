import { useMemo, useState } from "react";
import { KeyboardAvoidingView, Linking, Modal, Platform, StyleSheet, TextInput, View } from "react-native";

import { useI18n } from "../i18n";
import { api, legalUrl, messageOf } from "../lib/api";
import type { FeedPost } from "../lib/types";
import { Button } from "./Button";
import { Choice, type Option } from "./Choice";
import { colors, fonts } from "./theme";
import { Txt } from "./Txt";

type Props = { visible: boolean; onClose: () => void; onPosted: (post: FeedPost) => void };

/** "Apni jeet share karo" wala box. */
export function Composer({ visible, onClose, onPosted }: Props) {
  const { t, lang } = useI18n();
  const [text, setText] = useState("");
  const [tag, setTag] = useState("win");
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  const tags = useMemo<Option<string>[]>(
    () => [
      { value: "win", label: t("tagWin") },
      { value: "study", label: t("tagStudy") },
      { value: "fitness", label: t("tagFitness") },
      { value: "career", label: t("tagCareer") },
      { value: "other", label: t("tagOther") },
    ],
    [t],
  );

  async function submit() {
    setSaving(true);
    setError(null);
    try {
      const post = await api.createPost(text.trim(), tag);
      setText("");
      onPosted(post);
    } catch (err) {
      setError(messageOf(err));
    } finally {
      setSaving(false);
    }
  }

  return (
    <Modal visible={visible} animationType="slide" transparent onRequestClose={onClose}>
      <KeyboardAvoidingView style={styles.backdrop} behavior={Platform.OS === "ios" ? "padding" : undefined}>
        <View style={styles.sheet}>
          <Txt variant="heading">{t("shareTitle")}</Txt>
          <Choice options={tags} value={tag} onChange={setTag} />
          <TextInput
            value={text}
            onChangeText={setText}
            placeholder={t("sharePlaceholder")}
            placeholderTextColor={colors.pencil}
            multiline
            maxLength={500}
            textAlignVertical="top"
            style={styles.input}
            accessibilityLabel={t("shareTitle")}
          />
          <Txt variant="small" style={styles.counter}>
            {text.length}/500
          </Txt>
          <Txt variant="small">{t("communityNote")}</Txt>
          <View style={styles.rules}>
            <Button label={t("termsOfUse")} kind="quiet" onPress={() => void Linking.openURL(legalUrl("/terms/", lang))} />
          </View>
          {error ? <Txt variant="hand">{error}</Txt> : null}
          <View style={styles.actions}>
            <View style={styles.flex}>
              <Button label={t("cancel")} kind="outline" onPress={onClose} />
            </View>
            <View style={styles.flex}>
              <Button label={t("post")} onPress={submit} loading={saving} disabled={text.trim().length < 3} />
            </View>
          </View>
        </View>
      </KeyboardAvoidingView>
    </Modal>
  );
}

const styles = StyleSheet.create({
  backdrop: { flex: 1, justifyContent: "flex-end", backgroundColor: "rgba(20, 29, 74, 0.45)" },
  sheet: {
    padding: 20,
    paddingBottom: 32,
    gap: 12,
    borderTopLeftRadius: 24,
    borderTopRightRadius: 24,
    backgroundColor: colors.paper,
  },
  input: {
    minHeight: 120,
    padding: 14,
    borderRadius: 14,
    borderWidth: 1.5,
    borderColor: colors.rule,
    backgroundColor: colors.white,
    fontFamily: fonts.hand,
    fontSize: 19,
    lineHeight: 27,
    color: colors.ink,
  },
  counter: { alignSelf: "flex-end", marginTop: -6 },
  rules: { alignItems: "flex-start", marginTop: -8 },
  actions: { flexDirection: "row", gap: 12 },
  flex: { flex: 1 },
});
