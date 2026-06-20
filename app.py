import streamlit as st
import time

# --- 1. ARCHITECTURE & APP CONFIG ---
st.set_page_config(page_title="IPL Draft", layout="wide")

# --- CLEAN DARK COMPACT AESTHETIC GRAPHICS ---
st.markdown("""
<style>
    /* Dark canvas layout */
    .stApp {
        background-color: #0b0d10;
        color: #cfd8dc;
    }
    /* Tab formatting */
    .stTabs [data-baseweb="tab-list"] {
        gap: 6px;
        background-color: #12161a;
        padding: 4px;
        border-radius: 6px;
    }
    .stTabs [data-baseweb="tab"] {
        background-color: #181d24;
        color: #78909c;
        border-radius: 4px;
        padding: 6px 14px;
        font-size: 13px;
    }
    .stTabs [aria-selected="true"] {
        background-color: #1e88e5 !important;
        color: #ffffff !important;
        font-weight: 600;
    }
    /* Ultra-compact chat log container */
    .chat-scroll {
        background-color: #07080a;
        border: 1px solid #263238;
        padding: 8px;
        height: 380px;
        overflow-y: auto;
        border-radius: 6px;
        margin-bottom: 5px;
    }
    /* Dynamic line styling for micro-text logs */
    .chat-msg-line {
        font-size: 11px;
        line-height: 1.3;
        margin-bottom: 2px;
        font-family: -apple-system, BlinkMacSystemFont, sans-serif;
    }
    .chat-user {
        color: #90caf9;
        font-weight: 600;
    }
    .chat-sys-alert {
        color: #ffb74d;
        font-weight: 500;
        font-style: italic;
    }
</style>
""", unsafe_allow_html=True)

# --- 2. THE CHOSEN 20 IPL PLAYER DATABASE ---
if "player_db" not in st.session_state:
    st.session_state.player_db = {
        "Virat Kohli": "Indian", "MS Dhoni": "Indian", "Rohit Sharma": "Indian",
        "Jasprit Bumrah": "Indian", "Suryakumar Yadav": "Indian", "Hardik Pandya": "Indian",
        "Yashasvi Jaiswal": "Indian", "Rinku Singh": "Indian", "Ruturaj Gaikwad": "Indian",
        "Rishabh Pant": "Indian", "Shreyas Iyer": "Indian", "Sanju Samson": "Indian",
        "David Miller": "Overseas", "Rashid Khan": "Overseas", "Jos Buttler": "Overseas",
        "Heinrich Klaasen": "Overseas", "Travis Head": "Overseas", "Glenn Maxwell": "Overseas",
        "Mitchell Starc": "Overseas", "Pat Cummins": "Overseas"
    }

TEAM_COLORS = {
    "CSK": "#fdb813", "RCB": "#a61c22", "PBKS": "#ed1f24", "LSG": "#800020",
    "GT": "#252c33", "KKR": "#3a225d", "MI": "#004ba0", "DC": "#0078bc",
    "RR": "#ea1a85", "SRH": "#f26522"
}

# --- 3. SESSION STATE SETUP ---
if "game_state" not in st.session_state:
    st.session_state.game_state = {
        "teams": {name: {"owner": None, "picks": [], "time_left": 360, "skipped_turns": 0, "board_positions": {}} for name in TEAM_COLORS.keys()},
        "allowed_teams": list(TEAM_COLORS.keys()), 
        "order": [],
        "current_turn_index": 0,
        "is_started": False,
        "is_paused": False,
        "host_name": None,
        "chat_log": [], # Stores tuples: (type, user/text, message)
        "ticker": "Waiting for host configuration to launch.",
        "ticker_color": "#1e88e5",
        "last_tick_time": time.time(),
        "users_logged_in": set()
    }

gs = st.session_state.game_state
current_time = time.time()

# --- 4. ENGINE SEQUENCER ---
def advance_turn():
    gs["current_turn_index"] += 1
    if gs["current_turn_index"] >= len(gs["order"]):
        gs["ticker"] = "Draft Concluded!"
        gs["ticker_color"] = "#2e7d32"
        return
    
    next_team = gs["order"][gs["current_turn_index"]]
    if not gs["teams"][next_team]["owner"]:
        gs["teams"][next_team]["skipped_turns"] += 1
        gs["chat_log"].append(("sys", "", f"{next_team} is currently vacant. Turn auto-skipped."))
        advance_turn()

# --- 5. TIMER ENGINE ---
if gs["is_started"] and not gs["is_paused"] and gs["order"] and gs["current_turn_index"] < len(gs["order"]):
    active_team = gs["order"][gs["current_turn_index"]]
    if gs["teams"][active_team]["owner"]:
        elapsed = current_time - gs["last_tick_time"]
        gs["teams"][active_team]["time_left"] = max(0, gs["teams"][active_team]["time_left"] - elapsed)
        
        if gs["teams"][active_team]["time_left"] <= 0:
            gs["chat_log"].append(("sys", "", f"{active_team} ran out of time! Skipping turn."))
            advance_turn()

gs["last_tick_time"] = current_time

# --- 6. IDENTIFICATION WALL ---
if "my_username" not in st.session_state:
    st.markdown("<h3 style='text-align: center; color: #ffffff; font-weight:400;'>Lobby Entry</h3>", unsafe_allow_html=True)
    with st.form("identity_gate", clear_on_submit=True):
        chosen_user = st.text_input("Enter Username:", max_chars=12).strip()
        if st.form_submit_button("Enter"):
            if chosen_user:
                st.session_state["my_username"] = chosen_user
                st.rerun()
            else:
                st.error("Username string required.")
    st.stop()

user_name = st.session_state["my_username"]

if user_name not in gs["users_logged_in"]:
    gs["users_logged_in"].add(user_name)
    gs["chat_log"].append(("sys", "", f"{user_name} has entered the lobby."))

# --- 7. AUTO-ASSIGN HOST POPULATOR ---
if gs["host_name"] is None:
    gs["host_name"] = user_name
    gs["chat_log"].append(("sys", "", f"{user_name} has been assigned room host."))

# --- 8. BUILD INTERACTIVE TABS ---
# Dynamically hides the first setup tab from normal players
tab_names = ["Host Dashboard", "Draft Arena", "My Team", "Franchise Matrix"] if gs["host_name"] == user_name else ["Draft Arena", "My Team", "Franchise Matrix"]
loaded_tabs = st.tabs(tab_names)

if gs["host_name"] == user_name:
    tab_host, tab_draft, tab_my_squad, tab_all_squads = loaded_tabs
else:
    tab_draft, tab_my_squad, tab_all_squads = loaded_tabs
    tab_host = None

# =====================================================================
# TAB: HOST PANEL (Only unlocks and shows for the active room host)
# =====================================================================
if tab_host:
    with tab_host:
        st.markdown("### Configuration Room")
        
        if not gs["is_started"]:
            # Team restriction matrix checkbox configuration
            st.markdown("**Select Active Franchises (Max 10):**")
            checked_teams = []
            chk_cols = st.columns(5)
            for i, t_name in enumerate(TEAM_COLORS.keys()):
                with chk_cols[i % 5]:
                    if st.checkbox(t_name, value=True, key=f"host_select_team_{t_name}"):
                        checked_teams.append(t_name)
            
            if st.button("Initialize & Start Draft", use_container_width=True):
                if checked_teams:
                    gs["allowed_teams"] = checked_teams
                    # Generate snake loop sequence dynamically for any length of claimed/allowed teams
                    snake_order = []
                    for r in range(1, 13):
                        snake_order.extend(checked_teams if r % 2 != 0 else reversed(checked_teams))
                    gs["order"] = snake_order
                    gs["is_started"] = True
                    gs["ticker"] = "The Draft is Live!"
                    gs["chat_log"].append(("sys", "", "The Draft has officially started!"))
                    st.rerun()
                else:
                    st.error("Must select at least 1 team to initialize draft sequence.")
        else:
            # Post-commence match operations panels
            status_lbl = "Resume Draft Clock" if gs["is_paused"] else "Pause Draft Clock"
            if st.button(status_lbl, use_container_width=True):
                gs["is_paused"] = not gs["is_paused"]
                status_str = "PAUSED" if gs["is_paused"] else "RESUMED"
                gs["chat_log"].append(("sys", "", f"Host has {status_str.lower()} the draft countdown."))
                st.rerun()
                
            st.markdown("---")
            col_admin_k, col_admin_h = st.columns(2)
            
            with col_admin_k:
                kick_target = st.selectbox("Kick Team Owner:", options=[None] + list(gs["teams"].keys()))
                if kick_target and st.button("Execute Kick", use_container_width=True):
                    if gs["teams"][kick_target]["owner"]:
                        old_owner = gs["teams"][kick_target]["owner"]
                        gs["teams"][kick_target]["owner"] = None
                        gs["chat_log"].append(("sys", "", f"Host kicked {old_owner} from {kick_target}."))
                        st.rerun()
                        
            with col_admin_h:
                # Dynamic roster host transition choice selector
                all_current_users = list(gs["users_logged_in"])
                new_host_choice = st.selectbox("Reassign Host Crown:", options=[None] + [u for u in all_current_users if u != user_name])
                if new_host_choice and st.button("Pass Privileges", use_container_width=True):
                    gs["host_name"] = new_host_choice
                    gs["chat_log"].append(("sys", "", f"Host privileges passed to {new_host_choice}."))
                    st.rerun()

# =====================================================================
# TAB 1: DRAFT ARENA (The Core Communication & Interaction Window)
# =====================================================================
with tab_draft:
    # Top mini status animation box display
    current_active_team = gs["order"][gs["current_turn_index"]] if (gs["order"] and gs["current_turn_index"] < len(gs["order"])) else None
    display_color = TEAM_COLORS.get(current_active_team, "#1c232b") if current_active_team else "#1c232b"
    
    st.markdown(f"""
    <div style='background: linear-gradient(90deg, {display_color}, #090c0f); padding: 8px 16px; border-radius: 4px; border-left: 4px solid {display_color}; margin-bottom: 12px;'>
        <span style='margin: 0; color: #ffffff; font-size: 15px; font-weight: 500;'>{gs['ticker']}</span>
    </div>
    """, unsafe_allow_html=True)

    # Layout Partition: Left Side Controls, Right Side Chat Log Monitor
    col_draft_engine, col_chat_engine = st.columns([1, 1])
    
    with col_draft_engine:
        # Franchise Registration Modal Trigger Pop-up
        with st.popover("Manage Franchise Pick / Claim Slot", use_container_width=True):
            st.markdown("### Team Registry")
            for t_name in gs["allowed_teams"]:
                t_data = gs["teams"][t_name]
                col_t_txt, col_t_btn = st.columns([2, 1])
                col_t_txt.markdown(f"<span style='color:{TEAM_COLORS[t_name]}; font-weight:bold;'>{t_name}</span>: {t_data['owner'] if t_data['owner'] else 'Vacant'}", unsafe_allow_html=True)
                
                if not t_data["owner"]:
                    if col_t_btn.button("Claim", key=f"pop_claim_{t_name}"):
                        t_data["owner"] = user_name
                        bonus = t_data["skipped_turns"]
                        gs["chat_log"].append(("sys", "", f"{user_name} claimed {t_name}."))
                        st.rerun()
                elif t_data["owner"] == user_name:
                    if col_t_btn.button("Vacate", key=f"pop_vacate_{t_name}"):
                        t_data["owner"] = None
                        gs["chat_log"].append(("sys", "", f"{user_name} vacated {t_name}."))
                        st.rerun()
                        
        st.markdown("---")
        
        # Selection processing module execution
        if gs["is_started"] and gs["order"] and gs["current_turn_index"] < len(gs["order"]):
            current_team = gs["order"][gs["current_turn_index"]]
            current_data = gs["teams"][current_team]
            
            tmins = int(current_data["time_left"] // 60)
            tsecs = int(current_data["time_left"] % 60)
            
            st.markdown(f"**Turn Slot:** <span style='color:{TEAM_COLORS[current_team]}; font-weight:bold;'>{current_team}</span> ({current_data['owner'] if current_data['owner'] else 'Vacant'})", unsafe_allow_html=True)
            st.markdown(f"**Countdown Pool:** `{tmins}m {tsecs}s`")
            
            search_input = st.text_input("Search Engine (Type 2+ letters):", value="", key="arena_player_search").strip()
            
            if len(search_input) >= 2:
                filtered_list = [p for p in st.session_state.player_db.keys() if p.lower().startswith(search_input.lower())]
                selected_player = st.selectbox("Matching Pool Dropdown:", options=["-- Select Player --"] + filtered_list)
            else:
                st.caption("Enter 2+ characters to query names database.")
                selected_player = "-- Select Player --"
                
            if user_name == current_data["owner"]:
                if gs["is_paused"]:
                    st.warning("Draft processing is paused.")
                elif selected_player != "-- Select Player --":
                    if st.button("Confirm Choice Lock", use_container_width=True):
                        already_taken = any(selected_player in t["picks"] for t in gs["teams"].values())
                        
                        if already_taken:
                            st.error("Target selected by an alternate group registry.")
                        else:
                            p_type = st.session_state.player_db[selected_player]
                            overseas_count = sum(1 for p in current_data["picks"] if st.session_state.player_db[p] == "Overseas")
                            
                            if p_type == "Overseas" and overseas_count >= 4:
                                st.error("Overseas roster constraints capacity limit reached.")
                            else:
                                current_data["picks"].append(selected_player)
                                gs["ticker"] = f"{current_team} selected {selected_player}!"
                                gs["chat_log"].append(("sys", "", f"{current_team} selected {selected_player} ({p_type})"))
                                
                                if current_data["skipped_turns"] > 0:
                                    current_data["skipped_turns"] -= 1
                                else:
                                    advance_turn()
                                st.rerun()
        else:
            st.caption("Waiting for draft timeline initiation sequence.")

    with col_chat_engine:
        # Micro-text line parser loop
        chat_lines_html = ""
        for msg_type, sender, content in gs["chat_log"]:
            if msg_type == "user":
                chat_lines_html += f"<div class='chat-msg-line'><span class='chat-user'>{sender}:</span> {content}</div>"
            else:
                chat_lines_html += f"<div class='chat-msg-line'><span class='chat-sys-alert'>{content}</span></div>"
                
        st.markdown(f"<div class='chat-scroll'>{chat_lines_html}</div>", unsafe_allow_html=True)
        
        with st.form("chat_messaging_form", clear_on_submit=True):
            text_payload = st.text_input("Message:", label_visibility="collapsed")
            if st.form_submit_button("Send") and text_payload.strip():
                gs["chat_log"].append(("user", user_name, text_payload.strip()))
                st.rerun()

# =====================================================================
# TAB 2: MY TEAM (Roster Layout Assignment Grid)
# =====================================================================
with tab_my_squad:
    my_claimed = [t for t, d in gs["teams"].items() if d["owner"] == user_name]
    
    if not my_claimed:
        st.caption("Enroll / Claim an active franchise slot from the Draft Arena layout to manage roster board positions.")
    else:
        target_team = my_claimed[0]
        team_data = gs["teams"][target_team]
        
        os_cnt = sum(1 for p in team_data["picks"] if st.session_state.player_db[p] == "Overseas")
        ind_cnt = len(team_data["picks"]) - os_cnt
        
        st.markdown(f"### Board Layout: {target_team}")
        st.caption(f"Squad Count: {len(team_data['picks'])}/12 | Indian Count: {ind_cnt} | Overseas: {os_cnt}/4")
        
        assigned_players = set(team_data["board_positions"].values())
        unassigned_pool = [p for p in team_data["picks"] if p not in assigned_players]
        
        if unassigned_pool:
            st.markdown(f"**Available Pool Selection:** {', '.join(unassigned_pool)}")
            
        st.markdown("---")
        
        # 12-Slot dropdown interchangeable grid system
        for slot in range(1, 13):
            col_lbl, col_sel = st.columns([1, 4])
            current_occupant = team_data["board_positions"].get(f"Slot {slot}", "-- Empty --")
            
            col_lbl.markdown(f"<div style='font-size:12px; padding-top:4px;'>Slot {slot}:</div>", unsafe_allow_html=True)
            dropdown_choices = ["-- Empty --"] + team_data["picks"]
            
            try:
                sel_idx = dropdown_choices.index(current_occupant)
            except ValueError:
                sel_idx = 0
                
            chosen_player = col_sel.selectbox(
                f"Position Select {slot}", options=dropdown_choices, index=sel_idx,
                key=f"team_position_dropdown_{slot}_{target_team}", label_visibility="collapsed"
            )
            
            if chosen_player != current_occupant:
                if chosen_player != "-- Empty --":
                    # Clear out duplicates from other rows to preserve unique positioning copies
                    old_dupes = [k for k, v in team_data["board_positions"].items() if v == chosen_player]
                    for d_slot in old_dupes:
                        team_data["board_positions"][d_slot] = "-- Empty --"
                        
                if chosen_player == "-- Empty --":
                    team_data["board_positions"].pop(f"Slot {slot}", None)
                else:
                    team_data["board_positions"][f"Slot {slot}"] = chosen_player
                st.rerun()

# =====================================================================
# TAB 3: FRANCHISE MATRIX (Global Tracking Overview Screen)
# =====================================================================
with tab_all_squads:
    st.markdown("### Global Franchise Matrix")
    for t_name in gs["allowed_teams"]:
        t_info = gs["teams"][t_name]
        os_cnt = sum(1 for p in t_info["picks"] if st.session_state.player_db[p] == "Overseas")
        ind_cnt = len(t_info["picks"]) - os_cnt
        
        tmins = int(t_info["time_left"] // 60)
        tsecs = int(t_info["time_left"] % 60)
        
        st.markdown(f"""
        <div style='padding: 8px 12px; background-color: #12161b; border-left: 4px solid {TEAM_COLORS[t_name]}; border-radius: 4px; margin-bottom: 8px;'>
            <span style='font-size: 14px; font-weight: bold; color: #ffffff;'>{t_name}</span> 
            <span style='font-size: 12px; color: #78909c;'> | Manager: {t_info['owner'] if t_info['owner'] else 'Vacant'} | Clock Pool: {tmins}m {tsecs}s</span><br/>
            <span style='font-size: 11px; color: #90a4ae;'>Lineup Balance: Indian: {ind_cnt} | Overseas: {os_cnt}/4</span><br/>
            <span style='font-size: 12px; color: #eceff1;'>Squad: {", ".join(t_info['picks']) if t_info['picks'] else 'Empty'}</span>
        </div>
        """, unsafe_allow_html=True)

# Central heartbeat to sync state changes across connected screens
time.sleep(1)
st.rerun()
