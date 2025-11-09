"""Streamlit frontend for GoodFoods reservation system."""
import streamlit as st
import httpx
import json
from datetime import datetime
import uuid

# Page config
st.set_page_config(
    page_title="GoodFoods Reservation Assistant",
    page_icon="🍽️",
    layout="wide"
)

# API endpoint
API_BASE_URL = st.sidebar.text_input("API URL", value="http://localhost:8000")

# Initialize session state
if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())
if "messages" not in st.session_state:
    st.session_state.messages = []
if "recommendations" not in st.session_state:
    st.session_state.recommendations = []
if "selected_venue" not in st.session_state:
    st.session_state.selected_venue = None
if "booking_modal" not in st.session_state:
    st.session_state.booking_modal = False

def call_chat_api(user_msg: str):
    """Call the orchestrator chat API."""
    try:
        response = httpx.post(
            f"{API_BASE_URL}/chat",
            json={
                "session_id": st.session_state.session_id,
                "user_msg": user_msg
            },
            timeout=30.0
        )
        response.raise_for_status()
        return response.json()
    except Exception as e:
        return {"reply": f"Error connecting to API: {str(e)}", "tool_result": None, "reasoning": None}

def format_datetime(dt_str: str) -> str:
    """Format ISO datetime string for display."""
    try:
        dt = datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
        return dt.strftime("%B %d, %Y at %I:%M %p")
    except:
        return dt_str

def display_venue_card(venue: dict):
    """Display a venue recommendation card."""
    col1, col2 = st.columns([3, 1])
    
    with col1:
        st.subheader(venue.get("name", "Unknown"))
        st.write(f"📍 {venue.get('address', '')}, {venue.get('city', '')}")
        st.write(f"🍴 {venue.get('cuisine', '')} | ⭐ {venue.get('rating', 'N/A')} | 💰 ${venue.get('avg_spend', 'N/A')}")
        if venue.get("tags"):
            tags_str = " | ".join(venue.get("tags", []))
            st.caption(f"Tags: {tags_str}")
    
    with col2:
        if st.button("Book", key=f"book_{venue.get('restaurant_id')}"):
            st.session_state.selected_venue = venue
            st.session_state.booking_modal = True
            st.rerun()

# Main UI
st.title("🍽️ GoodFoods Reservation Assistant")
st.markdown("Chat with me to find and book restaurants!")

# Sidebar
with st.sidebar:
    st.header("Session Info")
    st.write(f"Session ID: `{st.session_state.session_id[:8]}...`")
    if st.button("Clear Chat"):
        st.session_state.messages = []
        st.session_state.recommendations = []
        st.rerun()

# Chat interface
chat_container = st.container()

with chat_container:
    # Display chat history
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            # Display reasoning if available (for assistant messages)
            if msg.get("reasoning") and msg["role"] == "assistant":
                with st.expander("🧠 Thinking Process", expanded=False):
                    reasoning_display = msg['reasoning'].replace("[THINKING]", "").replace("[/THINKING]", "").strip()
                    st.markdown(reasoning_display)
            
            st.write(msg["content"])
            
            # Display tool results if available
            if msg.get("tool_result"):
                tool_result = msg["tool_result"]
                if tool_result.get("ok"):
                    if "venues" in tool_result:
                        st.session_state.recommendations = tool_result["venues"]
                    elif "reservation" in tool_result:
                        res = tool_result["reservation"]
                        st.success(f"✅ Reservation confirmed! ID: {res.get('id')}")

# Recommendations display
if st.session_state.recommendations:
    st.divider()
    st.header("Recommended Venues")
    
    for venue in st.session_state.recommendations:
        with st.expander(f"{venue.get('name')} - {venue.get('cuisine')} (Score: {venue.get('score', 0):.2f})"):
            col1, col2 = st.columns([2, 1])
            with col1:
                st.write(f"**Address:** {venue.get('address')}, {venue.get('city')}")
                st.write(f"**Rating:** ⭐ {venue.get('rating')}")
                st.write(f"**Average Spend:** ${venue.get('avg_spend')}")
                st.write(f"**Capacity:** {venue.get('capacity')} seats")
                if venue.get("tags"):
                    st.write(f"**Tags:** {', '.join(venue.get('tags', []))}")
            with col2:
                if st.button("Book This Venue", key=f"book_exp_{venue.get('restaurant_id')}"):
                    st.session_state.selected_venue = venue
                    st.session_state.booking_modal = True
                    st.rerun()

# Booking modal
if st.session_state.booking_modal and st.session_state.selected_venue:
    st.divider()
    st.header("Book Reservation")
    
    venue = st.session_state.selected_venue
    
    with st.form("booking_form"):
        st.write(f"**Restaurant:** {venue.get('name')}")
        
        col1, col2 = st.columns(2)
        with col1:
            party_size = st.number_input("Party Size", min_value=1, max_value=20, value=2)
            booking_date = st.date_input("Date", value=datetime.now().date())
        with col2:
            booking_time = st.time_input("Time", value=datetime.now().replace(hour=19, minute=0).time())
            customer_name = st.text_input("Your Name", value="")
        
        customer_phone = st.text_input("Phone Number", value="")
        customer_email = st.text_input("Email (optional)", value="")
        special_requests = st.text_area("Special Requests (optional)", value="")
        
        col1, col2 = st.columns(2)
        with col1:
            submit_booking = st.form_submit_button("Confirm Booking", type="primary")
        with col2:
            cancel_booking = st.form_submit_button("Cancel")
        
        if cancel_booking:
            st.session_state.booking_modal = False
            st.session_state.selected_venue = None
            st.rerun()
        
        if submit_booking:
            if not customer_name or not customer_phone:
                st.error("Please provide your name and phone number.")
            else:
                # Format datetime
                booking_datetime = datetime.combine(booking_date, booking_time).isoformat()
                
                # Create booking message
                booking_msg = f"Book {venue.get('name')} (restaurant_id: {venue.get('restaurant_id')}) for {party_size} people on {booking_datetime}. My name is {customer_name}, phone is {customer_phone}"
                if customer_email:
                    booking_msg += f", email is {customer_email}"
                if special_requests:
                    booking_msg += f". Special requests: {special_requests}"
                
                with st.spinner("Processing booking..."):
                    response = call_chat_api(booking_msg)
                    
                    st.session_state.messages.append({
                        "role": "user",
                        "content": booking_msg
                    })
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": response.get("reply", ""),
                        "reasoning": response.get("reasoning"),
                        "tool_result": response.get("tool_result")
                    })
                    
                    if response.get("tool_result") and response.get("tool_result").get("ok"):
                        st.success("✅ Booking confirmed!")
                        st.session_state.booking_modal = False
                        st.session_state.selected_venue = None
                        st.session_state.recommendations = []
                    else:
                        error_msg = response.get("tool_result", {}).get("message", "Booking failed")
                        st.error(f"❌ {error_msg}")
                
                st.rerun()

# Chat input
user_input = st.chat_input("Type your message here...")

if user_input:
    # Add user message to history
    st.session_state.messages.append({"role": "user", "content": user_input})
    
    # Show user message
    with st.chat_message("user"):
        st.write(user_input)
    
    # Get assistant response
    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            response = call_chat_api(user_input)
            reply = response.get("reply", "I'm sorry, I couldn't process that request.")
            reasoning = response.get("reasoning")
            
            # Display reasoning if available - show [THINKING] content prominently
            if reasoning:
                with st.expander("🧠 Thinking Process", expanded=True):
                    # Format reasoning nicely - preserve formatting
                    reasoning_display = reasoning.strip()
                    # Remove [THINKING] tags if present (shouldn't be, but just in case)
                    reasoning_display = reasoning_display.replace("[THINKING]", "").replace("[/THINKING]", "").strip()
                    # Preserve line breaks and formatting
                    st.markdown(reasoning_display)
            
            st.write(reply)
            
            # Handle tool results
            tool_result = response.get("tool_result")
            if tool_result:
                if tool_result.get("ok"):
                    if "venues" in tool_result:
                        venues = tool_result["venues"]
                        st.session_state.recommendations = venues
                        st.success(f"Found {len(venues)} recommendations!")
                    elif "reservation" in tool_result:
                        res = tool_result["reservation"]
                        st.success(f"✅ Reservation #{res.get('id')} confirmed!")
                        st.json(res)
                else:
                    st.error(f"Error: {tool_result.get('message', 'Unknown error')}")
            
            # Add assistant message to history
            st.session_state.messages.append({
                "role": "assistant",
                "content": reply,
                "reasoning": reasoning,
                "tool_result": tool_result
            })
    
    st.rerun()

