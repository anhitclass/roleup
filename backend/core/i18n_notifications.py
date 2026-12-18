"""
Push notifications ke texts, teeno bhashaon me. core/i18n.py inhe MESSAGES me jod deta hai.
`n_<key>_t` = title, `n_<key>_b` = body. `ncat_<category>` = settings me category ka naam, `_d` = description.
"""


def _m(hinglish: str, hi: str, en: str) -> dict:
    return {"hinglish": hinglish, "hi": hi, "en": en}


NOTIFICATION_MESSAGES = {
    # ---- Duels ----
    "n_duel_invite_t": _m("⚔️ Duel challenge!", "⚔️ मुक़ाबले की चुनौती!", "⚔️ Duel challenge!"),
    "n_duel_invite_b": _m(
        "{name} ne aapko 7 din ke duel ka challenge diya. 48 ghante me jawab do.",
        "{name} ने आपको 7 दिन के मुक़ाबले की चुनौती दी है। 48 घंटे में जवाब दें।",
        "{name} challenged you to a 7-day duel. Reply within 48 hours.",
    ),
    "n_duel_accepted_t": _m("⚔️ Duel shuru!", "⚔️ मुक़ाबला शुरू!", "⚔️ Duel on!"),
    "n_duel_accepted_b": _m(
        "{name} ne aapka challenge accept kar liya. 7 din, poora zor!",
        "{name} ने आपकी चुनौती स्वीकार कर ली। 7 दिन, पूरा ज़ोर!",
        "{name} accepted your challenge. 7 days, full effort!",
    ),
    "n_duel_declined_t": _m("Duel nahi hua", "मुक़ाबला नहीं हुआ", "Duel declined"),
    "n_duel_declined_b": _m(
        "{name} ne is baar duel mana kar diya. Kisi aur ko challenge karo!",
        "{name} ने इस बार मुक़ाबला मना कर दिया। किसी और को चुनौती दें!",
        "{name} declined this time. Challenge someone else!",
    ),
    "n_duel_cancelled_t": _m("Duel cancel", "मुक़ाबला रद्द", "Duel cancelled"),
    "n_duel_cancelled_b": _m(
        "{name} ne apna challenge wapas le liya.",
        "{name} ने अपनी चुनौती वापस ले ली।",
        "{name} withdrew their challenge.",
    ),
    "n_duel_expired_t": _m("Challenge expire ho gaya", "चुनौती की समय-सीमा ख़त्म", "Challenge expired"),
    "n_duel_expired_b": _m(
        "{name} ne 48 ghante me jawab nahi diya.",
        "{name} ने 48 घंटे में जवाब नहीं दिया।",
        "{name} didn't reply within 48 hours.",
    ),
    "n_duel_won_t": _m("🏆 Duel jeet gaye!", "🏆 मुक़ाबला जीत गए!", "🏆 You won the duel!"),
    "n_duel_won_b": _m(
        "Aapne {name} ko {mine}-{theirs} se haraya. Shaabaash!",
        "आपने {name} को {mine}-{theirs} से हराया। शाबाश!",
        "You beat {name} {mine}-{theirs}. Well done!",
    ),
    "n_duel_lost_t": _m("Duel khatam", "मुक़ाबला ख़त्म", "Duel over"),
    "n_duel_lost_b": _m(
        "{name} {theirs}-{mine} se jeete. Agli baar aapki baari!",
        "{name} {theirs}-{mine} से जीते। अगली बार आपकी बारी!",
        "{name} won {theirs}-{mine}. Next time it's your turn!",
    ),
    "n_duel_draw_t": _m("Duel barabar!", "मुक़ाबला बराबर!", "It's a draw!"),
    "n_duel_draw_b": _m(
        "Aap aur {name} dono {mine} points par rahe.",
        "आप और {name} दोनों {mine} पॉइंट्स पर रहे।",
        "You and {name} both finished on {mine} points.",
    ),
    "n_duel_last_day_t": _m("⚔️ Duel ka aakhri din", "⚔️ मुक़ाबले का आख़िरी दिन", "⚔️ Last day of your duel"),
    "n_duel_last_day_b": _m(
        "{name} ke saath score {mine}-{theirs}. Aaj poora zor lagao!",
        "{name} के साथ स्कोर {mine}-{theirs}। आज पूरा ज़ोर लगाएँ!",
        "It's {mine}-{theirs} against {name}. Give it everything today!",
    ),
    # ---- Chat aur feed ----
    "n_chat_message_t": _m("💬 {name}", "💬 {name}", "💬 {name}"),
    "n_chat_message_b": _m("{text}", "{text}", "{text}"),
    "n_post_cheer_t": _m("👏 Shaabaash mili!", "👏 शाबाशी मिली!", "👏 You got a cheer!"),
    "n_post_cheer_b": _m(
        "{name} ne aapki post par Shaabaash diya.",
        "{name} ने आपकी पोस्ट पर शाबाशी दी।",
        "{name} cheered your post.",
    ),
    "n_post_hidden_t": _m("Aapki post review me hai", "आपकी पोस्ट समीक्षा में है", "Your post is under review"),
    "n_post_hidden_b": _m(
        "Kuch logon ne report kiya, isliye post abhi chhupi hai. Team jald check karegi.",
        "कुछ लोगों ने रिपोर्ट किया, इसलिए पोस्ट अभी छिपी है। टीम जल्द जाँच करेगी।",
        "A few people reported it, so it's hidden for now. Our team will check it soon.",
    ),
    "n_post_removed_t": _m("Post hata di gayi", "पोस्ट हटा दी गई", "Post removed"),
    "n_post_removed_b": _m(
        "Aapki post community rules ke khilaf thi, isliye hata di gayi.",
        "आपकी पोस्ट समुदाय के नियमों के ख़िलाफ़ थी, इसलिए हटा दी गई।",
        "Your post broke the community rules, so it was removed.",
    ),
    "n_post_restored_t": _m("Post wapas dikh rahi hai", "पोस्ट फिर से दिख रही है", "Your post is back"),
    "n_post_restored_b": _m(
        "Review ke baad aapki post feed par wapas aa gayi.",
        "समीक्षा के बाद आपकी पोस्ट फ़ीड पर वापस आ गई।",
        "After review, your post is back on the feed.",
    ),
    # ---- League ----
    "n_overtaken_t": _m("📉 {name} aage nikal gaye!", "📉 {name} आगे निकल गए!", "📉 {name} just passed you!"),
    "n_overtaken_b": _m(
        "League me ab aap #{rank} par ho. Ek task karke wapas aage aao!",
        "लीग में अब आप #{rank} पर हैं। एक टास्क करके फिर आगे आएँ!",
        "You're now #{rank} in your league. Do a task and take it back!",
    ),
    "n_week_promoted_t": _m("⬆️ Promotion!", "⬆️ प्रमोशन!", "⬆️ Promoted!"),
    "n_week_promoted_b": _m(
        "Pichhle hafte aap #{rank} rahe. Ab aap {tier} league me ho!",
        "पिछले हफ़्ते आप #{rank} रहे। अब आप {tier} लीग में हैं!",
        "You finished #{rank} last week. Welcome to the {tier} league!",
    ),
    "n_week_demoted_t": _m("Naya hafta, naya mauka", "नया हफ़्ता, नया मौका", "New week, new chance"),
    "n_week_demoted_b": _m(
        "Pichhle hafte aap #{rank} rahe, isliye ab {tier} league me ho. Is hafte wapas upar jao!",
        "पिछले हफ़्ते आप #{rank} रहे, इसलिए अब {tier} लीग में हैं। इस हफ़्ते फिर ऊपर जाएँ!",
        "You finished #{rank} last week, so you're in {tier} now. Climb back up this week!",
    ),
    "n_week_stayed_t": _m("Hafte ka result", "हफ़्ते का नतीजा", "Weekly result"),
    "n_week_stayed_b": _m(
        "Pichhle hafte aap #{rank} rahe aur {tier} league me hi ho. Is hafte top me aao!",
        "पिछले हफ़्ते आप #{rank} रहे और {tier} लीग में ही हैं। इस हफ़्ते टॉप पर आएँ!",
        "You finished #{rank} last week and stay in {tier}. Aim for the top this week!",
    ),
    "n_week_champion_t": _m("🏆 Weekly Champion!", "🏆 वीकली चैंपियन!", "🏆 Weekly Champion!"),
    "n_week_champion_b": _m(
        "Aap pichhle hafte apni league me #1 rahe. Badge mil gaya!",
        "आप पिछले हफ़्ते अपनी लीग में #1 रहे। बैज मिल गया!",
        "You finished #1 in your league last week. Badge unlocked!",
    ),
    "n_league_last_day_t": _m("🏁 Hafte ka aakhri din", "🏁 हफ़्ते का आख़िरी दिन", "🏁 Last day of the week"),
    "n_league_last_day_b": _m(
        "Aap league me #{rank} par ho. Aaj ke tasks se rank pakki karo!",
        "आप लीग में #{rank} पर हैं। आज के टास्क से रैंक पक्की करें!",
        "You're #{rank} in your league. Lock in your rank with today's tasks!",
    ),
    # ---- Squad ----
    "n_squad_joined_t": _m("👥 Squad me naya saathi", "👥 स्क्वॉड में नया साथी", "👥 New squad member"),
    "n_squad_joined_b": _m("{name} {squad} me aa gaye!", "{name} {squad} में आ गए!", "{name} joined {squad}!"),
    "n_squad_left_t": _m("Squad update", "स्क्वॉड अपडेट", "Squad update"),
    "n_squad_left_b": _m("{name} ne {squad} chhod diya.", "{name} ने {squad} छोड़ दिया।", "{name} left {squad}."),
    # ---- Inaam ----
    "n_referral_joined_t": _m("🤝 Dost aa gaya!", "🤝 दोस्त आ गया!", "🤝 Your friend joined!"),
    "n_referral_joined_b": _m(
        "{name} ne aapke invite code se join kiya. 3 din tasks karein toh dono ko streak freeze!",
        "{name} ने आपके इनवाइट कोड से जॉइन किया। 3 दिन टास्क करें तो दोनों को स्ट्रीक फ़्रीज़!",
        "{name} joined with your invite code. If they do tasks on 3 days, you both get a streak freeze!",
    ),
    "n_referral_rewarded_t": _m("🧊 Streak freeze mila!", "🧊 स्ट्रीक फ़्रीज़ मिला!", "🧊 Streak freeze earned!"),
    "n_referral_rewarded_b": _m(
        "{name} ne 3 din tasks kiye. Aapko ek streak freeze aur \"Dost Laaye\" badge mila!",
        "{name} ने 3 दिन टास्क किए। आपको एक स्ट्रीक फ़्रीज़ और \"दोस्त लाए\" बैज मिला!",
        "{name} did tasks on 3 days. You got a streak freeze and the \"Squad Builder\" badge!",
    ),
    "n_referral_bonus_t": _m("🧊 Streak freeze mila!", "🧊 स्ट्रीक फ़्रीज़ मिला!", "🧊 Streak freeze earned!"),
    "n_referral_bonus_b": _m(
        "Invite ke saath join karne ka inaam: ek streak freeze.",
        "इनवाइट से जुड़ने का इनाम: एक स्ट्रीक फ़्रीज़।",
        "Your reward for joining with an invite: one streak freeze.",
    ),
    "n_badge_earned_t": _m("{emoji} Naya badge!", "{emoji} नया बैज!", "{emoji} New badge!"),
    "n_badge_earned_b": _m("Aapko \"{badge}\" badge mila.", "आपको \"{badge}\" बैज मिला।", "You earned the \"{badge}\" badge."),
    "n_level_up_t": _m("⭐ Level up!", "⭐ लेवल अप!", "⭐ Level up!"),
    "n_level_up_b": _m("Aap ab {level} ho. Aise hi chalte raho!", "अब आप {level} हैं। ऐसे ही चलते रहें!", "You're now {level}. Keep going!"),
    "n_season_trophy_t": _m("{emoji} Season trophy!", "{emoji} सीज़न ट्रॉफ़ी!", "{emoji} Season trophy!"),
    "n_season_trophy_b": _m(
        "{season} season me aap #{rank} rahe. Hall of Fame me naam aa gaya!",
        "{season} सीज़न में आप #{rank} रहे। हॉल ऑफ़ फ़ेम में नाम आ गया!",
        "You finished #{rank} in the {season} season. You're in the Hall of Fame!",
    ),
    # ---- Challenges, mission, journey ----
    "n_challenge_done_t": _m("🎯 Challenge poora!", "🎯 चैलेंज पूरा!", "🎯 Challenge complete!"),
    "n_challenge_done_b": _m(
        "Aapne \"{title}\" ke saare {days} din poore kiye!",
        "आपने \"{title}\" के सभी {days} दिन पूरे किए!",
        "You finished all {days} days of \"{title}\"!",
    ),
    "n_challenge_reminder_t": _m("🎯 Aaj ka check-in baaki", "🎯 आज का चेक-इन बाकी", "🎯 Today's check-in is pending"),
    "n_challenge_reminder_b": _m(
        "\"{title}\" ka aaj ka check-in abhi baaki hai. Ab tak {n}/{days}.",
        "\"{title}\" का आज का चेक-इन अभी बाकी है। अब तक {n}/{days}।",
        "Your \"{title}\" check-in for today is still pending. So far {n}/{days}.",
    ),
    "n_mission_countdown_t": _m("🎯 {title}", "🎯 {title}", "🎯 {title}"),
    "n_mission_countdown_b": _m(
        "Bas {n} din baaki! Aaj ka har task isi ki taraf ek kadam hai.",
        "बस {n} दिन बाकी! आज का हर टास्क इसी की ओर एक कदम है।",
        "Only {n} days left! Every task today is a step towards it.",
    ),
    "n_mission_today_t": _m("🎯 Aaj ka din: {title}", "🎯 आज का दिन: {title}", "🎯 Today's the day: {title}"),
    "n_mission_today_b": _m(
        "Jis din ka intezaar tha, wo aa gaya. All the best! 🍀",
        "जिस दिन का इंतज़ार था, वो आ गया। ऑल द बेस्ट! 🍀",
        "The day you've worked for is here. All the best! 🍀",
    ),
    "n_journey_stage_t": _m("🧭 Naya padaav unlock!", "🧭 नया पड़ाव खुला!", "🧭 New stage unlocked!"),
    "n_journey_stage_b": _m(
        "Aapki 90 din ki journey ka agla padaav shuru: {stage}.",
        "आपकी 90 दिन की यात्रा का अगला पड़ाव शुरू: {stage}।",
        "The next stage of your 90-day journey begins: {stage}.",
    ),
    "n_program_approved_t": _m("✅ Program approve ho gaya", "✅ प्रोग्राम मंज़ूर हो गया", "✅ Program approved"),
    "n_program_approved_b": _m("\"{title}\" ab sabko dikhega.", "\"{title}\" अब सबको दिखेगा।", "\"{title}\" is now visible to everyone."),
    "n_program_rejected_t": _m("Program approve nahi hua", "प्रोग्राम मंज़ूर नहीं हुआ", "Program not approved"),
    "n_program_rejected_b": _m(
        "\"{title}\" abhi publish nahi ho saka. Badlav karke naya program bhejo.",
        "\"{title}\" अभी प्रकाशित नहीं हो सका। बदलाव करके नया प्रोग्राम भेजें।",
        "\"{title}\" couldn't be published. Make changes and submit a new one.",
    ),
    # ---- Roz ke reminders ----
    "n_morning_plan_t": _m("☀️ Aaj ka plan taiyar hai", "☀️ आज का प्लान तैयार है", "☀️ Today's plan is ready"),
    "n_morning_plan_b": _m(
        "{coach}: pehla task {time} par hai: {task}",
        "{coach}: पहला टास्क {time} पर है: {task}",
        "{coach}: your first task is at {time}: {task}",
    ),
    "n_morning_open_t": _m("☀️ Naya din, naya mauka", "☀️ नया दिन, नया मौका", "☀️ A new day, a new chance"),
    "n_morning_open_b": _m(
        "Aaj ka plan dekho aur pehla task shuru karo!",
        "आज का प्लान देखें और पहला टास्क शुरू करें!",
        "Check today's plan and start your first task!",
    ),
    "n_task_due_t": _m("⏰ {time}: {task}", "⏰ {time}: {task}", "⏰ {time}: {task}"),
    "n_task_due_b": _m(
        "Ab is task ka time hai. Poora karke tick karo!",
        "अब इस टास्क का समय है। पूरा करके टिक करें!",
        "It's time for this task. Finish it and tick it off!",
    ),
    "n_tasks_due_t": _m("⏰ {n} tasks ka time", "⏰ {n} टास्क का समय", "⏰ Time for {n} tasks"),
    "n_tasks_due_b": _m(
        "{task} aur baaki tasks ab kar sakte ho.",
        "{task} और बाकी टास्क अब कर सकते हैं।",
        "{task} and the others are ready to do now.",
    ),
    "n_streak_risk_t": _m("🔥 {n} din ka streak khatre me!", "🔥 {n} दिन की स्ट्रीक ख़तरे में!", "🔥 Your {n}-day streak is at risk!"),
    "n_streak_risk_b": _m(
        "Aaj abhi tak koi task nahi hua. Sone se pehle bas ek task kar lo.",
        "आज अभी तक कोई टास्क नहीं हुआ। सोने से पहले बस एक टास्क कर लें।",
        "No task done yet today. Do just one before bed.",
    ),
    "n_evening_start_t": _m("Aaj ka din abhi baaki hai", "आज का दिन अभी बाकी है", "There's still time today"),
    "n_evening_start_b": _m(
        "Koi task nahi hua? Ek chhota task abhi karo, shuruaat yahi hai. 💪",
        "कोई टास्क नहीं हुआ? एक छोटा टास्क अभी करें, शुरुआत यही है। 💪",
        "Nothing done yet? Do one small task now. That's how it starts. 💪",
    ),
    "n_evening_perfect_t": _m("💯 Perfect Day ke kareeb!", "💯 परफ़ेक्ट डे के क़रीब!", "💯 Close to a Perfect Day!"),
    "n_evening_perfect_b": _m(
        "Bas {k} task aur, aur aaj ka Perfect Day bonus aapka.",
        "बस {k} टास्क और, और आज का परफ़ेक्ट डे बोनस आपका।",
        "Just {k} more and today's Perfect Day bonus is yours.",
    ),
    "n_comeback_t": _m("🌅 Aapki yaad aayi!", "🌅 आपकी याद आई!", "🌅 We missed you!"),
    "n_comeback_b": _m(
        "{n} din ho gaye. Aaj ka plan halka rahega, wapas aao!",
        "{n} दिन हो गए। आज का प्लान हल्का रहेगा, वापस आइए!",
        "It's been {n} days. Today's plan will be light, so come back!",
    ),
    "n_test_push_t": _m("🔔 Notifications chal rahe hain!", "🔔 नोटिफ़िकेशन चल रहे हैं!", "🔔 Notifications are working!"),
    "n_test_push_b": _m("Ye test notification hai. Sab theek hai.", "यह टेस्ट नोटिफ़िकेशन है। सब ठीक है।", "This is a test notification. All good."),
    # ---- Settings me categories ----
    "ncat_daily": _m("Roz ke reminders", "रोज़ के रिमाइंडर", "Daily reminders"),
    "ncat_daily_d": _m(
        "Subah ka plan, shaam ka check-in aur wapsi ki yaad",
        "सुबह का प्लान, शाम का चेक-इन और वापसी की याद",
        "Morning plan, evening check-in and come-back nudges",
    ),
    "ncat_tasks": _m("Task ka time", "टास्क का समय", "Task times"),
    "ncat_tasks_d": _m("Har task ke time par yaad", "हर टास्क के समय पर याद", "A reminder when each task is due"),
    "ncat_streak": _m("Streak", "स्ट्रीक", "Streak"),
    "ncat_streak_d": _m("Streak tootne se pehle alert", "स्ट्रीक टूटने से पहले अलर्ट", "An alert before your streak breaks"),
    "ncat_league": _m("League", "लीग", "League"),
    "ncat_league_d": _m(
        "Koi aage nikle, hafte ka result aur aakhri din",
        "कोई आगे निकले, हफ़्ते का नतीजा और आख़िरी दिन",
        "When someone passes you, weekly results and the last day",
    ),
    "ncat_duels": _m("Duels", "मुक़ाबले", "Duels"),
    "ncat_duels_d": _m("Naye challenge, jawab aur result", "नई चुनौती, जवाब और नतीजा", "New challenges, replies and results"),
    "ncat_chat": _m("Chat", "चैट", "Chat"),
    "ncat_chat_d": _m("Competitors ke naye messages", "कॉम्पिटिटर्स के नए मैसेज", "New messages from competitors"),
    "ncat_social": _m("Home feed", "होम फ़ीड", "Home feed"),
    "ncat_social_d": _m("Aapki post par Shaabaash aur review", "आपकी पोस्ट पर शाबाशी और समीक्षा", "Cheers and reviews on your posts"),
    "ncat_squad": _m("Squad", "स्क्वॉड", "Squad"),
    "ncat_squad_d": _m("Squad me kaun aaya ya gaya", "स्क्वॉड में कौन आया या गया", "Who joins or leaves your squad"),
    "ncat_challenges": _m("21 din ke challenges", "21 दिन के चैलेंज", "21-day challenges"),
    "ncat_challenges_d": _m("Roz ke check-in ki yaad", "रोज़ के चेक-इन की याद", "Daily check-in reminders"),
    "ncat_goals": _m("Mission aur journey", "मिशन और यात्रा", "Mission and journey"),
    "ncat_goals_d": _m(
        "Mission countdown aur journey ke naye padaav",
        "मिशन काउंटडाउन और यात्रा के नए पड़ाव",
        "Mission countdown and new journey stages",
    ),
    "ncat_rewards": _m("Inaam aur badges", "इनाम और बैज", "Rewards and badges"),
    "ncat_rewards_d": _m(
        "Badges, season trophy aur referral inaam",
        "बैज, सीज़न ट्रॉफ़ी और रेफ़रल इनाम",
        "Badges, season trophies and referral rewards",
    ),
    "ncat_announcements": _m("RoleUp ki khabar", "RoleUp की ख़बरें", "RoleUp news"),
    "ncat_announcements_d": _m("Team ki zaroori jaankari", "टीम की ज़रूरी जानकारी", "Important updates from the team"),
    # ---- API ke jawab ----
    "push_token_invalid": _m("Push token sahi nahi hai.", "पुश टोकन सही नहीं है।", "That push token isn't valid."),
    "push_test_sent": _m(
        "Test notification bhej diya. Kuch second me aana chahiye.",
        "टेस्ट नोटिफ़िकेशन भेज दिया। कुछ सेकंड में आना चाहिए।",
        "Test notification sent. It should arrive in a few seconds.",
    ),
    "push_test_no_device": _m(
        "Is phone ka push abhi register nahi hua. Notifications ki permission do aur app dobara kholo.",
        "इस फ़ोन का पुश अभी रजिस्टर नहीं हुआ। नोटिफ़िकेशन की अनुमति दें और ऐप फिर से खोलें।",
        "Push isn't registered on this phone yet. Allow notifications and reopen the app.",
    ),
    "push_test_wait": _m("Ek minute ruk kar dobara try karo.", "एक मिनट रुककर फिर कोशिश करें।", "Wait a minute and try again."),
    "push_skip_disabled": _m(
        "Server par push notifications abhi band hain.",
        "सर्वर पर पुश नोटिफ़िकेशन अभी बंद हैं।",
        "Push notifications are switched off on the server.",
    ),
}
