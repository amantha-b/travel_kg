import streamlit as st
import requests
from bs4 import BeautifulSoup
import pandas as pd
import networkx as nx
import matplotlib.pyplot as plt
from datetime import datetime, timedelta
import time
import re

# Set up the page
st.set_page_config(page_title="Live Event Travel Planner", layout="wide")
st.title("🎭 Live Event Travel Planner - Real Events from Eventbrite")

# Initialize session state
if 'itinerary' not in st.session_state:
    st.session_state.itinerary = None
if 'user_data' not in st.session_state:
    st.session_state.user_data = {}
if 'events_data' not in st.session_state:
    st.session_state.events_data = {}

# Sample destination attractions (we'll keep this static)
DESTINATION_ATTRACTIONS = {
    "New York": [
        {"name": "Statue of Liberty", "type": "landmark", "cost": 24, "duration": 3, "category": "must-see"},
        {"name": "Central Park", "type": "park", "cost": 0, "duration": 4, "category": "nature"},
        {"name": "Metropolitan Museum", "type": "museum", "cost": 25, "duration": 4, "category": "art"},
        {"name": "Times Square", "type": "landmark", "cost": 0, "duration": 2, "category": "modern"},
        {"name": "Brooklyn Bridge", "type": "landmark", "cost": 0, "duration": 2, "category": "historical"},
        {"name": "High Line Park", "type": "park", "cost": 0, "duration": 2, "category": "nature"}
    ],
    "Los Angeles": [
        {"name": "Hollywood Walk of Fame", "type": "landmark", "cost": 0, "duration": 2, "category": "entertainment"},
        {"name": "Santa Monica Pier", "type": "landmark", "cost": 0, "duration": 3, "category": "beach"},
        {"name": "Getty Center", "type": "museum", "cost": 0, "duration": 4, "category": "art"},
        {"name": "Griffith Observatory", "type": "landmark", "cost": 0, "duration": 3, "category": "science"},
        {"name": "Venice Beach", "type": "beach", "cost": 0, "duration": 3, "category": "beach"}
    ],
    "Chicago": [
        {"name": "Millennium Park", "type": "park", "cost": 0, "duration": 2, "category": "nature"},
        {"name": "Art Institute of Chicago", "type": "museum", "cost": 25, "duration": 4, "category": "art"},
        {"name": "Navy Pier", "type": "landmark", "cost": 0, "duration": 3, "category": "entertainment"},
        {"name": "Willis Tower Skydeck", "type": "landmark", "cost": 28, "duration": 2, "category": "modern"},
        {"name": "Magnificent Mile", "type": "shopping", "cost": 0, "duration": 3, "category": "shopping"}
    ]
}

def scrape_eventbrite_events(city, max_events=20):
    """Scrape real events from Eventbrite for a given city"""
    events = []
    
    # Eventbrite search URL for the city
    search_url = f"https://www.eventbrite.com/d/{city.replace(' ', '-')}--{city.replace(' ', '-').lower()}/all-events/"
    
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        
        response = requests.get(search_url, headers=headers, timeout=10)
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Find event cards - Eventbrite structure
        event_cards = soup.find_all('div', class_=lambda x: x and 'event-card' in x) or \
                     soup.find_all('div', class_=lambda x: x and 'discover-search-desktop-card' in x)
        
        if not event_cards:
            # Alternative selectors
            event_cards = soup.find_all('div', attrs={'data-testid': 'organizer-profile-event-card'})
        
        for card in event_cards[:max_events]:
            try:
                event_data = {}
                
                # Extract event name
                name_elem = card.find('h3') or card.find('h2') or card.find(['div', 'span'], class_=lambda x: x and 'event-title' in str(x).lower())
                if name_elem:
                    event_data['name'] = name_elem.get_text().strip()
                else:
                    continue
                
                # Extract date
                date_elem = card.find('time') or card.find(['div', 'span'], class_=lambda x: x and 'date' in str(x).lower())
                if date_elem:
                    event_data['date'] = date_elem.get_text().strip()
                else:
                    event_data['date'] = "Date not specified"
                
                # Extract location
                location_elem = card.find(['div', 'span'], class_=lambda x: x and 'location' in str(x).lower())
                if location_elem:
                    event_data['location'] = location_elem.get_text().strip()
                else:
                    event_data['location'] = city
                
                # Extract price (this is tricky as Eventbrite often hides it)
                price_elem = card.find(['div', 'span'], class_=lambda x: x and 'price' in str(x).lower())
                if price_elem:
                    price_text = price_elem.get_text().strip()
                    # Try to extract price numbers
                    price_match = re.search(r'\$?(\d+)', price_text)
                    if price_match:
                        event_data['cost'] = int(price_match.group(1))
                    else:
                        event_data['cost'] = 0  # Free or price not found
                else:
                    event_data['cost'] = 0
                
                # Estimate duration and category
                event_data['duration'] = 2  # Default 2 hours
                event_data['category'] = "entertainment"  # Default category
                
                # Determine category based on event name
                name_lower = event_data['name'].lower()
                if any(word in name_lower for word in ['concert', 'music', 'band', 'dj']):
                    event_data['category'] = "music"
                elif any(word in name_lower for word in ['food', 'wine', 'beer', 'tasting', 'cooking']):
                    event_data['category'] = "food"
                elif any(word in name_lower for word in ['art', 'gallery', 'exhibition', 'museum']):
                    event_data['category'] = "art"
                elif any(word in name_lower for word in ['comedy', 'improv', 'stand-up']):
                    event_data['category'] = "comedy"
                elif any(word in name_lower for word in ['theater', 'play', 'drama', 'broadway']):
                    event_data['category'] = "theater"
                elif any(word in name_lower for word in ['sports', 'fitness', 'yoga', 'marathon']):
                    event_data['category'] = "sports"
                elif any(word in name_lower for word in ['tech', 'startup', 'business', 'networking']):
                    event_data['category'] = "business"
                
                events.append(event_data)
                
            except Exception as e:
                continue
                
    except Exception as e:
        st.warning(f"Could not fetch live events for {city}. Using sample events instead.")
        # Return sample events if scraping fails
        events = get_sample_events(city)
    
    return events

def get_sample_events(city):
    """Return sample events when scraping fails"""
    sample_events = {
        "New York": [
            {"name": "Broadway Show - The Lion King", "date": "Next Friday", "location": "Times Square", "cost": 89, "duration": 3, "category": "theater"},
            {"name": "Comedy Cellar Stand-up Night", "date": "This Saturday", "location": "Greenwich Village", "cost": 25, "duration": 2, "category": "comedy"},
            {"name": "Jazz Night at Blue Note", "date": "Tomorrow", "location": "West Village", "cost": 35, "duration": 3, "category": "music"},
            {"name": "Food Tour of Little Italy", "date": "This Weekend", "location": "Little Italy", "cost": 65, "duration": 3, "category": "food"},
            {"name": "Central Park Photography Workshop", "date": "Sunday", "location": "Central Park", "cost": 45, "duration": 2, "category": "workshop"}
        ],
        "Los Angeles": [
            {"name": "Hollywood Comedy Show", "date": "Friday Night", "location": "Hollywood", "cost": 30, "duration": 2, "category": "comedy"},
            {"name": "Santa Monica Beach Yoga", "date": "Saturday Morning", "location": "Santa Monica", "cost": 20, "duration": 2, "category": "fitness"},
            {"name": "LA Food Festival", "date": "This Weekend", "location": "Downtown LA", "cost": 40, "duration": 4, "category": "food"},
            {"name": "Sunset Concert Series", "date": "Sunday Evening", "location": "Venice Beach", "cost": 25, "duration": 3, "category": "music"}
        ],
        "Chicago": [
            {"name": "Blues Night at Kingston Mines", "date": "Tonight", "location": "Lincoln Park", "cost": 15, "duration": 3, "category": "music"},
            {"name": "Chicago Architecture Tour", "date": "Saturday", "location": "River North", "cost": 35, "duration": 3, "category": "tour"},
            {"name": "Deep Dish Pizza Making Class", "date": "This Weekend", "location": "West Loop", "cost": 55, "duration": 2, "category": "food"},
            {"name": "Improv Comedy at Second City", "date": "Friday Night", "location": "Old Town", "cost": 45, "duration": 2, "category": "comedy"}
        ]
    }
    return sample_events.get(city, [])

def create_travel_knowledge_graph(destination, events, user_preferences):
    """Create a knowledge graph for the destination with real events"""
    G = nx.Graph()
    
    # Add user node
    G.add_node("user", type="user", budget=user_preferences['budget'], days=user_preferences['days'])
    
    # Add attractions
    for attr in DESTINATION_ATTRACTIONS[destination]:
        G.add_node(attr['name'], type="attraction", **attr)
        G.add_edge("user", attr['name'], relation="interested_in", weight=0.5)
    
    # Add real events from Eventbrite
    for event in events:
        event_node_name = f"Event: {event['name']}"
        G.add_node(event_node_name, type="event", **event)
        G.add_edge("user", event_node_name, relation="available", weight=0.7)
    
    # Add similarity relationships
    for i, attr1 in enumerate(DESTINATION_ATTRACTIONS[destination]):
        for j, attr2 in enumerate(DESTINATION_ATTRACTIONS[destination]):
            if i < j and attr1['category'] == attr2['category']:
                G.add_edge(attr1['name'], attr2['name'], relation="similar", weight=0.8)
    
    return G

def generate_smart_itinerary(destination, days, budget, preferences, events):
    """Generate itinerary with real events"""
    daily_budget = budget / days
    itinerary = {}
    
    # Filter events by user preferences
    preferred_categories = [cat for cat, selected in preferences.items() if selected]
    filtered_events = [event for event in events if event['category'] in preferred_categories]
    
    # Sort attractions by cost and match with preferences
    attractions = [attr for attr in DESTINATION_ATTRACTIONS[destination] 
                  if attr['category'] in preferred_categories]
    attractions.sort(key=lambda x: x['cost'])
    
    # Plan each day
    for day in range(1, days + 1):
        day_plan = []
        day_budget_remaining = daily_budget
        day_hours_remaining = 8
        
        # Try to add an event for this day
        event_added = False
        for event in filtered_events:
            if (event['cost'] <= day_budget_remaining and 
                event['duration'] <= day_hours_remaining and
                not any(event['name'] in item['activity'] for sublist in itinerary.values() for item in sublist)):
                
                day_plan.append({
                    "time": "Evening",
                    "activity": event['name'],
                    "type": "event",
                    "cost": event['cost'],
                    "duration": event['duration'],
                    "category": event['category'],
                    "location": event.get('location', destination),
                    "date": event.get('date', 'Check website')
                })
                day_budget_remaining -= event['cost']
                day_hours_remaining -= event['duration']
                event_added = True
                break
        
        # Add attractions for the day
        for attraction in attractions:
            if (attraction['cost'] <= day_budget_remaining and 
                attraction['duration'] <= day_hours_remaining and
                not any(attraction['name'] in item['activity'] for sublist in itinerary.values() for item in sublist)):
                
                time_slot = "Morning" if day_hours_remaining > 4 else "Afternoon"
                day_plan.append({
                    "time": time_slot,
                    "activity": attraction['name'],
                    "type": "attraction",
                    "cost": attraction['cost'],
                    "duration": attraction['duration'],
                    "category": attraction['category'],
                    "location": destination
                })
                day_budget_remaining -= attraction['cost']
                day_hours_remaining -= attraction['duration']
        
        itinerary[f"Day {day}"] = day_plan
    
    return itinerary

def display_live_itinerary(itinerary, destination, days, budget, events):
    """Display the itinerary with live events"""
    st.header(f"🗓️ Your {days}-Day {destination} Itinerary with Live Events")
    
    # Show live events first
    st.subheader("🎭 Live Events Found:")
    event_df = pd.DataFrame(events)
    if not event_df.empty:
        st.dataframe(event_df[['name', 'date', 'location', 'cost', 'category']], use_container_width=True)
    
    total_cost = 0
    total_activities = 0
    
    for day, plans in itinerary.items():
        st.subheader(f"**{day}**")
        
        if not plans:
            st.write("Free day - explore at your own pace!")
            continue
            
        day_cost = sum(item['cost'] for item in plans)
        total_cost += day_cost
        
        for activity in plans:
            total_activities += 1
            emoji = "🎭" if activity['type'] == 'event' else "📍"
            cost_display = f"${activity['cost']}" if activity['cost'] > 0 else "Free"
            
            col1, col2, col3 = st.columns([3, 2, 1])
            with col1:
                st.write(f"{emoji} **{activity['activity']}**")
                st.caption(f"📍 {activity.get('location', destination)}")
                if activity['type'] == 'event':
                    st.caption(f"📅 {activity.get('date', 'Check event details')}")
            with col2:
                st.write(f"⏱️ {activity['duration']}h | {activity['time']}")
                st.caption(f"#{activity['category']}")
            with col3:
                st.write(f"💰 {cost_display}")
            
            st.divider()
    
    # Summary
    st.success(f"**Trip Summary:** {total_activities} activities | Total Cost: ${total_cost} | Remaining Budget: ${budget - total_cost}")

def visualize_travel_graph(G, destination):
    """Visualize the travel knowledge graph"""
    st.header("📊 Travel Knowledge Graph with Live Events")
    
    fig, ax = plt.subplots(figsize=(14, 10))
    
    pos = nx.spring_layout(G, k=3, iterations=50)
    
    # Color nodes by type
    node_colors = []
    node_sizes = []
    for node in G.nodes():
        if G.nodes[node]['type'] == 'user':
            node_colors.append('lightblue')
            node_sizes.append(2000)
        elif G.nodes[node]['type'] == 'attraction':
            node_colors.append('lightgreen')
            node_sizes.append(1500)
        else:  # event
            node_colors.append('lightcoral')
            node_sizes.append(1200)
    
    # Draw the graph
    nx.draw(G, pos, 
            with_labels=True, 
            labels={node: node if len(node) < 25 else node[:22] + "..." for node in G.nodes()},
            node_color=node_colors, 
            node_size=node_sizes,
            font_size=7, 
            font_weight='bold',
            edge_color='gray',
            width=1.5,
            alpha=0.8,
            ax=ax)
    
    ax.set_title(f"Live Travel Knowledge Graph: {destination}\n(Blue=User, Green=Attractions, Red=Live Events)", fontsize=12)
    st.pyplot(fig)

# Main application
def main():
    st.sidebar.header("✈️ Travel Preferences")
    
    # Step 1: Destination
    destination = st.sidebar.selectbox(
        "Choose your destination:",
        ["New York", "Los Angeles", "Chicago"]
    )
    
    # Step 2: Trip duration
    days = st.sidebar.slider(
        "Trip duration (days):",
        min_value=1, max_value=7, value=3
    )
    
    # Step 3: Budget
    budget = st.sidebar.number_input(
        "Total budget (USD):",
        min_value=100, max_value=5000, value=500, step=50
    )
    
    # Step 4: Interests
    st.sidebar.subheader("Your Interests")
    preferences = {
        "music": st.sidebar.checkbox("Music Events", True),
        "food": st.sidebar.checkbox("Food & Dining", True),
        "art": st.sidebar.checkbox("Art & Culture", True),
        "comedy": st.sidebar.checkbox("Comedy Shows", False),
        "theater": st.sidebar.checkbox("Theater", False),
        "sports": st.sidebar.checkbox("Sports & Fitness", False),
        "business": st.sidebar.checkbox("Business & Tech", False)
    }
    
    # Scrape events when destination changes or button clicked
    if st.sidebar.button("🔍 Scrape Live Events", type="primary") or destination not in st.session_state.events_data:
        with st.spinner(f"Scraping live events in {destination}..."):
            events = scrape_eventbrite_events(destination, max_events=15)
            st.session_state.events_data[destination] = events
            st.sidebar.success(f"Found {len(events)} live events!")
    
    # Generate itinerary button
    if st.sidebar.button("🎯 Generate Smart Itinerary", type="secondary"):
        if destination in st.session_state.events_data:
            with st.spinner("Creating your perfect itinerary with live events..."):
                st.session_state.user_data = {
                    'destination': destination,
                    'days': days,
                    'budget': budget,
                    'preferences': preferences
                }
                
                st.session_state.itinerary = generate_smart_itinerary(
                    destination, days, budget, preferences, 
                    st.session_state.events_data[destination]
                )
    
    # Display results
    if st.session_state.itinerary and st.session_state.user_data.get('destination') == destination:
        display_live_itinerary(
            st.session_state.itinerary,
            destination,
            days,
            budget,
            st.session_state.events_data[destination]
        )
        
        # Show knowledge graph
        G = create_travel_knowledge_graph(
            destination,
            st.session_state.events_data[destination],
            st.session_state.user_data
        )
        visualize_travel_graph(G, destination)
        
    else:
        # Welcome message
        st.markdown("""
        ## 🎭 Live Event Travel Planner
        
        **How it works:**
        1. Choose your destination city
        2. Click **"Scrape Live Events"** to find real events from Eventbrite
        3. Set your trip duration and budget
        4. Select your interests
        5. Generate your personalized itinerary!
        
        *We'll find real events happening during your trip and create a perfect schedule.*
        """)
        
        # Show current events if available
        if destination in st.session_state.events_data:
            st.subheader(f"🎯 Live Events Found in {destination}")
            events_df = pd.DataFrame(st.session_state.events_data[destination])
            st.dataframe(events_df[['name', 'date', 'location', 'cost', 'category']], use_container_width=True)

if __name__ == "__main__":
    main()# FILE: app.py
import streamlit as st
import requests
from bs4 import BeautifulSoup
import pandas as pd
import networkx as nx
import matplotlib.pyplot as plt
from datetime import datetime, timedelta
import time
import re

# Set up the page with better UI
st.set_page_config(
    page_title="🌍 Smart Travel Planner", 
    layout="wide",
    page_icon="🌍"
)

# Custom CSS for better styling
st.markdown("""
<style>
    .main-header {
        font-size: 3rem !important;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .sub-header {
        font-size: 1.8rem !important;
        font-weight: bold;
        color: #2e86ab;
        margin-top: 2rem;
        margin-bottom: 1rem;
    }
    .section-header {
        font-size: 1.5rem !important;
        font-weight: bold;
        color: #ff6b6b;
        margin-top: 1.5rem;
        margin-bottom: 1rem;
    }
    .info-text {
        font-size: 1.2rem !important;
        line-height: 1.6;
    }
    .stButton button {
        font-size: 1.2rem !important;
        padding: 0.5rem 2rem;
    }
    .stSelectbox, .stDateInput, .stNumberInput, .stSlider {
        font-size: 1.2rem !important;
    }
    .recommendation-card {
        background-color: #f0f8ff;
        padding: 1.5rem;
        border-radius: 10px;
        border-left: 5px solid #1f77b4;
        margin: 1rem 0;
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state
if 'itinerary' not in st.session_state:
    st.session_state.itinerary = None
if 'user_data' not in st.session_state:
    st.session_state.user_data = {}
if 'events_data' not in st.session_state:
    st.session_state.events_data = {}

# Famous restaurants database for major cities
FAMOUS_RESTAURANTS = {
    "new york": {
        "breakfast": [
            {"name": "Balthazar Restaurant", "cuisine": "French", "price": "$$", "neighborhood": "SoHo"},
            {"name": "Russ & Daughters", "cuisine": "Jewish Deli", "price": "$$", "neighborhood": "Lower East Side"},
            {"name": "Sarabeth's", "cuisine": "American", "price": "$$", "neighborhood": "Upper West Side"}
        ],
        "lunch": [
            {"name": "Katz's Delicatessen", "cuisine": "Jewish Deli", "price": "$$", "neighborhood": "Lower East Side"},
            {"name": "Joe's Pizza", "cuisine": "Pizza", "price": "$", "neighborhood": "Greenwich Village"},
            {"name": "Shake Shack", "cuisine": "American", "price": "$$", "neighborhood": "Madison Square Park"}
        ],
        "dinner": [
            {"name": "Carbone", "cuisine": "Italian", "price": "$$$", "neighborhood": "Greenwich Village"},
            {"name": "Le Bernardin", "cuisine": "French Seafood", "price": "$$$$", "neighborhood": "Midtown"},
            {"name": "Peter Luger Steak House", "cuisine": "Steakhouse", "price": "$$$$", "neighborhood": "Brooklyn"}
        ]
    },
    "paris": {
        "breakfast": [
            {"name": "Café de Flore", "cuisine": "French", "price": "$$", "neighborhood": "Saint-Germain-des-Prés"},
            {"name": "Ladurée", "cuisine": "French Patisserie", "price": "$$", "neighborhood": "Champs-Élysées"},
            {"name": "Angelina", "cuisine": "French Tea Room", "price": "$$", "neighborhood": "Rue de Rivoli"}
        ],
        "lunch": [
            {"name": "Le Comptoir du Relais", "cuisine": "French Bistro", "price": "$$", "neighborhood": "Saint-Germain"},
            {"name": "Bouillon Chartier", "cuisine": "Traditional French", "price": "$", "neighborhood": "9th Arrondissement"},
            {"name": "L'As du Fallafel", "cuisine": "Middle Eastern", "price": "$", "neighborhood": "Le Marais"}
        ],
        "dinner": [
            {"name": "Tour d'Argent", "cuisine": "French Haute Cuisine", "price": "$$$$", "neighborhood": "5th Arrondissement"},
            {"name": "Septime", "cuisine": "Modern French", "price": "$$$", "neighborhood": "11th Arrondissement"},
            {"name": "Frenchie", "cuisine": "French Contemporary", "price": "$$$", "neighborhood": "2nd Arrondissement"}
        ]
    },
    "london": {
        "breakfast": [
            {"name": "The Wolseley", "cuisine": "European", "price": "$$", "neighborhood": "Mayfair"},
            {"name": "Dishoom", "cuisine": "Indian", "price": "$$", "neighborhood": "Covent Garden"},
            {"name": "Granger & Co", "cuisine": "Australian", "price": "$$", "neighborhood": "Notting Hill"}
        ],
        "lunch": [
            {"name": "Borough Market", "cuisine": "Various", "price": "$$", "neighborhood": "London Bridge"},
            {"name": "Flat Iron", "cuisine": "Steak", "price": "$$", "neighborhood": "Covent Garden"},
            {"name": "Franco Manca", "cuisine": "Pizza", "price": "$", "neighborhood": "Brixton"}
        ],
        "dinner": [
            {"name": "The Ledbury", "cuisine": "Modern European", "price": "$$$$", "neighborhood": "Notting Hill"},
            {"name": "Duck & Waffle", "cuisine": "British", "price": "$$$", "neighborhood": "City of London"},
            {"name": "Hawksmoor", "cuisine": "Steakhouse", "price": "$$$", "neighborhood": "Covent Garden"}
        ]
    },
    "tokyo": {
        "breakfast": [
            {"name": "Tsukiji Outer Market", "cuisine": "Japanese Seafood", "price": "$$", "neighborhood": "Tsukiji"},
            {"name": "Bills", "cuisine": "Australian", "price": "$$", "neighborhood": "Omotesando"},
            {"name": "Sukiyabashi Jiro", "cuisine": "Sushi", "price": "$$$$", "neighborhood": "Ginza"}
        ],
        "lunch": [
            {"name": "Ichiran Ramen", "cuisine": "Ramen", "price": "$", "neighborhood": "Shibuya"},
            {"name": "Uobei Sushi", "cuisine": "Sushi", "price": "$", "neighborhood": "Shibuya"},
            {"name": "Tonkatsu Maisen", "cuisine": "Tonkatsu", "price": "$$", "neighborhood": "Harajuku"}
        ],
        "dinner": [
            {"name": "Sukiyabashi Jiro", "cuisine": "Sushi", "price": "$$$$", "neighborhood": "Ginza"},
            {"name": "Robot Restaurant", "cuisine": "Japanese Entertainment", "price": "$$$", "neighborhood": "Shinjuku"},
            {"name": "Gonpachi", "cuisine": "Japanese", "price": "$$", "neighborhood": "Roppongi"}
        ]
    },
    "rome": {
        "breakfast": [
            {"name": "Roscioli Caffè", "cuisine": "Italian Cafe", "price": "$$", "neighborhood": "Campo de' Fiori"},
            {"name": "Sant'Eustachio Il Caffè", "cuisine": "Italian Coffee", "price": "$$", "neighborhood": "Pantheon"},
            {"name": "Pasticceria Regoli", "cuisine": "Italian Pastry", "price": "$", "neighborhood": "Termini"}
        ],
        "lunch": [
            {"name": "Da Enzo", "cuisine": "Roman", "price": "$$", "neighborhood": "Trastevere"},
            {"name": "Pizzeria da Baffetto", "cuisine": "Pizza", "price": "$", "neighborhood": "Navona"},
            {"name": "Trattoria Luzzi", "cuisine": "Roman", "price": "$$", "neighborhood": "Celio"}
        ],
        "dinner": [
            {"name": "La Pergola", "cuisine": "Italian Fine Dining", "price": "$$$$", "neighborhood": "Monte Mario"},
            {"name": "Roscioli", "cuisine": "Roman", "price": "$$$", "neighborhood": "Campo de' Fiori"},
            {"name": "Armando al Pantheon", "cuisine": "Roman", "price": "$$$", "neighborhood": "Pantheon"}
        ]
    }
}

def get_restaurant_recommendation(city, meal_type):
    """Get famous restaurant recommendation based on city and meal type"""
    city_lower = city.lower()
    
    # Find the best matching city
    best_match = None
    for known_city in FAMOUS_RESTAURANTS.keys():
        if known_city in city_lower or city_lower in known_city:
            best_match = known_city
            break
    
    if best_match and meal_type in FAMOUS_RESTAURANTS[best_match]:
        restaurants = FAMOUS_RESTAURANTS[best_match][meal_type]
        if restaurants:
            return restaurants[0]  # Return the first recommendation
    
    # Fallback recommendations for unknown cities
    fallback_restaurants = {
        "breakfast": {"name": "Local Cafe", "cuisine": "International", "price": "$$", "neighborhood": "City Center"},
        "lunch": {"name": "Popular Local Restaurant", "cuisine": "Local Cuisine", "price": "$$", "neighborhood": "Downtown"},
        "dinner": {"name": "Fine Dining Experience", "cuisine": "International", "price": "$$$", "neighborhood": "City Center"}
    }
    return fallback_restaurants.get(meal_type, fallback_restaurants["lunch"])

def scrape_eventbrite_events(city, max_events=15):
    """Scrape real events from Eventbrite for a given city"""
    events = []
    
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        
        # Eventbrite search URL
        search_url = f"https://www.eventbrite.com/d/{city.replace(' ', '-')}--{city.replace(' ', '-').lower()}/all-events/"
        
        response = requests.get(search_url, headers=headers, timeout=10)
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Try different selectors for event cards
        event_cards = (soup.find_all('div', class_=lambda x: x and 'event-card' in x) or 
                      soup.find_all('div', class_=lambda x: x and 'discover-search-desktop-card' in x) or
                      soup.find_all('div', attrs={'data-testid': 'organizer-profile-event-card'}))
        
        for card in event_cards[:max_events]:
            try:
                event_data = {}
                
                # Extract event name
                name_elem = card.find('h3') or card.find('h2') or card.find(['div', 'span'], class_=lambda x: x and 'event-title' in str(x).lower())
                if name_elem:
                    event_data['name'] = name_elem.get_text().strip()
                else:
                    continue
                
                # Extract date
                date_elem = card.find('time') or card.find(['div', 'span'], class_=lambda x: x and 'date' in str(x).lower())
                event_data['date'] = date_elem.get_text().strip() if date_elem else "Check website for dates"
                
                # Extract location
                location_elem = card.find(['div', 'span'], class_=lambda x: x and 'location' in str(x).lower())
                event_data['location'] = location_elem.get_text().strip() if location_elem else city
                
                # Extract price
                price_elem = card.find(['div', 'span'], class_=lambda x: x and 'price' in str(x).lower())
                if price_elem:
                    price_text = price_elem.get_text().strip()
                    price_match = re.search(r'\$?(\d+)', price_text)
                    event_data['cost'] = int(price_match.group(1)) if price_match else 0
                else:
                    event_data['cost'] = 0
                
                # Estimate duration and determine meal time
                event_data['duration'] = 2
                event_data['category'] = "entertainment"
                
                # Determine category and meal time
                name_lower = event_data['name'].lower()
                if any(word in name_lower for word in ['concert', 'music', 'band', 'dj']):
                    event_data['category'] = "music"
                    event_data['meal_time'] = "dinner"
                elif any(word in name_lower for word in ['food', 'wine', 'beer', 'tasting', 'cooking']):
                    event_data['category'] = "food"
                    event_data['meal_time'] = "lunch"
                elif any(word in name_lower for word in ['art', 'gallery', 'exhibition', 'museum']):
                    event_data['category'] = "art"
                    event_data['meal_time'] = "lunch"
                elif any(word in name_lower for word in ['comedy', 'improv', 'stand-up']):
                    event_data['category'] = "comedy"
                    event_data['meal_time'] = "dinner"
                elif any(word in name_lower for word in ['theater', 'play', 'drama', 'broadway']):
                    event_data['category'] = "theater"
                    event_data['meal_time'] = "dinner"
                elif any(word in name_lower for word in ['sports', 'fitness', 'yoga', 'marathon']):
                    event_data['category'] = "sports"
                    event_data['meal_time'] = "lunch"
                else:
                    event_data['meal_time'] = "lunch"
                
                events.append(event_data)
                
            except Exception as e:
                continue
                
    except Exception as e:
        st.warning(f"Could not fetch live events for {city}. Using sample events instead.")
        events = get_sample_events(city)
    
    return events

def get_sample_events(city):
    """Return sample events when scraping fails"""
    sample_events = {
        "new york": [
            {"name": "Broadway Show - The Lion King", "date": "Next Friday", "location": "Times Square", "cost": 89, "duration": 3, "category": "theater", "meal_time": "dinner"},
            {"name": "Comedy Cellar Stand-up Night", "date": "This Saturday", "location": "Greenwich Village", "cost": 25, "duration": 2, "category": "comedy", "meal_time": "dinner"},
            {"name": "Metropolitan Museum Tour", "date": "Tomorrow", "location": "Upper East Side", "cost": 25, "duration": 3, "category": "art", "meal_time": "lunch"},
            {"name": "Central Park Food Festival", "date": "This Weekend", "location": "Central Park", "cost": 45, "duration": 4, "category": "food", "meal_time": "lunch"}
        ],
        "paris": [
            {"name": "Louvre Museum Guided Tour", "date": "Next Week", "location": "Louvre", "cost": 30, "duration": 3, "category": "art", "meal_time": "lunch"},
            {"name": "Seine River Cruise", "date": "This Weekend", "location": "Seine River", "cost": 25, "duration": 2, "category": "sightseeing", "meal_time": "dinner"},
            {"name": "Eiffel Tower Light Show", "date": "Tonight", "location": "Champ de Mars", "cost": 15, "duration": 1, "category": "entertainment", "meal_time": "dinner"}
        ],
        "london": [
            {"name": "West End Theater Show", "date": "Friday Night", "location": "West End", "cost": 65, "duration": 3, "category": "theater", "meal_time": "dinner"},
            {"name": "British Museum Exhibition", "date": "This Weekend", "location": "Bloomsbury", "cost": 20, "duration": 3, "category": "art", "meal_time": "lunch"},
            {"name": "Thames River Walk", "date": "Saturday", "location": "River Thames", "cost": 0, "duration": 2, "category": "sightseeing", "meal_time": "lunch"}
        ]
    }
    
    city_lower = city.lower()
    for known_city in sample_events.keys():
        if known_city in city_lower:
            return sample_events[known_city]
    
    # Generic events for unknown cities
    return [
        {"name": f"City Tour of {city}", "date": "This Weekend", "location": "City Center", "cost": 25, "duration": 3, "category": "sightseeing", "meal_time": "lunch"},
        {"name": f"Local Cultural Festival", "date": "Next Week", "location": "Downtown", "cost": 15, "duration": 4, "category": "cultural", "meal_time": "dinner"},
        {"name": "Evening Entertainment Show", "date": "Friday Night", "location": "Entertainment District", "cost": 35, "duration": 2, "category": "entertainment", "meal_time": "dinner"}
    ]

def generate_smart_itinerary(destination, start_date, end_date, budget, events):
    """Generate itinerary with real events and restaurant recommendations"""
    days = (end_date - start_date).days + 1
    daily_budget = budget / days if days > 0 else budget
    itinerary = {}
    
    # Plan each day
    for day in range(days):
        current_date = start_date + timedelta(days=day)
        day_plan = []
        day_budget_remaining = daily_budget
        
        # Add breakfast recommendation
        breakfast = get_restaurant_recommendation(destination, "breakfast")
        day_plan.append({
            "time": "Morning",
            "activity": f"Breakfast at {breakfast['name']}",
            "type": "restaurant",
            "cost": 0,  # Restaurant cost not included in budget
            "duration": 1,
            "category": "dining",
            "details": f"{breakfast['cuisine']} • {breakfast['price']} • {breakfast['neighborhood']}"
        })
        
        # Add events for the day
        events_added = 0
        for event in events:
            if (event['cost'] <= day_budget_remaining and 
                events_added < 2):  # Max 2 events per day
                
                # Add event
                day_plan.append({
                    "time": "Afternoon" if event['meal_time'] == 'lunch' else "Evening",
                    "activity": event['name'],
                    "type": "event",
                    "cost": event['cost'],
                    "duration": event['duration'],
                    "category": event['category'],
                    "location": event.get('location', destination),
                    "date": event.get('date', 'Check website')
                })
                day_budget_remaining -= event['cost']
                events_added += 1
                
                # Add restaurant recommendation based on event time
                restaurant = get_restaurant_recommendation(destination, event['meal_time'])
                day_plan.append({
                    "time": event['meal_time'].title(),
                    "activity": f"{event['meal_time'].title()} at {restaurant['name']}",
                    "type": "restaurant",
                    "cost": 0,
                    "duration": 1.5,
                    "category": "dining",
                    "details": f"{restaurant['cuisine']} • {restaurant['price']} • {restaurant['neighborhood']}"
                })
        
        itinerary[f"Day {day + 1} ({current_date.strftime('%a, %b %d')})"] = day_plan
    
    return itinerary, days

def display_enhanced_itinerary(itinerary, destination, days, budget, events, start_date, end_date):
    """Display the itinerary with enhanced UI"""
    st.markdown('<div class="main-header">🌍 Your Personalized Travel Itinerary</div>', unsafe_allow_html=True)
    
    # Trip summary
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("📍 Destination", destination)
    with col2:
        st.metric("📅 Duration", f"{days} days")
    with col3:
        st.metric("💰 Budget", f"${budget}")
    with col4:
        st.metric("🗓️ Dates", f"{start_date.strftime('%b %d')} - {end_date.strftime('%b %d')}")
    
    st.markdown('<div class="sub-header">🎭 Live Events Found</div>', unsafe_allow_html=True)
    if events:
        event_df = pd.DataFrame(events)
        st.dataframe(event_df[['name', 'date', 'location', 'cost', 'category']], use_container_width=True)
    
    st.markdown('<div class="sub-header">🗓️ Daily Itinerary</div>', unsafe_allow_html=True)
    
    total_cost = 0
    total_activities = 0
    
    for day, plans in itinerary.items():
        st.markdown(f'<div class="section-header">{day}</div>', unsafe_allow_html=True)
        
        for activity in plans:
            total_activities += 1
            if activity['type'] == 'event':
                total_cost += activity['cost']
            
            # Different styling based on activity type
            if activity['type'] == 'restaurant':
                st.markdown(f"""
                <div class="recommendation-card">
                    <div style="font-size: 1.3rem; font-weight: bold; color: #e74c3c;">🍽️ {activity['activity']}</div>
                    <div style="font-size: 1.1rem; color: #666; margin: 0.5rem 0;">⏰ {activity['time']} • ⏱️ {activity['duration']}h</div>
                    <div style="font-size: 1.1rem; color: #2c3e50;">{activity['details']}</div>
                </div>
                """, unsafe_allow_html=True)
            else:
                emoji = "🎭" if activity['type'] == 'event' else "📍"
                cost_display = f" | 💰 ${activity['cost']}" if activity['cost'] > 0 else ""
                
                st.markdown(f"""
                <div style="background-color: #e8f4f8; padding: 1.2rem; border-radius: 10px; border-left: 5px solid #3498db; margin: 0.8rem 0;">
                    <div style="font-size: 1.3rem; font-weight: bold; color: #2980b9;">{emoji} {activity['activity']}</div>
                    <div style="font-size: 1.1rem; color: #666; margin: 0.5rem 0;">
                        ⏰ {activity['time']} • ⏱️ {activity['duration']}h{cost_display}
                    </div>
                    <div style="font-size: 1.1rem; color: #2c3e50;">
                        📍 {activity.get('location', destination)} | #{activity['category']}
                    </div>
                    {f"<div style='font-size: 1rem; color: #7f8c8d; margin-top: 0.5rem;'>📅 {activity['date']}</div>" if activity.get('date') else ''}
                </div>
                """, unsafe_allow_html=True)
    
    # Final summary
    st.markdown('<div class="sub-header">📊 Trip Summary</div>', unsafe_allow_html=True)
    summary_col1, summary_col2, summary_col3 = st.columns(3)
    with summary_col1:
        st.metric("Total Activities", total_activities)
    with summary_col2:
        st.metric("Events Cost", f"${total_cost}")
    with summary_col3:
        st.metric("Remaining Budget", f"${budget - total_cost}")

# Main application
def main():
    st.markdown('<div class="main-header">🌍 Smart Travel Planner</div>', unsafe_allow_html=True)
    
    st.markdown("""
    <div class="info-text">
    Plan your perfect trip with live event recommendations and famous restaurant suggestions! 
    Enter your travel details below and let AI create your personalized itinerary.
    </div>
    """, unsafe_allow_html=True)
    
    # Input section with better styling
    st.markdown('<div class="section-header">✈️ Enter Your Travel Details</div>', unsafe_allow_html=True)
    
    col1, col2 = st.columns(2)
    
    with col1:
        # Destination - any city in the world
        destination = st.text_input(
            "📍 Destination City:",
            placeholder="e.g., New York, Paris, Tokyo...",
            help="Enter any city in the world"
        )
        
        # Date inputs - only future dates
        today = datetime.now().date()
        col1a, col1b = st.columns(2)
        with col1a:
            start_date = st.date_input(
                "📅 Arrival Date:",
                min_value=today,
                value=today + timedelta(days=7),
                help="Select your arrival date"
            )
        with col1b:
            end_date = st.date_input(
                "📅 Departure Date:",
                min_value=start_date,
                value=start_date + timedelta(days=3),
                help="Select your departure date"
            )
    
    with col2:
        # Budget input
        budget = st.number_input(
            "💰 Total Budget (USD):",
            min_value=100,
            max_value=10000,
            value=1000,
            step=100,
            help="Your total budget for the trip"
        )
        
        # Calculate trip duration
        if start_date and end_date:
            days = (end_date - start_date).days + 1
            if days > 0:
                daily_budget = budget / days
                st.info(f"**Trip Duration:** {days} days | **Daily Budget:** ${daily_budget:.0f}")
    
    # Action buttons
    st.markdown('<div class="section-header">🎯 Generate Your Itinerary</div>', unsafe_allow_html=True)
    
    col3, col4 = st.columns(2)
    
    with col3:
        if st.button("🔍 Find Live Events", type="primary", use_container_width=True):
            if destination:
                with st.spinner(f"Searching for live events in {destination}..."):
                    events = scrape_eventbrite_events(destination)
                    st.session_state.events_data[destination] = events
                    st.success(f"Found {len(events)} live events in {destination}!")
            else:
                st.error("Please enter a destination city first.")
    
    with col4:
        if st.button("🎯 Generate Complete Itinerary", type="secondary", use_container_width=True):
            if not destination:
                st.error("Please enter a destination city.")
            elif start_date >= end_date:
                st.error("Departure date must be after arrival date.")
            elif destination in st.session_state.events_data:
                with st.spinner("Creating your personalized itinerary..."):
                    st.session_state.user_data = {
                        'destination': destination,
                        'start_date': start_date,
                        'end_date': end_date,
                        'budget': budget
                    }
                    
                    itinerary, calculated_days = generate_smart_itinerary(
                        destination, start_date, end_date, budget,
                        st.session_state.events_data[destination]
                    )
                    st.session_state.itinerary = itinerary
                    st.session_state.calculated_days = calculated_days
            else:
                st.warning("Please find live events first to generate the best itinerary.")
    
    # Display results
    if (st.session_state.itinerary and 
        st.session_state.user_data.get('destination') == destination):
        
        display_enhanced_itinerary(
            st.session_state.itinerary,
            destination,
            st.session_state.calculated_days,
            budget,
            st.session_state.events_data[destination],
            start_date,
            end_date
        )

if __name__ == "__main__":
    main()