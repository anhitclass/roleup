# RoleUp: Play Store Guide

Ye guide Play Console ke har form ke liye copy-paste jawab deti hai. Jawab is app ke asli behaviour ke hisaab se likhe gaye hain; app me kuch naya jodo (jaise analytics, ads ya payments), toh yahan ke jawab bhi badalne honge. Google ke forms ke sawal thode alag shabdon me ho sakte hain, isliye matlab dekh kar jawab chuno. Ye legal advice nahi hai; launch se pehle Privacy Policy aur Terms ek baar kisi lawyer se check karwa lena.

## 1. Upload se pehle ye zaroor karo

| Kaam | Kyun zaroori |
|---|---|
| Backend ko HTTPS domain par deploy karo aur 24x7 chalu rakho | Review ke time server band mila toh app "kaam nahi karti" bolkar reject ho sakti hai |
| Server ki `.env` me `LEGAL_OWNER_NAME`, `LEGAL_CONTACT_EMAIL`, `LEGAL_EFFECTIVE_DATE`, `LEGAL_JURISDICTION` bharo | Privacy Policy aur Terms me aapka naam aur email dikhega; khaali rahe toh page par warning dikhti hai |
| Browser me `https://<domain>/privacy/`, `/terms/` aur `/delete-account/` khol kar dekho | Ye links Play Console me dene hain |
| App build me `EXPO_PUBLIC_API_URL=https://<domain>` set karo | Iske bina release app server tak nahi pahunchega |
| Listing me AI ka zikr hai toh server par `ANTHROPIC_API_KEY` zaroor lagao | Listing me AI likha ho aur app template plans de, toh ise misleading maana ja sakta hai |
| Reviewer ke liye test account banao (Section 4) | App login maangta hai |
| Apna icon, splash screen aur unique package name (jaise `com.<aapkanaam>.roleup`) lagao | Package name publish ke baad kabhi nahi badal sakta |
| Production server par `seed_demo_users` kabhi mat chalana | Nakli users wali league misleading maani ja sakti hai |
| Play Store aur trademark me "RoleUp" naam check karo | Kisi aur ka naam ya brand lene par rejection ya notice aa sakta hai |
| Personal developer account hai toh 12+ testers ke saath lagatar 14 din closed testing | Production access ke liye Google ki shart |
| Admin panel me roz "Social reports" aur "Content reports" check karo | Feed aur chat wali apps ke liye Google ko asli moderation chahiye |

## 2. Links

| Play Console ka field | Kya daalna hai |
|---|---|
| Privacy policy URL | `https://<aapka-domain>/privacy/` |
| Delete account URL (Data safety form me) | `https://<aapka-domain>/delete-account/` |
| Terms of use | `https://<aapka-domain>/terms/` |
| Contact email | Wahi jo `LEGAL_CONTACT_EMAIL` me hai |

Ye pages English me khulte hain; Hindi ke liye link ke aakhir me `?lang=hi` lagao. Inki readable copies `privacy-policy.html` aur `terms-of-use.html` me bhi hain.

## 3. Store listing

**App name** (27/30 characters):

```
RoleUp: Role Model Routines
```

**Short description** (77/80 characters):

```
Live your day like a cricketer, doctor or topper. AI plans, points & leagues.
```

**Full description:**

```
RoleUp turns your role model into a daily routine you can actually follow.

Pick who you want to be like: a Cricketer, Doctor, Topper Student, Soldier, Movie Star or Entrepreneur. Tell RoleUp when you wake up, when you're busy and how much free time you have. Every day you get a realistic plan of small tasks that fits your life, made by an AI coach in English, Hindi or Hinglish.

WHAT YOU GET
• A daily plan that works around your college or office hours and protects your sleep
• Tasks for body, mind, skill and discipline, each with a short "why"
• Points, streaks and levels, from beginner to Legend
• Weekly leagues of up to 30 people: finish near the top to move up a league
• A Home feed where people share their wins and cheer each other on
• Competitor chat that unlocks after a 7-day streak or 1,000 XP
• A report card with your week, streaks and badges
• Solo Mode, if you'd rather not compete

SAFE AND FAIR
• No extreme diets or workouts in plans
• Daily point limits and task time windows keep leagues fair
• No ads
• Offensive words, phone numbers and links are blocked; report and block anyone
• Delete your account and data any time

Role models in RoleUp are general types, not real people.
RoleUp is not medical advice. If you have a health condition or injury, talk to a doctor before exercising.
RoleUp is for people aged 18 and above.
```

**Category:** Health & Fitness

**Hindi listing** (optional; Play Console me "Translations" se add karo):

```
RoleUp: रोल मॉडल रूटीन
```

```
क्रिकेटर, डॉक्टर या टॉपर जैसा दिन जिएँ। AI प्लान, पॉइंट्स और लीग।
```

```
RoleUp आपके रोल मॉडल को एक ऐसी रोज़ की दिनचर्या में बदलता है, जिसे आप सच में निभा सकें।

चुनिए आप किसके जैसा बनना चाहते हैं: क्रिकेटर, डॉक्टर, टॉपर स्टूडेंट, फ़ौजी, मूवी स्टार या उद्यमी। बताइए आप कब उठते हैं, कब व्यस्त रहते हैं और आपके पास कितना खाली समय है। हर दिन आपको छोटे-छोटे टास्क वाला एक ऐसा प्लान मिलता है जो आपकी ज़िंदगी में फ़िट हो, जिसे AI कोच हिंदी, English या Hinglish में बनाता है।

आपको क्या मिलता है
• कॉलेज या ऑफ़िस के समय के हिसाब से बना रोज़ का प्लान, जो आपकी नींद का भी ध्यान रखे
• शरीर, दिमाग़, हुनर और अनुशासन के टास्क, हर टास्क के साथ छोटा-सा "क्यों"
• पॉइंट्स, स्ट्रीक और लेवल, शुरुआत से लेजेंड तक
• 30 लोगों तक की हफ़्तेवार लीग: टॉप पर रहें और ऊपर की लीग में जाएँ
• होम फ़ीड, जहाँ लोग अपनी जीत शेयर करते हैं और एक-दूसरे को शाबाशी देते हैं
• कॉम्पिटिटर चैट, जो 7 दिन की स्ट्रीक या 1,000 XP पर खुलती है
• आपके हफ़्ते, स्ट्रीक और बैज वाला रिपोर्ट कार्ड
• मुक़ाबला न करना चाहें तो सोलो मोड

सुरक्षित और ईमानदार
• प्लान में कोई ख़तरनाक डाइट या कसरत नहीं
• रोज़ की पॉइंट्स सीमा और टास्क के समय से लीग ईमानदार रहती है
• कोई विज्ञापन नहीं
• गंदे शब्द, फ़ोन नंबर और लिंक अपने आप रुकते हैं; किसी को भी रिपोर्ट या ब्लॉक करें
• कभी भी अकाउंट और डेटा डिलीट करें

RoleUp के रोल मॉडल आम टाइप हैं, असली लोग नहीं।
RoleUp मेडिकल सलाह नहीं देता। कोई बीमारी या चोट हो तो कसरत से पहले डॉक्टर से सलाह लें।
RoleUp सिर्फ़ 18 साल और उससे ज़्यादा उम्र के लोगों के लिए है।
```

**Graphics:**

| Cheez | Size |
|---|---|
| App icon | 512 × 512 PNG (taiyar: `store/play-icon-512.png`) |
| Feature graphic | 1024 × 500 (taiyar: `store/feature-graphic-1024x500.png`) |
| Phone screenshots | 2 se 8 (asli app ke: Home feed, Aaj, League podium, Chat, Report card) |

Screenshots me kisi celebrity ki photo, nakli ranking, ya "No. 1 app" aur "guaranteed results" jaise claims mat daalna. League ka screenshot apne asli test accounts se lena, demo users se nahi.

## 4. App access

Play Console me ye chuno: `All or some functionality in my app is restricted`.

Reviewer chat bhi dekh sake, iske liye admin panel (`/admin/`) me `playreview` ka Profile kholkar Total XP 1000 kar do, aur `playreview2` naam ka doosra account bhi isi tarah bana kar onboarding karwa do; dono ek hi league me honge. Test account aise banao: production server wale app me `playreview` naam se account banao, English chuno, aur koi bhi role model lekar onboarding poori karo. Ye account kabhi delete mat karna; password badlo toh yahan bhi update karna.

Instructions box me ye paste karo:

```
Login is required. On first launch, choose "English", then log in with:
Username: playreview
Password: <your test password>

The account has already finished onboarding.
Today tab: the daily plan. A task can be ticked from 2 hours before its scheduled time. Tap a task to see why it matters, or to report it.
League tab: the weekly leaderboard.
Report card tab: progress, settings, Privacy policy, Terms of use and account deletion.
Home tab: the community feed. Long-press or use the menu on a post to report it or block the user.
Chat tab: competitor chat unlocks at a 7-day streak or 1,000 XP. This test account has 1,000 XP, so you can open a chat with "playreview2" from the League or Chat tab. Long-press a message to report it; the menu at the top blocks the user.
```

## 5. Ads

`No, my app does not contain ads`

## 6. Content rating

Category: `All Other App Types`

| Sawal ka topic | Jawab |
|---|---|
| Violence | No |
| Sexual content ya nudity | No |
| Bad language | No |
| Alcohol, tobacco ya drugs | No |
| Gambling | No |
| Fear ya horror | No |
| Users aapas me baat ya content share kar sakte hain? | Yes: text chat aur Home feed par text posts (photo ya audio nahi). Moderation ke sawal par: report, block aur auto-filter hai |
| User ki location share hoti hai? | No |
| Digital purchases | No |
| Unrestricted internet access | No |

## 7. Target audience and content

| Sawal | Jawab |
|---|---|
| Target age groups | Sirf `18 and over` |
| Could your app unintentionally appeal to children? | No |

## 8. Data safety

| Sawal | Jawab |
|---|---|
| Does your app collect or share any of the required user data types? | Yes |
| Is all of the user data collected by your app encrypted in transit? | Yes (ye tabhi sach hai jab backend HTTPS par ho) |
| Account creation method | Username and password |
| Do you provide a way for users to request that their data is deleted? | Yes, `https://<aapka-domain>/delete-account/` |

| Play ka data type | Collected | Shared | Required ya Optional | Purposes |
|---|---|---|---|---|
| Personal info: User IDs (username) | Yes | No | Required | App functionality, Account management |
| Personal info: Email address | Yes | No | Optional | Account management |
| Personal info: Other info (date of birth; college or company name) | Yes | No | Required (date of birth), college/company optional | Account management, App functionality |
| Health and fitness: Health info (health notes) | Yes | No | Optional | App functionality |
| Health and fitness: Fitness info (fitness level, exercise tasks) | Yes | No | Required | App functionality, Personalization |
| App activity: App interactions (tasks, points, league, focus timer, duels, squads, challenges, missions, cheers, reports) | Yes | No | Required | App functionality, Fraud prevention, security, and compliance |
| App activity: Other user-generated content (Home feed posts) | Yes | No | Optional | App functionality |
| Messages: Other in-app messages (competitor chat, AI coach chat) | Yes | No | Optional | App functionality |

Har data type ke liye "Is this data processed ephemerally?" ka jawab `No` hai. Baaki sab types (Location, Financial info, Emails, SMS or MMS, Photos and videos, Audio, Files and docs, Calendar, Contacts, Web browsing, App info and performance, Device or other IDs) ke liye "not collected" rakho.

"Shared" isliye `No` hai kyunki Google un service providers ko sharing nahi maanta jo aapki taraf se data process karte hain, jaise hosting aur AI provider Anthropic; ye baat Privacy Policy me likhi hai. Baad me analytics ya crash reporting (jaise Firebase ya Sentry) jodo, toh ye form update karna.

## 9. Baaki declarations

| Form | Jawab |
|---|---|
| News apps | No |
| Government apps | No |
| Financial features | My app doesn't provide any financial features |
| Health apps | Sirf fitness ya activity wale features chuno; medical, disease ya clinical wale options mat chuno |
| Advertising ID | No |

Pehla build upload karne ke baad Play Console ke App bundle explorer me permissions dekh lena. Agar `com.google.android.gms.permission.AD_ID` dikhe, toh `mobile/app.json` ke `android` me `"blockedPermissions": ["com.google.android.gms.permission.AD_ID"]` jodkar naya build banao.

## 10. Rejection ka khatra: kya check kiya

| Google ki policy | Is app me | Status |
|---|---|---|
| AI-generated content: users ko bura content report karne ka option | Har task aur coach message par "Report" button; reports admin panel me | Jod diya |
| Privacy policy app ke andar aur public link par | Login screen aur Report card me links, `/privacy/` page | Jod diya |
| Account deletion app ke andar aur web link se | Report card me delete, `/delete-account/` page | Jod diya |
| Health advice | Onboarding aur Report card me disclaimer, Terms me "not medical advice", AI plans par safety rules | Jod diya |
| Impersonation aur intellectual property | Sirf role model types, kisi real celebrity ka naam ya photo nahi | Theek hai |
| Real-money gambling ya contests | Koi cash prize ya entry fee nahi | Theek hai; aage bhi mat jodna |
| Bachche (Families policy) | 18+ checkbox aur target audience 18+ | Theek hai |
| Sensitive permissions | Location, camera, contacts jaisi koi permission nahi | Theek hai |
| User-generated content (Home feed aur chat) | Terms me community rules; gande shabd, phone, email aur link apne aap block; har post aur message par report; user block; 3 reports par post apne aap chhupti hai; admin panel me review | Jod diya; reports roz dekhna aapka kaam |
| Strangers se chat | Sirf 18+, sirf apni league ke competitors, 7 din streak ya 1000 XP ke baad, phone/link share nahi ho sakte, 1 minute me 15 messages tak | Jod diya |
| Broken functionality | Server 24x7, HTTPS aur sahi API URL | Aapko karna hai |
| Misleading listing | Medical claims, "guaranteed results", nakli reviews ya ranking nahi | Aapko dhyan rakhna hai |

AI reports dekhne ke liye admin panel (`/admin/`) me "Content reports" kholo. Koi report aaye toh content dekh kar zaroorat ho toh guardrails (`planner/services/guardrails.py`) me rule jodo, phir report ko "Reviewed" mark karo.

### Naye features ke saath dhyan dene wali baatein

AI coach ke har jawab par "🚩 Report" button hai, jo Google Play ki AI-generated content policy ke liye zaroori hai; reported jawab admin panel me "Coach messages" ke andar `reported` filter se dikhte hain. Reminders phone par hi set hote hain (local notifications), isliye Android 13+ par app pehli baar reminder on karne par permission maangta hai. App me koi cash prize ya paid entry contest nahi hai; duels, seasons aur challenges ke inaam sirf badges aur trophies hain.

## 11. Release ka order

1. Internal testing me pehla build upload karke khud chala kar dekho.
2. Closed testing me 12+ testers ke saath lagatar 14 din chalao (personal account ke liye zaroori).
3. Production access ke liye apply karo, phir production release banao.
4. Google ka koi policy email aaye, toh usme bataya issue theek karke naya build upload karo.
