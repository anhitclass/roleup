import { useCallback, useEffect, useState } from "react";
import { ActivityIndicator, Linking, StyleSheet, Switch, View } from "react-native";

import { useI18n } from "../i18n";
import { api, messageOf } from "../lib/api";
import { useNotifications } from "../lib/notifications";
import type { NotificationPrefs } from "../lib/types";
import { Button } from "../ui/Button";
import { gradients } from "../ui/gradients";
import { StackScreen } from "../ui/StackScreen";
import { colors } from "../ui/theme";
import { Txt } from "../ui/Txt";
import { useToast } from "../ui/useToast";

/** Har type ke notifications ka on/off, sone ke time chup, aur is phone par push ka haal. */
export default function NotificationSettingsScreen() {
  const { t, lang } = useI18n();
  const toast = useToast();
  const show = toast.show;
  const { pushStatus, retryPush } = useNotifications();
  const [prefs, setPrefs] = useState<NotificationPrefs | null>(null);
  const [testing, setTesting] = useState(false);
  const [retrying, setRetrying] = useState(false);

  const load = useCallback(async () => {
    try {
      setPrefs(await api.notificationPrefs());
    } catch (err) {
      show(messageOf(err));
    }
  }, [show]);

  useEffect(() => {
    void load();
  }, [load, lang]);

  async function toggle(key: string, enabled: boolean) {
    setPrefs((current) =>
      current ? { ...current, categories: current.categories.map((c) => (c.key === key ? { ...c, enabled } : c)) } : current,
    );
    try {
      setPrefs(await api.saveNotificationPrefs({ categories: { [key]: enabled } }));
    } catch (err) {
      show(messageOf(err));
      void load();
    }
  }

  async function toggleQuiet(value: boolean) {
    setPrefs((current) => (current ? { ...current, quiet_hours: value } : current));
    try {
      setPrefs(await api.saveNotificationPrefs({ quiet_hours: value }));
    } catch (err) {
      show(messageOf(err));
      void load();
    }
  }

  async function sendTest() {
    setTesting(true);
    try {
      show((await api.testPush()).detail);
    } catch (err) {
      show(messageOf(err));
    } finally {
      setTesting(false);
    }
  }

  async function retry() {
    setRetrying(true);
    try {
      await retryPush();
      await load();
    } finally {
      setRetrying(false);
    }
  }

  const statusText =
    pushStatus === "registered"
      ? t("pushOn")
      : pushStatus === "denied"
        ? t("pushDenied")
        : pushStatus === "unavailable"
          ? t("pushUnavailable")
          : t("pushChecking");

  return (
    <StackScreen title={t("notifSettingsTitle")} emoji="⚙️" colors={gradients.chat} overlay={toast.node}>
      <View style={styles.card}>
        <Txt variant="heading">{t("pushStatusTitle")}</Txt>
        <Txt>{statusText}</Txt>
        {pushStatus === "registered" ? (
          <Button label={t("pushTest")} kind="outline" onPress={sendTest} loading={testing} />
        ) : null}
        {pushStatus === "denied" ? (
          <Button label={t("pushOpenSettings")} kind="outline" onPress={() => void Linking.openSettings()} />
        ) : null}
        {pushStatus !== "registered" && pushStatus !== "unknown" ? (
          <Button label={t("pushRetry")} kind="quiet" onPress={retry} loading={retrying} />
        ) : null}
      </View>

      {!prefs ? (
        <ActivityIndicator color={colors.ink} />
      ) : (
        <>
          <View style={styles.card}>
            <Row title={t("quietHoursTitle")} hint={t("quietHoursHint")} value={prefs.quiet_hours} onChange={toggleQuiet} />
          </View>
          <Txt variant="heading">{t("notifCategoriesTitle")}</Txt>
          <View style={styles.card}>
            {prefs.categories.map((category, index) => (
              <View key={category.key} style={index > 0 ? styles.divider : undefined}>
                <Row
                  title={category.name}
                  hint={category.description}
                  value={category.enabled}
                  onChange={(value) => void toggle(category.key, value)}
                />
              </View>
            ))}
          </View>
        </>
      )}
    </StackScreen>
  );
}

function Row({ title, hint, value, onChange }: { title: string; hint: string; value: boolean; onChange: (value: boolean) => void }) {
  return (
    <View style={styles.row}>
      <View style={styles.flex}>
        <Txt variant="bodyMedium">{title}</Txt>
        <Txt variant="small">{hint}</Txt>
      </View>
      <Switch
        value={value}
        onValueChange={onChange}
        trackColor={{ true: colors.ink, false: colors.rule }}
        thumbColor={colors.white}
        accessibilityLabel={title}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  card: { backgroundColor: colors.white, borderRadius: 18, padding: 14, gap: 10, borderWidth: 1, borderColor: colors.rule },
  row: { flexDirection: "row", alignItems: "center", gap: 12, paddingVertical: 6 },
  divider: { borderTopWidth: StyleSheet.hairlineWidth, borderTopColor: colors.rule, paddingTop: 6 },
  flex: { flex: 1 },
});
