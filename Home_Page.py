import streamlit as st

# Title of App
st.title("Web Development Labs 03 & 04")

# Assignment Data
# TODO: Fill out your team number, section, and team members

st.header("CS 1301")
st.subheader("Team 103, Web Development - Section FAC")
st.subheader("Derek Luo, Adelle Grijalva")

# TODO (optional): Add a group photo to the images folder and show it here, for example:
# st.image("images/group_photo.jpg")


# Introduction
# TODO: Write a quick description for all of your pages in this lab below, in the form:
#       1. **Page Name**: Description
#       2. **Page Name**: Description
#       3. **Page Name**: Description


tab1, tab2 = st.tabs(["Welcome", "Our Pages"])

with tab1:
    st.write("Welcome to our Streamlit Web Development app! You can navigate between the pages using the sidebar to the left.")

with tab2:
    st.write("1. **Disease Finder**: A search tool that sorts conditions by body system then name. Learn about affected organs and specific symptoms, causes, and prevention methods.")
    st.write("2. **HealthLine**: A friendly chatbot ready to answer your questions about diseases, conditions, or just body systems in general!")
    st.write("3. **MedAgent**: An AI agent that looks up real NIH data to answer your questions about conditions, body systems, and symptoms, and shows which tools it used.")