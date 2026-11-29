import { Image, Pressable, ScrollView, StyleSheet, View } from "react-native";

import logo from "../../assets/icon.png";
import { SafeAreaView } from "react-native-safe-area-context";

import { useI18n, type Lang } from "../i18n";
import { colors, MARGIN_X } from "../ui/theme";
import { Txt } from "../ui/Txt";

const OPTIONS: { lang: Lang; label: string; hint: string }[] = [
  { lang: "en", label: "English", hint: "Everything in English" },
  { lang: "hi", label: "हिंदी", hint: "सब कुछ हिंदी में" },
  { lang: "hinglish", label: "Hinglish", hint: "Hindi, English letters me" },
];

/** App pehli baar khulne par: bhasha chuno. Ye teeno bhashaon me likha hai. */
export default function LanguageScreen() {
  const { setLang } = useI18n();

  return (
    <SafeAreaView style={styles.safe}>
      <ScrollView contentContainerStyle={styles.page}>
        <View style={styles.marginLine} />
        <Image source={logo} style={styles.logo} accessibilityIgnoresInvertColors />
        <Txt variant="title" style={styles.brand}>
          RoleUp
        </Txt>
        <Txt variant="heading">Choose your language</Txt>
        <Txt variant="heading">अपनी भाषा चुनें</Txt>
        <Txt variant="heading">Apni bhasha chuno</Txt>

        <View style={styles.options}>
          {OPTIONS.map((option) => (
            <Pressable
              key={option.lang}
              onPress={() => void setLang(option.lang)}
              accessibilityRole="button"
              accessibilityLabel={`${option.label}. ${option.hint}`}
              style={({ pressed }) => [styles.option, pressed && styles.pressed]}
            >
              <Txt variant="title" style={styles.optionLabel}>
                {option.label}
              </Txt>
              <Txt variant="small">{option.hint}</Txt>
            </Pressable>
          ))}
        </View>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: colors.paper },
  page: { paddingLeft: MARGIN_X + 18, paddingRight: 24, paddingTop: 48, paddingBottom: 40, minHeight: "100%" },
  marginLine: { position: "absolute", left: MARGIN_X, top: 0, bottom: 0, width: 1.5, backgroundColor: colors.margin },
  logo: { width: 84, height: 84, borderRadius: 22, marginBottom: 12 },
  brand: { fontSize: 46, lineHeight: 56, marginBottom: 16 },
  options: { marginTop: 28, gap: 14 },
  option: {
    paddingVertical: 14,
    paddingHorizontal: 18,
    borderRadius: 14,
    borderWidth: 1.5,
    borderColor: colors.ink,
    backgroundColor: colors.white,
  },
  pressed: { backgroundColor: colors.highlight },
  optionLabel: { fontSize: 28, lineHeight: 36 },
});
