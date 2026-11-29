import { Tabs } from "expo-router/js-tabs";
import { StyleSheet, Text } from "react-native";

import { useI18n } from "../../i18n";
import { colors, fonts } from "../../ui/theme";

function TabEmoji({ emoji, focused }: { emoji: string; focused: boolean }) {
  return <Text style={[styles.emoji, !focused && styles.dim]}>{emoji}</Text>;
}

export default function TabsLayout() {
  const { t } = useI18n();
  return (
    <Tabs
      screenOptions={{
        headerShown: false,
        tabBarActiveTintColor: colors.ink,
        tabBarInactiveTintColor: colors.pencil,
        tabBarStyle: { backgroundColor: colors.white, borderTopColor: colors.rule, height: 64, paddingTop: 6 },
        tabBarLabelStyle: { fontFamily: fonts.bodyMedium, fontSize: 11 },
        sceneStyle: { backgroundColor: colors.paper },
      }}
    >
      <Tabs.Screen name="index" options={{ title: t("tabHome"), tabBarIcon: ({ focused }) => <TabEmoji emoji="🏠" focused={focused} /> }} />
      <Tabs.Screen name="today" options={{ title: t("tabToday"), tabBarIcon: ({ focused }) => <TabEmoji emoji="📒" focused={focused} /> }} />
      <Tabs.Screen name="league" options={{ title: t("tabLeague"), tabBarIcon: ({ focused }) => <TabEmoji emoji="🏆" focused={focused} /> }} />
      <Tabs.Screen name="arena" options={{ title: t("tabArena"), tabBarIcon: ({ focused }) => <TabEmoji emoji="🏟️" focused={focused} /> }} />
      <Tabs.Screen name="chat" options={{ href: null, title: t("tabChat") }} />
      <Tabs.Screen name="profile" options={{ title: t("tabProfile"), tabBarIcon: ({ focused }) => <TabEmoji emoji="🎖️" focused={focused} /> }} />
    </Tabs>
  );
}

const styles = StyleSheet.create({
  emoji: { fontSize: 21 },
  dim: { opacity: 0.45 },
});
