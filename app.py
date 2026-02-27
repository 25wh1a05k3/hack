import streamlit as st
import pandas as pd
import sqlite3
import json
from datetime import datetime, timedelta

# --- 1. DATABASE ARCHITECTURE ---
def init_db():
    conn = sqlite3.connect('prep_coach.db')
    c = conn.cursor()
    # Table for mock test results
    c.execute('''CREATE TABLE IF NOT EXISTS results 
                 (id INTEGER PRIMARY KEY, topic TEXT, score INTEGER, total INTEGER, time_spent_min INTEGER)''')
    # Table for the generated plan (to persist data)
    c.execute('''CREATE TABLE IF NOT EXISTS plans 
                 (id INTEGER PRIMARY KEY, date TEXT, schedule TEXT)''')
    conn.commit()
    return conn

# --- 2. ADAPTIVE LOGIC: ERROR ANALYZER ---
def analyze_performance(df):
    df['accuracy'] = (df['score'] / df['total']) * 100
    # Identifying weak areas: Accuracy < 60% or Time > 10 mins per 5 questions
    weak_topics = df[df['accuracy'] < 60].copy()
    return weak_topics

# --- 3. AI ENGINE: REVISION GENERATOR ---
def generate_ai_plan(weak_topics_list):
    # Simulated LLM logic (Replace with your OpenAI/Gemini API key call)
    # prompt = f"Create a 7-day plan for these weak areas: {weak_topics_list}"
    
    plan = {}
    today = datetime.now()
    
    for i in range(1, 8):
        day_date = (today + timedelta(days=i)).strftime("%Y-%m-%d")
        if i <= 4:
            topic = weak_topics_list[i % len(weak_topics_list)] if weak_topics_list else "General Review"
            plan[day_date] = f"Focus on **{topic}**. Solve 30 practice problems and review theory."
        elif i <= 6:
            plan[day_date] = "Mixed Bag Practice: Full-length sectional mocks."
        else:
            plan[day_date] = "Final Grand Mock Test & Strategy Review."
            
    return plan

# --- 4. STREAMLIT UI (THE WEBSITE) ---
def main():
    st.set_page_config(page_title="AI Entrance Coach", layout="wide")
    conn = init_db()

    st.title("🚀 #42: Personalized Entrance Exam Coach")
    st.markdown("---")

    # SIDEBAR: Input Mock Data
    st.sidebar.header("📊 Input Mock Test Data")
    with st.sidebar.form("data_form"):
        topic = st.selectbox("Topic", ["Calculus", "Organic Chemistry", "Physics - Mechanics", "Logic & Reasoning"])
        score = st.number_input("Correct Answers", min_value=0, max_value=50, value=10)
        total = st.number_input("Total Questions", min_value=1, max_value=50, value=20)
        time_spent = st.number_input("Time Spent (mins)", min_value=1, value=15)
        
        if st.form_submit_button("Add Result"):
            conn.execute("INSERT INTO results (topic, score, total, time_spent_min) VALUES (?,?,?,?)", 
                         (topic, score, total, time_spent))
            conn.commit()
            st.success("Result Saved!")

    # MAIN PANEL: Dashboard
    col1, col2 = st.columns([1, 1])

    with col1:
        st.subheader("📈 Performance Tracking")
        df = pd.read_sql_query("SELECT * FROM results", conn)
        if not df.empty:
            df['Accuracy %'] = (df['score'] / df['total']) * 100
            st.dataframe(df[['topic', 'score', 'total', 'Accuracy %']], use_container_width=True)
            
            # Visualization
            st.bar_chart(df.set_index('topic')['Accuracy %'])
        else:
            st.info("No data yet. Add mock results in the sidebar.")

    with col2:
        st.subheader("📅 7-Day Revision Plan")
        if not df.empty:
            weak_topics = analyze_performance(df)
            if st.button("Generate/Update AI Plan"):
                topics_to_fix = weak_topics['topic'].tolist()
                plan = generate_ai_plan(topics_to_fix)
                
                # Save to DB
                conn.execute("DELETE FROM plans") # Clear old plan
                conn.execute("INSERT INTO plans (date, schedule) VALUES (?,?)", 
                             (datetime.now().strftime("%Y-%m-%d"), json.dumps(plan)))
                conn.commit()
                st.rerun()

            # Display Plan from DB
            plan_data = conn.execute("SELECT schedule FROM plans").fetchone()
            if plan_data:
                schedule = json.loads(plan_data[0])
                for date, task in schedule.items():
                    with st.expander(f"🗓️ {date}"):
                        st.write(task)
            else:
                st.warning("Click 'Generate AI Plan' to start.")
        else:
            st.write("Complete a mock test to see your plan.")

    # STUDY MATERIAL SECTION
    st.markdown("---")
    st.subheader("📚 Recommended Study Material")
    if not df.empty:
        weak_areas = analyze_performance(df)['topic'].unique()
        for area in weak_areas:
            st.info(f"**{area}:** Recommended Resource — [Khan Academy {area} Module](https://www.khanacademy.org/search?page_search_query={area.replace(' ', '%20')})")

if __name__ == "__main__":
    main()