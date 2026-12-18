import { Kalam_400Regular, Kalam_700Bold } from "@expo-google-fonts/kalam";
import { Mukta_400Regular, Mukta_500Medium, Mukta_700Bold } from "@expo-google-fonts/mukta";
import { useFonts } from "expo-font";
import { Stack } from "expo-router";
import { StatusBar } from "expo-status-bar";
import { ActivityIndicator, StyleSheet, View } from "react-native";
import { SafeAreaProvider } from "react-native-safe-area-context";

import { I18nProvider, useI18n } from "../i18n";
import { AuthProvider, useAuth } from "../lib/auth";
import { NotificationsProvider } from "../lib/notifications";
import { useAutoUpdates } from "../lib/updates";
import { Button } from "../ui/Button";
import { colors } from "../ui/theme";
import { Txt } from "../ui/Txt";

export default function RootLayout() {
  useAutoUpdates();
  const [fontsLoaded, fontError] = useFonts({
    Kalam_400Regular,
    Kalam_700Bold,
    Mukta_400Regular,
    Mukta_500Medium,
    Mukta_700Bold,
  });

  if (!fontsLoaded && !fontError) {
    return <View style={styles.blank} />;
  }

  return (
    <SafeAreaProvider>
      <I18nProvider>
        <AuthProvider>
          <StatusBar style="dark" />
          <RootNavigator />
        </AuthProvider>
      </I18nProvider>
    </SafeAreaProvider>
  );
}

function RootNavigator() {
  const { ready, lang, t } = useI18n();
  const { status, profile, bootError, retryBoot, signOut } = useAuth();
  const hasLang = lang !== null;
  const signedIn = status === "signedIn";
  const onboarded = Boolean(profile?.onboarding_complete);

  return (
    <NotificationsProvider enabled={hasLang && signedIn && onboarded}>
    <View style={styles.fill}>
      <Stack screenOptions={{ headerShown: false, contentStyle: { backgroundColor: colors.paper } }}>
        <Stack.Protected guard={!hasLang}>
          <Stack.Screen name="language" />
        </Stack.Protected>
        <Stack.Protected guard={hasLang && !signedIn}>
          <Stack.Screen name="login" />
        </Stack.Protected>
        <Stack.Protected guard={hasLang && signedIn && !onboarded}>
          <Stack.Screen name="onboarding" />
        </Stack.Protected>
        <Stack.Protected guard={hasLang && signedIn && onboarded}>
          <Stack.Screen name="(tabs)" />
          <Stack.Screen name="chat/[id]" />
          <Stack.Screen name="focus" />
          <Stack.Screen name="duels" />
          <Stack.Screen name="squad" />
          <Stack.Screen name="season" />
          <Stack.Screen name="challenges" />
          <Stack.Screen name="challenge/[slug]" />
          <Stack.Screen name="orgs" />
          <Stack.Screen name="mission" />
          <Stack.Screen name="journey" />
          <Stack.Screen name="programs" />
          <Stack.Screen name="coach" />
          <Stack.Screen name="wrapped" />
          <Stack.Screen name="invite" />
          <Stack.Screen name="notifications" />
          <Stack.Screen name="notification-settings" />
        </Stack.Protected>
      </Stack>

      {!ready || status === "loading" ? (
        <View style={styles.overlay}>
          <Txt variant="title">RoleUp</Txt>
          <ActivityIndicator color={colors.ink} style={styles.gap} />
        </View>
      ) : null}

      {ready && hasLang && status === "error" ? (
        <View style={styles.overlay}>
          <Txt variant="heading">{t("serverDown")}</Txt>
          <Txt style={styles.center}>{bootError}</Txt>
          <View style={styles.actions}>
            <Button label={t("retry")} onPress={retryBoot} />
            <Button label={t("logout")} kind="quiet" onPress={signOut} />
          </View>
        </View>
      ) : null}
    </View>
    </NotificationsProvider>
  );
}

const styles = StyleSheet.create({
  blank: { flex: 1, backgroundColor: colors.paper },
  fill: { flex: 1, backgroundColor: colors.paper },
  overlay: {
    position: "absolute",
    top: 0,
    left: 0,
    right: 0,
    bottom: 0,
    backgroundColor: colors.paper,
    alignItems: "center",
    justifyContent: "center",
    padding: 32,
    gap: 12,
  },
  gap: { marginTop: 8 },
  center: { textAlign: "center" },
  actions: { alignSelf: "stretch", gap: 8, marginTop: 12 },
});
