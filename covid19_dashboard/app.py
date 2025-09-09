import streamlit as st
import pandas as pd
from datetime import datetime
import requests
import matplotlib.pyplot as plt

st.title("COVID-19 Tracker Dashboard")

st.markdown(
    """
    <style>
    .stApp {
        background-color: #e6f7ff;  /* pale blue */
    }
    h1 {
        color: #003366 !important;  /* dark navy for contrast */
    }
    h2, h3, h4 {
        color: #005580 !important;  /* medium blue */
    }
    </style>
    """,
    unsafe_allow_html=True
)

tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
    "Cases Dashboard", 
    "Vaccination Tracker", 
    "Prediction", 
    "Heatmap",
    "News & Alerts",
    "India States & Districts"
])




# ──────────────────────────────────────────────────────────────
# 1) CASES DASHBOARD (existing code)
# ──────────────────────────────────────────────────────────────
with tab1:
    url = "https://disease.sh/v3/covid-19/countries"
    data = requests.get(url).json()
    df = pd.DataFrame(data)

    country_list = ["Global"] + sorted(df['country'].unique().tolist())
    selected_country = st.sidebar.selectbox("Select Country", country_list)

    if selected_country != "Global":
        data = df[df['country'] == selected_country]
    else:
        data = df.sum(numeric_only=True).to_frame().T

    st.subheader("Latest Figures:")
    st.dataframe(data[['cases', 'todayCases', 'deaths', 'recovered']])

    fig, ax = plt.subplots()
    ax.bar(["Cases", "Deaths", "Recovered"],
           data[['cases', 'deaths', 'recovered']].values[0])
    ax.set_xlabel("Category")
    ax.set_ylabel("Number of People")
    ax.set_title(f"COVID-19 Status in {selected_country}")
    st.pyplot(fig)

# ──────────────────────────────────────────────────────────────
# 2) VACCINATION TRACKER
# ──────────────────────────────────────────────────────────────
with tab2:
    st.subheader("Vaccination Growth Over Time")

    vac_country = selected_country if selected_country != "Global" else "India"  # default if global
    url_vac = f"https://disease.sh/v3/covid-19/vaccine/coverage/countries/{vac_country}?lastdays=30"
    vac_data = requests.get(url_vac).json()

    if 'timeline' in vac_data:
        timeline = vac_data['timeline']
        # Convert dict to dataframe (date → total)
        vac_timeline_df = pd.DataFrame(list(timeline.items()), columns=['date', 'total_doses'])
        vac_timeline_df['date'] = pd.to_datetime(vac_timeline_df['date'])

        st.write(f"*Vaccination trend for last 30 days in {vac_country}:*")
        st.dataframe(vac_timeline_df.tail())

        # Plot
        fig2, ax2 = plt.subplots()
        ax2.plot(vac_timeline_df['date'], vac_timeline_df['total_doses'])
        ax2.set_xlabel("Date")
        ax2.set_ylabel("Total doses given")
        ax2.set_title("30-Day Vaccination Timeline")
        plt.xticks(rotation=45)
        st.pyplot(fig2)
    else:
        st.warning("Vaccination data not available for the selected country.")

# ──────────────────────────────────────────────────────────────
# 3) PREDICTION TAB – daily NEW cases forecast
# ──────────────────────────────────────────────────────────────
with tab3:
    st.subheader("Predict Next 7 Days (Daily New Cases)")

    pred_country = selected_country if selected_country != "Global" else "India"

    hist_url = f"https://disease.sh/v3/covid-19/historical/{pred_country}?lastdays=180"
    hist_data = requests.get(hist_url).json()

    if "timeline" in hist_data:
        cases_dict = hist_data["timeline"]["cases"]
        df_cum = pd.DataFrame(list(cases_dict.items()), columns=["ds", "cum_cases"])
        df_cum["ds"] = pd.to_datetime(df_cum["ds"])
        df_cum["cum_cases"] = df_cum["cum_cases"].astype(int)

        # Calculate daily new cases
        df_cum["y"] = df_cum["cum_cases"].diff().fillna(0)

        # Keep only date + new cases
        df = df_cum[["ds", "y"]]

        from prophet import Prophet
        m = Prophet()
        m.fit(df)

        future = m.make_future_dataframe(periods=7)
        forecast = m.predict(future)

        # Plot actual (new cases) and predicted
        fig3, ax3 = plt.subplots()
        ax3.plot(df["ds"], df["y"], label="Actual Daily New Cases")
        ax3.plot(forecast["ds"], forecast["yhat"], label="Predicted")
        ax3.legend()
        ax3.set_xlabel("Date")
        ax3.set_ylabel("New Cases")
        ax3.set_title(f"7-Day New Case Forecast for {pred_country}")
        plt.xticks(rotation=45)
        st.pyplot(fig3)

        # Show only future predicted 7 days
        st.write("*Predicted New Cases (Next 7 Days):*")
        st.dataframe(
            forecast.tail(7)[["ds", "yhat"]].rename(columns={"ds": "Date", "yhat": "Predicted New Cases"})
        )
    else:
        st.warning("Prediction data not available for this country.")

# ──────────────────────────────────────────────────────────────
# 4) WORLD HEATMAP TAB
# ──────────────────────────────────────────────────────────────
with tab4:
    st.subheader("Global COVID-19 Heatmap (Total Cases)")

    import plotly.express as px

    world_url = "https://disease.sh/v3/covid-19/countries"
    world_data = requests.get(world_url).json()
    world_df = pd.DataFrame(world_data)

    # Extract ISO3 country code from nested column
    world_df['iso3'] = world_df['countryInfo'].apply(lambda x: x.get('iso3'))

    # Plot
    fig_map = px.choropleth(
        world_df,
        locations="iso3",              # Now using extracted column
        color="cases",
        hover_name="country",
        color_continuous_scale="Reds",
        title="COVID-19 Total Cases by Country"
    )
    st.plotly_chart(fig_map, use_container_width=True)
#9a3c65811b394dd5b6b7d84f672f033d

# ──────────────────────────────────────────────────────────────
# 5) NEWS & ALERTS TAB (filtered by selected country)
# ──────────────────────────────────────────────────────────────
with tab5:
    st.subheader("Latest COVID-19 News & Alerts")

    NEWS_API_KEY = "9a3c65811b394dd5b6b7d84f672f033d"  # Replace with your actual NewsAPI key

    # Use the same country selected in sidebar, but for NewsAPI we need English names or common words
    # We'll feed the selected country name as a search keyword
    news_country_keyword = selected_country if selected_country != "Global" else "COVID"

    news_url = (
        "https://newsapi.org/v2/everything?"
        f"q=covid+{news_country_keyword}&language=en&sortBy=publishedAt&pageSize=10&apiKey={NEWS_API_KEY}"
    )

    news = requests.get(news_url).json()

    if news.get("status") == "ok":
        articles = news["articles"]
        if len(articles) == 0:
            st.info(f"No recent news found for *{news_country_keyword}*. Showing general COVID news.")
        for art in articles:
            st.markdown(f"{art['title']}")
            st.markdown(f"{art['source']['name']} — {art['publishedAt'][:10]}")
            st.markdown(f"[Read more]({art['url']})")
            st.write("---")
    else:
        st.warning("Unable to fetch news. Check your API key or internet connection.")

#──────────────────────────────────────────────────────────────
#6. INDIA STATES AND DISTRICTS
#──────────────────────────────────────────────────────────────

with tab6:
    st.subheader("India: State & District Level COVID-19")

    # Fetch latest India COVID data (working API)
    url = "https://data.incovid19.org/v4/min/data.min.json"
    resp = requests.get(url)

    if resp.status_code == 200:
        try:
            state_data = resp.json()
        except ValueError:
            st.error("Error: Invalid JSON received from API.")
            state_data = {}
    else:
        st.error(f"Error fetching data: {resp.status_code}")
        state_data = {}

    if state_data:
        # Show last updated timestamp if available
        if "TT" in state_data and "meta" in state_data["TT"] and "last_updated" in state_data["TT"]["meta"]:
            last_updated = state_data["TT"]["meta"]["last_updated"]
            try:
                dt = datetime.fromisoformat(last_updated.replace("Z", "+00:00"))
                st.info(f"Data last updated on: {dt.strftime('%d %B %Y, %I:%M %p')}")
            except:
                st.info(f"Data last updated on: {last_updated}")

        # Remove TT (All-India aggregate) from state list
        states = sorted([s for s in state_data.keys() if s != "TT"])
        selected_state = st.selectbox("Select State", ["All India"] + states)

        # ---------------- ALL INDIA ----------------
        if selected_state == "All India":
            st.write("### All-India Summary")
            india_total = {
                "Confirmed": sum(
                    state_data[s]["total"].get("confirmed", 0) for s in states if "total" in state_data[s]
                ),
                "Recovered": sum(
                    state_data[s]["total"].get("recovered", 0) for s in states if "total" in state_data[s]
                ),
                "Deceased": sum(
                    state_data[s]["total"].get("deceased", 0) for s in states if "total" in state_data[s]
                ),
            }

            df = pd.DataFrame(list(india_total.items()), columns=["Category", "Count"])
            df["Percentage"] = (df["Count"] / df["Count"].sum() * 100).round(2)

            # Bar chart
            fig, ax = plt.subplots()
            ax.bar(df["Category"], df["Count"], color="purple")
            ax.set_title("All India - COVID Summary (Bar Chart)")
            ax.set_ylabel("Cases")
            plt.xticks(rotation=45)
            st.pyplot(fig)

            # Percentage Table
            st.write("#### Percentage Distribution")
            st.table(df)

        # ---------------- STATE LEVEL ----------------
        else:
            st.write(f"### {selected_state} — State Summary")
            totals = state_data[selected_state].get("total", {})

            if totals:
                df = pd.DataFrame(list(totals.items()), columns=["Category", "Count"])
                df["Percentage"] = (df["Count"] / df["Count"].sum() * 100).round(2)

                # Bar chart
                fig, ax = plt.subplots()
                ax.bar(df["Category"], df["Count"], color="skyblue")
                ax.set_title(f"{selected_state} - COVID Summary (Bar Chart)")
                ax.set_ylabel("Cases")
                plt.xticks(rotation=45)
                st.pyplot(fig)

                # Percentage Table
                st.write("#### Percentage Distribution")
                st.table(df)

            # ---------------- DISTRICT LEVEL ----------------
            districts = state_data[selected_state].get("districts", {})

            if districts:
                selected_district = st.selectbox(
                    "Select District", ["All Districts"] + list(districts.keys())
                )

                # All districts in the state
                if selected_district == "All Districts":
                    st.write(f"### All Districts in {selected_state}")
                    district_totals = {
                        d: districts[d].get("total", {}).get("confirmed", 0)
                        for d in districts
                    }

                    if district_totals:
                        df = pd.DataFrame(list(district_totals.items()), columns=["District", "Confirmed Cases"])
                        df["Percentage"] = (df["Confirmed Cases"] / df["Confirmed Cases"].sum() * 100).round(2)

                        # Bar chart
                        fig, ax = plt.subplots(figsize=(8, 4))
                        ax.bar(df["District"], df["Confirmed Cases"], color="orange")
                        ax.set_title(f"{selected_state} - District-wise Confirmed Cases (Bar Chart)")
                        ax.set_ylabel("Confirmed Cases")
                        plt.xticks(rotation=90)
                        st.pyplot(fig)

                        # Percentage Table
                        st.write("#### Percentage Distribution")
                        st.table(df)

                # Single district summary
                else:
                    st.write(f"### {selected_state} → {selected_district}")
                    district_total = districts[selected_district].get("total", {})
                    if district_total:
                        df = pd.DataFrame(list(district_total.items()), columns=["Category", "Count"])
                        df["Percentage"] = (df["Count"] / df["Count"].sum() * 100).round(2)

                        # Bar chart
                        fig, ax = plt.subplots()
                        ax.bar(df["Category"], df["Count"], color="green")
                        ax.set_title(f"{selected_state} → {selected_district} - Summary (Bar Chart)")
                        ax.set_ylabel("Cases")
                        plt.xticks(rotation=45)
                        st.pyplot(fig)

                        # Percentage Table
                        st.write("#### Percentage Distribution")
                        st.table(df)
            else:
                st.info(f"No district data available for {selected_state}.")
    else:
        st.warning("Could not load India COVID data.")



