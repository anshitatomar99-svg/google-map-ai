import streamlit as st
import folium
from streamlit_folium import st_folium
from pydantic import BaseModel
from google import genai

# 1. Define the exact JSON structure we want Gemini to return
class Stop(BaseModel):
    day: int
    place_name: str
    latitude: float
    longitude: float
    description: str
    estimated_time: str

class RoadTripPlan(BaseModel):
    trip_title: str
    summary: str
    stops: list[Stop]

# 2. Page Configuration
st.set_page_config(page_title="Google Map AI", page_icon="🗺️", layout="wide")
st.title("🗺️ Google Map AI — Road Trip Planner")
st.caption("Powered by Gemini AI & Interactive Maps")

# Initialize Gemini Client using Streamlit Secrets
client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])

# 3. Sidebar Inputs
with st.sidebar:
    st.header("Plan Your Trip")
    start_city = st.text_input("Start Location", placeholder="e.g., Haridwar")
    destination = st.text_input("Destination", placeholder="e.g., Dehradun")
    days = st.slider("Trip Duration (Days)", 1, 7, 3)
    interests = st.multiselect(
        "Interests",
        ["Scenic Views", "Local Food", "Adventure", "Temples & Culture", "Hidden Gems", "Budget-Friendly"],
        default=["Scenic Views", "Local Food"]
    )
    generate_btn = st.button("Generate Route 🚀", type="primary", use_container_width=True)

# 4. Call Gemini API with automatic model fallback
if generate_btn:
    if not start_city or not destination:
        st.warning("Please enter both a start location and a destination.")
    else:
        with st.spinner("Planning your route and finding coordinates..."):
            interest_text = ", ".join(interests) if interests else "general sightseeing"
            prompt = (
                f"Plan a {days}-day road trip from {start_city} to {destination}. "
                f"Focus on these interests: {interest_text}. "
                f"Include 4 to 6 key stops in geographical order from start to destination, "
                f"with accurate real-world latitude and longitude coordinates for each stop."
            )

            models_to_try = ["gemini-3.5-flash-lite", "gemini-4-hydrogen"]
            success = False
            last_error = None

            for model_name in models_to_try:
                try:
                    interaction = client.interactions.create(
                        model=model_name,
                        input=prompt,
                        generation_config={"thinking_level": "low"},
                        response_format={
                            "type": "text",
                            "mime_type": "application/json",
                            "schema": RoadTripPlan.model_json_schema(),
                        },
                    )
                    st.session_state["trip_plan"] = RoadTripPlan.model_validate_json(
                        interaction.output_text
                    )
                    success = True
                    break
                except Exception as e:
                    last_error = e
                    continue

            if not success:
                st.error(f"All models are currently busy. Last error: {last_error}")

# 5. Display Map & Itinerary (persists across Streamlit reruns)
if "trip_plan" in st.session_state:
    plan: RoadTripPlan = st.session_state["trip_plan"]
    st.subheader(plan.trip_title)
    st.write(plan.summary)

    col1, col2 = st.columns([3, 2])

    with col1:
        first_stop = plan.stops[0]
        m = folium.Map(location=[first_stop.latitude, first_stop.longitude], zoom_start=7)

        route_coords = []
        for idx, stop in enumerate(plan.stops, start=1):
            coord = [stop.latitude, stop.longitude]
            route_coords.append(coord)
            folium.Marker(
                location=coord,
                popup=f"<b>Day {stop.day}: {stop.place_name}</b><br>{stop.description}",
                tooltip=f"{idx}. {stop.place_name}",
                icon=folium.Icon(color="blue", icon="info-sign"),
            ).add_to(m)

        # Draw a line connecting the stops in order
        folium.PolyLine(route_coords, color="#4285F4", weight=4, opacity=0.8).add_to(m)

        # Fit map bounds to show all stops cleanly
        m.fit_bounds(route_coords)
        st_folium(m, width=None, height=500, returned_objects=[])

    with col2:
        st.markdown("### 📍 Stop-by-Stop Itinerary")
        for idx, stop in enumerate(plan.stops, start=1):
            with st.expander(f"Day {stop.day} — {idx}. {stop.place_name}", expanded=(idx == 1)):
                st.write(stop.description)
                st.caption(f"⏱️ Recommended time: {stop.estimated_time}")
                st.caption(f"🌐 Coordinates: {stop.latitude:.4f}, {stop.longitude:.4f}")
else:
    st.info("Enter your start location and destination in the sidebar to generate an AI-powered road trip map.")