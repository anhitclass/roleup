"""
Backend ke saare user-facing texts teen bhashaon me: Hinglish (default), Hindi (Devanagari), English.
Personas ke texts unke `translations` field me hain. App har request me `X-App-Language` header bhejta hai.
"""
from django.core.exceptions import ObjectDoesNotExist

LANGS = ("hinglish", "hi", "en")
DEFAULT_LANG = "hinglish"
LANGUAGE_HEADER = "HTTP_X_APP_LANGUAGE"


def normalize(value) -> str | None:
    value = (value or "").strip().lower()
    return value if value in LANGS else None


def request_lang(request) -> str:
    """Header ki bhasha, warna user ki profile ki, warna Hinglish."""
    header = normalize(request.META.get(LANGUAGE_HEADER))
    if header:
        return header
    user = getattr(request, "user", None)
    if user is not None and user.is_authenticated:
        try:
            language = normalize(user.profile.language)
        except ObjectDoesNotExist:
            language = None
        if language:
            return language
    return DEFAULT_LANG


MESSAGES = {
    "age_required": {
        "hinglish": "Abhi ye app sirf 18 saal ya usse bade users ke liye hai.",
        "hi": "अभी यह ऐप सिर्फ़ 18 साल या उससे ज़्यादा उम्र वालों के लिए है।",
        "en": "For now, this app is only for people aged 18 or older.",
    },
    "username_taken": {
        "hinglish": "Ye username pehle se kisi ne le liya hai. Koi aur chuno.",
        "hi": "यह यूज़रनेम पहले से किसी ने ले लिया है। कोई दूसरा चुनें।",
        "en": "That username is already taken. Try another one.",
    },
    "username_invalid": {
        "hinglish": "Username me sirf letters, numbers aur @ . + - _ chal sakte hain.",
        "hi": "यूज़रनेम में सिर्फ़ अक्षर, नंबर और @ . + - _ चल सकते हैं।",
        "en": "Usernames can only use letters, numbers and @ . + - _",
    },
    "password_too_short": {
        "hinglish": "Password kam se kam 8 characters ka hona chahiye.",
        "hi": "पासवर्ड कम से कम 8 अक्षरों का होना चाहिए।",
        "en": "Password must be at least 8 characters.",
    },
    "password_too_common": {
        "hinglish": "Ye password bahut aam hai. Koi mushkil password chuno.",
        "hi": "यह पासवर्ड बहुत आम है। कोई मुश्किल पासवर्ड चुनें।",
        "en": "That password is too common. Pick a harder one.",
    },
    "password_entirely_numeric": {
        "hinglish": "Password sirf numbers ka nahi ho sakta.",
        "hi": "पासवर्ड सिर्फ़ नंबरों का नहीं हो सकता।",
        "en": "Password can't be only numbers.",
    },
    "password_too_similar": {
        "hinglish": "Password username jaisa nahi hona chahiye.",
        "hi": "पासवर्ड यूज़रनेम जैसा नहीं होना चाहिए।",
        "en": "Password is too similar to your username.",
    },
    "busy_both": {
        "hinglish": "Busy time ke liye start aur end dono do, ya dono khaali chhodo.",
        "hi": "व्यस्त समय के लिए शुरू और ख़त्म दोनों दें, या दोनों खाली छोड़ें।",
        "en": "Give both a start and an end for your busy hours, or leave both empty.",
    },
    "busy_same": {
        "hinglish": "Busy start aur end same nahi ho sakte.",
        "hi": "व्यस्त समय का शुरू और ख़त्म एक जैसा नहीं हो सकता।",
        "en": "Busy hours can't start and end at the same time.",
    },
    "sleep_range": {
        "hinglish": "Neend 4 se 12 ghante ke beech honi chahiye. Uthne aur sone ka time check karo.",
        "hi": "नींद 4 से 12 घंटे के बीच होनी चाहिए। उठने और सोने का समय जाँचें।",
        "en": "Sleep should be between 4 and 12 hours. Check your wake-up time and bedtime.",
    },
    "onboarding_first": {
        "hinglish": "Pehle onboarding poori karo.",
        "hi": "पहले ऑनबोर्डिंग पूरी करें।",
        "en": "Please finish onboarding first.",
    },
    "task_not_found": {
        "hinglish": "Task nahi mila.",
        "hi": "टास्क नहीं मिला।",
        "en": "Task not found.",
    },
    "not_today": {
        "hinglish": "Sirf aaj ke tasks tick ho sakte hain.",
        "hi": "सिर्फ़ आज के टास्क टिक हो सकते हैं।",
        "en": "Only today's tasks can be ticked.",
    },
    "already_done": {
        "hinglish": "Ye task pehle hi ho chuka hai.",
        "hi": "यह टास्क पहले ही हो चुका है।",
        "en": "This task is already done.",
    },
    "too_early": {
        "hinglish": "Ye task {time} ka hai. {opens} ke baad tick kar paoge.",
        "hi": "यह टास्क {time} का है। {opens} के बाद टिक कर पाएँगे।",
        "en": "This task is at {time}. You can tick it after {opens}.",
    },
    "too_fast": {
        "hinglish": "Itni jaldi itne tasks? Thoda ruk kar tick karo.",
        "hi": "इतनी जल्दी इतने टास्क? थोड़ा रुककर टिक करें।",
        "en": "That's a lot of ticks at once. Wait a moment and try again.",
    },
    "undo_not_today": {
        "hinglish": "Sirf aaj ke tasks ki tick hata sakte ho.",
        "hi": "सिर्फ़ आज के टास्क की टिक हटा सकते हैं।",
        "en": "You can only untick today's tasks.",
    },
    "not_done": {
        "hinglish": "Ye task abhi tick hi nahi hua.",
        "hi": "यह टास्क अभी टिक ही नहीं हुआ।",
        "en": "This task hasn't been ticked yet.",
    },
    "regen_started": {
        "hinglish": "Aaj ke tasks shuru ho chuke hain, ab plan nahi badal sakta.",
        "hi": "आज के टास्क शुरू हो चुके हैं, इसलिए अब प्लान नहीं बदल सकता।",
        "en": "You've already started today's tasks, so the plan can't change now.",
    },
    "regen_limit": {
        "hinglish": "Aaj plan badalne ki limit poori ho gayi.",
        "hi": "आज प्लान बदलने की सीमा पूरी हो गई।",
        "en": "You've used up today's plan changes.",
    },
    "fb_points": {"hinglish": "+{n} points!", "hi": "+{n} पॉइंट्स!", "en": "+{n} points!"},
    "fb_bonus": {
        "hinglish": "Perfect Day bonus +{n} 💯",
        "hi": "परफ़ेक्ट डे बोनस +{n} 💯",
        "en": "Perfect Day bonus +{n} 💯",
    },
    "fb_late": {
        "hinglish": "Der se tick kiya, isliye aadhe points mile.",
        "hi": "देर से टिक किया, इसलिए आधे पॉइंट्स मिले।",
        "en": "Ticked late, so you got half points.",
    },
    "fb_capped": {
        "hinglish": "Aaj ki {cap} points limit poori ho gayi.",
        "hi": "आज की {cap} पॉइंट्स की सीमा पूरी हो गई।",
        "en": "You've hit today's {cap}-point limit.",
    },
    "fb_streak": {"hinglish": "🔥 {n} din ka streak", "hi": "🔥 {n} दिन की स्ट्रीक", "en": "🔥 {n}-day streak"},
    "undo_done": {
        "hinglish": "Tick hat gayi. -{n} points.",
        "hi": "टिक हटा दी गई। -{n} पॉइंट्स।",
        "en": "Tick removed. -{n} points.",
    },
    "coach_default": {
        "hinglish": "Aaj ka din tumhara hai. Ek ek task, poore dil se!",
        "hi": "आज का दिन तुम्हारा है। एक-एक टास्क, पूरे दिल से!",
        "en": "Today is yours. One task at a time, with full heart!",
    },
    "coach_easier": {
        "hinglish": " Pichhle kuch din mushkil rahe, isliye aaj plan thoda halka hai.",
        "hi": " पिछले कुछ दिन मुश्किल रहे, इसलिए आज प्लान थोड़ा हल्का है।",
        "en": " The last few days were tough, so today's plan is a little lighter.",
    },
    "coach_harder": {
        "hinglish": " Tum lagatar shaandaar kar rahe ho, aaj ek Level-up Challenge hai!",
        "hi": " तुम लगातार शानदार कर रहे हो, आज एक लेवल-अप चैलेंज है!",
        "en": " You've been on fire, so today has a Level-up Challenge!",
    },
    "coach_sleep": {
        "hinglish": " Aur haan, aaj thoda jaldi sone ki koshish karna.",
        "hi": " और हाँ, आज थोड़ा जल्दी सोने की कोशिश करना।",
        "en": " And try to sleep a little earlier tonight.",
    },
    "coach_minimal": {
        "hinglish": "Aaj ka din busy hai, isliye plan chhota hai. Chhote kadam bhi aage le jaate hain!",
        "hi": "आज का दिन व्यस्त है, इसलिए प्लान छोटा है। छोटे कदम भी आगे ले जाते हैं!",
        "en": "Today is busy, so the plan is short. Small steps still move you forward!",
    },
    "levelup_title": {
        "hinglish": "Level-up Challenge: {title}",
        "hi": "लेवल-अप चैलेंज: {title}",
        "en": "Level-up Challenge: {title}",
    },
}

MESSAGES.update(
    {
        "report_thanks": {
            "hinglish": "Shukriya! Report mil gayi, hum ise check karenge.",
            "hi": "धन्यवाद! रिपोर्ट मिल गई, हम इसे जाँचेंगे।",
            "en": "Thanks! We got your report and will review it.",
        },
        "report_invalid": {
            "hinglish": "Report bhejne me dikkat hui. Dobara try karo.",
            "hi": "रिपोर्ट भेजने में दिक़्क़त हुई। फिर से कोशिश करें।",
            "en": "Couldn't send the report. Please try again.",
        },
        "report_missing": {
            "hinglish": "Ye content ab maujood nahi hai.",
            "hi": "यह कंटेंट अब मौजूद नहीं है।",
            "en": "This content no longer exists.",
        },
    }
)

MESSAGES.update(
    {
        "post_length": {
            "hinglish": "Post 3 se 500 characters ke beech honi chahiye.",
            "hi": "पोस्ट 3 से 500 अक्षरों के बीच होनी चाहिए।",
            "en": "A post needs 3 to 500 characters.",
        },
        "post_limit": {
            "hinglish": "Aaj ke liye 3 posts ho gayi. Kal phir share karna!",
            "hi": "आज के लिए 3 पोस्ट हो गईं। कल फिर शेयर करें!",
            "en": "You've shared 3 posts today. Share more tomorrow!",
        },
        "ugc_offensive": {
            "hinglish": "Is text me aise shabd hain jo yahan allowed nahi. Pyaar se likho 🙂",
            "hi": "इस टेक्स्ट में ऐसे शब्द हैं जिनकी यहाँ इजाज़त नहीं है। प्यार से लिखें 🙂",
            "en": "That text has words we don't allow here. Please keep it kind 🙂",
        },
        "ugc_contact": {
            "hinglish": "Safety ke liye phone number, email ya link share karna allowed nahi hai.",
            "hi": "सुरक्षा के लिए फ़ोन नंबर, ईमेल या लिंक शेयर करने की इजाज़त नहीं है।",
            "en": "For safety, phone numbers, emails and links aren't allowed.",
        },
        "post_not_found": {"hinglish": "Post nahi mili.", "hi": "पोस्ट नहीं मिली।", "en": "Post not found."},
        "report_own": {
            "hinglish": "Apni hi post ya message report nahi kar sakte.",
            "hi": "अपनी ही पोस्ट या मैसेज रिपोर्ट नहीं कर सकते।",
            "en": "You can't report your own post or message.",
        },
        "user_not_found": {"hinglish": "User nahi mila.", "hi": "यूज़र नहीं मिला।", "en": "User not found."},
        "block_self": {"hinglish": "Khud ko block nahi kar sakte.", "hi": "ख़ुद को ब्लॉक नहीं कर सकते।", "en": "You can't block yourself."},
        "blocked_done": {
            "hinglish": "{name} block ho gaye. Ab aap ek-doosre ki posts aur chat nahi dekhoge.",
            "hi": "{name} ब्लॉक हो गए। अब आप एक-दूसरे की पोस्ट और चैट नहीं देखेंगे।",
            "en": "{name} is blocked. You won't see each other's posts or chats.",
        },
        "unblocked_done": {"hinglish": "{name} unblock ho gaye.", "hi": "{name} अनब्लॉक हो गए।", "en": "{name} is unblocked."},
        "chat_locked": {
            "hinglish": "Competitor chat {streak} din ke streak ya {xp} XP ke baad khulegi.",
            "hi": "कॉम्पिटिटर चैट {streak} दिन की स्ट्रीक या {xp} XP के बाद खुलेगी।",
            "en": "Competitor chat unlocks at a {streak}-day streak or {xp} XP.",
        },
        "chat_other_locked": {
            "hinglish": "{name} ki chat abhi locked hai.",
            "hi": "{name} की चैट अभी लॉक है।",
            "en": "{name} hasn't unlocked chat yet.",
        },
        "chat_not_competitor": {
            "hinglish": "Nayi chat sirf apni league ke competitors se shuru kar sakte ho.",
            "hi": "नई चैट सिर्फ़ अपनी लीग के कॉम्पिटिटर्स से शुरू कर सकते हैं।",
            "en": "You can only start a chat with competitors in your league.",
        },
        "chat_blocked": {"hinglish": "Is user se chat nahi ho sakti.", "hi": "इस यूज़र से चैट नहीं हो सकती।", "en": "You can't chat with this user."},
        "chat_solo": {
            "hinglish": "Solo Mode me competitor chat band rehti hai.",
            "hi": "सोलो मोड में कॉम्पिटिटर चैट बंद रहती है।",
            "en": "Competitor chat is off in Solo Mode.",
        },
        "chat_too_fast": {
            "hinglish": "Thoda dheere! 1 minute me 15 messages tak bhej sakte ho.",
            "hi": "थोड़ा धीरे! 1 मिनट में 15 मैसेज तक भेज सकते हैं।",
            "en": "Slow down! You can send up to 15 messages a minute.",
        },
        "message_length": {
            "hinglish": "Message 1 se 500 characters ka hona chahiye.",
            "hi": "मैसेज 1 से 500 अक्षरों का होना चाहिए।",
            "en": "A message needs 1 to 500 characters.",
        },
        "chat_not_found": {"hinglish": "Chat nahi mili.", "hi": "चैट नहीं मिली।", "en": "Chat not found."},
        "ach_streak": {
            "hinglish": "{name} ne {n} din ka streak poora kiya! 🔥",
            "hi": "{name} ने {n} दिन की स्ट्रीक पूरी की! 🔥",
            "en": "{name} hit a {n}-day streak! 🔥",
        },
        "ach_level": {
            "hinglish": "{name} ab {level} ban gaye! {emoji}",
            "hi": "{name} अब {level} बन गए! {emoji}",
            "en": "{name} is now {level}! {emoji}",
        },
        "ach_champion": {
            "hinglish": "{name} apni league ke Weekly Champion bane! 🏆",
            "hi": "{name} अपनी लीग के वीकली चैंपियन बने! 🏆",
            "en": "{name} became their league's Weekly Champion! 🏆",
        },
        "ach_badge": {
            "hinglish": "{name} ko \"{badge}\" badge mila {emoji}",
            "hi": "{name} को \"{badge}\" बैज मिला {emoji}",
            "en": "{name} earned the \"{badge}\" badge {emoji}",
        },
    }
)

MESSAGES.update(
    {
        'focus_invalid': {'hinglish': '25 ya 50 minute ka session chuno.', 'hi': '25 या 50 मिनट का सेशन चुनें।', 'en': 'Pick a 25 or 50 minute session.'},
        'focus_not_found': {'hinglish': 'Koi chalta hua session nahi mila.', 'hi': 'कोई चलता हुआ सेशन नहीं मिला।', 'en': 'No running session found.'},
        'focus_done': {'hinglish': 'Shaandaar focus! {minutes} min poore, +{n} points.', 'hi': 'शानदार फ़ोकस! {minutes} मिनट पूरे, +{n} पॉइंट्स।', 'en': 'Great focus! {minutes} min done, +{n} points.'},
        'focus_capped': {'hinglish': 'Session save ho gaya. Aaj ki focus points limit poori ho chuki hai.', 'hi': 'सेशन सेव हो गया। आज की फ़ोकस पॉइंट्स सीमा पूरी हो चुकी है।', 'en': "Session saved. You've reached today's focus point limit."},
        'focus_abandoned': {'hinglish': 'Session beech me ruk gaya, isliye is baar points nahi.', 'hi': 'सेशन बीच में रुक गया, इसलिए इस बार पॉइंट्स नहीं।', 'en': 'Session ended early, so no points this time.'},
        'duel_self': {'hinglish': 'Khud ko challenge nahi kar sakte.', 'hi': 'ख़ुद को चुनौती नहीं दे सकते।', 'en': "You can't challenge yourself."},
        'duel_blocked': {'hinglish': 'Is user ke saath duel nahi ho sakta.', 'hi': 'इस यूज़र के साथ मुक़ाबला नहीं हो सकता।', 'en': "You can't duel this user."},
        'duel_unavailable': {'hinglish': '{name} abhi duel nahi le sakte.', 'hi': '{name} अभी मुक़ाबला नहीं ले सकते।', 'en': "{name} can't take duels right now."},
        'duel_solo': {'hinglish': 'Solo Mode me duel band hai.', 'hi': 'सोलो मोड में मुक़ाबला बंद है।', 'en': 'Duels are off in Solo Mode.'},
        'duel_not_rival': {'hinglish': 'Sirf apni league ya squad ke logon ko challenge kar sakte ho.', 'hi': 'सिर्फ़ अपनी लीग या स्क्वॉड के लोगों को चुनौती दे सकते हैं।', 'en': 'You can only challenge people in your league or squad.'},
        'duel_exists': {'hinglish': '{name} ke saath pehle se duel chal raha hai.', 'hi': '{name} के साथ पहले से मुक़ाबला चल रहा है।', 'en': 'You already have a duel with {name}.'},
        'duel_limit': {'hinglish': 'Ek saath {n} duel tak hi ho sakte hain.', 'hi': 'एक साथ {n} मुक़ाबले तक ही हो सकते हैं।', 'en': 'You can have up to {n} open duels at a time.'},
        'duel_sent': {'hinglish': '{name} ko challenge bhej diya! ⚔️', 'hi': '{name} को चुनौती भेज दी! ⚔️', 'en': 'Challenge sent to {name}! ⚔️'},
        'duel_started': {'hinglish': 'Duel shuru! 7 din abhi se. ⚔️', 'hi': 'मुक़ाबला शुरू! 7 दिन अभी से। ⚔️', 'en': 'Duel on! 7 days start now. ⚔️'},
        'duel_not_found': {'hinglish': 'Duel nahi mila.', 'hi': 'मुक़ाबला नहीं मिला।', 'en': 'Duel not found.'},
        'duel_declined': {'hinglish': 'Duel mana kar diya.', 'hi': 'मुक़ाबला मना कर दिया।', 'en': 'Duel declined.'},
        'duel_cancelled': {'hinglish': 'Duel cancel ho gaya.', 'hi': 'मुक़ाबला रद्द हो गया।', 'en': 'Duel cancelled.'},
        'squad_name': {'hinglish': 'Squad ka naam 3 se 30 characters ka ho.', 'hi': 'स्क्वॉड का नाम 3 से 30 अक्षरों का हो।', 'en': 'A squad name needs 3 to 30 characters.'},
        'squad_already': {'hinglish': 'Aap pehle se ek squad me ho. Pehle use chhodo.', 'hi': 'आप पहले से एक स्क्वॉड में हैं। पहले उसे छोड़ें।', 'en': "You're already in a squad. Leave it first."},
        'squad_not_found': {'hinglish': 'Is code ka koi squad nahi mila.', 'hi': 'इस कोड का कोई स्क्वॉड नहीं मिला।', 'en': 'No squad with that code.'},
        'squad_full': {'hinglish': 'Ye squad bhar gaya hai (5 members).', 'hi': 'यह स्क्वॉड भर गया है (5 सदस्य)।', 'en': 'This squad is full (5 members).'},
        'squad_joined': {'hinglish': '{name} me swagat hai! 👥', 'hi': '{name} में स्वागत है! 👥', 'en': 'Welcome to {name}! 👥'},
        'squad_left': {'hinglish': 'Aapne squad chhod diya.', 'hi': 'आपने स्क्वॉड छोड़ दिया।', 'en': 'You left the squad.'},
        'squad_none': {'hinglish': 'Aap kisi squad me nahi ho.', 'hi': 'आप किसी स्क्वॉड में नहीं हैं।', 'en': "You're not in a squad."},
        'challenge_not_found': {'hinglish': 'Challenge nahi mila.', 'hi': 'चैलेंज नहीं मिला।', 'en': 'Challenge not found.'},
        'challenge_join_first': {'hinglish': 'Pehle challenge me judo.', 'hi': 'पहले चैलेंज में जुड़ें।', 'en': 'Join the challenge first.'},
        'challenge_checked': {'hinglish': 'Aaj ka check-in ho chuka hai. Kal milte hain!', 'hi': 'आज का चेक-इन हो चुका है। कल मिलते हैं!', 'en': 'Already checked in today. See you tomorrow!'},
        'challenge_expired': {'hinglish': 'Is round ke 30 din khatam ho gaye.', 'hi': 'इस राउंड के 30 दिन ख़त्म हो गए।', 'en': "This round's 30 days are over."},
        'challenge_done': {'hinglish': 'Ye challenge aap poora kar chuke ho! 🎯', 'hi': 'यह चैलेंज आप पूरा कर चुके हैं! 🎯', 'en': "You've already completed this challenge! 🎯"},
        'challenge_checkin_ok': {'hinglish': 'Din {n} poora! 🔥', 'hi': 'दिन {n} पूरा! 🔥', 'en': 'Day {n} done! 🔥'},
        'challenge_completed': {'hinglish': 'Challenge poora! 🎯 Aapne saare {days} din kiye.', 'hi': 'चैलेंज पूरा! 🎯 आपने सभी {days} दिन किए।', 'en': 'Challenge complete! 🎯 You did all {days} days.'},
        'challenge_joined': {'hinglish': 'Aap jud gaye! Jis din karo, check-in karo.', 'hi': 'आप जुड़ गए! जिस दिन करें, चेक-इन करें।', 'en': "You're in! Check in every day you do it."},
        'org_name': {'hinglish': 'Naam 3 se 80 characters ka ho.', 'hi': 'नाम 3 से 80 अक्षरों का हो।', 'en': 'The name needs 3 to 80 characters.'},
        'org_joined': {'hinglish': 'Ab aap {name} ki taraf se ho! 🎓', 'hi': 'अब आप {name} की ओर से हैं! 🎓', 'en': 'You now represent {name}! 🎓'},
        'org_left': {'hinglish': 'Aapne {name} chhod diya.', 'hi': 'आपने {name} छोड़ दिया।', 'en': 'You left {name}.'},
        'mission_title': {'hinglish': 'Mission 3 se 60 characters ka ho.', 'hi': 'मिशन 3 से 60 अक्षरों का हो।', 'en': 'A mission needs 3 to 60 characters.'},
        'mission_date': {'hinglish': 'Kal se 3 saal ke beech ki date chuno.', 'hi': 'कल से 3 साल के बीच की तारीख़ चुनें।', 'en': 'Pick a date between tomorrow and 3 years from now.'},
        'coach_limit': {'hinglish': 'Aaj coach se {n} messages ho gaye. Kal baat karte hain!', 'hi': 'आज कोच से {n} मैसेज हो गए। कल बात करते हैं!', 'en': "That's {n} coach messages today. Let's talk tomorrow!"},
        'coach_greeting': {'hinglish': 'Namaste! Main {coach} hoon. Routine, padhai ya workout ke baare me kuch bhi pucho.', 'hi': 'नमस्ते! मैं {coach} हूँ। दिनचर्या, पढ़ाई या कसरत के बारे में कुछ भी पूछें।', 'en': "Hi! I'm {coach}. Ask me anything about your routine, study or workout."},
        'coach_fb_distress': {'hinglish': 'Ye sunkar mujhe sach me fikr ho rahi hai. Aap akele nahi ho. Abhi kisi bharose ke insaan se baat karo, ya Tele-MANAS ko 14416 par call karo (free, 24 ghante). Turant khatra ho toh 112 par call karo.', 'hi': 'यह सुनकर मुझे सच में फ़िक्र हो रही है। आप अकेले नहीं हैं। अभी किसी भरोसेमंद इंसान से बात करें, या Tele-MANAS को 14416 पर कॉल करें (मुफ़्त, 24 घंटे)। तुरंत ख़तरा हो तो 112 पर कॉल करें।', 'en': "I'm really sorry you're feeling this way. You're not alone. Please talk to someone you trust right now, or call Tele-MANAS on 14416 (free, 24x7). If you're in immediate danger, call 112."},
        'coach_fb_missed': {'hinglish': 'Ek din chhootna sabke saath hota hai. Aaj task ka 10 minute wala chhota version kar lo, aur plan bhaari lage toh Aaj tab par "Naya plan banao" dabao.', 'hi': 'एक दिन छूटना सबके साथ होता है। आज टास्क का 10 मिनट वाला छोटा रूप कर लें, और प्लान भारी लगे तो आज टैब पर "नया प्लान बनाएँ" दबाएँ।', 'en': 'Missing a day happens to everyone. Do a 10-minute version of the task today, and if the plan feels heavy, tap "Make a new one" on the Today tab.'},
        'coach_fb_tired': {'hinglish': 'Thakaan ek signal hai, haar nahi. Aaj sabse halka task karo, paani piyo aur time par so jao. Aaram bhi training ka hissa hai.', 'hi': 'थकान एक संकेत है, हार नहीं। आज सबसे हल्का टास्क करें, पानी पिएँ और समय पर सो जाएँ। आराम भी ट्रेनिंग का हिस्सा है।', 'en': 'Feeling tired is a signal, not a failure. Do the lightest task today, drink water and sleep on time. Rest is part of training.'},
        'coach_fb_study': {'hinglish': 'Focus timer try karo: 25 minute padhai, 5 minute break. Sabse mushkil topic se shuru karo, aur pehle kal ke notes revise karo.', 'hi': 'फ़ोकस टाइमर आज़माएँ: 25 मिनट पढ़ाई, 5 मिनट ब्रेक। सबसे मुश्किल टॉपिक से शुरू करें, और पहले कल के नोट्स दोहराएँ।', 'en': "Try the Focus timer: 25 minutes of study, 5 minutes of break. Start with the hardest topic, and revise yesterday's notes first."},
        'coach_fb_default': {'hinglish': 'Aap aaye, yahi achhi shuruaat hai. Aaj ki list ka sabse chhota task chuno aur abhi poora karo. Aaj kya rok raha hai?', 'hi': 'आप आए, यही अच्छी शुरुआत है। आज की लिस्ट का सबसे छोटा टास्क चुनें और अभी पूरा करें। आज क्या रोक रहा है?', 'en': "Showing up is a great start. Pick the smallest task on today's list and finish it now. What's holding you back today?"},
        'coach_comeback': {'hinglish': 'Wapas swagat hai! 🌅 Aaj ka plan halka hai, aaram se shuru karo.', 'hi': 'फिर से स्वागत है! 🌅 आज का प्लान हल्का है, आराम से शुरू करें।', 'en': "Welcome back! 🌅 Today's plan is light so you can restart easily."},
        'invite_text': {'hinglish': 'RoleUp try karo: roz ka plan, leagues aur duels. Mera code {code} daalo, hum dono ko streak freeze milega! {link}', 'hi': 'RoleUp आज़माएँ: रोज़ का प्लान, लीग और मुक़ाबले। मेरा कोड {code} डालें, हम दोनों को स्ट्रीक फ़्रीज़ मिलेगा! {link}', 'en': 'Try RoleUp: daily plans, leagues and duels. Use my code {code} and we both get a streak freeze! {link}'},
        'invite_link_fallback': {'hinglish': 'Play Store par "RoleUp" search karo.', 'hi': 'Play Store पर "RoleUp" खोजें।', 'en': 'Search "RoleUp" on the Play Store.'},
        'ach_challenge': {'hinglish': '{name} ne "{title}" challenge poora kiya! {emoji}', 'hi': '{name} ने "{title}" चैलेंज पूरा किया! {emoji}', 'en': '{name} finished the "{title}" challenge! {emoji}'},
        'ach_duel': {'hinglish': '{name} ne 1v1 duel jeeta! ⚔️', 'hi': '{name} ने 1v1 मुक़ाबला जीता! ⚔️', 'en': '{name} won a 1v1 duel! ⚔️'},
        'ach_season': {'hinglish': '{name} {season} season me #1 aaye! 🥇', 'hi': '{name} {season} सीज़न में #1 रहे! 🥇', 'en': '{name} topped the {season} season! 🥇'},
        'dob_invalid': {'hinglish': 'Sahi janam tareekh daalo.', 'hi': 'सही जन्म तिथि डालें।', 'en': 'Enter a valid date of birth.'},
        'referral_invalid': {'hinglish': 'Ye invite code maujood nahi hai.', 'hi': 'यह इनवाइट कोड मौजूद नहीं है।', 'en': "That invite code doesn't exist."},
    }
)

# Push notifications ke texts (alag file me, taaki ye file chhoti rahe)
from .i18n_notifications import NOTIFICATION_MESSAGES  # noqa: E402

MESSAGES.update(NOTIFICATION_MESSAGES)

TIER_NAMES = {
    "hinglish": ["Bronze", "Silver", "Gold", "Platinum", "Diamond", "Legend League"],
    "en": ["Bronze", "Silver", "Gold", "Platinum", "Diamond", "Legend League"],
    "hi": ["ब्रॉन्ज़", "सिल्वर", "गोल्ड", "प्लैटिनम", "डायमंड", "लेजेंड लीग"],
}

WEEKDAYS = {
    "hinglish": ["Som", "Mangal", "Budh", "Guru", "Shukra", "Shani", "Ravi"],
    "hi": ["सोम", "मंगल", "बुध", "गुरु", "शुक्र", "शनि", "रवि"],
    "en": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],
}

DEFAULT_LEVEL_NAMES = {
    "hinglish": ["Rookie", "Rising", "Pro", "Star", "Legend"],
    "en": ["Rookie", "Rising", "Pro", "Star", "Legend"],
    "hi": ["रूकी", "राइज़िंग", "प्रो", "स्टार", "लेजेंड"],
}

BADGE_TEXT = {
    "first_task": {
        "hinglish": ("Pehla Kadam", "Pehla task poora kiya"),
        "hi": ("पहला कदम", "पहला टास्क पूरा किया"),
        "en": ("First Step", "Completed your first task"),
    },
    "first_perfect_day": {
        "hinglish": ("Perfect Day", "Ek din me 80% se zyada tasks"),
        "hi": ("परफ़ेक्ट डे", "एक दिन में 80% से ज़्यादा टास्क"),
        "en": ("Perfect Day", "Finished 80%+ of a day's tasks"),
    },
    "streak_7": {
        "hinglish": ("7 Din Ki Aag", "7 din ka streak"),
        "hi": ("7 दिन की आग", "7 दिन की स्ट्रीक"),
        "en": ("7-Day Fire", "A 7-day streak"),
    },
    "streak_30": {
        "hinglish": ("30 Din Ka Yodha", "30 din ka streak"),
        "hi": ("30 दिन का योद्धा", "30 दिन की स्ट्रीक"),
        "en": ("30-Day Warrior", "A 30-day streak"),
    },
    "streak_100": {
        "hinglish": ("100 Din Legend", "100 din ka streak"),
        "hi": ("100 दिन लेजेंड", "100 दिन की स्ट्रीक"),
        "en": ("100-Day Legend", "A 100-day streak"),
    },
    "weekly_champion": {
        "hinglish": ("Weekly Champion", "Hafte ke end me apni league me #1"),
        "hi": ("वीकली चैंपियन", "हफ़्ते के अंत में अपनी लीग में #1"),
        "en": ("Weekly Champion", "Finished #1 in your league for the week"),
    },
}

# Har persona ke saath aane wale fixed tasks aur fallback tasks
BADGE_TEXT.update(
    {
        "duel_winner": {"hinglish": ("Duel Vijeta", "1v1 duel jeeta"), "hi": ("मुक़ाबला विजेता", "1v1 मुक़ाबला जीता"), "en": ("Duel Winner", "Won a 1v1 duel")},
        "season_gold": {"hinglish": ("Season Champion", "Mahine ke season me #1"), "hi": ("सीज़न चैंपियन", "महीने के सीज़न में #1"), "en": ("Season Champion", "#1 in a monthly season")},
        "season_silver": {"hinglish": ("Season Runner-up", "Season me #2"), "hi": ("सीज़न उपविजेता", "सीज़न में #2"), "en": ("Season Runner-up", "#2 in a monthly season")},
        "season_bronze": {"hinglish": ("Season Bronze", "Season me #3"), "hi": ("सीज़न ब्रॉन्ज़", "सीज़न में #3"), "en": ("Season Bronze", "#3 in a monthly season")},
        "challenge_finisher": {"hinglish": ("Challenge Finisher", "21 din ka challenge poora kiya"), "hi": ("चैलेंज विजेता", "21 दिन का चैलेंज पूरा किया"), "en": ("Challenge Finisher", "Completed a 21-day challenge")},
        "recruiter": {"hinglish": ("Dost Laaye", "Ek dost laaye jo 3 din tika"), "hi": ("दोस्त लाए", "एक दोस्त लाए जो 3 दिन टिका"), "en": ("Squad Builder", "Brought a friend who stayed 3 days")},
        "comeback": {"hinglish": ("Comeback", "Break ke baad wapas aaye"), "hi": ("वापसी", "ब्रेक के बाद वापस आए"), "en": ("Comeback", "Came back after a break")},
    }
)

TRACK_NAMES = {
    "student": {"hinglish": "College students", "hi": "कॉलेज स्टूडेंट्स", "en": "College students"},
    "aspirant": {"hinglish": "Exam aspirants", "hi": "परीक्षा की तैयारी", "en": "Exam aspirants"},
    "professional": {"hinglish": "Working professionals", "hi": "नौकरी-पेशा", "en": "Working professionals"},
    "fitness": {"hinglish": "Fitness", "hi": "फ़िटनेस", "en": "Fitness"},
    "": {"hinglish": "General", "hi": "सामान्य", "en": "General"},
}

MONTH_NAMES = {
    "hinglish": ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"],
    "en": ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"],
    "hi": ["जनवरी", "फ़रवरी", "मार्च", "अप्रैल", "मई", "जून", "जुलाई", "अगस्त", "सितंबर", "अक्टूबर", "नवंबर", "दिसंबर"],
}

BUILTIN_TASKS = {
    "anchor_morning": {
        "hinglish": ("Uthte hi paani piyo aur 5 minute stretching", "Din ki shuruaat body ko jagane se hoti hai"),
        "hi": ("उठते ही पानी पिएँ और 5 मिनट स्ट्रेचिंग करें", "दिन की शुरुआत शरीर को जगाने से होती है"),
        "en": ("Drink water and stretch for 5 minutes after waking", "A good day starts by waking up your body"),
    },
    "anchor_night": {
        "hinglish": ("Phone door rakho aur sone ki taiyari karo", "Achhi neend se hi agle din energy aati hai"),
        "hi": ("फ़ोन दूर रखें और सोने की तैयारी करें", "अच्छी नींद से ही अगले दिन ऊर्जा आती है"),
        "en": ("Put your phone away and get ready for bed", "Good sleep is where tomorrow's energy comes from"),
    },
    "generic_walk": {
        "hinglish": ("15 minute walk", "Roz thoda chalna sabse aasaan fitness habit hai"),
        "hi": ("15 मिनट टहलें", "रोज़ थोड़ा चलना सबसे आसान फ़िटनेस आदत है"),
        "en": ("15-minute walk", "A short daily walk is the easiest fitness habit"),
    },
    "generic_read": {
        "hinglish": ("10 page koi achhi book padho", "Padhne ki aadat dimaag ko tez rakhti hai"),
        "hi": ("किसी अच्छी किताब के 10 पन्ने पढ़ें", "पढ़ने की आदत दिमाग़ को तेज़ रखती है"),
        "en": ("Read 10 pages of a good book", "Reading keeps your mind sharp"),
    },
    "generic_top3": {
        "hinglish": ("Kal ke top 3 kaam likho", "Plan ke saath din bekaar nahi jaata"),
        "hi": ("कल के 3 सबसे ज़रूरी काम लिखें", "प्लान के साथ दिन बेकार नहीं जाता"),
        "en": ("Write tomorrow's top 3 tasks", "With a plan, no day goes to waste"),
    },
}


def tr(key: str, lang: str = DEFAULT_LANG, **params) -> str:
    entry = MESSAGES.get(key)
    if entry is None:
        return key
    text = entry.get(lang) or entry[DEFAULT_LANG]
    return text.format(**params) if params else text


def tier_name(tier: int, lang: str = DEFAULT_LANG) -> str:
    names = TIER_NAMES.get(lang, TIER_NAMES[DEFAULT_LANG])
    return names[max(0, min(tier, len(names) - 1))]


def weekday_labels(lang: str = DEFAULT_LANG) -> list[str]:
    return WEEKDAYS.get(lang, WEEKDAYS[DEFAULT_LANG])


def default_level_names(lang: str = DEFAULT_LANG) -> list[str]:
    return DEFAULT_LEVEL_NAMES.get(lang, DEFAULT_LEVEL_NAMES[DEFAULT_LANG])


def badge_text(code: str, lang: str = DEFAULT_LANG) -> tuple[str, str]:
    texts = BADGE_TEXT[code]
    return texts.get(lang) or texts[DEFAULT_LANG]


def builtin_task_text(key: str, lang: str = DEFAULT_LANG) -> tuple[str, str]:
    texts = BUILTIN_TASKS[key]
    return texts.get(lang) or texts[DEFAULT_LANG]


def persona_text(persona, lang: str = DEFAULT_LANG) -> dict:
    """Persona ke naam, tagline, coach, level names wagairah us bhasha me (na mile toh Hinglish)."""
    base = {
        "name": persona.name,
        "tagline": persona.tagline,
        "description": persona.description,
        "coach_name": persona.coach_name,
        "coach_lines": list(persona.coach_lines or []),
        "level_names": list(persona.level_names or []),
    }
    if lang == DEFAULT_LANG:
        return base
    extra = (getattr(persona, "translations", None) or {}).get(lang) or {}
    return {key: extra.get(key) or value for key, value in base.items()}


def persona_level_names(persona, lang: str = DEFAULT_LANG) -> list[str]:
    if persona is None:
        return default_level_names(lang)
    return persona_text(persona, lang)["level_names"] or default_level_names(lang)


def task_text(persona, template: dict, lang: str = DEFAULT_LANG) -> tuple[str, str]:
    title, why = template.get("title", ""), template.get("why", "")
    if lang != DEFAULT_LANG and persona is not None:
        tasks = ((getattr(persona, "translations", None) or {}).get(lang) or {}).get("tasks") or {}
        found = tasks.get(template.get("key", ""))
        if found:
            title, why = found[0], found[1]
    return title, why


def track_name(track: str, lang: str = DEFAULT_LANG) -> str:
    names = TRACK_NAMES.get(track or "", TRACK_NAMES[""])
    return names.get(lang) or names[DEFAULT_LANG]


def month_label(key: str, lang: str = DEFAULT_LANG) -> str:
    """'2026-11' -> 'November 2026' / 'नवंबर 2026'."""
    try:
        year, month = (int(part) for part in key.split("-"))
        return f"{MONTH_NAMES.get(lang, MONTH_NAMES[DEFAULT_LANG])[month - 1]} {year}"
    except (ValueError, IndexError):
        return key
