import streamlit as st
import pandas as pd
import altair as alt

st.set_page_config(page_title="Does Representation Pay in Hollywood?", layout="wide")

PRIMARY_DATA_URL = "https://raw.githubusercontent.com/fivethirtyeight/data/master/bechdel/movies.csv"
SECONDARY_DATA_URL = "https://raw.githubusercontent.com/fivethirtyeight/data/master/next-bechdel/nextBechdel_castGender.csv"
REPO_URL = "https://github.com/JacobBirger/IS445FinalProject"

st.title("Does Representation Pay? Inside Hollywood's Bechdel Test Numbers (1970–2013)")
st.markdown("**Author / Group Member:** Jacob Birger")
st.markdown(
    f"**Data Sources:** [FiveThirtyEight Bechdel Test Dataset (CSV)]({PRIMARY_DATA_URL}) | "
    f"[FiveThirtyEight Next Bechdel Cast Gender Dataset (CSV)]({SECONDARY_DATA_URL}) | "
    f"**Source Code:** [GitHub Repository]({REPO_URL})"
)

@st.cache_data
def load_primary_data():
    df = pd.read_csv(PRIMARY_DATA_URL)
    for col in ["budget_2013$", "domgross_2013$", "intgross_2013$"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df = df.dropna(subset=["budget_2013$", "intgross_2013$", "clean_test", "year"])
    df = df[df["budget_2013$"] > 0].copy()
    df["budget_m"] = df["budget_2013$"] / 1e6
    df["intgross_m"] = df["intgross_2013$"] / 1e6
    df["roi"] = df["intgross_2013$"] / df["budget_2013$"]
    label_map = {
        "ok": "Passed All Criteria",
        "dubious": "Dubious Pass",
        "men": "Only Talk About Men",
        "notalk": "Women Don't Talk to Each Other",
        "nowomen": "Fewer Than Two Named Women"
    }
    df["detailed_result"] = df["clean_test"].map(label_map)
    return df

@st.cache_data
def load_cast_data():
    cast_df = pd.read_csv(SECONDARY_DATA_URL)
    cast_df.columns = [c.strip().upper() for c in cast_df.columns]
    cast_df = cast_df.dropna(subset=["MOVIE", "GENDER", "TYPE"])
    cast_df["GENDER"] = cast_df["GENDER"].astype(str).str.strip().str.title()
    cast_df["TYPE"] = cast_df["TYPE"].astype(str).str.strip().str.title()
    cast_df = cast_df[cast_df["GENDER"].isin(["Male", "Female"])]
    return cast_df

df = load_primary_data()
cast_df = load_cast_data()

st.write(
    "Since the foundation of Hollywood, male-led blockbusters were always seen as the safest bet "
    "when it came to making money in the global box office. In order to see if this assumption is "
    "actually valid, we can look at almost 1800 theatrical movies that were released between the "
    "years 1970 and 2013 through the perspective of the Bechdel Test which is a simple benchmark "
    "that asks if a movie has two or more female characters who talk to each other about something "
    "other then men. Comparing each movie's test result against it's production budget and overall "
    "worldwide ticket sales while adjusting for inflation, a different story emerges. "
)

st.header("1. Big Budgets vs. Big Returns: Exploring the Box Office")
st.write(
    "Use the controls below in order to explore just how much the studios spend to make a movie vs. "
    "how much it ended up earning with the dollars adjusted for inflation in order for a fair "
    "comparison. Click either item in the legend in order to highlight the movies that passed or "
    "failed or hover over any specific dot to further look at the corresponding movie title and "
    "return on investment. Looking at the graph, the absolute largest budgets are still skewed towards "
    "the movies that fail the test but passing movies are still able to consistently generate strong "
    "global returns in both the mid and high budget tiers."
)

col1, col2 = st.columns([1, 1])
with col1:
    year_range = st.slider(
        "Select Release Year Range",
        min_value=int(df["year"].min()),
        max_value=int(df["year"].max()),
        value=(1990, 2013)
    )
with col2:
    all_categories = sorted(df["detailed_result"].dropna().unique().tolist())
    selected_categories = st.multiselect(
        "Filter by Detailed Bechdel Test Outcome",
        options=all_categories,
        default=all_categories
    )

filtered_df = df[
    (df["year"] >= year_range[0]) &
    (df["year"] <= year_range[1]) &
    (df["detailed_result"].isin(selected_categories))
]

legend_selection = alt.selection_point(fields=["binary"], bind="legend")

scatter = (
    alt.Chart(filtered_df)
    .mark_circle(size=70)
    .encode(
        x=alt.X("budget_m:Q", title="Production Budget (Millions, 2013 USD)"),
        y=alt.Y("intgross_m:Q", title="Worldwide Gross Revenue (Millions, 2013 USD)"),
        color=alt.Color(
            "binary:N",
            title="Bechdel Test Result",
            scale=alt.Scale(domain=["PASS", "FAIL"], range=["#1f77b4", "#e6550d"])
        ),
        opacity=alt.condition(legend_selection, alt.value(0.75), alt.value(0.1)),
        tooltip=[
            alt.Tooltip("title:N", title="Movie Title"),
            alt.Tooltip("year:O", title="Release Year"),
            alt.Tooltip("binary:N", title="Bechdel Result"),
            alt.Tooltip("detailed_result:N", title="Detailed Category"),
            alt.Tooltip("budget_m:Q", title="Budget ($M)", format=",.1f"),
            alt.Tooltip("intgross_m:Q", title="Worldwide Gross ($M)", format=",.1f"),
            alt.Tooltip("roi:Q", title="Return on Investment (x)", format=".2f")
        ]
    )
    .add_params(legend_selection)
    .properties(
        title="Inflation-Adjusted Budget vs. Worldwide Gross by Bechdel Test Result",
        height=500
    )
    .interactive()
)

st.altair_chart(scatter, use_container_width=True)

st.header("2. Has Hollywood Actually Improved Over Time?")
st.write(
    "Looking at ant of the individual movies will only tell a part of the story as it also matters "
    "if the industry moves in the right direction over time. This interactive chart is able to track "
    "the overall percentage of films that pass the Bechdel Test each year from 1970 to 2013. The "
    "user can switch between the raw yearly pass rate or a smoothed 5 year rolling average that is "
    "able to help mitigate year-to-year noise. In the plot we can see that even though there is some "
    "steady progress since the 1970s, Hollywood is still hovering around just a 50% pass rate in the "
    "more recent years."
)

trend_mode = st.radio(
    "Display Mode for Historical Trend",
    options=["5-Year Rolling Average", "Raw Yearly Percentage"],
    horizontal=True
)

yearly_pass = (
    df.groupby("year", as_index=False)
    .agg(
        pass_rate=("binary", lambda s: (s == "PASS").mean() * 100),
        film_count=("title", "count")
    )
    .sort_values("year")
)
yearly_pass["rolling_5yr"] = yearly_pass["pass_rate"].rolling(window=5, min_periods=1).mean()

y_col = "rolling_5yr" if trend_mode == "5-Year Rolling Average" else "pass_rate"
y_title = "5-Year Rolling Pass Rate (%)" if trend_mode == "5-Year Rolling Average" else "Yearly Pass Rate (%)"

trend_chart = (
    alt.Chart(yearly_pass)
    .mark_line(point=True, color="#1f77b4", strokeWidth=2.5)
    .encode(
        x=alt.X("year:O", title="Release Year", axis=alt.Axis(values=list(range(1970, 2015, 5)))),
        y=alt.Y(f"{y_col}:Q", title=y_title, scale=alt.Scale(domain=[0, 100])),
        tooltip=[
            alt.Tooltip("year:O", title="Year"),
            alt.Tooltip("pass_rate:Q", title="Yearly Pass Rate (%)", format=".1f"),
            alt.Tooltip("rolling_5yr:Q", title="5-Year Rolling Avg (%)", format=".1f"),
            alt.Tooltip("film_count:Q", title="Movies in Dataset")
        ]
    )
    .properties(
        title="Share of Movies Passing the Bechdel Test (1970–2013)",
        height=380
    )
)

st.altair_chart(trend_chart, use_container_width=True)
st.caption(
    f"Source: Contextual visualization created by Jacob Birger using FiveThirtyEight's Bechdel Test "
    f"dataset ({PRIMARY_DATA_URL}). Code available at {REPO_URL}."
)

st.header("3. Beyond the Bechdel Test: Who Gets Cast in Top-Grossing Films?")
st.write(
    "Since the Bechdel Test is a low bar that most movies are able to pass through with just one "
    "small scene, we are able to add more context from a second dataset that tracks the gender of "
    "every credited cast member across the 50 highest grossing films in the year 2016. Using the "
    "dropdown below, the user can filter by role type in order to see how male and female casting "
    "compares (leading, supporting, ensemble). These two datasets together show that women led "
    "stories perform well financially yet women are still noticeably underrepresented when it comes "
    "to overall screen roles."
)

role_types = ["All Roles"] + sorted(cast_df["TYPE"].unique().tolist())
selected_role = st.selectbox("Filter Cast Breakdown by Role Type", options=role_types)

if selected_role == "All Roles":
    cast_filtered = cast_df
else:
    cast_filtered = cast_df[cast_df["TYPE"] == selected_role]

gender_summary = (
    cast_filtered.groupby(["TYPE", "GENDER"], as_index=False)
    .size()
    .rename(columns={"size": "actor_count"})
)

cast_chart = (
    alt.Chart(gender_summary)
    .mark_bar()
    .encode(
        x=alt.X("TYPE:N", title="Cast Role Type", axis=alt.Axis(labelAngle=0)),
        y=alt.Y("actor_count:Q", title="Number of Credited Actors"),
        xOffset="GENDER:N",
        color=alt.Color(
            "GENDER:N",
            title="Actor Gender",
            scale=alt.Scale(domain=["Female", "Male"], range=["#1f77b4", "#e6550d"])
        ),
        tooltip=[
            alt.Tooltip("TYPE:N", title="Role Type"),
            alt.Tooltip("GENDER:N", title="Gender"),
            alt.Tooltip("actor_count:Q", title="Credited Actors", format=",")
        ]
    )
    .properties(
        title="Cast Gender Distribution in Top-Grossing Films (The Next Bechdel Dataset)",
        height=380
    )
)

st.altair_chart(cast_chart, use_container_width=True)
st.caption(
    f"Source: Contextual visualization created by Jacob Birger using FiveThirtyEight's Next Bechdel "
    f"Cast Gender dataset ({SECONDARY_DATA_URL}). Code available at {REPO_URL}."
)