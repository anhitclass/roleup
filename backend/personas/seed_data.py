"""
MVP ke 6 personas. Base text Hinglish me hai; English ("en") aur Hindi ("hi") `translations` me.
Yahan badlav karke `python manage.py seed_personas` chalao.

Har task template:
  key (translations ke liye), title, why, pillar (body/mind/skill/discipline),
  duration (minutes), points, slot (morning/evening/night/any), proof (none/note/photo/steps)
"""

PERSONAS = [
    {
        "slug": "cricketer",
        "name": "Cricketer",
        "emoji": "🏏",
        "color": "#1E7A4C",
        "tagline": "Fitness, fielding aur match sense, roz thoda thoda.",
        "description": "Stamina, skill practice aur khel ki samajh par focus.",
        "coach_name": "Coach Arjun",
        "coach_lines": [
            "Aaj ka din ek nayi innings hai. Pehli ball se focus!",
            "Champion ek din me nahi bante, roz ki practice se bante hain.",
            "Aaj thoda pasina, kal bada score.",
        ],
        "pillar_focus": {"body": 0.4, "skill": 0.35, "mind": 0.1, "discipline": 0.15},
        "level_names": ["Gully Player", "Club Player", "State Player", "National Star", "Legend"],
        "ai_brief": (
            "Disciplined professional cricketer archetype: stamina and sprints, core strength, "
            "fielding drills (catching, throwing against a wall), shadow batting footwork, "
            "watching and analysing matches, recovery and early sleep. Scale everything to an "
            "ordinary person's day; no professional training volume."
        ),
        "task_library": [
            {"key": "cr_run", "title": "Running ya skipping", "why": "Fielding aur running between the wickets ka stamina yahin se banta hai", "pillar": "body", "duration": 20, "points": 25, "slot": "morning", "proof": "steps"},
            {"key": "cr_sprint", "title": "Sprint drill: 6 baar 20 meter tez daud", "why": "Quick singles aur fielding me speed kaam aati hai", "pillar": "body", "duration": 15, "points": 20, "slot": "morning", "proof": "none"},
            {"key": "cr_breakfast", "title": "Protein wala nashta (ande, paneer, sprouts ya chana)", "why": "Muscles ki recovery ke liye protein zaroori hai", "pillar": "body", "duration": 15, "points": 10, "slot": "morning", "proof": "photo"},
            {"key": "cr_core", "title": "Core workout: plank, crunches, leg raises", "why": "Strong core se batting aur bowling dono me balance aata hai", "pillar": "body", "duration": 15, "points": 20, "slot": "evening", "proof": "none"},
            {"key": "cr_catch", "title": "Catching aur throwing drill (deewar ke saath ya ground par)", "why": "Achhe fielders roz haath aur nazar ka taalmel practice karte hain", "pillar": "skill", "duration": 30, "points": 30, "slot": "evening", "proof": "photo"},
            {"key": "cr_shadow", "title": "Shadow batting: footwork aur shots ki practice", "why": "Bina ball ke bhi technique roz pakki hoti hai", "pillar": "skill", "duration": 20, "points": 25, "slot": "any", "proof": "none"},
            {"key": "cr_watch", "title": "Ek match ki highlights dekhkar 3 seekhne wali baatein likho", "why": "Khel ki samajh dekhne aur sochne se badhti hai", "pillar": "mind", "duration": 15, "points": 15, "slot": "night", "proof": "note"},
            {"key": "cr_visual", "title": "10 minute visualization: apni best innings imagine karo", "why": "Achhe players dimaag me pehle match jeet-te hain", "pillar": "mind", "duration": 10, "points": 15, "slot": "night", "proof": "none"},
            {"key": "cr_stretch", "title": "Stretching aur cool-down", "why": "Injury se bachne ke liye body ko recover karna padta hai", "pillar": "discipline", "duration": 10, "points": 10, "slot": "evening", "proof": "none"},
        ],
        "translations": {
            "en": {
                "name": "Cricketer",
                "tagline": "Fitness, fielding and match sense, a little every day.",
                "description": "Focus on stamina, skill practice and game awareness.",
                "coach_name": "Coach Arjun",
                "coach_lines": [
                    "Today is a new innings. Focus from the very first ball!",
                    "Champions aren't made in a day. They're made by daily practice.",
                    "A little sweat today, a big score tomorrow.",
                ],
                "level_names": ["Gully Player", "Club Player", "State Player", "National Star", "Legend"],
                "tasks": {
                    "cr_run": ["Running or skipping", "Stamina for fielding and running between the wickets starts here"],
                    "cr_sprint": ["Sprint drill: 6 fast 20-metre runs", "Speed helps with quick singles and fielding"],
                    "cr_breakfast": ["Protein-rich breakfast (eggs, paneer, sprouts or chana)", "Protein helps your muscles recover"],
                    "cr_core": ["Core workout: plank, crunches, leg raises", "A strong core gives balance to batting and bowling"],
                    "cr_catch": ["Catching and throwing drill (against a wall or on the ground)", "Good fielders train hand-eye coordination every day"],
                    "cr_shadow": ["Shadow batting: footwork and shot practice", "Technique gets sharper every day, even without a ball"],
                    "cr_watch": ["Watch match highlights and write down 3 lessons", "Game sense grows by watching and thinking"],
                    "cr_visual": ["10-minute visualisation: picture your best innings", "Great players win the match in their mind first"],
                    "cr_stretch": ["Stretching and cool-down", "Recovery keeps injuries away"],
                },
            },
            "hi": {
                "name": "क्रिकेटर",
                "tagline": "फ़िटनेस, फ़ील्डिंग और मैच की समझ, रोज़ थोड़ा-थोड़ा।",
                "description": "स्टैमिना, स्किल प्रैक्टिस और खेल की समझ पर ध्यान।",
                "coach_name": "कोच अर्जुन",
                "coach_lines": [
                    "आज का दिन एक नई पारी है। पहली गेंद से फ़ोकस!",
                    "चैंपियन एक दिन में नहीं बनते, रोज़ की प्रैक्टिस से बनते हैं।",
                    "आज थोड़ा पसीना, कल बड़ा स्कोर।",
                ],
                "level_names": ["गली प्लेयर", "क्लब प्लेयर", "स्टेट प्लेयर", "नेशनल स्टार", "लेजेंड"],
                "tasks": {
                    "cr_run": ["दौड़ या रस्सी कूद", "फ़ील्डिंग और विकेटों के बीच दौड़ का स्टैमिना यहीं से बनता है"],
                    "cr_sprint": ["स्प्रिंट ड्रिल: 6 बार 20 मीटर तेज़ दौड़", "तेज़ सिंगल और फ़ील्डिंग में रफ़्तार काम आती है"],
                    "cr_breakfast": ["प्रोटीन वाला नाश्ता (अंडे, पनीर, अंकुरित अनाज या चना)", "मांसपेशियों की रिकवरी के लिए प्रोटीन ज़रूरी है"],
                    "cr_core": ["कोर वर्कआउट: प्लैंक, क्रंचेज़, लेग रेज़", "मज़बूत कोर से बैटिंग और बॉलिंग दोनों में संतुलन आता है"],
                    "cr_catch": ["कैचिंग और थ्रोइंग ड्रिल (दीवार के सहारे या मैदान में)", "अच्छे फ़ील्डर रोज़ हाथ और आँख का तालमेल प्रैक्टिस करते हैं"],
                    "cr_shadow": ["शैडो बैटिंग: फ़ुटवर्क और शॉट्स की प्रैक्टिस", "बिना गेंद के भी तकनीक रोज़ पक्की होती है"],
                    "cr_watch": ["किसी मैच की हाइलाइट्स देखकर 3 सीखने वाली बातें लिखें", "खेल की समझ देखने और सोचने से बढ़ती है"],
                    "cr_visual": ["10 मिनट विज़ुअलाइज़ेशन: अपनी सबसे अच्छी पारी की कल्पना करें", "अच्छे खिलाड़ी पहले मन में मैच जीतते हैं"],
                    "cr_stretch": ["स्ट्रेचिंग और कूल-डाउन", "चोट से बचने के लिए शरीर को रिकवर करना पड़ता है"],
                },
            },
        },
    },
    {
        "slug": "doctor",
        "name": "Doctor",
        "emoji": "🩺",
        "color": "#2B59C3",
        "tagline": "Gehri padhai, fixed routine aur logon ki parwah.",
        "description": "Lambe focus, revision aur sehat ki aadaton par focus.",
        "coach_name": "Dr. Meera",
        "coach_lines": [
            "Ek ek topic, ek ek din. Aise hi doctor bante hain.",
            "Shaant dimaag, saaf notes, pakki neend. Aaj bas itna.",
            "Doosron ka khayal rakhne se pehle apna khayal rakhna seekho.",
        ],
        "pillar_focus": {"mind": 0.45, "discipline": 0.3, "skill": 0.15, "body": 0.1},
        "level_names": ["Medical Student", "Intern", "Resident", "Specialist", "Legend"],
        "ai_brief": (
            "Dedicated doctor archetype: long distraction-free study blocks, spaced revision, "
            "reading about health and science, a fixed early routine, explaining concepts clearly, "
            "listening to people with empathy, light daily exercise and good sleep. Keep it a "
            "realistic day for a student or working person."
        ),
        "task_library": [
            {"key": "dr_deep", "title": "Ek topic 45 minute bina phone ke padho", "why": "Doctor lambe focus ke saath padhne ki aadat se bante hain", "pillar": "mind", "duration": 45, "points": 30, "slot": "any", "proof": "note"},
            {"key": "dr_revise", "title": "Kal padhe topic ka 20 minute revision", "why": "Revision se cheezein lambe samay tak yaad rehti hain", "pillar": "mind", "duration": 20, "points": 20, "slot": "morning", "proof": "none"},
            {"key": "dr_article", "title": "Health ya science ka ek article padho aur 3 points likho", "why": "Roz kuch naya padhna dimaag ko taza rakhta hai", "pillar": "mind", "duration": 20, "points": 15, "slot": "night", "proof": "note"},
            {"key": "dr_diagram", "title": "Ek diagram ya flowchart banakar topic samjhao", "why": "Kisi cheez ko samjhana usse seekhne ka best tareeka hai", "pillar": "skill", "duration": 20, "points": 20, "slot": "any", "proof": "photo"},
            {"key": "dr_listen", "title": "Family ya dost se 15 minute dhyan se baat karo", "why": "Achha doctor achha listener bhi hota hai", "pillar": "skill", "duration": 15, "points": 15, "slot": "evening", "proof": "none"},
            {"key": "dr_walk", "title": "20 minute brisk walk", "why": "Khud fit rehkar hi doosron ko fit rehna sikha sakte hain", "pillar": "body", "duration": 20, "points": 20, "slot": "morning", "proof": "steps"},
            {"key": "dr_desk", "title": "Desk aur padhai ki jagah saaf karo", "why": "Saaf jagah me dimaag bhi saaf kaam karta hai", "pillar": "discipline", "duration": 10, "points": 10, "slot": "morning", "proof": "none"},
            {"key": "dr_plan", "title": "Kal ka plan aur to-do list banao", "why": "Achha din raat ki planning se shuru hota hai", "pillar": "discipline", "duration": 10, "points": 10, "slot": "night", "proof": "none"},
            {"key": "dr_breathe", "title": "10 minute deep breathing", "why": "Shaant dimaag pressure me bhi sahi faisle leta hai", "pillar": "discipline", "duration": 10, "points": 15, "slot": "night", "proof": "none"},
        ],
        "translations": {
            "en": {
                "name": "Doctor",
                "tagline": "Deep study, a steady routine and care for people.",
                "description": "Focus on long concentration, revision and healthy habits.",
                "coach_name": "Dr. Meera",
                "coach_lines": [
                    "One topic, one day at a time. That's how doctors are made.",
                    "Calm mind, clean notes, solid sleep. That's all for today.",
                    "Learn to take care of yourself before you take care of others.",
                ],
                "level_names": ["Medical Student", "Intern", "Resident", "Specialist", "Legend"],
                "tasks": {
                    "dr_deep": ["Study one topic for 45 minutes with your phone away", "Doctors are built on long, focused study"],
                    "dr_revise": ["20-minute revision of yesterday's topic", "Revision makes things stick for longer"],
                    "dr_article": ["Read a health or science article and note 3 points", "Reading something new keeps your mind fresh"],
                    "dr_diagram": ["Explain a topic with a diagram or flowchart", "Explaining something is the best way to learn it"],
                    "dr_listen": ["Talk with family or a friend for 15 minutes and really listen", "A good doctor is also a good listener"],
                    "dr_walk": ["20-minute brisk walk", "Staying fit yourself is how you teach others to stay fit"],
                    "dr_desk": ["Tidy your desk and study space", "A clean space helps a clear mind"],
                    "dr_plan": ["Plan tomorrow and write a to-do list", "A good day starts with planning the night before"],
                    "dr_breathe": ["10 minutes of deep breathing", "A calm mind makes good decisions under pressure"],
                },
            },
            "hi": {
                "name": "डॉक्टर",
                "tagline": "गहरी पढ़ाई, तय दिनचर्या और लोगों की परवाह।",
                "description": "लंबे फ़ोकस, रिवीज़न और सेहत की आदतों पर ध्यान।",
                "coach_name": "डॉ. मीरा",
                "coach_lines": [
                    "एक-एक टॉपिक, एक-एक दिन। ऐसे ही डॉक्टर बनते हैं।",
                    "शांत दिमाग़, साफ़ नोट्स, पक्की नींद। आज बस इतना।",
                    "दूसरों का ख़याल रखने से पहले अपना ख़याल रखना सीखो।",
                ],
                "level_names": ["मेडिकल स्टूडेंट", "इंटर्न", "रेज़िडेंट", "स्पेशलिस्ट", "लेजेंड"],
                "tasks": {
                    "dr_deep": ["एक टॉपिक 45 मिनट बिना फ़ोन के पढ़ें", "डॉक्टर लंबे फ़ोकस के साथ पढ़ने की आदत से बनते हैं"],
                    "dr_revise": ["कल पढ़े टॉपिक का 20 मिनट रिवीज़न", "रिवीज़न से चीज़ें लंबे समय तक याद रहती हैं"],
                    "dr_article": ["सेहत या विज्ञान का एक लेख पढ़ें और 3 बातें लिखें", "रोज़ कुछ नया पढ़ना दिमाग़ को ताज़ा रखता है"],
                    "dr_diagram": ["डायग्राम या फ़्लोचार्ट बनाकर टॉपिक समझाएँ", "किसी चीज़ को समझाना उसे सीखने का सबसे अच्छा तरीका है"],
                    "dr_listen": ["परिवार या दोस्त से 15 मिनट ध्यान से बात करें", "अच्छा डॉक्टर अच्छा श्रोता भी होता है"],
                    "dr_walk": ["20 मिनट तेज़ चाल से टहलें", "ख़ुद फ़िट रहकर ही दूसरों को फ़िट रहना सिखा सकते हैं"],
                    "dr_desk": ["डेस्क और पढ़ाई की जगह साफ़ करें", "साफ़ जगह में दिमाग़ भी साफ़ काम करता है"],
                    "dr_plan": ["कल का प्लान और टू-डू लिस्ट बनाएँ", "अच्छा दिन रात की प्लानिंग से शुरू होता है"],
                    "dr_breathe": ["10 मिनट गहरी साँसें लें", "शांत दिमाग़ दबाव में भी सही फ़ैसले लेता है"],
                },
            },
        },
    },
    {
        "slug": "topper",
        "name": "Topper Student",
        "emoji": "📚",
        "color": "#7A3E9D",
        "tagline": "Smart padhai, revision aur galtiyon se seekhna.",
        "description": "Focused study blocks, mock tests aur achhi neend par focus.",
        "coach_name": "Mentor Tara",
        "coach_lines": [
            "Toppers zyada nahi, sahi tareeke se padhte hain. Chalo shuru karein!",
            "Aaj ki ek ghante ki imaandaar padhai, kal ke result me dikhegi.",
            "Galti se mat daro, usse notebook me likho aur aage badho.",
        ],
        "pillar_focus": {"mind": 0.55, "discipline": 0.3, "body": 0.1, "skill": 0.05},
        "level_names": ["Beginner", "Achiever", "Rank Holder", "Topper", "Legend"],
        "ai_brief": (
            "Top-ranking student archetype: pomodoro study blocks, active recall and revision, "
            "practice questions and short mock tests, an error notebook, phone-free study time, "
            "short walks for focus, planning the next day, and 7-8 hours of sleep."
        ),
        "task_library": [
            {"key": "tp_pomo", "title": "Pomodoro: 2 baar 25 minute padhai (beech me 5 minute break)", "why": "Chhote focused blocks me padhai zyada yaad rehti hai", "pillar": "mind", "duration": 55, "points": 30, "slot": "any", "proof": "note"},
            {"key": "tp_revise", "title": "Pichhle din ka 20 minute revision", "why": "Jo revise hota hai wahi exam me yaad aata hai", "pillar": "mind", "duration": 20, "points": 20, "slot": "morning", "proof": "none"},
            {"key": "tp_mock", "title": "20 practice questions ya ek chhota mock test", "why": "Practice se speed aur confidence dono badhte hain", "pillar": "skill", "duration": 30, "points": 25, "slot": "evening", "proof": "note"},
            {"key": "tp_errors", "title": "Galat answers ki notebook update karo", "why": "Toppers apni galtiyon se sabse zyada seekhte hain", "pillar": "mind", "duration": 15, "points": 15, "slot": "night", "proof": "note"},
            {"key": "tp_sheet", "title": "Ek formula ya fact sheet banao", "why": "Short notes last minute revision me jaan bachate hain", "pillar": "mind", "duration": 20, "points": 20, "slot": "any", "proof": "photo"},
            {"key": "tp_read", "title": "10 minute koi achhi book ya newspaper padho", "why": "Padhne ki aadat har subject me madad karti hai", "pillar": "mind", "duration": 10, "points": 10, "slot": "morning", "proof": "none"},
            {"key": "tp_phone", "title": "Padhai ke time phone doosre kamre me rakho", "why": "Phone door ho toh focus apne aap badhta hai", "pillar": "discipline", "duration": 5, "points": 15, "slot": "any", "proof": "none"},
            {"key": "tp_walk", "title": "15 minute walk ya halki exercise", "why": "Thoda chalne se dimaag fresh hota hai aur focus badhta hai", "pillar": "body", "duration": 15, "points": 15, "slot": "evening", "proof": "steps"},
            {"key": "tp_timetable", "title": "Kal ka study timetable likho", "why": "Plan ke saath padhai me time waste nahi hota", "pillar": "discipline", "duration": 10, "points": 10, "slot": "night", "proof": "none"},
        ],
        "translations": {
            "en": {
                "name": "Topper Student",
                "tagline": "Smart study, revision and learning from mistakes.",
                "description": "Focus on study blocks, mock tests and good sleep.",
                "coach_name": "Mentor Tara",
                "coach_lines": [
                    "Toppers don't study more, they study right. Let's begin!",
                    "One honest hour of study today shows up in tomorrow's result.",
                    "Don't fear mistakes. Write them in your notebook and move on.",
                ],
                "level_names": ["Beginner", "Achiever", "Rank Holder", "Topper", "Legend"],
                "tasks": {
                    "tp_pomo": ["Pomodoro: 2 × 25 minutes of study (5-minute break in between)", "Short, focused blocks help you remember more"],
                    "tp_revise": ["20-minute revision of yesterday's work", "What you revise is what you remember in the exam"],
                    "tp_mock": ["20 practice questions or a short mock test", "Practice builds speed and confidence"],
                    "tp_errors": ["Update your mistakes notebook", "Toppers learn the most from their mistakes"],
                    "tp_sheet": ["Make a formula or fact sheet", "Short notes save the day in last-minute revision"],
                    "tp_read": ["Read a good book or the newspaper for 10 minutes", "A reading habit helps in every subject"],
                    "tp_phone": ["Keep your phone in another room while you study", "With the phone away, focus comes naturally"],
                    "tp_walk": ["15-minute walk or light exercise", "A little movement refreshes your mind and focus"],
                    "tp_timetable": ["Write tomorrow's study timetable", "With a plan, no study time is wasted"],
                },
            },
            "hi": {
                "name": "टॉपर स्टूडेंट",
                "tagline": "स्मार्ट पढ़ाई, रिवीज़न और ग़लतियों से सीखना।",
                "description": "पढ़ाई के फ़ोकस ब्लॉक, मॉक टेस्ट और अच्छी नींद पर ध्यान।",
                "coach_name": "मेंटर तारा",
                "coach_lines": [
                    "टॉपर ज़्यादा नहीं, सही तरीके से पढ़ते हैं। चलो शुरू करें!",
                    "आज की एक घंटे की ईमानदार पढ़ाई कल के रिज़ल्ट में दिखेगी।",
                    "ग़लती से मत डरो, उसे नोटबुक में लिखो और आगे बढ़ो।",
                ],
                "level_names": ["बिगिनर", "अचीवर", "रैंक होल्डर", "टॉपर", "लेजेंड"],
                "tasks": {
                    "tp_pomo": ["पोमोडोरो: 2 बार 25 मिनट पढ़ाई (बीच में 5 मिनट ब्रेक)", "छोटे फ़ोकस वाले ब्लॉक में पढ़ाई ज़्यादा याद रहती है"],
                    "tp_revise": ["पिछले दिन का 20 मिनट रिवीज़न", "जो रिवाइज़ होता है वही परीक्षा में याद आता है"],
                    "tp_mock": ["20 प्रैक्टिस सवाल या एक छोटा मॉक टेस्ट", "प्रैक्टिस से रफ़्तार और आत्मविश्वास दोनों बढ़ते हैं"],
                    "tp_errors": ["ग़लत जवाबों की नोटबुक अपडेट करें", "टॉपर अपनी ग़लतियों से सबसे ज़्यादा सीखते हैं"],
                    "tp_sheet": ["फ़ॉर्मूला या फ़ैक्ट शीट बनाएँ", "छोटे नोट्स आख़िरी समय के रिवीज़न में बहुत काम आते हैं"],
                    "tp_read": ["10 मिनट कोई अच्छी किताब या अख़बार पढ़ें", "पढ़ने की आदत हर विषय में मदद करती है"],
                    "tp_phone": ["पढ़ाई के समय फ़ोन दूसरे कमरे में रखें", "फ़ोन दूर हो तो फ़ोकस अपने आप बढ़ता है"],
                    "tp_walk": ["15 मिनट टहलना या हल्की कसरत", "थोड़ा चलने से दिमाग़ ताज़ा होता है और फ़ोकस बढ़ता है"],
                    "tp_timetable": ["कल का स्टडी टाइमटेबल लिखें", "प्लान के साथ पढ़ाई में समय बर्बाद नहीं होता"],
                },
            },
        },
    },
    {
        "slug": "fauji",
        "name": "Fauji",
        "emoji": "🪖",
        "color": "#556B2F",
        "tagline": "Subah jaldi, mazboot body aur pakka discipline.",
        "description": "Physical training, saaf-suthri aadatein aur mental strength par focus.",
        "coach_name": "Subedar Veer",
        "coach_lines": [
            "Discipline ka matlab hai: mood ho ya na ho, kaam hoga.",
            "Bistar theek, joote taiyar, mann pakka. Aaj ka mission shuru!",
            "Mushkil din hi mazboot fauji banate hain.",
        ],
        "pillar_focus": {"discipline": 0.4, "body": 0.4, "mind": 0.1, "skill": 0.1},
        "level_names": ["Recruit", "Cadet", "Officer", "Commander", "Legend"],
        "ai_brief": (
            "Soldier archetype: early fixed wake-up, physical training (running, push-ups, squats, "
            "planks), making the bed and keeping things tidy, preparing kit for tomorrow, reading "
            "about leadership or history, basic first-aid knowledge, reviewing the day, fixed meal "
            "and sleep times. Bodyweight only, scaled to the user's fitness."
        ),
        "task_library": [
            {"key": "fj_bed", "title": "Bistar theek karo aur kamra saaf karo", "why": "Din ki pehli jeet chhoti cheez se shuru hoti hai", "pillar": "discipline", "duration": 10, "points": 10, "slot": "morning", "proof": "photo"},
            {"key": "fj_run", "title": "Running: 2 km ya 20 minute", "why": "Fauji ki pehchaan uski stamina hai", "pillar": "body", "duration": 20, "points": 25, "slot": "morning", "proof": "steps"},
            {"key": "fj_pt", "title": "Push-ups, squats aur sit-ups ke 3 round", "why": "Roz ki PT se body mazboot aur mann pakka hota hai", "pillar": "body", "duration": 15, "points": 20, "slot": "morning", "proof": "none"},
            {"key": "fj_plank", "title": "Plank hold: 3 baar 30-45 second", "why": "Core strength har physical kaam ki neev hai", "pillar": "body", "duration": 10, "points": 15, "slot": "evening", "proof": "none"},
            {"key": "fj_firstaid", "title": "First aid ka ek topic seekho (jaise CPR ke steps)", "why": "Mushkil waqt me madad karna bhi ek skill hai", "pillar": "skill", "duration": 15, "points": 15, "slot": "any", "proof": "note"},
            {"key": "fj_read", "title": "Leadership ya history ki book ke 10 page padho", "why": "Achha leader padhkar aur sochkar banta hai", "pillar": "mind", "duration": 15, "points": 15, "slot": "night", "proof": "none"},
            {"key": "fj_kit", "title": "Kal ke kapde aur joote taiyar rakho", "why": "Taiyari me discipline, mushkil me jeet dilata hai", "pillar": "discipline", "duration": 10, "points": 10, "slot": "night", "proof": "none"},
            {"key": "fj_review", "title": "Din ka review likho: kya achha hua, kya sudharna hai", "why": "Har din ka review agle din ko behtar banata hai", "pillar": "mind", "duration": 10, "points": 10, "slot": "night", "proof": "note"},
            {"key": "fj_meals", "title": "Teeno meal fixed time par khao", "why": "Fixed routine se body aur mann dono stable rehte hain", "pillar": "discipline", "duration": 5, "points": 10, "slot": "any", "proof": "none"},
        ],
        "translations": {
            "en": {
                "name": "Soldier",
                "tagline": "Early mornings, a strong body and firm discipline.",
                "description": "Focus on physical training, tidy habits and mental strength.",
                "coach_name": "Subedar Veer",
                "coach_lines": [
                    "Discipline means the work gets done, mood or no mood.",
                    "Bed made, boots ready, mind steady. Today's mission begins!",
                    "Tough days make strong soldiers.",
                ],
                "level_names": ["Recruit", "Cadet", "Officer", "Commander", "Legend"],
                "tasks": {
                    "fj_bed": ["Make your bed and tidy your room", "The day's first win starts with something small"],
                    "fj_run": ["Run 2 km (or for 20 minutes)", "A soldier is known by their stamina"],
                    "fj_pt": ["3 rounds of push-ups, squats and sit-ups", "Daily PT makes the body strong and the mind firm"],
                    "fj_plank": ["Plank hold: 3 × 30-45 seconds", "Core strength is the base of all physical work"],
                    "fj_firstaid": ["Learn one first-aid topic (like the steps of CPR)", "Helping in a crisis is a skill too"],
                    "fj_read": ["Read 10 pages of a leadership or history book", "Good leaders are made by reading and reflecting"],
                    "fj_kit": ["Lay out tomorrow's clothes and shoes", "Discipline in preparation brings victory in tough times"],
                    "fj_review": ["Review your day: what went well, what to improve", "Each day's review makes the next one better"],
                    "fj_meals": ["Eat all three meals at fixed times", "A fixed routine keeps body and mind steady"],
                },
            },
            "hi": {
                "name": "फ़ौजी",
                "tagline": "सुबह जल्दी, मज़बूत शरीर और पक्का अनुशासन।",
                "description": "शारीरिक ट्रेनिंग, साफ़-सुथरी आदतों और मानसिक ताक़त पर ध्यान।",
                "coach_name": "सूबेदार वीर",
                "coach_lines": [
                    "अनुशासन का मतलब है: मूड हो या न हो, काम होगा।",
                    "बिस्तर ठीक, जूते तैयार, मन पक्का। आज का मिशन शुरू!",
                    "मुश्किल दिन ही मज़बूत फ़ौजी बनाते हैं।",
                ],
                "level_names": ["रिक्रूट", "कैडेट", "ऑफ़िसर", "कमांडर", "लेजेंड"],
                "tasks": {
                    "fj_bed": ["बिस्तर ठीक करें और कमरा साफ़ करें", "दिन की पहली जीत छोटी चीज़ से शुरू होती है"],
                    "fj_run": ["दौड़: 2 किमी या 20 मिनट", "फ़ौजी की पहचान उसका स्टैमिना है"],
                    "fj_pt": ["पुश-अप, स्क्वैट और सिट-अप के 3 राउंड", "रोज़ की पीटी से शरीर मज़बूत और मन पक्का होता है"],
                    "fj_plank": ["प्लैंक होल्ड: 3 बार 30-45 सेकंड", "कोर की ताक़त हर शारीरिक काम की नींव है"],
                    "fj_firstaid": ["फ़र्स्ट एड का एक टॉपिक सीखें (जैसे CPR के स्टेप)", "मुश्किल वक़्त में मदद करना भी एक हुनर है"],
                    "fj_read": ["लीडरशिप या इतिहास की किताब के 10 पन्ने पढ़ें", "अच्छा लीडर पढ़कर और सोचकर बनता है"],
                    "fj_kit": ["कल के कपड़े और जूते तैयार रखें", "तैयारी का अनुशासन मुश्किल में जीत दिलाता है"],
                    "fj_review": ["दिन का रिव्यू लिखें: क्या अच्छा हुआ, क्या सुधारना है", "हर दिन का रिव्यू अगले दिन को बेहतर बनाता है"],
                    "fj_meals": ["तीनों खाने तय समय पर खाएँ", "तय दिनचर्या से शरीर और मन दोनों स्थिर रहते हैं"],
                },
            },
        },
    },
    {
        "slug": "movie-star",
        "name": "Movie Star",
        "emoji": "🎬",
        "color": "#C0392B",
        "tagline": "Fitness, dance, acting aur confidence ki practice.",
        "description": "Body, performance skills aur self-care par focus.",
        "coach_name": "Director Neel",
        "coach_lines": [
            "Lights, camera, discipline! Aaj ka scene tumhara hai.",
            "Screen par dikhne wali chamak roz ki mehnat se aati hai.",
            "Confidence practice se aata hai. Aaj ek take aur!",
        ],
        "pillar_focus": {"skill": 0.4, "body": 0.35, "discipline": 0.15, "mind": 0.1},
        "level_names": ["Newcomer", "Supporting Actor", "Lead Actor", "Superstar", "Legend"],
        "ai_brief": (
            "Film actor archetype: regular workouts, dance practice, acting and expression practice "
            "in front of a mirror, voice and diction exercises, grooming and skincare, healthy eating "
            "and hydration, studying film scenes, practising confident self-introduction. No extreme "
            "diets or body-image pressure."
        ),
        "task_library": [
            {"key": "ms_workout", "title": "Full body workout", "why": "Fit body se energy aur confidence dono aate hain", "pillar": "body", "duration": 30, "points": 30, "slot": "morning", "proof": "photo"},
            {"key": "ms_food", "title": "Aaj junk food ki jagah ghar ka healthy khana", "why": "Fit dikhne aur feel karne ki shuruaat plate se hoti hai", "pillar": "body", "duration": 5, "points": 15, "slot": "any", "proof": "photo"},
            {"key": "ms_water", "title": "Din bhar me 8 glass paani", "why": "Paani se energy aur skin dono achhe rehte hain", "pillar": "body", "duration": 5, "points": 10, "slot": "any", "proof": "none"},
            {"key": "ms_dance", "title": "Dance practice: ek gaane ke 2 naye steps seekho", "why": "Har achha performer roz kuch naya seekhta hai", "pillar": "skill", "duration": 20, "points": 25, "slot": "evening", "proof": "none"},
            {"key": "ms_mirror", "title": "Shishe ke saamne ek scene ki acting practice", "why": "Actors roz apne expressions par kaam karte hain", "pillar": "skill", "duration": 15, "points": 20, "slot": "evening", "proof": "none"},
            {"key": "ms_voice", "title": "Voice aur diction: 10 minute zor se padhna", "why": "Saaf awaaz aur sahi uchcharan performance me jaan daalte hain", "pillar": "skill", "duration": 10, "points": 15, "slot": "morning", "proof": "none"},
            {"key": "ms_intro", "title": "2 minute ka self-introduction record karo", "why": "Camera ke saamne confidence practice se aata hai", "pillar": "skill", "duration": 10, "points": 15, "slot": "any", "proof": "note"},
            {"key": "ms_scene", "title": "Ek achhi film ka ek scene dekhkar notes banao", "why": "Achhe actors doosron ka kaam dhyan se dekhte hain", "pillar": "mind", "duration": 20, "points": 15, "slot": "night", "proof": "note"},
            {"key": "ms_care", "title": "Skincare aur grooming routine", "why": "Apna khayal rakhna bhi professional aadat hai", "pillar": "discipline", "duration": 10, "points": 10, "slot": "night", "proof": "none"},
        ],
        "translations": {
            "en": {
                "name": "Movie Star",
                "tagline": "Practise fitness, dance, acting and confidence.",
                "description": "Focus on your body, performance skills and self-care.",
                "coach_name": "Director Neel",
                "coach_lines": [
                    "Lights, camera, discipline! Today's scene is yours.",
                    "The shine on screen comes from hard work every day.",
                    "Confidence comes with practice. One more take today!",
                ],
                "level_names": ["Newcomer", "Supporting Actor", "Lead Actor", "Superstar", "Legend"],
                "tasks": {
                    "ms_workout": ["Full-body workout", "A fit body brings both energy and confidence"],
                    "ms_food": ["Home-cooked healthy food instead of junk today", "Looking and feeling fit starts on your plate"],
                    "ms_water": ["8 glasses of water through the day", "Water helps your energy and your skin"],
                    "ms_dance": ["Dance practice: learn 2 new steps from a song", "Every good performer learns something new each day"],
                    "ms_mirror": ["Act out one scene in front of a mirror", "Actors work on their expressions every day"],
                    "ms_voice": ["Voice and diction: read aloud for 10 minutes", "A clear voice and good pronunciation bring a performance to life"],
                    "ms_intro": ["Record a 2-minute self-introduction", "Confidence on camera comes with practice"],
                    "ms_scene": ["Watch one scene from a good film and take notes", "Good actors study other people's work closely"],
                    "ms_care": ["Skincare and grooming routine", "Taking care of yourself is a professional habit"],
                },
            },
            "hi": {
                "name": "मूवी स्टार",
                "tagline": "फ़िटनेस, डांस, एक्टिंग और आत्मविश्वास की प्रैक्टिस।",
                "description": "शरीर, परफ़ॉर्मेंस स्किल और अपनी देखभाल पर ध्यान।",
                "coach_name": "डायरेक्टर नील",
                "coach_lines": [
                    "लाइट्स, कैमरा, अनुशासन! आज का सीन तुम्हारा है।",
                    "स्क्रीन पर दिखने वाली चमक रोज़ की मेहनत से आती है।",
                    "आत्मविश्वास प्रैक्टिस से आता है। आज एक टेक और!",
                ],
                "level_names": ["न्यूकमर", "सपोर्टिंग एक्टर", "लीड एक्टर", "सुपरस्टार", "लेजेंड"],
                "tasks": {
                    "ms_workout": ["फ़ुल बॉडी वर्कआउट", "फ़िट शरीर से ऊर्जा और आत्मविश्वास दोनों आते हैं"],
                    "ms_food": ["आज जंक फ़ूड की जगह घर का हेल्दी खाना", "फ़िट दिखने और महसूस करने की शुरुआत थाली से होती है"],
                    "ms_water": ["दिन भर में 8 गिलास पानी", "पानी से ऊर्जा और त्वचा दोनों अच्छे रहते हैं"],
                    "ms_dance": ["डांस प्रैक्टिस: किसी गाने के 2 नए स्टेप सीखें", "हर अच्छा परफ़ॉर्मर रोज़ कुछ नया सीखता है"],
                    "ms_mirror": ["शीशे के सामने एक सीन की एक्टिंग प्रैक्टिस", "एक्टर रोज़ अपने एक्सप्रेशन पर काम करते हैं"],
                    "ms_voice": ["आवाज़ और उच्चारण: 10 मिनट ज़ोर से पढ़ें", "साफ़ आवाज़ और सही उच्चारण परफ़ॉर्मेंस में जान डालते हैं"],
                    "ms_intro": ["2 मिनट का अपना परिचय रिकॉर्ड करें", "कैमरे के सामने आत्मविश्वास प्रैक्टिस से आता है"],
                    "ms_scene": ["किसी अच्छी फ़िल्म का एक सीन देखकर नोट्स बनाएँ", "अच्छे एक्टर दूसरों का काम ध्यान से देखते हैं"],
                    "ms_care": ["स्किनकेयर और ग्रूमिंग रूटीन", "अपना ख़याल रखना भी एक प्रोफ़ेशनल आदत है"],
                },
            },
        },
    },
    {
        "slug": "entrepreneur",
        "name": "Entrepreneur",
        "emoji": "🚀",
        "color": "#D35400",
        "tagline": "Deep work, seekhna aur roz kuch banana.",
        "description": "Focus, skills, networking aur planning par focus.",
        "coach_name": "Mentor Ishaan",
        "coach_lines": [
            "Bade sapne, chhote steps. Aaj ka step kya hai?",
            "Founder ka sabse bada asset: focus. Aaj usse bachao.",
            "Roz 1% behtar, saal ke ant me 37 guna aage.",
        ],
        "pillar_focus": {"mind": 0.35, "skill": 0.35, "discipline": 0.2, "body": 0.1},
        "level_names": ["Dreamer", "Builder", "Founder", "Leader", "Legend"],
        "ai_brief": (
            "Startup founder archetype: a deep-work block on the most important task, learning a "
            "practical skill, reading business books, reaching out to one new person, brainstorming "
            "ideas, tracking spending, writing tomorrow's top three priorities, a walk with a podcast "
            "and a daily reflection."
        ),
        "task_library": [
            {"key": "ent_deep", "title": "Deep work: 45 minute ek important kaam bina distraction", "why": "Bade kaam lambe focus se hi hote hain", "pillar": "skill", "duration": 45, "points": 30, "slot": "any", "proof": "note"},
            {"key": "ent_skill", "title": "Ek nayi skill ki 20 minute practice (coding, design ya sales)", "why": "Founder ko har roz thoda naya seekhna padta hai", "pillar": "skill", "duration": 20, "points": 25, "slot": "any", "proof": "none"},
            {"key": "ent_connect", "title": "Ek naye insaan se connect karo (call, message ya LinkedIn)", "why": "Opportunities logon ke through aati hain", "pillar": "skill", "duration": 15, "points": 20, "slot": "evening", "proof": "none"},
            {"key": "ent_book", "title": "Business ya skill ki book ke 10 page padho", "why": "Doosron ke tajurbe se seekhna sabse sasta shortcut hai", "pillar": "mind", "duration": 20, "points": 15, "slot": "morning", "proof": "none"},
            {"key": "ent_brainstorm", "title": "Ek problem par 10 minute brainstorming, 5 idea likho", "why": "Ideas ki aadat hi naye business ki shuruaat hai", "pillar": "mind", "duration": 10, "points": 15, "slot": "any", "proof": "note"},
            {"key": "ent_reflect", "title": "Din ka reflection: 3 seekh likho", "why": "Jo likha jaata hai, wahi sudharta hai", "pillar": "mind", "duration": 10, "points": 10, "slot": "night", "proof": "note"},
            {"key": "ent_walk", "title": "20 minute walk aur ek achha podcast", "why": "Chalte hue dimaag naye idea sochta hai", "pillar": "body", "duration": 20, "points": 20, "slot": "morning", "proof": "steps"},
            {"key": "ent_top3", "title": "Kal ke top 3 kaam likho", "why": "Priority clear ho toh din bekaar nahi jaata", "pillar": "discipline", "duration": 10, "points": 10, "slot": "night", "proof": "none"},
            {"key": "ent_money", "title": "Aaj ka kharcha likho", "why": "Paise ka hisaab rakhna har founder ki aadat hai", "pillar": "discipline", "duration": 5, "points": 10, "slot": "night", "proof": "none"},
        ],
        "translations": {
            "en": {
                "name": "Entrepreneur",
                "tagline": "Deep work, learning and building something every day.",
                "description": "Focus on concentration, skills, networking and planning.",
                "coach_name": "Mentor Ishaan",
                "coach_lines": [
                    "Big dreams, small steps. What's today's step?",
                    "A founder's biggest asset is focus. Protect it today.",
                    "1% better every day adds up to 37 times better in a year.",
                ],
                "level_names": ["Dreamer", "Builder", "Founder", "Leader", "Legend"],
                "tasks": {
                    "ent_deep": ["Deep work: 45 minutes on one important task, no distractions", "Big things get done with long focus"],
                    "ent_skill": ["20 minutes practising a new skill (coding, design or sales)", "A founder has to learn a little every day"],
                    "ent_connect": ["Connect with one new person (call, message or LinkedIn)", "Opportunities come through people"],
                    "ent_book": ["Read 10 pages of a business or skills book", "Learning from others' experience is the cheapest shortcut"],
                    "ent_brainstorm": ["Brainstorm one problem for 10 minutes and write 5 ideas", "The idea habit is where new businesses begin"],
                    "ent_reflect": ["Daily reflection: write down 3 lessons", "What gets written gets improved"],
                    "ent_walk": ["20-minute walk with a good podcast", "Walking helps your mind find new ideas"],
                    "ent_top3": ["Write tomorrow's top 3 tasks", "With clear priorities, no day goes to waste"],
                    "ent_money": ["Write down today's spending", "Tracking money is every founder's habit"],
                },
            },
            "hi": {
                "name": "उद्यमी",
                "tagline": "डीप वर्क, सीखना और रोज़ कुछ बनाना।",
                "description": "फ़ोकस, हुनर, नेटवर्किंग और प्लानिंग पर ध्यान।",
                "coach_name": "मेंटर ईशान",
                "coach_lines": [
                    "बड़े सपने, छोटे कदम। आज का कदम क्या है?",
                    "फ़ाउंडर की सबसे बड़ी पूँजी है फ़ोकस। आज उसे बचाओ।",
                    "रोज़ 1% बेहतर, साल के अंत में 37 गुना आगे।",
                ],
                "level_names": ["ड्रीमर", "बिल्डर", "फ़ाउंडर", "लीडर", "लेजेंड"],
                "tasks": {
                    "ent_deep": ["डीप वर्क: एक ज़रूरी काम पर 45 मिनट, बिना ध्यान भटके", "बड़े काम लंबे फ़ोकस से ही होते हैं"],
                    "ent_skill": ["किसी नए हुनर की 20 मिनट प्रैक्टिस (कोडिंग, डिज़ाइन या सेल्स)", "फ़ाउंडर को हर दिन थोड़ा नया सीखना पड़ता है"],
                    "ent_connect": ["एक नए व्यक्ति से जुड़ें (कॉल, मैसेज या LinkedIn)", "मौके लोगों के ज़रिए आते हैं"],
                    "ent_book": ["बिज़नेस या हुनर की किताब के 10 पन्ने पढ़ें", "दूसरों के तजुर्बे से सीखना सबसे सस्ता शॉर्टकट है"],
                    "ent_brainstorm": ["किसी समस्या पर 10 मिनट सोचें और 5 आइडिया लिखें", "आइडिया की आदत ही नए बिज़नेस की शुरुआत है"],
                    "ent_reflect": ["दिन का रिफ़्लेक्शन: 3 सीख लिखें", "जो लिखा जाता है, वही सुधरता है"],
                    "ent_walk": ["20 मिनट की सैर और एक अच्छा पॉडकास्ट", "चलते हुए दिमाग़ नए आइडिया सोचता है"],
                    "ent_top3": ["कल के 3 सबसे ज़रूरी काम लिखें", "प्राथमिकता साफ़ हो तो दिन बेकार नहीं जाता"],
                    "ent_money": ["आज का ख़र्च लिखें", "पैसों का हिसाब रखना हर फ़ाउंडर की आदत है"],
                },
            },
        },
    },
]

# "Sarkari Naukri" section ke role models (alag file me, taaki ye file chhoti rahe)
from .seed_data_govt import GOVT_PERSONAS  # noqa: E402

PERSONAS = PERSONAS + GOVT_PERSONAS
