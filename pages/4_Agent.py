# Lab 4: Agent page
# TODO: Rename this file to fit your page. Keep the number at the front.
#
# Your chatbot again, but now the agent can call your own Python functions as tools
# (see "Giving Your Agent Tools" on Canvas).
# It should:
#   - include at least 2 data-processing functions for your API, written by you, with type
#     hints and docstrings (the agent reads these to decide when to use each tool)
#   - include at least 2 extra tools, which you may build with help from AI. Base these tools
#     on the "cool things to do" in your Dream Project Plan (see "Building Tools for Your Plan" on Canvas)
#   - leave a comment on each tool, and any other code, that AI helped you write
#   - give your tools to a Pydantic AI Agent with tools=[...]
#   - use Streamlit's chat elements, remember the conversation, and use try/except
#   - show what the agent did: which tools it called, and a display of their results
#     (see "Displaying What the Agent Does" on Canvas)

import requests
import streamlit as st
from pydantic_ai import Agent

# SECTION 1: Helper functions copied from our Lab 3 data page.


# Our 6 body systems and the ICD-10 letter 
body_systems = {
    "Respiratory": "J",
    "Heart & Blood Vessels": "I",
    "Digestive": "K",
    "Nervous System": "G",
    "Skin": "L",
    "Bones & Muscles": "M",
}


# Returns {condition name: ICD-10 code} for one body-system letter
@st.cache_data
def get_conditions(letter):
    url = "https://clinicaltables.nlm.nih.gov/api/conditions/v3/search?terms=*&q=icd10cm_codes:" + letter + "*&df=consumer_name&ef=icd10cm_codes&maxList=500"
    response = requests.get(url)
    data = response.json()

    codes = data[2]["icd10cm_codes"]
    names = data[3]

    conditions = {}
    for i in range(len(names)):
        name = names[i][0]
        code = codes[i].split(",")[0]
        if code.startswith(letter):
            conditions[name] = code
    return conditions


# Returns the MedlinePlus entry for one ICD-10 code, or {} if there isn't one
@st.cache_data
def get_entry(code):
    url = "https://connect.medlineplus.gov/service?mainSearchCriteria.v.cs=2.16.840.1.113883.6.90&mainSearchCriteria.v.c=" + code + "&knowledgeResponseType=application/json"
    response = requests.get(url)
    if response.status_code != 200:
        return {}
    data = response.json()
    if "entry" not in data["feed"] or len(data["feed"]["entry"]) == 0:
        return {}
    return data["feed"]["entry"][0]


# Returns the text under the first <h3> heading that contains one of the keywords, or ""
def get_section(summary, keywords):
    pieces = summary.split("<h3>")
    for piece in pieces:
        parts = piece.split("</h3>")
        if len(parts) == 2:
            heading = parts[0].lower()
            for keyword in keywords:
                if keyword in heading:
                    return parts[1]
    return ""


# Returns the description part of a summary
def get_about(summary):
    if "<h3>" not in summary:
        return summary
    pieces = summary.split("<h3>")
    return pieces[1].split("</h3>")[1]


#turns a body system name into its ICD-10 letter. Returns "" if it isn't one of ours.
def find_letter(body_system):
    cleaned = body_system.strip().lower()         #cleans up 
    for name in body_systems:                      # loop over our 6 body system names
        if cleaned == name.lower():                # EXACT match only
            return body_systems[name]              
    return ""                                      # not one of our body systems




# Your tools go here (You must define your tools before your agent!):

def list_conditions(body_system: str) -> dict:
    """List of conditions found under one body system name.

    Args:
        body_system: Exactly one of: Respiratory, Heart & Blood Vessels, Digestive, Nervous System, Skin, Bones & Muscles.
    """
    letter = find_letter(body_system)
    if letter == "":
        return {"error": "Not one of our body systems", "body_systems": list(body_systems.keys())}
    try:
        conditions = get_conditions(letter)
    except:
        return {"error": "Could not reach the Clinical Tables API"}

    names = list(conditions.keys())
    names.sort()
    if len(names) == 0:
        return {"error": "Error with the API, please try again"}

    return {
        "body_system": body_system,
        "count": len(names),
        "conditions": names,
    }

def get_condition_info(name: str) -> dict:
    """Look up one condition/diseases' summary, symptoms, causes, and prevention method(s)

    Args:
        name: The name of a specific condition/disease (e.g "Asthma", "Bronchitis")
    """
    #Clean Input and catch name if empty 
    name = name.strip().lower()
    if name == "":
        return {"error": "No name was given"}

    #search API by name

    url = "https://clinicaltables.nlm.nih.gov/api/conditions/v3/search?terms=" + name + "&df=consumer_name&ef=icd10cm_codes&maxList=5"
    try:
        response = requests.get(url)
        data = response.json()
    except:
        return {"error": "Could not reach the API. Try again in a minute, or ask me about a different condition/disease." }
    
    names = []
    for item in data[3]:                 # data[3] looks like [["Asthma"], ["Asthma - mild"], ...]
        names.append(item[0])          # pull the name out of each little list
    if len(names) == 0:
        return {"error": "No condition named " + name + " was found."}
    codes = data[2]["icd10cm_codes"]     # same order as names

    # Look for an exact match 
    found_name = ""
    code = ""
    for i in range(len(names)):
        if names[i].lower() == name.strip().lower():
            found_name = names[i]
            code = codes[i]

    # No exact match, but only one result 
    if found_name == "" and len(names) == 1:
        found_name = names[0]
        code = codes[0]

    # Still nothing picked so let the user choose
    if found_name == "":
        return {"did_you_mean": names, "message": "Several conditions match. Ask the user which one they mean."}

    if code is None:   #prevents AttributeError crash if there was no ICD-10 code,
        return {"error": "Clinical Tables has no ICD-10 code, so MedlinePlus can't look it up."}
    code = code.split(",")[0]

#Get MedlinePlus Page
    entry = get_entry(code)
    if entry == {}:
        return {"error": "Medline Plus has no page for " + found_name}

    summary = entry["summary"]["_value"]


    info = {
        "name": found_name,
        "code": code,
        "about": get_about(summary),
        "symptoms": get_section(summary, ["symptom", "signs", "problems can"]),
        "causes": get_section(summary, ["what causes", "causes of", "cause of"]),
        "prevention": get_section(summary, ["prevent"]),
    }

    for key in info:
        if info[key] == "":
            info[key] = "Not listed in MedlinePlus."

    return info



#AI assisted EXTRA TOOL 1 - symptom search
def find_conditions_by_symptom(symptom:str, body_system:str) -> dict:
    """Find conditions in one body system whose MedlinePlus summary mentions a symptom.

    Args:
        symptom: A short symptom word, e.g. 'cough' or 'rash'.
        body_system: Exactly one of: Respiratory, Heart & Blood Vessels, Digestive, Nervous System, Skin, Bones & Muscles.
    """

    symptom = symptom.strip().lower()
    if symptom == "":                   #empty system would match EVERY condtion (hidden wrong answer)
        return {"error": "No symptom was given"}

    letter = find_letter(body_system)
    if letter == "":
        return {"error": "'" + body_system + "' is not one of our body systems."}
    try:
        conditions = get_conditions(letter)      #condition name:ICD-10 code from clinicla tables
    except:
        return {"error":"Could not reach the Clinical Tables API."}

    matches = []                                   # names of conditions that mention the symptom
    checked = 0                                    # how many conditions we looked at
    with_data = 0                                  # how many of those actually had a MedlinePlus summary
    for name in conditions:
        if checked == 25:                          # stop at 25, to stay under MedlinePlus's 100 requests/minute limit
            break
        checked = checked + 1

        try:
            entry = get_entry(conditions[name])    # MedlinePlus info for this condition's code
        except:
            entry = {}                             # treat a failed request like "no data"
        if entry == {}:                            # no MedlinePlus page -> skip it
            continue

        with_data = with_data + 1
        summary = entry["summary"]["_value"]
        text = get_section(summary, ["symptom", "signs", "problems can"]) + get_about(summary)
        if symptom in text.lower():                # does the symptoms section or description mention it?
            matches.append(name)
    if with_data == 0:                             # nothing came back at all -> say so, don't claim "no matches"
        return {"error": "MedlinePlus did not return any data. Try again in a minute."}

    return {"symptom": symptom, "body_system": body_system, "checked": with_data, "matches": matches}

 #AI- Assisted - EXTRA TOOL 2 --- "number of conditions per catergory chart"
def count_conditions_by_system() -> dict:
    """Count how many conditions are in each of our 6 body systems, to compare body systems."""
    counts = {}                                    # will become {"Respiratory": 99, "Skin": 120, ...}
    for name in body_systems:                      # loop over our 6 body systems
        try:
            conditions = get_conditions(body_systems[name])
        except:
            return {"error": "Could not reach the Clinical Tables API."}
        counts[name] = len(conditions)             # how many conditions this body system has
    total = 0
    for name in counts:                            # add up all 6 counts
        total = total + counts[name]
    if total == 0:                                 # 0 everywhere means the API failed, not that there are no conditions
        return {"error": "The API returned no conditions. Try again in a minute."}

    return {"counts": counts, "total": total}


# Your agent goes here:
agent = Agent(
    "google:gemini-3.5-flash-lite",
    instructions=(
        "You are MedAgent, a calm and clear reference assistant for students studying diseases and conditions. "
        "Use your tools to look up real data instead of guessing: "
        "get_condition_info for one condition, list_conditions for a body system's conditions, "
        "find_conditions_by_symptom to search by symptom, and count_conditions_by_system to compare body systems. "
        "If get_condition_info returns did_you_mean, ask the user which one they mean, then call it again with their choice. "
        "If a tool returns an error or says a section is not listed, say so. Never fill in missing information yourself. "
        "Keep answers to 3-5 short sentences. Only talk about medical conditions. "
        "Never diagnose anyone; if someone describes their own symptoms, tell them to see a doctor."
    ),
    tools=[get_condition_info, list_conditions, find_conditions_by_symptom, count_conditions_by_system],
)

#Showing Steps + Results 
# steps = result.new_messages() from that question, tool_results = the list from "Collect the results"
def show_reply(reply, steps, tool_results):
    st.write(reply)                                            # result.output: the agent's written answer
    if len(tool_results) == 0:                                 # no tools used = no dropdowns
        return

    with st.expander("Steps the agent took"):
        # Canvas "Show the tool calls" loop, copied as it is
        for message in steps:
            for part in message.parts:
                if part.part_kind == "tool-call":
                    st.write("Called", part.tool_name, "with", part.args_as_dict())
                elif part.part_kind == "tool-return":
                    st.write(part.tool_name, "returned", part.content)

    with st.expander("Results"):
        # Canvas "Make it your own" pattern: check which tool each result came from
        for item in tool_results:
            result = item["result"]
            if "error" in result:                              # checked if any of our tools can return an error
                st.warning(result["error"])
            elif "did_you_mean" in result:                     # get_condition_info found several matches
                st.write("Did you mean:", result["did_you_mean"])
            elif item["tool"] == "get_condition_info":         # a paragraph or a list -> stacked sections
                st.subheader(result["name"] + " (" + result["code"] + ")")
                for section in ["About", "Symptoms", "Causes", "Prevention"]:
                    st.markdown("**" + section + "**")
                    st.markdown(result[section.lower()], unsafe_allow_html=True)   
            elif item["tool"] == "list_conditions":            # one key number + a list >> st.metric + st.dataframe
                st.metric(result["body_system"] + " conditions", result["count"])
                st.dataframe({"Condition": result["conditions"]})
            elif item["tool"] == "find_conditions_by_symptom": # one key number + a list >> st.metric + st.dataframe
                st.metric("Conditions mentioning '" + result["symptom"] + "' (out of " + str(result["checked"]) + " checked)", len(result["matches"]))
                st.dataframe({"Condition": result["matches"]})
            elif item["tool"] == "count_conditions_by_system": # a dictionary of numbers >> st.bar_chart
                chart = {"Body system": list(result["counts"].keys()), "Conditions": list(result["counts"].values())}
                st.bar_chart(chart, x="Body system", y="Conditions")


# =====================================================================
# SECTION 6:Agent Same pattern as our Lab 3 chatbot + Canvas "Collect the results"
# =====================================================================
st.title("MedAgent")
st.write("Ask about a condition, list a body system's conditions, search by symptom, or compare body systems!")

# New names (not "messages"/"memory"), because st.session_state is shared by ALL pages
if "agent_memory" not in st.session_state:
    st.session_state["agent_memory"] = []                      # agents memory
if "agent_messages" not in st.session_state:
    st.session_state["agent_messages"] = []                    # what the page shows

for message in st.session_state["agent_messages"]:            
    with st.chat_message(message["role"]):
        if message["role"] == "user":
            st.write(message["content"])
        else:
            show_reply(message["content"], message["steps"], message["tool_results"])

prompt = st.chat_input("Try: Which respiratory conditions have cough as a symptom?")
if prompt:
    with st.chat_message("user"):
        st.write(prompt)
    st.session_state["agent_messages"].append({"role": "user", "content": prompt})

    try:
        result = agent.run_sync(prompt, message_history=st.session_state["agent_memory"])
        reply = result.output
        st.session_state["agent_memory"] = result.all_messages()
        steps = result.new_messages()                          # every message from THIS question (for the Steps dropdown)

        # Canvas "Collect the results for your own display" loop
        tool_results = []
        for message in result.new_messages():
            for part in message.parts:
                if part.part_kind == "tool-return":
                    tool_results.append({"tool": part.tool_name, "result": part.content})
    except Exception :
        reply = "Sorry, something went wrong. DEBUG: " + str(error)   # TEMPORARY
        steps = []
        tool_results = []
    with st.chat_message("assistant"):
        show_reply(reply, steps, tool_results)
    # Canvas reminder: save tool_results (and steps) in st.session_state so the dropdowns still work after the next message
    st.session_state["agent_messages"].append({"role": "assistant", "content": reply, "steps": steps, "tool_results": tool_results})

