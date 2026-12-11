import { useState, type ComponentProps } from "react";
import { Image, KeyboardAvoidingView, Linking, Platform, Pressable, ScrollView, StyleSheet, TextInput, View } from "react-native";

import logo from "../../assets/icon.png";
import { SafeAreaView } from "react-native-safe-area-context";

import { useI18n } from "../i18n";
import { legalUrl, messageOf } from "../lib/api";
import { ageFrom, parseDMY } from "../lib/dates";
import { useAuth } from "../lib/auth";
import { Button } from "../ui/Button";
import { colors, fonts, MARGIN_X } from "../ui/theme";
import { Txt } from "../ui/Txt";

type Mode = "login" | "register";

export default function LoginScreen() {
  const { signIn, signUp } = useAuth();
  const { t, lang, setLang } = useI18n();
  const [mode, setMode] = useState<Mode>("login");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [email, setEmail] = useState("");
  const [dob, setDob] = useState("");
  const [referral, setReferral] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit() {
    setError(null);
    if (!username.trim() || !password) {
      setError(t("fillBoth"));
      return;
    }
    const birthDate = mode === "register" ? parseDMY(dob) : null;
    if (mode === "register" && !birthDate) {
      setError(t("dobInvalid"));
      return;
    }
    if (mode === "register" && birthDate && ageFrom(birthDate) < 18) {
      setError(t("adultsOnly"));
      return;
    }
    setBusy(true);
    try {
      if (mode === "login") await signIn(username.trim(), password);
      else await signUp(username.trim(), password, email.trim(), birthDate ?? "", referral.trim());
    } catch (err) {
      setError(messageOf(err));
      setBusy(false);
    }
  }

  return (
    <SafeAreaView style={styles.safe}>
      <KeyboardAvoidingView style={styles.safe} behavior={Platform.OS === "ios" ? "padding" : undefined}>
        <ScrollView contentContainerStyle={styles.page} keyboardShouldPersistTaps="handled">
          <View style={styles.marginLine} />
          <Image source={logo} style={styles.logo} accessibilityIgnoresInvertColors />
          <Txt variant="title" style={styles.brand}>RoleUp</Txt>
          <Txt style={styles.tagline}>{t("tagline")}</Txt>

          <View style={styles.switcher} accessibilityRole="tablist">
            {(["login", "register"] as Mode[]).map((item) => (
              <Pressable
                key={item}
                onPress={() => {
                  setMode(item);
                  setError(null);
                }}
                accessibilityRole="tab"
                accessibilityState={{ selected: mode === item }}
                style={[styles.switchItem, mode === item && styles.switchItemOn]}
              >
                <Txt variant="bodyMedium" style={mode === item ? styles.switchTextOn : styles.switchText}>
                  {item === "login" ? t("tabLogin") : t("tabRegister")}
                </Txt>
              </Pressable>
            ))}
          </View>

          <Field label={t("username")} value={username} onChangeText={setUsername} autoComplete="username" />
          <Field
            label={t("password")}
            value={password}
            onChangeText={setPassword}
            secureTextEntry
            autoComplete={mode === "login" ? "password" : "new-password"}
            hint={mode === "register" ? t("passwordHint") : undefined}
          />
          {mode === "register" ? (
            <>
              <Field label={t("emailOptional")} value={email} onChangeText={setEmail} keyboardType="email-address" autoComplete="email" />
              <Field
                label={t("dobLabel")}
                value={dob}
                onChangeText={setDob}
                keyboardType="numbers-and-punctuation"
                maxLength={10}
                placeholder="DD-MM-YYYY"
                hint={t("adultsOnly")}
              />
              <Field
                label={t("referralLabel")}
                value={referral}
                onChangeText={(value) => setReferral(value.toUpperCase())}
                autoCapitalize="characters"
                maxLength={12}
              />
            </>
          ) : null}

          {error ? <Txt variant="hand" style={styles.error}>{error}</Txt> : null}

          <View style={styles.submit}>
            <Button label={mode === "login" ? t("loginButton") : t("registerButton")} onPress={submit} loading={busy} />
          </View>
          <View style={styles.legal}>
            {mode === "register" ? <Txt variant="small">{t("agreeNotice")}</Txt> : null}
            <View style={styles.legalLinks}>
              <Button label={t("termsOfUse")} kind="quiet" onPress={() => void Linking.openURL(legalUrl("/terms/", lang))} />
              <Button label={t("privacyPolicy")} kind="quiet" onPress={() => void Linking.openURL(legalUrl("/privacy/", lang))} />
            </View>
          </View>
          <View style={styles.language}>
            <Button label={t("changeLanguage")} kind="quiet" onPress={() => void setLang(null)} />
          </View>
        </ScrollView>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

type FieldProps = ComponentProps<typeof TextInput> & { label: string; hint?: string };

function Field({ label, hint, ...input }: FieldProps) {
  return (
    <View style={styles.field}>
      <Txt variant="label">{label}</Txt>
      <TextInput
        {...input}
        accessibilityLabel={label}
        autoCapitalize="none"
        autoCorrect={false}
        placeholderTextColor={colors.pencil}
        style={styles.input}
      />
      {hint ? <Txt variant="small">{hint}</Txt> : null}
    </View>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: colors.paper },
  page: { paddingLeft: MARGIN_X + 18, paddingRight: 24, paddingTop: 48, paddingBottom: 40, minHeight: "100%" },
  marginLine: { position: "absolute", left: MARGIN_X, top: 0, bottom: 0, width: 1.5, backgroundColor: colors.margin },
  logo: { width: 84, height: 84, borderRadius: 22, marginBottom: 12 },
  brand: { fontSize: 46, lineHeight: 56 },
  tagline: { color: colors.pencil, marginBottom: 28 },
  switcher: { flexDirection: "row", gap: 8, marginBottom: 20 },
  switchItem: { paddingVertical: 8, paddingHorizontal: 14, borderRadius: 18, borderWidth: 1.5, borderColor: colors.rule },
  switchItemOn: { backgroundColor: colors.ink, borderColor: colors.ink },
  switchText: { color: colors.ink },
  switchTextOn: { color: colors.paper },
  field: { marginBottom: 18, gap: 2 },
  input: {
    fontFamily: fonts.hand,
    fontSize: 20,
    color: colors.ink,
    paddingVertical: 8,
    borderBottomWidth: 1.5,
    borderBottomColor: colors.ink,
  },
  checkRow: { flexDirection: "row", alignItems: "center", gap: 12, paddingVertical: 8, marginBottom: 8 },
  checkbox: {
    width: 26,
    height: 26,
    borderRadius: 6,
    borderWidth: 1.5,
    borderColor: colors.ink,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: colors.white,
  },
  checkboxOn: { backgroundColor: colors.ink },
  checkMark: { color: colors.paper, fontSize: 16, lineHeight: 20 },
  checkText: { flex: 1 },
  error: { marginTop: 4 },
  submit: { marginTop: 20 },
  legal: { marginTop: 16, gap: 2 },
  legalLinks: { flexDirection: "row", flexWrap: "wrap", gap: 4 },
  language: { marginTop: 24, alignItems: "flex-start" },
});
