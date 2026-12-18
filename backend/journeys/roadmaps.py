"""Curated 90-day outcomes. These are learning goals, not professional qualifications."""
PHASES = [('Foundation', 1, 15), ('Skill Development', 16, 30), ('Execution', 31, 60), ('Real-world Results', 61, 90)]
# Each tuple: skill, measurable milestone, safe practice action, existing planner pillar.
ROADMAPS = {
    'entrepreneur': [
        ('Business fundamentals', 'Document a customer problem and three assumptions.', 'Write one customer problem or business assumption', 'mind'),
        ('Customer research', 'Summarize findings from five voluntary customer conversations or research sources.', 'Review one customer need and record an insight', 'skill'),
        ('Execution', 'Create a simple prototype or service outline and document feedback.', 'Improve one small part of your prototype or service outline', 'skill'),
        ('Measurement', 'Compare your initial assumptions with feedback and write a next-step plan.', 'Review one business result and record a next step', 'discipline'),
    ],
    'topper': [
        ('Study discipline', 'Complete a baseline practice test and identify three weak topics.', 'Review one weak topic and write a short summary', 'discipline'),
        ('Subject knowledge', 'Complete a revision set and record scores by topic.', 'Solve a small set of practice questions', 'skill'),
        ('Exam technique', 'Complete a timed practice set and review mistakes.', 'Practice one timed question set', 'skill'),
        ('Learning outcomes', 'Compare a final practice test with the baseline and plan revision.', 'Review errors from your latest practice test', 'mind'),
    ],
    'cricketer': [
        ('Game knowledge', 'Record a baseline of a comfortable cricket skill and study basic rules.', 'Review a cricket rule or technique and take notes', 'mind'),
        ('Technique', 'Document feedback on one basic technique from safe practice or observation.', 'Review a cricket technique video and note one improvement', 'skill'),
        ('Game awareness', 'Record decisions from three practice or observed game situations.', 'Analyze one cricket game situation', 'skill'),
        ('Performance review', 'Compare technique notes with baseline and identify next steps.', 'Review your cricket practice notes', 'discipline'),
    ],
    'doctor': [
        ('Science literacy', 'Summarize three basic science concepts from reliable educational sources.', 'Review a basic science concept', 'mind'),
        ('Study skills', 'Create a study set and record practice quiz results.', 'Review a science study question', 'skill'),
        ('Communication', 'Explain an educational science concept in plain language.', 'Practice explaining a science concept clearly', 'skill'),
        ('Learning outcomes', 'Compare practice quiz results and identify topics to revisit.', 'Review science learning progress', 'discipline'),
    ],
    'fauji': [
        ('Discipline', 'Record a realistic daily routine and review consistency.', 'Review your routine and choose one practical improvement', 'discipline'),
        ('Teamwork', 'Describe three examples of constructive teamwork or communication.', 'Reflect on one constructive teamwork example', 'skill'),
        ('Planning', 'Complete a safe personal planning project and document progress.', 'Plan one achievable step in a personal project', 'skill'),
        ('Consistency', 'Review your routine records and choose a sustainable next goal.', 'Review your routine and write a next step', 'mind'),
    ],
    'movie-star': [
        ('Expression', 'Record a baseline reading or performance for private review.', 'Practice reading a short passage expressively', 'skill'),
        ('Performance skills', 'Document feedback on voice, expression or storytelling.', 'Practice a short storytelling exercise', 'skill'),
        ('Creative execution', 'Produce a short original performance or scene.', 'Work on one short original scene', 'skill'),
        ('Portfolio', 'Compare your final performance with the baseline and write improvements.', 'Review your performance notes', 'mind'),
    ],
    # Sarkari Naukri role models
    'ias-officer': [
        ('GS foundation', 'Complete NCERT basics for two GS subjects and list three weak areas.', 'Read one NCERT topic and write a short summary', 'mind'),
        ('Answer writing', 'Write ten practice answers and review them against key points.', 'Write one practice answer and check its structure', 'skill'),
        ('Test practice', 'Complete two full-length practice tests and analyse your mistakes.', 'Solve a small set of practice MCQs', 'skill'),
        ('Revision and review', 'Compare your latest test score with your first one and plan the next revision cycle.', 'Review your mistakes and plan revision', 'discipline'),
    ],
    'bank-po': [
        ('Basics and speed', 'Record baseline times for 20 simplification questions and one puzzle set.', 'Practise a short timed quant set', 'skill'),
        ('Sectional practice', 'Complete five sectional tests and track accuracy by section.', 'Take a short sectional practice test', 'skill'),
        ('Full mocks', 'Complete four full-length mocks and keep an error notebook.', 'Review one mock and note your mistakes', 'mind'),
        ('Score review', 'Compare your latest mock scores with your baseline and set targets.', 'Review your progress and set the next target', 'discipline'),
    ],
    'ssc-officer': [
        ('Syllabus mapping', 'List the full syllabus and mark your strong and weak topics.', 'Review one syllabus topic and mark your level', 'discipline'),
        ('Topic practice', 'Finish one maths and one GK topic each week and record quiz scores.', 'Practise one maths or GK topic', 'skill'),
        ('Previous year papers', 'Solve five previous year papers with timers and analyse them.', 'Solve part of a previous year paper', 'skill'),
        ('Final revision', 'Compare paper scores over time and plan the final revision.', 'Revise your weakest topic', 'mind'),
    ],
    'railway-officer': [
        ('Basics', 'Record baseline scores in maths, reasoning and general science.', 'Practise one basic maths or reasoning topic', 'mind'),
        ('Practice routine', 'Follow a daily study timetable for two weeks and record completion.', 'Complete one timed practice set', 'discipline'),
        ('CBT practice', 'Complete five previous year CBT papers and analyse your mistakes.', 'Solve part of a previous year CBT paper', 'skill'),
        ('Fitness and review', 'Compare test scores and a comfortable running time with your baseline.', 'Review your test and fitness notes', 'body'),
    ],
    'police-officer': [
        ('Fitness base', 'Record a comfortable running time and baseline strength, safely.', 'Do a gentle run or walk and note how it felt', 'body'),
        ('Written basics', 'Study GK, reasoning and basic law topics and record quiz scores.', 'Study one GK or law topic', 'mind'),
        ('Test practice', 'Complete five previous year papers and analyse your mistakes.', 'Solve part of a previous year paper', 'skill'),
        ('Readiness review', 'Compare fitness notes and test scores with your baseline and plan next steps.', 'Review your progress and plan the next step', 'discipline'),
    ],
    'govt-teacher': [
        ('Pedagogy basics', 'Summarise the main child development theories in your own words.', 'Read one pedagogy topic and summarise it', 'mind'),
        ('Subject mastery', 'Revise your subject syllabus and record quiz scores by chapter.', 'Revise one chapter of your subject', 'skill'),
        ('Teaching practice', 'Explain five topics aloud or to a learner and note the feedback.', 'Practise explaining one topic aloud', 'skill'),
        ('Exam readiness', 'Complete three previous year papers and compare your scores.', 'Review a previous year paper and your mistakes', 'discipline'),
    ],
    'default': [
        ('Self-awareness', 'Write a specific goal and a baseline measure.', 'Write one observation about your current goal', 'mind'),
        ('Consistency', 'Document a repeatable practice routine and its results.', 'Practice one small step toward your goal', 'discipline'),
        ('Application', 'Complete one small project related to your goal.', 'Work on one manageable step of your project', 'skill'),
        ('Reflection', 'Compare your results with your baseline and plan next steps.', 'Review your goal progress and write a next step', 'mind'),
    ],
}


def make_stages(persona, objectives=None):
    entries = ROADMAPS.get(persona.slug, ROADMAPS['default'])
    return [dict(index=i, title=title, start=start, end=end, skill=title if objectives else skill,
                 objective=objectives[i] if objectives else objective,
                 action='Review one safe, achievable step toward your current program goal' if objectives else action,
                 pillar='discipline' if objectives else pillar)
            for i, ((title, start, end), (skill, objective, action, pillar)) in enumerate(zip(PHASES, entries))]
