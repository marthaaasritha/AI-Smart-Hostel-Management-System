"""Interactive Smart Hostel demonstration: run with streamlit run dashboard.py."""
import sqlite3
import pandas as pd
import streamlit as st
import storage
import smart_engine as smart
import hostel_copilot as copilot
import mess
import theme_settings as themes
from datetime import date, time

st.set_page_config(page_title='SR University | Smart Hostel', page_icon='🏫', layout='wide', initial_sidebar_state='collapsed')
if 'theme_preset' not in st.session_state:
    st.session_state['theme_preset'] = themes.load_theme_name()
if 'active_theme' not in st.session_state:
    st.session_state['active_theme'] = themes.load_theme_name()

st.markdown("""<style>
:root { --navy:#0b1631; --teal:#0b7775; }
.block-container {padding-top:1.1rem;max-width:1450px}
h1,h2,h3 {letter-spacing:-.02em}
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"],
[data-testid="stToolbar"], [data-testid="stDeployButton"],
[data-testid="stMainMenu"], [data-testid="stAppDeployButton"], #MainMenu, footer {display:none!important}
[data-testid="stHeader"] {background:transparent!important;height:0!important;min-height:0!important}
.block-container {padding-top:1.1rem!important}
[data-testid="stHorizontalBlock"] {align-items:stretch}
/* University-style navigation driven by Streamlit session state: never opens a new tab. */
.st-key-university_nav {background:#244881;border-radius:10px 10px 0 0;padding:15px 20px 12px;}
.st-key-university_nav [data-testid="stMarkdownContainer"] p {margin-bottom:0}
.st-key-university_nav .sru-logo-mark {color:#fff;font-size:2.1rem;font-weight:900;letter-spacing:-.08em;line-height:1}
.st-key-university_nav .sru-logo-name {color:#fff;font-size:.98rem;font-weight:800;letter-spacing:.06em;padding-left:8px}
.st-key-university_nav [data-testid="stPopover"] button {
  background:transparent!important;color:#fff!important;border:0!important;border-radius:7px!important;
  box-shadow:none!important;min-height:44px;padding:9px 8px!important;font-size:.92rem!important;font-weight:600!important;
}
.st-key-university_nav [data-testid="stPopover"] button:hover,
.st-key-university_nav [data-testid="stPopover"] button:focus-visible {background:rgba(255,255,255,.16)!important}
.st-key-university_nav [data-testid="stPopover"] button p {color:#fff!important}
.st-key-university_nav [data-testid="stPopover"] button svg {color:#fff!important}
.sru-subtitle {font-size:.9rem;color:#536d90;margin:10px 0 18px;}

[data-testid="stMetric"] {background:linear-gradient(130deg,#eaf5ff,#f1fffd);border:1px solid #c6e2e8;border-radius:18px;padding:18px;box-shadow:0 4px 20px rgba(12,56,92,.04)}
[data-testid="stMetricLabel"],[data-testid="stMetricValue"],[data-testid="stMetricDelta"] {color:#102b45!important}
.hero {background:linear-gradient(115deg,#0a2544,#075b6b);color:white;border-radius:20px;padding:24px 30px;margin-bottom:16px}
.hero h1{color:white!important;margin:0;font-size:2.05rem}
.hero p{color:#d9f1f3;margin:8px 0 0}
.section-note{color:#64748b;font-size:.9rem}
</style>""",unsafe_allow_html=True)
# One of five fixed themes is applied throughout the dashboard.
theme = themes.PRESETS[st.session_state['active_theme']]
nav_ink = themes.contrasting_text(theme['nav'])
card_ink = themes.contrasting_text(theme['cards'])
page_border = '#344560' if theme['mode'] == 'Dark' else '#D6E3F0'
secondary_ink = '#B3C6E0' if theme['mode'] == 'Dark' else '#506984'
st.markdown("""<style>
:root { --theme-nav: NAV; --theme-accent: ACCENT; --theme-bg: BG; --theme-card: CARD; --theme-text: TEXT; --theme-nav-ink: NAV_INK; --theme-card-ink: CARD_INK; --theme-border: BORDER; --theme-muted: MUTED; }
[data-testid="stAppViewContainer"], [data-testid="stAppViewContainer"] > .main, .stApp, .block-container {background:var(--theme-bg)!important;color:var(--theme-text)!important}
[data-testid="stMarkdownContainer"] h1, [data-testid="stMarkdownContainer"] h2, [data-testid="stMarkdownContainer"] h3,
[data-testid="stMarkdownContainer"] h4, [data-testid="stMarkdownContainer"] p {color:var(--theme-text)}
.st-key-university_nav {background:var(--theme-nav)!important;border:1px solid var(--theme-nav)!important}
.st-key-university_nav .sru-logo-mark, .st-key-university_nav .sru-logo-name,
.st-key-university_nav [data-testid="stPopover"] button,
.st-key-university_nav [data-testid="stPopover"] button p,
.st-key-university_nav [data-testid="stPopover"] button svg {color:var(--theme-nav-ink)!important}
.st-key-university_nav [data-testid="stPopover"] button:hover {background:rgba(128,128,128,.2)!important}
[data-testid="stMetric"] {background:var(--theme-card)!important;border:1px solid var(--theme-border)!important}
[data-testid="stMetric"] *, [data-testid="stMetricLabel"], [data-testid="stMetricValue"] {color:var(--theme-card-ink)!important}
.hero {background:linear-gradient(115deg,var(--theme-nav),var(--theme-accent))!important}
.hero h1,.hero p {color:var(--theme-nav-ink)!important}
.sru-subtitle,.section-note {color:var(--theme-muted)!important}
div[data-testid="stButton"] > button[kind="primary"],div[data-testid="stFormSubmitButton"] > button[kind="primary"] {background:var(--theme-accent)!important;border-color:var(--theme-accent)!important;color:white!important}
.st-key-theme_panel {border-top:1px solid rgba(255,255,255,.22)}
</style>""".replace('NAV_INK',nav_ink).replace('CARD_INK',card_ink).replace('ACCENT',theme['accent']).replace('BORDER',page_border).replace('MUTED',secondary_ink).replace('CARD',theme['cards']).replace('TEXT',theme['text']).replace('NAV',theme['nav']).replace('BG',theme['background']),unsafe_allow_html=True)
storage.initialize()
mess.init(storage.connect)

NAV_GROUPS = {
    'Dashboard': ['Smart Command Center', 'Overview'],
    'Hostel Operations': ['Students', 'Rooms & Allocation', 'Complaints', 'Fee Management', 'Visitors'],
    'Mess Services': ['🍽️ Mess & Food Tokens'],
    'Smart Tools': ['🤖 Hostel Copilot', 'AI Insights', 'Scenario Lab'],
    'Reports & Learning': ['Reports', '🧪 AI Coding Lab'],
}
PAGE_GROUP = {item: group for group, items in NAV_GROUPS.items() for item in items}
# Keep navigation inside this Streamlit session, rather than using HTML href links.
if 'current_page' not in st.session_state:
    st.session_state['current_page'] = 'Smart Command Center'
if 'pending_nav' in st.session_state:
    st.session_state['current_page'] = st.session_state.pop('pending_nav')
page = st.session_state['current_page']
if page not in PAGE_GROUP:
    page = 'Smart Command Center'
    st.session_state['current_page'] = page

with st.container(key='university_nav'):
    st.markdown('<div style="display:flex;align-items:center;gap:12px;">'
                '<span class="sru-logo-mark">sru</span>'
                '<span class="sru-logo-name">SR UNIVERSITY</span></div>',
                unsafe_allow_html=True)
    cols = st.columns([1, 1.5, 1.1, 1.1, 1.55, 0.95], gap='small')
    for column, (group, destinations) in zip(cols, NAV_GROUPS.items()):
        with column:
            # A native Streamlit popover is shown in-place instead of launching a browser tab.
            with st.popover(group.upper(), use_container_width=True):
                for destination in destinations:
                    label = ('✓ ' if page == destination else '') + destination
                    if st.button(label, key='nav_' + destination, width='stretch'):
                        st.session_state['current_page'] = destination
                        st.rerun()
    with cols[-1]:
        with st.popover('🎨 THEME', use_container_width=True):
            selected_theme = st.selectbox('Select dashboard theme', list(themes.PRESETS), key='theme_preset')
            st.caption('Five carefully selected themes. Your choice is saved automatically.')
            if st.button('Apply theme', key='save_theme', width='stretch'):
                themes.save_theme(selected_theme)
                st.session_state['active_theme'] = selected_theme
                st.rerun()
            if st.button('Use SR University Blue', key='reset_theme', width='stretch'):
                st.session_state['theme_preset'] = themes.DEFAULT_NAME
                themes.save_theme(themes.DEFAULT_NAME)
                st.session_state['active_theme'] = themes.DEFAULT_NAME
                st.rerun()
st.markdown('<div class="sru-subtitle">Hostel Management & Intelligent Operations</div>', unsafe_allow_html=True)


def df(query,args=()):
    return pd.DataFrame(storage.read(query,args))


def students():
    return df('SELECT * FROM students ORDER BY id')


def rooms():
    return df('''SELECT r.id,r.block,r.capacity,r.maintenance,COUNT(s.id) AS occupied,
      (r.capacity-COUNT(s.id)) AS available FROM rooms r LEFT JOIN students s ON s.room_id=r.id
      GROUP BY r.id ORDER BY r.id''')


def error_or_success(fn, *args):
    try:
        result = fn(*args)
        st.success('Saved successfully.')
        return result
    except (ValueError,sqlite3.IntegrityError) as exc:
        st.error(str(exc))
        return None


r = rooms()
s = students()
occupied = int(r['occupied'].sum())
capacity = int(r['capacity'].sum())
vacant_rooms = int((r['occupied'] == 0).sum())
pending = storage.read("SELECT COUNT(*) AS n FROM complaints WHERE status IN ('Pending','In Progress')")[0]['n']

complaints_all = df('SELECT * FROM complaints ORDER BY id DESC')
visitors_all = df('SELECT * FROM visitors ORDER BY id DESC')
health = smart.block_health(r)
summary = smart.occupancy_summary(r)
alerts = smart.smart_alerts(r, s, complaints_all)

if page == '🤖 Hostel Copilot':
    st.markdown('<div class="hero"><h1>🤖 Hostel Copilot · Live Chat</h1><p>Ask questions about hostel records, get explainable suggestions, and explore the scenario simulator.</p></div>', unsafe_allow_html=True)
    st.caption('Local assistant · Answers questions from hostel records · Read-only')
    mode = st.selectbox('Prompting mode', ['Zero-shot', 'Few-shot', 'Prompt chaining'], key='chat_mode',
        help='Educational modes show transparent response strategies; they are not real LLM prompting.')
    examples = ['How many beds are available?', 'Recommend a room', 'Show urgent complaints',
                'How many students need rooms?', 'How much fee is pending?', 'How many visitors are inside?',
                'What if 80 new students arrive?', 'What are the meal timings and food tokens?']
    choice = st.selectbox('Quick question (optional)', ['Choose an example...']+examples)
    if st.button('Ask selected question', disabled=choice=='Choose an example...'):
        st.session_state.setdefault('copilot_history',[]).append({'role':'user','content':choice})
        answer, steps = copilot.respond(choice,r,s,complaints_all,visitors_all,mode)
        st.session_state['copilot_history'].append({'role':'assistant','content':answer,'steps':steps})
    for message in st.session_state.get('copilot_history',[]):
        with st.chat_message(message['role']):
            st.markdown(message['content'])
            if 'steps' in message:
                with st.expander('🔎 How the answer was generated (prompt-chain trace)'):
                    for step in message['steps']:
                        st.write(step)
    user_question = st.chat_input('Ask about rooms, fees, complaints, mess timings, food tokens, or arrivals...')
    if user_question:
        st.session_state.setdefault('copilot_history',[]).append({'role':'user','content':user_question})
        answer, steps = copilot.respond(user_question,r,s,complaints_all,visitors_all,mode)
        st.session_state['copilot_history'].append({'role':'assistant','content':answer,'steps':steps})
        st.rerun()
    if st.button('🧹 Clear chat history'):
        st.session_state['copilot_history']=[]
        st.rerun()

elif page == '🧪 AI Coding Lab':
    st.title('🧪 AI-Assisted Coding & Prompt Engineering Lab')
    tabs=st.tabs(['Zero-shot vs Few-shot','Prompt Chaining','Testing & Validation'])
    with tabs[0]:
        st.subheader('Prompt Engineering Patterns')
        st.markdown('**Zero-shot:** ask a clear question without examples. **Few-shot:** provide a couple of examples showing the desired response style. In this project, both are educational templates; answers are produced by local rules.')
        zero='How many beds are available? Answer in one sentence and state how you calculated it.'
        few='Example 1: Q: 5 beds free? A: 5 ready-to-allocate beds. Example 2: Q: 2 pending tickets? A: 2 unresolved tickets. Now report hostel bed availability with the same concise format.'
        st.code(zero,language='text')
        st.code(few,language='text')
        student_prompt=st.text_area('Try a hostel question', value='How many beds are available?',key='lab_prompt')
        if st.button('Run prompt against local data',key='lab_run'):
            lab_mode=st.radio('Demonstration style',['Zero-shot','Few-shot'],horizontal=True,key='lab_mode')
            answer, trace = copilot.respond(student_prompt,r,s,complaints_all,visitors_all,lab_mode)
            st.markdown(answer)
            with st.expander('Explanation'):
                for step in trace: st.write(step)
    with tabs[1]:
        st.subheader('Prompt Chaining: Decomposing an AI-Assisted Task')
        st.write('Instead of relying on one opaque response, the chatbot follows four explicit stages:')
        st.markdown('**1. Interpret intent → 2. Read SQLite data → 3. Compute with validated rules → 4. Explain a human-reviewable recommendation.**')
        query=st.text_input('Scenario question',value='What if 100 new students arrive?',key='chain_query')
        if st.button('Run full reasoning trace',key='chain_run'):
            answer,trace=copilot.respond(query,r,s,complaints_all,visitors_all,'Prompt chaining')
            st.markdown(answer)
            for step in trace: st.write(step)
        st.caption('This is a deterministic processing pipeline, not a claim of exposing an LLM’s private reasoning.')
    with tabs[2]:
        st.subheader('Quality assurance: Unit tests, Doctest & Pytest')
        st.write('The project includes automated tests for intent detection, scenario parsing, chat answers, and existing occupancy analytics.')
        st.code('python -m pytest -q\npython -m pytest --doctest-modules hostel_copilot.py -q',language='powershell')
        st.markdown('**Boundary tests:** reject invalid room allocations; count maintenance rooms correctly; handle empty records; keep AI chat read-only.')
        st.warning('Test execution should be verified in VS Code before claiming all tests pass in your project viva.')

elif page == 'Smart Command Center':
    st.markdown('<div class="hero"><h1>Smart Hostel · Command Center</h1><p>Rooms, residents, dining, service requests, and priority actions in one place.</p></div>', unsafe_allow_html=True)
    kpis = st.columns(4)
    kpis[0].metric('Bed utilization', f"{summary['rate']:.1f}%", f"{summary['occupied']}/{summary['capacity']} beds")
    kpis[1].metric('Ready-to-allocate beds', int((r.loc[r['maintenance']==0,'available']).sum()) if not r.empty else 0)
    kpis[2].metric('Students waiting for a room', int(s['room_id'].isna().sum()))
    kpis[3].metric('Open service tickets', int(pending))
    today_toks=mess.tokens(storage.connect,mess.now_local().date())
    st.caption(f"Today’s meals: {len(today_toks)} tokens issued · {sum(t['status']=='Redeemed' for t in today_toks)} served")
    st.divider()
    a,b = st.columns([1.65,1])
    with a:
        st.subheader('🏢 Block Capacity Intelligence')
        if health.empty:
            st.info('No hostel rooms yet.')
        else:
            ch = health.set_index('block')[['occupied','available']]
            st.bar_chart(ch, horizontal=True, stack=True, x_label='Beds')
            st.dataframe(health.rename(columns={'utilization':'utilization %'}),hide_index=True,width='stretch')
    with b:
        st.subheader('🚨 Priority Action Queue')
        for item in alerts[:6]:
            badge = '🔴' if item['severity']=='High' else '🟠' if item['severity']=='Medium' else '🔵'
            with st.container(border=True):
                st.markdown(f"**{badge} {item['title']}**")
                st.caption(item['detail'])
                st.caption('Action: '+item['action'])
    c,d = st.columns(2)
    with c:
        st.subheader('💳 Fee Pulse')
        paid = float(s['fee_paid'].sum()) if not s.empty else 0
        billed = float(s['fee_due'].sum()) if not s.empty else 0
        st.progress(min(1.0,paid/billed) if billed else 0,text=f"₹{paid:,.0f} paid / ₹{billed:,.0f} billed")
        st.caption(f"Pending fees: ₹{max(0,billed-paid):,.0f}")
    with d:
        st.subheader('🧰 Ticket Triage')
        open_df = complaints_all[complaints_all['status'].isin(['Pending','In Progress'])]
        if open_df.empty:
            st.success('No unresolved maintenance requests in the demo database.')
        else:
            triage = open_df.copy()
            triage['smart_score'] = triage.apply(lambda x: smart.maintenance_score(x['category'], x['description'], x['status'])['score'],axis=1)
            triage['suggested_priority'] = triage.apply(lambda x: smart.maintenance_score(x['category'], x['description'], x['status'])['priority'],axis=1)
            st.dataframe(triage[['id','category','status','smart_score','suggested_priority']].sort_values('smart_score',ascending=False),hide_index=True,width='stretch')


elif page == 'Scenario Lab':
    st.title('🔮 What-if Scenario Lab')
    a,b = st.columns(2)
    new_students = a.slider('Expected new student arrivals', 0, 500, 60, 5)
    added_rooms = b.slider('Proposed new 3-bed rooms', 0, 150, 0, 1)
    result = smart.simulate_arrivals(r, new_students, added_rooms*3)
    x,y,z = st.columns(3)
    x.metric('Beds available for new arrivals', result['allocatable_beds'])
    y.metric('Projected bed utilization', f"{result['projected_rate']}%")
    z.metric('Unaccommodated arrivals', result['shortage'])
    if result['shortage']:
        st.error(f"Capacity gap: {result['shortage']} arrivals. At least {result['rooms_needed_3_beds']} more 3-bed rooms required under these assumptions.")
    else:
        st.success('The simulated room capacity can accommodate all expected arrivals.')
    st.caption(result['note'])
    st.subheader('Compare scenarios')
    comparison=[]
    for count in [0,25,50,100,150,200]:
        snap=smart.simulate_arrivals(r,count,added_rooms*3)
        comparison.append({'new arrivals':str(count),'shortage':snap['shortage'],'projected utilization (%)':snap['projected_rate']})
    st.dataframe(pd.DataFrame(comparison),hide_index=True,width='stretch')
    st.warning('Scenario results are illustrative capacity arithmetic, not statistical forecasts. They do not create new rooms or allocations.')

elif page == 'Reports':
    st.title('📥 Reports & Data Export')
    exports={'Rooms & Occupancy':r,'Students & Fees':s,'Maintenance Complaints':complaints_all,
             'Block Analytics':health,'Visitors':df('SELECT * FROM visitors ORDER BY id DESC')}
    report_name=st.selectbox('Choose report',list(exports))
    selected=exports[report_name]
    st.dataframe(selected,hide_index=True,width='stretch')
    st.download_button('Download CSV',selected.to_csv(index=False).encode('utf-8-sig'),file_name=report_name.lower().replace(' ','_').replace('&','and')+'.csv',mime='text/csv')

if page == 'Overview':
    st.title('Smart Hostel Management Dashboard')
    cols = st.columns(5)
    for col, title, value in zip(cols, ['Students','Rooms','Occupied Beds','Available Beds','Open Complaints'],
                                 [len(s),len(r),occupied,capacity-occupied,pending]):
        col.metric(title,value)
    st.metric('Vacant Rooms (no occupants)',vacant_rooms)
    left, middle, right = st.columns(3)
    with left:
        st.subheader('Occupancy by Block')
        block = r.groupby('block')[['occupied','capacity']].sum()
        st.bar_chart((100*block['occupied']/block['capacity']).rename('Occupancy %'), y_label='Percent')
    with middle:
        st.subheader('Fee Collection')
        paid = float(s['fee_paid'].sum())
        due = float(s['fee_due'].sum())
        st.metric('Collected',f'₹{paid:,.0f}',f'{100*paid/due:.1f}% of billed' if due else 'No bills')
        st.bar_chart(pd.DataFrame({'Amount (₹)':[paid,max(0,due-paid)]},index=['Paid','Outstanding']))
    with right:
        st.subheader('Rooms by Occupants')
        st.bar_chart(r['occupied'].value_counts().sort_index().rename('Rooms'))
    st.subheader('Recent Complaints')
    st.dataframe(df('SELECT id,student_id,category,priority,status,created_at FROM complaints ORDER BY id DESC LIMIT 8'),
                 hide_index=True,width='stretch')

elif page == '🍽️ Mess & Food Tokens':
    st.title('🍽️ Smart Mess & Fair-Serving Tokens')
    st.info('Fair serving policy: Each valid token authorizes ONE posted standard meal portion. '
            'This is a software eligibility control, not a physical food weighing system. '
            'Dining staff must follow the portion policy and accommodate approved dietary needs.')
    tab1, tab2, tab3, tab4 = st.tabs(['🕒 Timings & Menu','🎟️ Issue Tokens','✅ Serve Food / Validate','📊 Serving Analytics'])

    with tab1:
        st.subheader('Today’s Mess Timings (IST)')
        settings = mess.schedule(storage.connect)
        for item in settings:
            with st.container(border=True):
                x,y,z=st.columns([1,1.3,1.4])
                x.markdown(f"**{item['meal']}**")
                x.write(f"🕒 {item['start_time']} – {item['end_time']}")
                y.write(f"**Menu:** {item['menu']}")
                z.write(f"**Equal standard portion:** {item['portion']}")
                z.caption(f"Maximum daily tokens: {item['token_limit']}")
        with st.expander('⚙️ Admin: Edit meal timings, menu and portion sizes'):
            st.warning('Prototype admin settings: no authentication yet. Restrict this page before deploying with real students.')
            with st.form('update_meal_schedule'):
                chosen_meal = st.selectbox('Meal',mess.MEALS,key='edit_meal')
                current = next(row for row in settings if row['meal']==chosen_meal)
                a,b=st.columns(2)
                start=a.time_input('Serving starts',value=time.fromisoformat(current['start_time']),key=f"start_{chosen_meal}")
                end=b.time_input('Serving ends',value=time.fromisoformat(current['end_time']),key=f"end_{chosen_meal}")
                menu=st.text_input('Menu',value=current['menu'],key=f"menu_{chosen_meal}")
                portion=st.text_input('Standard portion per token',value=current['portion'],key=f"portion_{chosen_meal}")
                limit=st.number_input('Maximum tokens for this meal/day',min_value=1,max_value=100000,value=int(current['token_limit']),key=f"limit_{chosen_meal}")
                if st.form_submit_button('Save Meal Settings'):
                    try:
                        mess.change_schedule(storage.connect,chosen_meal,start.strftime('%H:%M'),end.strftime('%H:%M'),menu,portion,limit)
                        st.success('Meal schedule updated.')
                        st.rerun()
                    except ValueError as exc:
                        st.error(str(exc))

    with tab2:
        st.subheader('Issue one token per student per meal')
        st.caption('For a given date and meal, a student can receive only ONE token. Re-running bulk issue does not duplicate tokens.')
        meal_day=st.date_input('Serving date (IST)',value=mess.now_local().date(),key='meal_issue_date')
        chosen=st.selectbox('Meal type',mess.MEALS,key='meal_issue_type')
        ids=s['id'].tolist() if not s.empty else []
        left,right=st.columns(2)
        with left:
            st.markdown('**Individual Token**')
            if ids:
                sid=st.selectbox('Select registered student',ids,key='token_student')
                if st.button('🎟️ Generate Student Token',key='issue_individual'):
                    try:
                        code=mess.issue_one(storage.connect,sid,meal_day,chosen)
                        st.success(f'Generated {chosen} token for {sid}: {code}')
                        st.code(code)
                    except (ValueError,sqlite3.IntegrityError) as exc:
                        st.error(str(exc))
            else:
                st.warning('Register students first.')
        with right:
            st.markdown('**Bulk Issue (all registered students)**')
            st.write(f'{len(ids)} registered student(s)')
            st.caption('Issue tokens only up to the configured per-meal limit. Existing tokens are skipped.')
            confirm=st.checkbox('I confirm issuing meal tokens to registered students',key='confirm_bulk_tokens')
            if st.button('🎟️ Issue Tokens in Bulk',disabled=not confirm or not ids):
                try:
                    result=mess.issue_bulk(storage.connect,meal_day,chosen)
                    st.success(f"New tokens: {result['issued']}; already held: {result['already_had']}; no capacity: {result['no_capacity']}")
                    st.rerun()
                except (ValueError,sqlite3.IntegrityError) as exc:
                    st.error(str(exc))
        issued_data=mess.tokens(storage.connect,meal_day,chosen)
        st.subheader('Tokens for Selected Meal')
        if issued_data:
            st.dataframe(pd.DataFrame(issued_data),hide_index=True,width='stretch')
            st.download_button('⬇️ Download Token Register (CSV)',pd.DataFrame(issued_data).to_csv(index=False).encode('utf-8'),
                               file_name=f"meal_tokens_{meal_day}_{chosen.lower()}.csv",mime='text/csv')
            st.caption('Token codes are for demo use. For production, restrict code visibility and protect student information.')
        else:
            st.info('No tokens issued for this date and meal yet.')

    with tab3:
        st.subheader('Validate Token at the Mess Counter')
        st.write('Enter the student’s token and confirm student identity. Only one standard portion is authorized per token.')
        selected_date=st.date_input('Check tokens for date',value=mess.now_local().date(),key='meal_redeem_date')
        available_tokens=mess.tokens(storage.connect,selected_date)
        active_tokens=[tok for tok in available_tokens if tok['status']=='Issued']
        if active_tokens:
            with st.form('redeem_meal_token'):
                option={f"{t['student_id']} · {t['meal']} · {t['code']}":t['code'] for t in active_tokens}
                token_label=st.selectbox('Valid, unredeemed token',list(option))
                override=st.checkbox('Demo override: allow redemption outside the scheduled serving time (testing only)')
                serve=st.form_submit_button('✅ Mark One Standard Meal Served',type='primary')
            if serve:
                try:
                    meal_name=mess.redeem(storage.connect,option[token_label],demo_override=override)
                    st.success(f'{meal_name} served successfully. Token redeemed and cannot be used again.')
                    st.rerun()
                except ValueError as exc:
                    st.error(str(exc))
        else:
            st.info('There are no unredeemed tokens for this date. Issue tokens first.')
        st.caption('Real-world rule: food is served during the published meal window. Admin demo override is for testing only.')

    with tab4:
        st.subheader('Daily Meal Distribution Summary')
        report_date=st.date_input('Report date',value=mess.now_local().date(),key='meal_report_date')
        records=mess.tokens(storage.connect,report_date)
        for row in mess.schedule(storage.connect):
            meal_records=[t for t in records if t['meal']==row['meal']]
            count_served=sum(t['status']=='Redeemed' for t in meal_records)
            count_issued=len(meal_records)
            with st.container(border=True):
                st.markdown(f"**{row['meal']}** · {row['start_time']}–{row['end_time']} IST")
                a,b,c=st.columns(3)
                a.metric('Tokens issued',count_issued)
                b.metric('Meals served',count_served)
                c.metric('Still unredeemed',count_issued-count_served)
                st.progress(count_served/count_issued if count_issued else 0)
        if records:
            data=pd.DataFrame(records)
            st.dataframe(data,hide_index=True,width='stretch')
            st.download_button('⬇️ Download Food Distribution Report',data.to_csv(index=False).encode('utf-8'),
                               file_name=f'mess_distribution_{report_date}.csv',mime='text/csv')
        else:
            st.info('No food tokens for the selected date.')
    st.divider()

elif page == 'Students':
    st.title('Student Management')
    with st.expander('➕ Add a Student'):
        with st.form('add_student'):
            c1,c2 = st.columns(2)
            sid = c1.text_input('Student ID')
            name = c2.text_input('Full Name')
            dept = c1.selectbox('Department',['CSE','AI & ML','ECE','MBA'])
            year = c2.number_input('Academic Year',min_value=1,max_value=6,value=1)
            phone = c1.text_input('Contact Number (optional)')
            if st.form_submit_button('Save Student'):
                if not sid.strip() or not name.strip():
                    st.error('Student ID and name are required.')
                elif error_or_success(storage.add_student,sid,name,dept,year,phone) is None:
                    # Function returns None when successful; success message appears above.
                    pass
    st.dataframe(students(),hide_index=True,width='stretch')
    st.divider()
    st.subheader('🗑️ Delete Student')
    st.warning('Deleting a student also permanently removes their linked complaints and visitor records. '
               'Their allocated bed becomes available. This cannot be undone.')
    current = students()
    if current.empty:
        st.info('No students available to delete.')
    else:
        choices = {f"{row['id']} — {row['name']}": row['id'] for _, row in current.iterrows()}
        with st.form('delete_student_form'):
            chosen_label = st.selectbox('Select student to delete', list(choices.keys()))
            confirm = st.checkbox('I understand this permanently deletes the student and their related demo records.')
            submitted = st.form_submit_button('Delete Selected Student', type='primary')
        if submitted:
            if not confirm:
                st.error('Please tick the confirmation checkbox before deleting.')
            else:
                selected_id = choices[chosen_label]
                try:
                    n_complaints, n_visitors = storage.delete_student(selected_id)
                    st.success(f'Deleted {chosen_label}. Also removed {n_complaints} complaint(s) '
                               f'and {n_visitors} visitor record(s).')
                    st.rerun()
                except (ValueError, sqlite3.IntegrityError) as exc:
                    st.error(str(exc))

elif page == 'Rooms & Allocation':
    st.title('Rooms and Smart Allocation')
    rooms_view = r.copy()
    rooms_view['status'] = rooms_view.apply(lambda x: 'Maintenance' if x['maintenance'] else 'Full' if x['available']==0 else 'Vacant' if x['occupied']==0 else 'Partially Occupied',axis=1)
    st.dataframe(rooms_view,hide_index=True,width='stretch')
    st.subheader('Manage Hostel Rooms')
    add_tab, bulk_tab, edit_tab, delete_tab = st.tabs(['➕ Add Room', '➕ Add Multiple Rooms', '✏️ Edit Room', '🗑️ Delete Room'])
    with add_tab:
        with st.form('add_room_form'):
            c1, c2, c3 = st.columns(3)
            new_block = c1.selectbox('Hostel Block', ['A', 'B', 'C', 'D'], key='add_block')
            new_number = c2.text_input('Room Number', placeholder='11', help='Example: 11 produces A-11')
            new_capacity = c3.number_input('Beds in Room', min_value=1, max_value=20, value=3)
            if st.form_submit_button('Add Room'):
                try:
                    room_id = storage.add_room(new_block, new_number, new_capacity)
                    st.success(f'Added room {room_id}.')
                    st.rerun()
                except (ValueError, sqlite3.IntegrityError) as exc:
                    st.error(f'Unable to add room: {exc}. Check whether the room number already exists.')
    with bulk_tab:
        with st.form('bulk_rooms_form'):
            c1, c2, c3, c4 = st.columns(4)
            bulk_block = c1.selectbox('Hostel Block', ['A','B','C','D'], key='bulk_block')
            start = c2.number_input('Starting Room Number', min_value=1, max_value=9999, value=11)
            count = c3.number_input('How Many New Rooms?', min_value=1, max_value=500, value=10)
            beds = c4.number_input('Beds Per Room', min_value=1, max_value=20, value=3, key='bulk_beds')
            if st.form_submit_button('Create Multiple Rooms'):
                try:
                    created = storage.add_rooms_bulk(bulk_block, start, count, beds)
                    st.success(f'Created {len(created)} rooms, from {created[0][0]} to {created[-1][0]}.')
                    st.rerun()
                except (ValueError, sqlite3.IntegrityError) as exc:
                    st.error(f'Rooms were not added: {exc}. Choose room numbers that do not already exist.')
    with edit_tab:
        with st.form('edit_room_form'):
            edit_id = st.selectbox('Select Room', r['id'].tolist(), key='edit_room')
            current_room = r[r['id'] == edit_id].iloc[0]
            edit_capacity = st.number_input('Bed Capacity', min_value=1, max_value=20,
                                            value=int(current_room['capacity']))
            edit_maintenance = st.checkbox('Under Maintenance', value=bool(current_room['maintenance']))
            if st.form_submit_button('Save Room Changes'):
                try:
                    storage.update_room(edit_id, edit_capacity, edit_maintenance)
                    st.success('Room updated.')
                    st.rerun()
                except (ValueError, sqlite3.IntegrityError) as exc:
                    st.error(str(exc))
    with delete_tab:
        with st.form('delete_room_form'):
            remove_id = st.selectbox('Room to Delete', r['id'].tolist(), key='delete_room')
            st.warning('Only empty rooms can be deleted. This permanently removes the room.')
            confirm_room = st.checkbox('I confirm that I want to delete the selected room.')
            if st.form_submit_button('Delete Room'):
                if not confirm_room:
                    st.error('Please confirm before deleting.')
                else:
                    try:
                        storage.delete_room(remove_id)
                        st.success(f'Deleted room {remove_id}.')
                        st.rerun()
                    except (ValueError, sqlite3.IntegrityError) as exc:
                        st.error(str(exc))
    st.divider()
    unallocated = s[s['room_id'].isna()]
    allocated = s[s['room_id'].notna()]
    c1,c2 = st.columns(2)
    with c1:
        st.subheader('Allocate Room')
        if unallocated.empty:
            st.info('All students already have rooms. Add a student or release a room.')
        else:
            sid = st.selectbox('Unallocated Student',unallocated['id'].tolist())
            suggestion = storage.recommend(sid)
            if suggestion:
                st.info(f"Rule-based recommendation: {suggestion['id']} ({suggestion['occupied']}/{suggestion['capacity']} beds used)")
            choices = r[(r['available']>0)&(r['maintenance']==0)]['id'].tolist()
            selected = st.selectbox('Available Room',choices,index=choices.index(suggestion['id']) if suggestion and suggestion['id'] in choices else 0) if choices else None
            if st.button('Allocate Selected Room',disabled=not selected):
                try:
                    storage.allocate(sid,selected)
                    st.success(f'Allocated {selected} to {sid}.')
                    st.rerun()
                except (ValueError,sqlite3.IntegrityError) as exc:
                    st.error(str(exc))
    with c2:
        st.subheader('Release Room')
        if allocated.empty:
            st.info('No allocated students.')
        else:
            sid_release = st.selectbox('Student to Release',allocated['id'].tolist())
            if st.button('Release Room'):
                storage.release(sid_release)
                st.rerun()

elif page == 'Complaints':
    st.title('Maintenance & Complaints')
    with st.form('complaint'):
        sid = st.selectbox('Student',s['id'].tolist())
        category = st.selectbox('Category',['Electrical','Plumbing','Internet','Furniture','Housekeeping','Water Supply','Other'])
        desc = st.text_area('Problem Description')
        if st.form_submit_button('Register Complaint'):
            if desc.strip():
                priority = storage.register_complaint(sid,category,desc)
                st.success(f'Complaint submitted. Suggested priority: {priority}.')
            else:
                st.error('Enter a problem description.')
    complaints = df('SELECT * FROM complaints ORDER BY id DESC')
    st.dataframe(complaints,hide_index=True,width='stretch')
    st.subheader('Update Complaint Status')
    if not complaints.empty:
        cid = st.selectbox('Complaint ID',complaints['id'].tolist())
        status = st.selectbox('New Status',['Pending','In Progress','Resolved','Closed'])
        if st.button('Update Status'):
            storage.update_complaint(int(cid),status)
            st.rerun()

elif page == 'Fee Management':
    st.title('Hostel Fee Management')
    fees = s[['id','name','fee_due','fee_paid']].copy()
    fees['outstanding'] = fees['fee_due']-fees['fee_paid']
    st.metric('Total Outstanding Fees',f"₹{fees['outstanding'].sum():,.0f}")
    st.dataframe(fees,hide_index=True,width='stretch')
    st.subheader('Record Demo Payment')
    sid = st.selectbox('Student',s['id'].tolist())
    remain = float(fees.loc[fees['id']==sid,'outstanding'].iloc[0])
    st.caption(f'Balance remaining: ₹{remain:,.0f}')
    amount = st.number_input('Payment Amount (₹)',min_value=0.0,max_value=max(0.0,remain),value=0.0,step=500.0)
    if st.button('Record Payment (Demo)',disabled=amount<=0):
        try:
            storage.pay(sid,amount)
            st.rerun()
        except ValueError as exc:
            st.error(str(exc))

elif page == 'Visitors':
    st.title('Visitor Management')
    with st.form('visitor'):
        visitor = st.text_input('Visitor Name')
        sid = st.selectbox('Student to Visit',s['id'].tolist())
        purpose = st.text_input('Purpose')
        if st.form_submit_button('Register Check-In'):
            if visitor.strip() and purpose.strip():
                storage.checkin(visitor,sid,purpose)
                st.success('Visitor checked in.')
            else:
                st.error('Visitor name and purpose are required.')
    visits = df('SELECT * FROM visitors ORDER BY id DESC')
    if visits.empty:
        st.info('No visitors registered yet.')
    else:
        st.dataframe(visits,hide_index=True,width='stretch')
        active = visits[visits['checkout'].isna()]
        if not active.empty:
            vid = st.selectbox('Active Visitor ID',active['id'].tolist())
            if st.button('Check Out Visitor'):
                storage.checkout(int(vid))
                st.rerun()

elif page == 'AI Insights':
    st.title('🧠 Explainable AI-Assisted Insights')
    st.caption('Recommendations use transparent rules. Staff approve real-world decisions.')
    st.subheader('Hostel Health and Bottlenecks')
    st.dataframe(health,hide_index=True,width='stretch')
    st.subheader('Decision Rules / Recommendations')
    for item in alerts:
        with st.expander(f"{'🔴' if item['severity']=='High' else '🟠' if item['severity']=='Medium' else '🔵'} {item['title']}"):
            st.write(item['detail'])
            st.write('**Recommended human action:** '+item['action'])
    st.subheader('Complaint Priority Explainer')
    a,b=st.columns([1,2])
    category=a.selectbox('Complaint type',['Electrical','Plumbing','Internet','Furniture','Housekeeping','Water Supply','Other'], key='sim_category')
    description=b.text_input('Example issue (not submitted to database)',value='Water leaking in room', key='sim_desc')
    result=smart.maintenance_score(category,description)
    st.metric('Rule-based score',f"{result['score']}/100",result['priority'])
    st.caption('Explanation: '+result['reason'])
    st.info('Try words such as smoke, sparking, flood, leak or urgent. Real emergencies require staff response immediately; this score is only a demo.')
    st.subheader('Smart Room Suggestion')
    unallocated=s[s['room_id'].isna()]
    if unallocated.empty:
        st.info('All registered students already have rooms. Add or release a student to see a recommendation.')
    else:
        student=st.selectbox('Choose unallocated student',unallocated['id'].tolist(),key='insight_student')
        suggestion=storage.recommend(student)
        if suggestion:
            st.success(f"Recommended {suggestion['id']}: {suggestion['occupied']} of {suggestion['capacity']} beds used. "
                       'Partially occupied eligible rooms are filled first to consolidate usage.')
        else:
            st.warning('No eligible room currently available.')
