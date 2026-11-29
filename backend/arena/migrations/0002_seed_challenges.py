from django.db import migrations

CHALLENGES = [
    ("early-riser", "🌅", {
        "en": {"title": "21-day early riser", "description": "Wake up by 6:30 AM every day for 21 days.", "task": "Wake up by 6:30 AM"},
        "hinglish": {"title": "21 din early riser", "description": "21 din tak roz subah 6:30 tak utho.", "task": "Subah 6:30 tak utho"},
        "hi": {"title": "21 दिन जल्दी उठें", "description": "21 दिन तक रोज़ सुबह 6:30 तक उठें।", "task": "सुबह 6:30 तक उठें"},
    }),
    ("study-30", "📚", {
        "en": {"title": "21 days of 30-minute study", "description": "Study with full focus for at least 30 minutes a day.", "task": "30 minutes of focused study"},
        "hinglish": {"title": "21 din, roz 30 min padhai", "description": "Roz kam se kam 30 minute poore focus se padho.", "task": "30 minute focused padhai"},
        "hi": {"title": "21 दिन, रोज़ 30 मिनट पढ़ाई", "description": "रोज़ कम से कम 30 मिनट पूरे फ़ोकस से पढ़ें।", "task": "30 मिनट फ़ोकस के साथ पढ़ाई"},
    }),
    ("steps-5000", "🚶", {
        "en": {"title": "21 days, 5,000 steps", "description": "Walk at least 5,000 steps every day.", "task": "Walk 5,000 steps"},
        "hinglish": {"title": "21 din, 5000 kadam", "description": "Roz kam se kam 5000 kadam chalo.", "task": "5000 kadam chalo"},
        "hi": {"title": "21 दिन, 5000 क़दम", "description": "रोज़ कम से कम 5000 क़दम चलें।", "task": "5000 क़दम चलें"},
    }),
    ("no-junk", "🥗", {
        "en": {"title": "21 days without junk food", "description": "Skip packaged junk food and sugary drinks, and eat home-cooked meals.", "task": "No junk food today"},
        "hinglish": {"title": "21 din bina junk food", "description": "Packet wala junk food aur meethe drinks chhodo, ghar ka khana khao.", "task": "Aaj junk food nahi"},
        "hi": {"title": "21 दिन बिना जंक फ़ूड", "description": "पैकेट वाला जंक फ़ूड और मीठे ड्रिंक्स छोड़ें, घर का खाना खाएँ।", "task": "आज जंक फ़ूड नहीं"},
    }),
    ("phone-free-hour", "📵", {
        "en": {"title": "21 days, one phone-free hour", "description": "Spend one hour every day with your phone away.", "task": "One hour without the phone"},
        "hinglish": {"title": "21 din, 1 ghanta bina phone", "description": "Roz ek ghanta phone door rakho.", "task": "1 ghanta bina phone"},
        "hi": {"title": "21 दिन, 1 घंटा बिना फ़ोन", "description": "रोज़ एक घंटा फ़ोन दूर रखें।", "task": "1 घंटा बिना फ़ोन"},
    }),
]


def seed(apps, schema_editor):
    Challenge = apps.get_model("arena", "Challenge")
    for order, (slug, emoji, texts) in enumerate(CHALLENGES):
        Challenge.objects.update_or_create(slug=slug, defaults={"emoji": emoji, "texts": texts, "order": order, "days": 21})


class Migration(migrations.Migration):
    dependencies = [("arena", "0001_initial")]

    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
