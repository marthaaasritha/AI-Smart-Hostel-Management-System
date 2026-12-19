"""Read-only, explainable local hostel copilot and educational prompting examples.

No external LLM is used, and free-form text is not executed as SQL or Python.

>>> detect_intent('How many beds are available?')
'available'
>>> detect_intent('Show urgent complaints')
'complaints'
"""
import re
import mess
import storage
import pandas as pd
from smart_engine import maintenance_score, simulate_arrivals, block_health

TOPICS = {
    'available': ['available','vacant','free beds','empty beds','bed availability'],
    'rooms': ['room','allocation','allocate','recommend'],
    'complaints': ['complaint','maintenance','broken','leak','urgent','electric','plumbing','wifi','wi-fi'],
    'fees': ['fee','payment','outstanding','dues','unpaid'],
    'students': ['student','resident','registered','unallocated'],
    'visitors': ['visitor','guest','check-in','check out'],
    'scenario': ['arriv','expected','what if','what-if','new admissions','additional','forecast'],
    'food': ['food','mess','meal','breakfast','lunch','dinner','token','serving time','dining'],
    'help': ['help','what can','features','commands','hello','hi'],
}

PROMPT_EXAMPLES = [
    ('Zero-shot', 'How many available beds are there?', 'Ask directly; the assistant uses intent rules and current database records.'),
    ('Few-shot', 'Show complaints that need immediate attention', 'Specify a pattern with examples and let the assistant apply its deterministic prioritization.'),
    ('Prompt chaining', 'If 80 new students arrive, how many more rooms will we need?', 'Break the request into intent → data → calculations → response.'),
]


def detect_intent(message):
    """Determine an intent using transparent keyword rules, no trained classifier.

    >>> detect_intent('Pending hostel fee balance')
    'fees'
    >>> detect_intent('What if 70 new students arrive?')
    'scenario'
    """
    text = str(message or '').lower().strip()
    if not text:
        return 'help'
    # Higher priority for composite planning questions than generic 'students' or 'rooms'.
    if any(t in text for t in TOPICS['scenario']) and any(t in text for t in ('arriv','what if','what-if','expected','forecast','additional','admissions')):
        return 'scenario'
    if 'student' in text and ('need room' in text or 'without a room' in text or 'unallocated' in text):
        return 'students'
    for key in ['food','complaints','fees','visitors','available','rooms','students','help']:
        if any(t in text for t in TOPICS[key]):
            return key
    return 'unknown'


def parse_arrivals(message):
    """Only one bounded quantity, never arbitrary expressions.

    >>> parse_arrivals('What if 80 students arrive?')
    80
    >>> parse_arrivals('Forecast') is None
    True
    """
    match = re.search(r'\b(\d{1,4})\b', str(message))
    if not match:
        return None
    count = int(match.group(1))
    return count if 0 <= count <= 1000 else None



def format_few_shot(intent, facts, direct_answer):
    """Format a grounded response using a fixed example-style template.

    This is an educational simulation; it does not call an LLM.
    """
    fields = {
        'rooms': [('Recommended Room', facts.get('room_id')),
                  ('Block', facts.get('block')),
                  ('Occupied Beds', facts.get('occupied')),
                  ('Total Beds', facts.get('capacity')),
                  ('Available Beds', facts.get('free')),
                  ('Recommendation Rule', 'Fill eligible partially occupied rooms first')],
        'students': [('Registered Students', facts.get('registered')),
                     ('Waiting for Room', facts.get('unassigned'))],
        'available': [('Ready-to-allocate Beds', facts.get('ready')),
                      ('Total Beds', facts.get('capacity')),
                      ('Occupied Beds', facts.get('occupied'))],
        'fees': [('Outstanding Demo Fees', facts.get('outstanding')),
                 ('Students with Dues', facts.get('borrowers'))],
        'complaints': [('Open Complaints', facts.get('open_complaints')),
                       ('Highest-priority Ticket', facts.get('leading_ticket'))],
        'visitors': [('Checked-in Visitors', facts.get('active_visitors'))],
        'scenario': [('Expected Arrivals', facts.get('arrivals')),
                     ('Available Beds', facts.get('allocatable')),
                     ('Shortage', facts.get('shortage')),
                     ('Additional 3-bed Rooms', facts.get('rooms_needed'))],
    }
    rows = [(key,value) for key,value in fields.get(intent,[]) if value is not None]
    if not rows:
        return '**Few-shot style — example-guided response template**\n\n' + direct_answer
    lines = ['**Few-shot style — structured report**',
             '*Demonstration pattern: Question → fields → interpretation.*',
             '']
    lines += [f'- **{key}:** {value}' for key,value in rows]
    lines += ['', f'**Interpretation:** {direct_answer}']
    return '\n'.join(lines)


def format_prompt_chain(intent, facts, direct_answer):
    """Show the explicit (not hidden LLM) calculation pipeline."""
    source = {
        'rooms': 'Read room IDs, blocks, capacities, occupancy and maintenance flags.',
        'students': 'Read student IDs and their current room assignments.',
        'available': 'Read room capacities, occupancy and maintenance flags.',
        'fees': 'Read billed and paid fee totals from students.',
        'complaints': 'Read unresolved complaint categories, descriptions and statuses.',
        'visitors': 'Read visitor check-in and check-out records.',
        'scenario': 'Read current allocatable beds and the arrival count.',
        'food': 'Read meal schedules and today’s issued/redeemed tokens.',
    }.get(intent, 'Inspect supported question patterns and relevant records.')
    calculation = {
        'rooms': f"Filter to available, non-maintenance rooms; sort by occupancy descending then block and ID. Selected: {facts.get('room_id','none')}.",
        'students': f"Count total registrations ({facts.get('registered',0)}) and unassigned ({facts.get('unassigned',0)}).",
        'available': f"Sum available beds outside maintenance rooms: {facts.get('ready',0)}.",
        'fees': f"Outstanding = billed minus paid: {facts.get('outstanding','not available')}.",
        'complaints': f"Keep unresolved tickets ({facts.get('open_complaints',0)}) and rank by advisory score.",
        'visitors': f"Count visitor records with no checkout: {facts.get('active_visitors',0)}.",
        'scenario': f"Expected arrivals {facts.get('arrivals','unknown')} vs ready beds {facts.get('allocatable','unknown')}; shortage {facts.get('shortage','unknown')}; rooms needed {facts.get('rooms_needed','unknown')}.",
        'food': 'Compare token issue and redemption counts with meal schedules.',
    }.get(intent, 'Match a supported intent, or produce a safe help response.')
    return ('**Prompt chaining — visible processing stages**\n\n'
            f'**Step 1 · Interpret:** Recognized intent: `{intent}`.\n\n'
            f'**Step 2 · Retrieve:** {source}\n\n'
            f'**Step 3 · Evaluate:** {calculation}\n\n'
            f'**Step 4 · Explain:** {direct_answer}')


def respond(message, rooms, students, complaints, visitors=None, mode='Zero-shot'):
    """Return (text, explanation trace) from current records. Read-only."""
    if visitors is None:
        visitors = pd.DataFrame()
    intent = detect_intent(message)
    facts = {}
    trace = [f'1. Intent detection: {intent} (keyword/rule-based, not an LLM).',
             '2. Retrieved current in-memory views of the SQLite records.']
    cap = int(rooms['capacity'].sum()) if not rooms.empty else 0
    occ = int(rooms['occupied'].sum()) if not rooms.empty else 0
    ready = int(rooms.loc[rooms['maintenance']==0, 'available'].sum()) if not rooms.empty else 0
    unassigned = int(students['room_id'].isna().sum()) if not students.empty else 0
    open_complaints = complaints[complaints['status'].isin(['Pending','In Progress'])] if not complaints.empty else complaints
    trace.append('3. Applied validation, counting, filtering or heuristic scoring without changing records.')
    if intent == 'food':
        lines=[]
        today=mess.now_local().date()
        registered=mess.tokens(storage.connect,today)
        for rec in mess.schedule(storage.connect):
            rows=[x for x in registered if x['meal']==rec['meal']]
            done=sum(x['status']=='Redeemed' for x in rows)
            lines.append(f"**{rec['meal']}**: {rec['start_time']}–{rec['end_time']} IST; portion: {rec['portion']}; {done}/{len(rows)} tokens redeemed today.")
        result='\n\n'.join(lines)+'\n\nOne token per registered student per meal/date; visit **Mess & Food Tokens** to issue or redeem. Staff must serve the posted standard portion.'
    elif intent == 'available':
        facts.update(ready=ready, capacity=cap, occupied=occ)
        result = f'**Beds available for new allocations: {ready}.** Total physical capacity: {cap}; currently occupied: {occ}. Beds in maintenance rooms are excluded from the ready-to-allocate count.'
    elif intent == 'rooms':
        options = rooms[(rooms['available'] > 0) & (rooms['maintenance'] == 0)].sort_values(['occupied','block','id'], ascending=[False,True,True]) if not rooms.empty else rooms
        if options.empty:
            result = 'No eligible room is available. Review maintenance flags or add more rooms under **Rooms & Allocation**.'
        else:
            x = options.iloc[0]
            facts.update(room_id=str(x['id']), block=str(x['block']), occupied=int(x['occupied']), capacity=int(x['capacity']), free=int(x['available']))
            result = f"**Suggested room: {x['id']}** (Block {x['block']}, {int(x['occupied'])}/{int(x['capacity'])} occupied). The rule prioritizes eligible partially occupied rooms, then block and room ID. Confirm allocations on **Rooms & Allocation**."
    elif intent == 'complaints':
        if open_complaints.empty:
            facts.update(open_complaints=0)
            result = 'There are **no currently open complaints** in the database.'
        else:
            scored = [(int(row['id']), maintenance_score(row['category'],row['description'],row['status'])) for _,row in open_complaints.iterrows()]
            scored.sort(key=lambda x: x[1]['score'], reverse=True)
            leading = scored[:3]
            facts.update(open_complaints=len(open_complaints), leading_ticket=f"#{leading[0][0]} ({leading[0][1]['priority']})" if leading else None)
            result = f"**{len(open_complaints)} open complaint(s).** Highest triage scores: " + '; '.join(f"#{cid}: {info['priority']} ({info['score']}/100)" for cid,info in leading) + '. Scores are advisory; check emergencies immediately.'
    elif intent == 'fees':
        due = float(students['fee_due'].sum()) if not students.empty else 0
        paid = float(students['fee_paid'].sum()) if not students.empty else 0
        borrowers = int(((students['fee_due'] - students['fee_paid']) > 0).sum()) if not students.empty else 0
        facts.update(outstanding=f'₹{max(0,due-paid):,.0f}', borrowers=borrowers)
        result = f'**Outstanding demo fees: ₹{max(0,due-paid):,.0f}** across {borrowers} student(s). Collected: ₹{paid:,.0f} of ₹{due:,.0f} billed. These are locally recorded demo values, not verified bank transactions.'
    elif intent == 'students':
        facts.update(registered=len(students), unassigned=unassigned)
        result = f'**Registered students: {len(students)}.** Students without a room: {unassigned}. Use **Students** to manage records and **Rooms & Allocation** to assign beds.'
    elif intent == 'visitors':
        active = int(visitors['checkout'].isna().sum()) if not visitors.empty else 0
        facts.update(active_visitors=active)
        result = f'**Currently checked-in visitors: {active}.** Total visitor records: {len(visitors)}. Use **Visitors** to check people in and out.'
    elif intent == 'scenario':
        arrivals = parse_arrivals(message)
        if arrivals is None:
            result = 'Give an arrival count, for example: **What if 80 new students arrive?** You can also explore the sliders in **Scenario Lab**.'
        else:
            simulation = simulate_arrivals(rooms, arrivals)
            facts.update(arrivals=arrivals, allocatable=simulation['allocatable_beds'], shortage=simulation['shortage'], rooms_needed=simulation['rooms_needed_3_beds'])
            result = (f"**Scenario: {arrivals} new students.** Available allocatable beds: {simulation['allocatable_beds']}. "
                      f"Accommodation shortage: **{simulation['shortage']}**. "
                      f"Additional 3-bed rooms needed: **{simulation['rooms_needed_3_beds']}**. "
                      'This is a deterministic what-if calculation, not a learned prediction.')
            trace.append(f'3a. Parsed arrivals={arrivals}; excluded maintenance-bed capacity.')
    elif intent == 'help':
        result = ('I can answer questions about **available beds, recommended rooms, students, complaints, pending fees, visitors, mess timings and food tokens**, and **what-if arrival scenarios**. '
                  'Try “How many beds are available?”, “Show urgent complaints”, or “What if 80 students arrive?”. '
                  'I cannot make changes or access information outside this local demo.')
    else:
        result = ('I could not confidently match that question to a supported hostel topic. '
                  'Try asking about **students, rooms, available beds, complaints, fees, visitors or new arrivals**. '
                  'No action was taken.')
    trace.append('4. Composed an explanation grounded in the current figures; no database changes.')
    if mode == 'Few-shot':
        result = format_few_shot(intent, facts, result)
        trace.insert(0, 'Mode: few-shot *style demonstration*. A fixed example-based template organizes the answer; no LLM is invoked.')
    elif mode == 'Prompt chaining':
        result = format_prompt_chain(intent, facts, result)
        trace.insert(0, 'Mode: visible, deterministic prompt-chain demonstration: interpret → retrieve → evaluate → explain.')
    elif mode != 'Zero-shot':
        trace.insert(0, 'Unknown mode: answered using the default direct format.')
    return result, trace
