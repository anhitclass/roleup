import { router } from "expo-router";
import { Pressable, StyleSheet, Text, View } from "react-native";

import { useI18n } from "../i18n";
import { useNotifications } from "../lib/notifications";
import { colors, fonts } from "./theme";

/** Ghanti: naye notifications ki ginti ke saath; dabane par Notifications screen. */
export function Bell() {
  const { t } = useI18n();
  const { unread } = useNotifications();
  return (
    <Pressable
      onPress={() => router.push("/notifications")}
      hitSlop={10}
      accessibilityRole="button"
      accessibilityLabel={t("bellA11y", { n: unread })}
      style={({ pressed }) => [styles.bell, pressed && styles.pressed]}
    >
      <Text style={styles.icon}>🔔</Text>
      {unread > 0 ? (
        <View style={styles.badge}>
          <Text style={styles.badgeText}>{unread > 99 ? "99+" : unread}</Text>
        </View>
      ) : null}
    </Pressable>
  );
}

const styles = StyleSheet.create({
  bell: {
    width: 44,
    height: 44,
    borderRadius: 22,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: colors.white,
    borderWidth: 1,
    borderColor: colors.rule,
  },
  pressed: { opacity: 0.75 },
  icon: { fontSize: 20 },
  badge: {
    position: "absolute",
    top: -4,
    right: -4,
    minWidth: 20,
    height: 20,
    paddingHorizontal: 5,
    borderRadius: 10,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: colors.margin,
    borderWidth: 2,
    borderColor: colors.paper,
  },
  badgeText: { color: "#FFFFFF", fontFamily: fonts.bodyBold, fontSize: 11, lineHeight: 14 },
});
