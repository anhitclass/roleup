# RoleUp: AI Role Model Todo App (MVP)

Ye project do hisson me hai: `backend/` (Python, Django aur Django REST Framework) aur `mobile/` (React Native, Expo SDK 58, Expo Router). Isme plan ke Phase 1 ke saare features hain: login, onboarding, 6 role model personas, AI se roz ka plan, points aur streak, weekly leagues, badges aur report card.

## Project me kya kahan hai

| Folder | Kya hai |
|---|---|
| `backend/accounts` | Register, login (JWT), profile, onboarding, account delete |
| `backend/personas` | 6 personas aur unke Hinglish task templates (`seed_data.py`) |
| `backend/planner` | AI plan generator, safety guardrails, points aur streak engine |
| `backend/competition` | Weekly leagues, promotion/demotion, badges, leaderboards |
| `mobile/src/app` | Screens: login, onboarding, Aaj, League (Merit list), Report card |
| `mobile/src/lib` | API client, login session, types |
| `mobile/src/ui` | Design system: colors, fonts, buttons, task row |

## Zaroori cheezein

Computer par Python 3.11 ya 3.12 aur Node.js 22 ya usse naya LTS version chahiye (ye project Python 3.12 aur Node 22 par test hua hai). Phone par Play Store ya App Store se **Expo Go** app install karo. Phone aur computer ek hi WiFi par hone chahiye.

## Step 1: Backend chalao

Terminal kholo aur backend folder me jaakar virtual environment banao:

```bash
cd backend
python -m venv venv
```

Mac par `python` command na mile toh har jagah `python3` likho. Use activate karo. Windows par `venv\Scripts\activate`, aur Mac ya Linux par `source venv/bin/activate`. Phir packages install karo:

```bash
pip install -r requirements.txt
```

Ab `.env.example` ko `.env` naam se copy karo (Windows: `copy .env.example .env`, Mac/Linux: `cp .env.example .env`). Usme `DJANGO_DEBUG=True` pehle se hai. AI plans chahiye toh `ANTHROPIC_API_KEY` bhi daalo (ye optional hai, neeche dekho). Phir database banao aur server chalao:

```bash
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver 0.0.0.0:8000
```

`createsuperuser` sirf admin panel ke liye hai, skip bhi kar sakte ho. Browser me `http://localhost:8000/api/health/` kholo; `{"status": "ok"}` dikhe toh backend chal raha hai. `0.0.0.0` zaroori hai taaki phone computer tak pahunch sake. Windows firewall poochhe toh Python ko private network par allow karo.

## Step 2: Mobile app chalao

Doosra terminal kholo:

```bash
cd mobile
npm install
npx expo start
```

Terminal me QR code aayega. Android par Expo Go app se scan karo, iPhone par Camera app se. App apne aap usi computer ka IP lekar port 8000 par backend se jud jata hai.

Agar app "Server se connect nahi ho paya" bole, toh `mobile/.env.example` ko `mobile/.env` naam se copy karo aur usme `EXPO_PUBLIC_API_URL=http://<computer-ka-IP>:8000` likho. IP Windows par `ipconfig` (IPv4 Address) se, aur Mac par `ipconfig getifaddr en0` se milega. Phir `npx expo start -c` se dobara chalao.

## AI (Claude API)

Backend ki `.env` me `ANTHROPIC_API_KEY` daalne par har din ka plan Claude banata hai. Key na ho, ya AI kisi wajah se fail ho jaye, toh app built-in templates se plan bana deta hai, isliye app hamesha chalta rahega (template wale plans abhi sirf Hinglish me hain). Default model `claude-haiku-5-5` hai jo sasta aur fast hai; behtar plans ke liye `.env` me `AI_MODEL=claude-sonnet-5-5` kar sakte ho. API key banane aur latest models ya pricing ke liye https://docs.claude.com dekho.

AI ka har plan save hone se pehle safety rules se guzarta hai (`backend/planner/services/guardrails.py`): neend ke time aur college/office ke time me koi task nahi, free time se zyada kaam nahi, aur crash diet, fasting, supplements jaise tasks block. Plan galat ho toh AI ko ek baar sudharne ka mauka milta hai, phir bhi galat ho toh template plan banta hai.

API key sirf backend ki `.env` me rakho, app ke code me kabhi nahi. `.env` file git me commit mat karna (`.gitignore` me pehle se hai).

## Bhasha (English, हिंदी, Hinglish)

App pehli baar khulte hi bhasha poochta hai. Uske baad poora app usi bhasha me chalta hai: saari screens, server ke messages (errors, points wale messages), personas, tasks, coach ke messages, badges, league ke naam aur AI plans. Bhasha baad me Report card ki settings se, ya login screen par "Bhasha badlo" se badal sakte ho. Bhasha ya role model badalne par, agar aaj koi task tick nahi hua hai, toh aaj ka plan turant nayi bhasha me dobara ban jata hai.

Texts kahan hain: app ki screens ke `mobile/src/i18n/strings.ts` me, server ke messages `backend/core/i18n.py` me, aur personas ke `backend/personas/seed_data.py` ke `translations` me. App har request ke saath `X-App-Language` header bhejta hai.

## Competition kaise dikhta hai

Onboarding poori karte hi har user is hafte ki ek league me chala jata hai (ek league me 30 log, sab same tier ke). Jaise-jaise log signup karte hain, wo isi league me judte jaate hain. "Aaj" screen par peeli patti dikhati hai ki aap league me kis number par ho, aur League tab ki "Merit list" me sabki rank, level aur is hafte ke points hain. Upar wale (hara ▲) agle hafte upar ki league me jayenge aur neeche wale (laal ▼) ek league neeche, aur har league ka #1 "Weekly Champion" badge paata hai. Doosra tab us role model ke is hafte ke top 50 dikhata hai.

Akele test karne ke liye demo users bana sakte ho. Ye random points ke saath aapki league me dikhte hain:

```bash
python3 manage.py seed_demo_users --count 20
```

Hatane ke liye `python3 manage.py seed_demo_users --delete` chalao. Asli competition dekhna ho toh doosre phone par (ya logout karke) ek aur account banao aur dono se tasks tick karo.

## Game ke rules aur unki jagah

| Rule | Value | Code me kahan |
|---|---|---|
| Din ke max points | 150 | `planner/services/scoring.py` (`DAILY_CAP`) |
| Task kab se tick ho sakta hai | Apne time se 2 ghante pehle | `OPENS_BEFORE_MIN` |
| Der se tick | 3 ghante baad aadhe points | `LATE_AFTER_MIN` |
| Streak bonus | Har din +1%, max +25% | `STREAK_BONUS_PER_DAY`, `STREAK_BONUS_MAX` |
| Perfect Day | 80%+ tasks par +20 | `PERFECT_DAY_RATIO`, `PERFECT_DAY_BONUS` |
| Ek saath tick | 2 minute me max 3 | `RAPID_WINDOW_SECONDS`, `RAPID_MAX` |
| Streak freeze | Har hafte 1 free | `competition/services.py` |
| League size | 30 log | `competition/models.py` (`LEAGUE_SIZE`) |
| Promote aur demote | Top 5 aur bottom 5 (chhote group me kam), Bronze me demotion nahi | `competition/services.py` |
| Levels | 1,000 / 3,000 / 7,000 / 15,000 XP | `planner/services/levels.py` |

User ka "din" raat 4 baje badalta hai, taaki der raat tak jaagne wale ke tasks usi din me gine jayein.

## Weekly league ka result

Hafta Somvaar se Ravivaar tak chalta hai. Somvaar subah 6 baje ke baad jab koi bhi League screen kholta hai, pichhle hafte ka result apne aap ban jata hai, isliye cron zaroori nahi. Server par cron lagana ho toh har Somvaar subah `python manage.py close_week` chalao.

## Personas aur tasks badalna

`backend/personas/seed_data.py` me naye personas ya tasks jodo, phir `python manage.py seed_personas` chalao. Admin panel (`http://localhost:8000/admin`) se bhi personas badal sakte ho. Personas hamesha "type" ke hisaab se rakho, kisi real celebrity ke naam ya photo ke saath nahi.

## Tests

Backend me 77 automated tests hain (points, streak, leagues, safety rules, poora API flow, AI integration, aur Arena ke saare features):

```bash
cd backend
python manage.py test
```

Mobile code ka TypeScript check:

```bash
cd mobile
npx tsc --noEmit
```

## API endpoints

| Method | URL | Kaam |
|---|---|---|
| POST | `/api/auth/register/` | Naya account (`date_of_birth` 18+ ya `age_confirmed: true`; optional `referral_code`) |
| POST | `/api/auth/login/` | Login, JWT tokens milte hain |
| POST | `/api/auth/refresh/` | Naya access token |
| GET, PATCH, DELETE | `/api/me/` | Profile dekhna, badalna, account delete |
| POST | `/api/onboarding/` | Onboarding ke jawab |
| GET | `/api/personas/` | Saare personas |
| GET | `/api/plans/today/` | Aaj ka plan (pehli baar kholne par banta hai) |
| POST | `/api/plans/today/regenerate/` | Naya plan (koi task tick hone se pehle, din me 2 baar) |
| POST | `/api/tasks/{id}/complete/` | Task tick |
| POST | `/api/tasks/{id}/undo/` | Tick hatana |
| GET | `/api/league/current/` | Is hafte ki league |
| GET | `/api/leaderboard/persona/{slug}/` | Us persona ke is hafte ke top 50 |
| GET | `/api/badges/` | Saare badges, mile ya nahi |
| GET | `/api/stats/week/` | Pichhle 7 din ka hisaab |
| GET | `/api/focus/` | Focus timer ka hisaab aur league ka focus board |
| POST | `/api/focus/start/`, `/api/focus/{id}/finish/` | Session shuru (25 ya 50 min) aur khatam |
| GET, POST | `/api/duels/` | Mere duels, naya challenge (`username`) |
| POST | `/api/duels/{id}/accept/`, `.../decline/`, `.../cancel/` | Duel ka jawab |
| GET, POST | `/api/squad/` | Mera squad, naya squad |
| POST | `/api/squad/join/`, `/api/squad/leave/` | Code se judna, chhodna |
| GET | `/api/squad/leaderboard/` | Is hafte ke top squads |
| GET | `/api/season/` | Mahine ki ranking aur Hall of Fame |
| GET | `/api/challenges/`, `/api/challenges/{slug}/` | 21 din ke challenges |
| POST | `/api/challenges/{slug}/join/`, `.../checkin/` | Judna, roz ka check-in |
| GET | `/api/orgs/?q=` | College ya company search |
| POST | `/api/orgs/join/`, `/api/orgs/leave/` | College/company chunna, chhodna |
| GET | `/api/orgs/leaderboard/` | College/company leaderboard |
| GET, PUT, DELETE | `/api/mission/` | Mission countdown |
| GET | `/api/referral/` | Invite code aur share message |
| GET | `/api/wrapped/` | Mahine ka Wrapped |
| GET, POST | `/api/coach/` | AI coach se baat |
| POST | `/api/coach/{id}/report/` | Coach ka jawab report karna |

## Arena: naye features

App me naya **Arena** tab hai, jahan se ye sab khulta hai:

- **Goal wali leagues:** Leagues ab goal ke hisaab se bante hain: college students, exam aspirants, working professionals aur fitness. Ye onboarding ke jawab (kaam aur goal) se apne aap tay hota hai.
- **Focus timer:** 25 ya 50 minute ka session. Time server naapta hai; poora session hone par har 5 minute ka 1 point (din me 30 points tak), aur app se 1 minute se zyada bahar gaye toh session toot jata hai. League ka "Most Focused" board bhi hai.
- **1v1 Duel:** League ya squad ke kisi ko 7 din ka challenge. Jiske zyada points (tasks + focus), wo jeetta hai aur "Duel Vijeta" badge pata hai. Ek saath 3 duel tak, aur 48 ghante me accept na ho toh challenge khatam.
- **Squad:** 2 se 5 dosto ki team, invite code se. Sabke hafte ke points judte hain, aur jis din sab ek task karein, squad streak badhta hai. Isi se "accountability partner" bhi ho jata hai (2 logon ka squad).
- **Season aur Hall of Fame:** Har mahina naya season. Mahina khatam hone par top 3 ko trophy badge milta hai, aur wo Hall of Fame me hamesha dikhte hain.
- **21 din ke challenges:** 5 challenges pehle se hain (jaldi uthna, 30 min padhai, 5000 kadam, bina junk food, 1 ghanta bina phone). 30 din ke andar 21 check-in karne par badge aur Home feed par post. Naye challenges admin panel se jodo.
- **College aur company leagues:** User apna college ya company chunta hai (ya naya jodta hai), aur uske hafte ke points sabke saath judte hain. Admin panel me sahi naam ko "verified" kar sakte ho.
- **Mission countdown:** "Prelims tak 120 din" jaisa bada goal. Aaj screen par countdown dikhta hai aur AI plan ise dhyan me rakhta hai.
- **AI coach chat:** Hindi, Hinglish ya English me coach se baat, aur "🔊 Suno" se jawab sunna. API key na ho toh seedhe, pehle se likhe jawab aate hain. Khud ko nuksaan ya gehri pareshani wale message AI ko nahi jaate; app turant Tele-MANAS (14416) aur 112 ki jaankari deta hai. Din me 20 messages tak, aur har jawab report ho sakta hai.
- **Referral:** Har user ka 6 akshar ka invite code. Dost us code se signup karke 3 alag din tasks kare, toh dono ko ek streak freeze (zyada se zyada 3) aur laane wale ko "Dost Laaye" badge. Invite message me Play Store link ke liye `.env` me `APP_DOWNLOAD_URL` daalo.
- **Share cards aur Monthly Wrapped:** Profile me progress card aur Arena me mahine ka Wrapped, dono ek tap me photo bankar WhatsApp ya Instagram par share hote hain.
- **Comeback:** 3 din se zyada gayab rehne ke baad plan halka banta hai, coach swagat karta hai, aur pehla task karne par "Comeback" badge milta hai.
- **Reminders aur overtake alert:** Profile me "Roz ke reminders" on karne par phone uthne ke 10 minute baad aur shaam 8:30 baje yaad dilata hai. League me koi aapko peeche kar de, toh Aaj screen kholte hi bataya jata hai.
- **Signup par janam tareekh:** Checkbox ki jagah ab janam tareekh li jaati hai, aur 18 se kam umar par account nahi banta.
- **Creator routines:** Admin panel me kisi persona par `creator_name` bharne se wo "✨ {naam} ka routine" ke saath dikhta hai. Ye sirf creator ki likhit permission ke baad karna.

Expo Go me reminders (local notifications), share aur "Suno" chalte hain. Kuch Android phones par Expo Go notifications me dikkat de sakta hai; asli build (EAS) me ye theek chalte hain.

## Home feed aur competitor chat

Home tab par community feed hai: log apni jeet (exam clear, 5 km daud, naukri) share karte hain, doosre "Shaabaash" dete hain, aur streak, level-up aur Weekly Champion jaisi achievements apne aap post hoti hain (Report card me band kar sakte ho). Competitor chat 7 din ke streak ya 1000 XP ke baad khulti hai, sirf apni league ke un competitors ke saath jinki chat bhi khuli ho. Posts aur chat me gande shabd, phone number, email aur link apne aap rukte hain; har post aur message report ho sakta hai, users block ho sakte hain, aur 3 reports par post apne aap chhup jaati hai. Reports admin panel ke "Social reports" me dikhti hain. Rules `backend/social/services.py` aur `backend/social/views.py` me hain.

Naye app icon aur Play Store graphics `mobile/assets/` aur `store/` folder me hain.

## Play Store ke liye pages aur reports

Backend teen public pages deta hai: `/privacy/` (Privacy Policy), `/terms/` (Terms of Use) aur `/delete-account/` (app ke bahar se account delete karna). English default hai, Hindi ke liye `?lang=hi` lagao. In pages me naam aur email `.env` ke `LEGAL_OWNER_NAME` aur `LEGAL_CONTACT_EMAIL` se aate hain. App me har task aur coach message par "Report" button hai; reports admin panel ke "Content reports" me dikhti hain. Play Console ke forms ke jawab `Play-Store-Guide.md` me hain.

## Server par daalna (production)

Backend ko kisi bhi Python hosting par chala sakte ho jo Postgres deti ho. `.env` me `DJANGO_DEBUG=False`, ek lamba random `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS` me apna domain aur `DATABASE_URL` set karo. Phir `python manage.py migrate` chalao aur server `gunicorn config.wsgi` se start karo. Backend HTTPS par hona chahiye, kyunki Android ka asli (build kiya hua) app plain HTTP ko block karta hai. Admin panel ki CSS ke liye static files ko web server ya WhiteNoise jaise package se serve karna hoga.

App ke liye `mobile/.env` me `EXPO_PUBLIC_API_URL=https://<aapka-domain>` daalo, `app.json` me naam, icon aur `android.package` apne hisaab se set karo, aur EAS se build banao: pehli baar `npx eas-cli@latest build:configure`, phir `npx eas-cli@latest build -p android`. Iske liye free Expo account chahiye. Details: https://docs.expo.dev/build/setup/

## Abhi kya nahi hai (Phase 2)

Google login aur phone OTP (Google Cloud aur SMS provider ka account, DLT registration aur alag build chahiye), home screen widget (EAS build chahiye), server se push alerts (abhi app ke andar alert aur phone par local reminders hain), photo proof aur AI se uski jaanch, quiz duels (pehle jaanche hue sawalon ka bank chahiye), phone ke steps (Health Connect / HealthKit), AI weekly report aur Premium payments abhi nahi hain. Task me `proof` field pehle se rakhi hai taaki Phase 2 aasaan rahe. 18 se kam umar ke users ke liye app abhi band hai (wajah plan document ke safety section me hai).

## Dikkat aaye toh

"Server se connect nahi ho paya": check karo ki backend `0.0.0.0:8000` par chal raha hai, phone aur computer ek WiFi par hain, firewall Python ko rok nahi raha, aur `EXPO_PUBLIC_API_URL` me sahi IP hai. Expo Go "incompatible SDK" jaisa error de toh Expo Go app update karo; ye project SDK 58 par bana hai. Plan na dikhe toh pehle onboarding poori karo. AI plan ki jagah template plan aa raha ho toh backend terminal me error dekho (aksar API key galat hoti hai).
# roleup
