import { LinearGradient } from "expo-linear-gradient";
import { router } from "expo-router";
import type { ReactNode } from "react";
import { Pressable, RefreshControl, ScrollView, StyleSheet, Text, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";

import { useI18n } from "../i18n";
import { gradients, type Gradient } from "./gradients";
import { PaperBackground } from "./PaperBackground";
import { colors, fonts } from "./theme";

type Props = {
  title: string;
  emoji?: string;
  colors?: Gradient;
  children: ReactNode;
  refreshing?: boolean;
  onRefresh?: () => void;
  scroll?: boolean;
  overlay?: ReactNode;
};

/** Arena ke har screen ka dhaancha: rangeen header + back button + scroll. */
export function StackScreen({ title, emoji, colors: bar = gradients.ink, children, refreshing = false, onRefresh, scroll = true, overlay }: Props) {
  const { t } = useI18n();
  return (
    <SafeAreaView edges={["top", "bottom"]} style={styles.safe}>
      <PaperBackground />
      <LinearGradient colors={bar} start={{ x: 0, y: 0 }} end={{ x: 1, y: 1 }} style={styles.bar}>
        <Pressable
          onPress={() => (router.canGoBack() ? router.back() : router.replace("/"))}
          hitSlop={12}
          accessibilityRole="button"
          accessibilityLabel={t("back")}
          style={styles.backButton}
        >
          <Text style={styles.back}>‹</Text>
        </Pressable>
        <Text style={styles.title} numberOfLines={1} accessibilityRole="header">
          {emoji ? `${emoji}  ` : ""}
          {title}
        </Text>
      </LinearGradient>
      {scroll ? (
        <ScrollView
          contentContainerStyle={styles.content}
          keyboardShouldPersistTaps="handled"
          refreshControl={onRefresh ? <RefreshControl refreshing={refreshing} onRefresh={onRefresh} tintColor={colors.ink} /> : undefined}
        >
          {children}
        </ScrollView>
      ) : (
        <View style={styles.fill}>{children}</View>
      )}
      {overlay}
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: colors.paper },
  bar: { flexDirection: "row", alignItems: "center", gap: 6, paddingHorizontal: 12, paddingVertical: 12 },
  backButton: { width: 36, height: 36, borderRadius: 18, alignItems: "center", justifyContent: "center", backgroundColor: "rgba(255,255,255,0.18)" },
  back: { color: "#FFFFFF", fontSize: 30, lineHeight: 32, marginTop: -3 },
  title: { flex: 1, color: "#FFFFFF", fontFamily: fonts.bodyBold, fontSize: 20 },
  content: { padding: 16, paddingBottom: 48, gap: 14 },
  fill: { flex: 1 },
});
