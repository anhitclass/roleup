// Docs: https://docs.expo.dev/guides/customizing-metro/
const { getDefaultConfig } = require("expo/metro-config");

const config = getDefaultConfig(__dirname);

// macOS jab external drive (exFAT/FAT32) par files likhta hai, toh har file ke saath
// "._naam" wali chhupi AppleDouble file bana deta hai. Metro unhe code samajh kar padhta
// hai aur crash ho jaata hai, isliye unhe bundler se bahar rakhte hain.
const appleDouble = /(^|[\\/])\._[^\\/]*$/;
const current = config.resolver.blockList;
config.resolver.blockList = [
  ...(Array.isArray(current) ? current : current ? [current] : []),
  appleDouble,
];

module.exports = config;
