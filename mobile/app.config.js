// app.json ki saari settings yahan aati hain. Ye file sirf wo jodti hai jo file maujood hone par hi chahiye.
//
// Android push (Firebase Cloud Messaging) ke liye `google-services.json` chahiye:
//  - Seedha: Firebase console se download karke mobile/ folder me rakho (EAS build use upload kar deta hai).
//  - Repo public ho toh file commit mat karo; EAS me file variable banao:
//      eas env:create --environment production --name GOOGLE_SERVICES_JSON --type file --value ./google-services.json
// File na ho toh build phir bhi banega, bas Android par server push nahi aayenge. Poore steps: DEPLOY-VPS.md
const fs = require("fs");
const path = require("path");

module.exports = ({ config }) => {
  const localFile = path.join(__dirname, "google-services.json");
  const googleServicesFile = process.env.GOOGLE_SERVICES_JSON || (fs.existsSync(localFile) ? "./google-services.json" : undefined);
  return {
    ...config,
    android: {
      ...config.android,
      ...(googleServicesFile ? { googleServicesFile } : {}),
    },
  };
};
