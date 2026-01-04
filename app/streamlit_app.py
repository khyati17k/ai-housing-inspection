import streamlit as st
from snowflake.snowpark.context import get_active_session



session = get_active_session()

st.set_page_config(
    page_title="AI Housing Inspection",
    layout="wide"
)


st.markdown(
    """
    <style>
    .stApp {
        background-color: #0e1117;
        color: white;
    }

    h1, h2, h3, h4 {
        color: white;
    }

    div.stButton > button {
        background: linear-gradient(135deg, #6e8efb, #a777e3);
        color: white;
        border-radius: 12px;
        height: 3em;
        font-size: 16px;
        border: none;
    }

    div.stButton > button:hover {
        transform: scale(1.05);
    }

    .stSelectbox div[data-baseweb="select"] {
        background-color: #1c1f26;
        color: white;
        border-radius: 10px;
    }

    .stDataFrame {
        background-color: #1c1f26;
        border-radius: 12px;
    }

    footer {visibility: hidden;}
    </style>
    """,
    unsafe_allow_html=True
)


# Session State----------

if "page" not in st.session_state:
    st.session_state.page = "landing"

if "purpose" not in st.session_state:
    st.session_state.purpose = None


# LANDING PAGE---------

if st.session_state.page == "landing":

    st.markdown(
        """
        <div style="text-align:center; padding:50px;">
            <h1>🏠 AI Housing Inspection Assistant</h1>
            <p style="font-size:18px; color:#b0b3b8;">
                Smart risk detection • AI summaries • Room-wise insights
            </p>
        </div>
        """,
        unsafe_allow_html=True
    )

    col1, col2 = st.columns(2)

    with col1:
        if st.button("🏘️ I want to RENT a property", use_container_width=True):
            st.session_state.purpose = "RENT"
            st.session_state.page = "dashboard"

    with col2:
        if st.button("🏡 I want to BUY a property", use_container_width=True):
            st.session_state.purpose = "SALE"
            st.session_state.page = "dashboard"

    st.caption("AI-powered housing risk analysis using Snowflake Cortex")


# DASHBOARD------------------------------

elif st.session_state.page == "dashboard":

    purpose = st.session_state.purpose

    st.info(
        "🔑 Viewing inspection insights for **Rental Properties**"
        if purpose == "RENT"
        else "📑 Viewing inspection insights for **Properties for Sale**"
    )

    
    # Load Properties---------------
    @st.cache_data
    def load_properties(purpose):
        return session.sql(f"""
            SELECT property_id, address, city
            FROM properties
            WHERE property_purpose = '{purpose}'
            ORDER BY property_id
        """).to_pandas()

    properties_df = load_properties(purpose)

    property_map = {
        f"{row['PROPERTY_ID']} – {row['ADDRESS']} ({row['CITY']})": row['PROPERTY_ID']
        for _, row in properties_df.iterrows()
    }

    selected_property = st.selectbox(
        "Select Property",
        options=["-- Select Property --"] + list(property_map.keys())
    )

    if selected_property == "-- Select Property --":
        st.warning("Please select a property to continue.")
        st.stop()

    property_id = property_map[selected_property]

    
    # Data Loaders---------------
    
    @st.cache_data
    def load_adaptive_risk(pid):
        return session.sql(f"""
            SELECT adaptive_risk_level, total_risk
            FROM adaptive_property_risk
            WHERE property_id = '{pid}'
        """).to_pandas()

    @st.cache_data
    def load_summary(pid):
        return session.sql(f"""
            SELECT ai_summary
            FROM inspection_summary
            WHERE property_id = '{pid}'
        """).to_pandas()

    @st.cache_data
    def load_explain_my_risk(pid):
        return session.sql(f"""
            SELECT risk_explanation
            FROM explain_my_risk
            WHERE property_id = '{pid}'
        """).to_pandas()

    @st.cache_data
    def load_property_images(pid):
        return session.sql(f"""
            SELECT image_url, image_caption, room_type
            FROM property_images
            WHERE property_id = '{pid}'
        """).to_pandas()

    
    # Risk Overview  ------------------------------
    
    risk_df = load_adaptive_risk(property_id)
    summary_df = load_summary(property_id)
    explain_df = load_explain_my_risk(property_id)

    adaptive_risk_level = risk_df["ADAPTIVE_RISK_LEVEL"].iloc[0]
    adaptive_risk_score = int(risk_df["TOTAL_RISK"].iloc[0])

    st.markdown("### 📊 Property Risk Overview")

    col1, col2, col3 = st.columns(3)

    col1.markdown(
        f"""
        <div style="background:#1c1f26;padding:25px;border-radius:15px;text-align:center;">
            <div style="color:#b0b3b8;">Adaptive Risk Level</div>
            <div style="font-size:28px;font-weight:700;">{adaptive_risk_level}</div>
        </div>
        """,
        unsafe_allow_html=True
    )

    col2.markdown(
        f"""
        <div style="background:#1c1f26;padding:25px;border-radius:15px;text-align:center;">
            <div style="color:#b0b3b8;">Adaptive Risk Score</div>
            <div style="font-size:32px;font-weight:700;">{adaptive_risk_score}</div>
        </div>
        """,
        unsafe_allow_html=True
    )

    msg, color = (
        ("⚠️ High attention required", "#ff4b4b")
        if adaptive_risk_level == "High Risk"
        else ("⚠️ Issues detected", "#ffa726")
        if adaptive_risk_level == "Medium Risk"
        else ("✅ Property appears safe", "#66bb6a")
    )

    col3.markdown(
        f"""
        <div style="background:#1c1f26;padding:25px;border-radius:15px;
                    text-align:center;color:{color};font-weight:700;">
            {msg}
        </div>
        """,
        unsafe_allow_html=True
    )

    
    # AI Summary-----------------------
    
    st.subheader("🧾 AI Inspection Summary")
    st.markdown(
        f"""
        <div style="background:#1c1f26;padding:20px;border-radius:15px;
                    border-left:5px solid #6e8efb;">
            {summary_df["AI_SUMMARY"].iloc[0]}
        </div>
        """,
        unsafe_allow_html=True
    )

   
    # 🖼️ PROPERTY IMAGE GALLERY------------------
   
    st.subheader("🖼️ Property Image Gallery")

    images_df = load_property_images(property_id)

    if images_df.empty:
        st.info("No inspection images available for this property.")
    else:
        cols = st.columns(3)
        for idx, row in images_df.iterrows():
            with cols[idx % 3]:
                st.markdown(
                    f"""
                    <div style="background:#1c1f26;padding:12px;border-radius:18px;margin-bottom:18px;">
                        <img src="{row['IMAGE_URL']}"
                             style="width:100%;border-radius:14px;">
                        <div style="text-align:center;color:#b0b3b8;margin-top:10px;">
                            <b style="color:white;">{row['ROOM_TYPE']}</b><br>
                            {row['IMAGE_CAPTION']}
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

    
    # Explain My Risk --------------------------
   
    st.subheader("🧠 Explain My Risk")

    if explain_df.empty:
        st.success("No critical risk factors detected for this property.")
    else:
        st.markdown(
            f"""
            <div style="background:#1c1f26;padding:20px;border-radius:15px;
                        border-left:5px solid #ffa726;">
                {explain_df["RISK_EXPLANATION"].iloc[0]}
            </div>
            """,
            unsafe_allow_html=True
        )

    
    # Room-wise Findings -------------------
   
    @st.cache_data
    def load_findings(pid):
        return session.sql(f"""
            SELECT rm.room_type, f.finding_text, d.defect_type, d.severity_score
            FROM defect_scores d
            JOIN inspection_findings f ON d.finding_id = f.finding_id
            JOIN rooms rm ON f.room_id = rm.room_id
            WHERE rm.property_id = '{pid}'
            ORDER BY severity_score DESC
        """).to_pandas()

    st.subheader("🛠️ Room-wise Findings")
    st.dataframe(load_findings(property_id), use_container_width=True)

   
    # Room-wise Risk Heatmap --------------------------
   
    @st.cache_data
    def load_room_heatmap(pid):
        return session.sql(f"""
            SELECT room_type, room_risk
            FROM room_risk_heatmap
            WHERE property_id = '{pid}'
            ORDER BY room_risk DESC
        """).to_pandas()

    st.subheader("🔥 Room-wise Risk Heatmap")

    heatmap_df = load_room_heatmap(property_id)
    cols = st.columns(len(heatmap_df))

    for idx, row in heatmap_df.iterrows():
        risk = row["ROOM_RISK"]
        room = row["ROOM_TYPE"]

        bg, label = (
            ("#ff4b4b", "High Risk") if risk >= 6
            else ("#ffa726", "Medium Risk") if risk >= 3
            else ("#66bb6a", "Low Risk")
        )

        cols[idx].markdown(
            f"""
            <div style="background:{bg};padding:20px;border-radius:15px;
                        text-align:center;color:white;">
                <h4>{room}</h4>
                <p>{label}</p>
                <b>Score: {risk}</b>
            </div>
            """,
            unsafe_allow_html=True
        )

    
    st.markdown("---")
    if st.button("⬅️ Change Purpose"):
        st.session_state.page = "landing"
        st.session_state.purpose = None
