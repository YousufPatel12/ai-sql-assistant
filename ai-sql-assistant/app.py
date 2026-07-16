import streamlit as st
import sqlite3
from dotenv import load_dotenv
import os
from openai import OpenAI
# Load custom CSS
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

with open(os.path.join(BASE_DIR, "style.css")) as f:
    css = f.read()

load_dotenv()

openai_key = os.getenv("OPENAI_API_KEY")
client = OpenAI(api_key=openai_key)

def generate_sql_from_question(question):
        response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                        {"role": "system", "content":"You are an assistant that converts natural language questions into SQL queries." },
                        {"role": "user", "content":question}
                        
                ]
        )
        sql_query = response.choices[0].message.content
        
        sql_query = sql_query.strip()

        if "```" in sql_query:
           parts = sql_query.split("```")                       #this allows for the SQL provided by the AI to be delivered in a clean format
           if len(parts)>=2:
                  inner = parts[1].lstrip()
                  if inner.lower().startswith("sql"):
                         inner = inner[3:].lstrip()

                  sql_query = inner.strip()

        return sql_query


def is_safe_sql(query):
       unsafe_keywords = ["DROP", "DELETE", "UPDATE", "INSERT", "ALTER", "CREATE"]   #converts sql to uppercase and then checks for destructive keywords
       upper_query = query.upper()
       
       return not any(keyword in upper_query for keyword in unsafe_keywords)


def run_sql_query(query):
       connection = sqlite3.connect("sample_database.db")
       cursor = connection.cursor()

       try:
              cursor.execute(query)
              results = cursor.fetchall()
              columns = [description[0] for description in cursor.description]     #this connects to database and fetches all results, collects column names, then returns to streamlit and corrects all errors.
              connection.close()
              return results, columns
       except Exception as e:
              connection.close()
              return None, f"SQL error: {str(e)}"



st.set_page_config(page_title="AI SQL Assistant")

st.title("AI SQL Assistant")
st.write("Ask a question in plain english, and I will help you turn it in to SQL")
with st.form("user_question_form"):
        user_question = st.text_input("What would you like to know about your data?")

        submitted = st.form_submit_button("Generate SQL")

if submitted:
        sql = generate_sql_from_question(user_question)
        st.subheader("Generated SQL")
        st.code(sql,language="sql")

        #stops main app from running any unsafe SQL
        if not is_safe_sql(sql):
           st.error("The generated SQL looks unsafe to run. Please rephrase your question.")
           st.stop()

        results, columns_or_error = run_sql_query(sql)
        st.subheader("Results")

        if results is None:
             st.error(f"Error running SQL: {columns_or_error}")
        else:
               st.dataframe(
                      {columns_or_error[i]: [row[i] for row in results] for i in range(len(columns_or_error))}          #automatically formats the output nicely 
               )


