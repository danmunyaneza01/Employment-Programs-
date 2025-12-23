"""Interactive Streamlit dashboard to explore `data/data.xlsx`.

Run: streamlit run app/dashboard.py

Features:
- Sidebar filters for District, Program, and Year range
- Key metrics (total participants, avg completion rate, avg employment outlook)
- Charts: participants by program (bar), participants over time (line), completion rate histogram
- Filtered data table and CSV download
"""
from __future__ import annotations
from pathlib import Path
import sys
from typing import Optional

DATA_PATH = Path(r"C:\Users\USER\OneDrive\Desktop\Employment\data\data.xlsx")


def load_data(path: Path):
    try:
        import pandas as pd
    except Exception as e:  # pragma: no cover - environment dependent
        raise RuntimeError("pandas is required to load the dataset") from e

    if not path.exists():
        raise FileNotFoundError(f"Dataset not found at {path}")

    return pd.read_excel(path)


def main() -> int:
    try:
        import streamlit as st
        import pandas as pd
        import plotly.express as px
        import plotly.graph_objects as go
    except Exception as e:  # pragma: no cover - environment dependent
        print("ERROR: Required packages are not installed. Install requirements and re-run.")
        print("See: app/requirement.txt")
        print("Exception:", e)
        return 2

    st.set_page_config(page_title="Employment Program Explorer", layout="wide")

    # --- Background colour (very light sage green) -------------------------------------------------
    # Adjust BACKGROUND_COLOR to change the page background easily. This matches the pasted swatch.
    # Updated to use the user's provided pale-sage sample.
    BACKGROUND_COLOR = "#D9EAD9"  # very light sage green (hex) - tuneable

    st.markdown(
        f"""
        <style>
        /* Apply the sage background across common Streamlit containers so dark theme areas become light */
        html, body, .stApp, .main, .block-container, .reportview-container,
        [data-testid="stAppViewContainer"] > .main, [data-testid="stSidebar"] {{
            background-color: {BACKGROUND_COLOR} !important;
            background: {BACKGROUND_COLOR} !important;
        }}

        /* Ensure inner white blocks are slightly transparent so they blend with the sage background */
        .stFrame, .css-1d391kg, .block-container {{
            background-color: rgba(255,255,255,0.82) !important;
        }}

        /* Make Streamlit top toolbar and footer match the page background */
        [data-testid="stToolbar"], footer {{
            background-color: {BACKGROUND_COLOR} !important;
        }}

        /* KPI metric boxes: rectangular shadow, padding and solid background */
        [data-testid="metric-container"] {{
            border-radius: 6px !important; /* slightly rectangular */
            box-shadow: 0 6px 18px rgba(0,0,0,0.08) !important;
            padding: 10px 14px !important;
            background-color: rgba(255,255,255,0.95) !important;
            margin-bottom: 8px !important;
        }}

        /* Make the label and value align nicely and keep corners rectangular */
        [data-testid="metric-container"] .stMetric {{
            border-radius: 4px !important;
        }}

        /* Stronger rectangular look + larger metric typography for prominence */
        [data-testid="metric-container"] {{
            border-radius: 4px !important;
            padding: 12px 16px !important;
            box-shadow: 0 10px 24px rgba(0,0,0,0.12) !important;
        }}

        /* Metric value (big number) */
        [data-testid="metric-container"] .stMetric > div:nth-child(1),
        [data-testid="metric-container"] span[data-testid="stMetricValue"] {{
            font-size: 28px !important;
            font-weight: 700 !important;
            color: #0f1720 !important;
            line-height: 1 !important;
        }}

        /* Metric label (small text) */
        [data-testid="metric-container"] .stMetric > div:nth-child(2),
        [data-testid="metric-container"] span[data-testid="stMetricLabel"] {{
            font-size: 13px !important;
            color: #475569 !important;
            margin-top: 4px !important;
        }}

        /* Ensure headings and primary text use a dark color for contrast on sage background */
        .css-1v0mbdj, .css-18e3th9, .stMarkdown, h1, h2, h3, h4, p, span {{
            color: #0f1720 !important;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )
    st.title("Employment Programs — Interactive Explorer")

    try:
        df = load_data(DATA_PATH)
    except Exception as e:
        st.error(str(e))
        return 3

    # Normalise column names (strip) to avoid leading/trailing spaces in column names
    df.columns = [c.strip() if isinstance(c, str) else c for c in df.columns]

    # Inline filters placed under the KPI cards (horizontal layout)
    districts = sorted(df["District Name"].dropna().unique())
    programs = sorted(df["Program Name"].dropna().unique())
    years = sorted(df["Year"].dropna().unique())

    # Initialize session state defaults so KPIs can be computed using current selections
    # even though the actual selectbox widgets are rendered below the KPI cards.
    if "sel_district" not in st.session_state:
        st.session_state["sel_district"] = "All"
    if "sel_program" not in st.session_state:
        st.session_state["sel_program"] = "All"
    if "sel_year" not in st.session_state:
        st.session_state["sel_year"] = str(int(max(years))) if years else "All"

    # Read current selections from session state for filtering
    sel_district = st.session_state.get("sel_district", "All")
    sel_program = st.session_state.get("sel_program", "All")
    sel_year = st.session_state.get("sel_year", "All")

    # Apply filters
    mask = pd.Series(True, index=df.index)
    if sel_district and sel_district != "All":
        mask &= df["District Name"] == sel_district
    if sel_program and sel_program != "All":
        mask &= df["Program Name"] == sel_program
    if sel_year and sel_year != "All":
        try:
            yr = int(sel_year)
            mask &= df["Year"] == yr
        except Exception:
            # ignore if conversion fails
            pass

    filtered = df[mask].copy()

    # KPIs
    total_participants = int(filtered["Number of Participants"].sum()) if not filtered.empty else 0
    avg_completion = float(filtered["Completion Rate"].mean()) if not filtered.empty else 0.0
    avg_employment = float(filtered["Employment Outlook"].mean()) if not filtered.empty else 0.0

    # Render KPIs as colorful rounded cards (icon, large value, small label)
    def _kpi_card(label: str, value: str, bg: str, icon: str = "", extra_html: str = "") -> str:
        # Smaller KPI card: reduced padding, icon and value sizes to make the cards more compact
        return f"""
        <div style="display:flex;align-items:center;gap:12px;background:{bg};padding:12px;border-radius:10px;box-shadow:0 8px 18px rgba(2,6,23,0.08);">
          <div style="width:44zpx;height:44px;border-radius:50%;background:rgba(255,255,255,0.18);display:flex;align-items:center;justify-content:center;flex-shrink:0;">
            <div style="font-size:16px;color:white;">{icon}</div>
          </div>
          <div style="display:flex;flex-direction:column;">
            <div style="font-size:13px;color:rgba(255,255,255,0.92);margin-bottom:4px;font-weight:600;">{label}</div>
            <div style="font-size:28px;color:white;font-weight:700;line-height:1;">{value}</div>
            {extra_html}
          </div>
        </div>
        """

    # Colors chosen to match the example (blue, amber, navy/indigo)
    card_colors = ["linear-gradient(90deg,#2DA6FF,#1E90FF)", "linear-gradient(90deg,#F5B600,#F59E0B)", "linear-gradient(90deg,#3B82F6,#1E3A8A)"]
    icons = ["🏢", "📚", "📈"]

    col1, col2, col3 = st.columns([1.5, 1, 1])
    with col1:
        st.markdown(_kpi_card('Total Participants', f'{total_participants:,}', card_colors[0], icons[0]), unsafe_allow_html=True)
    with col2:
        st.markdown(_kpi_card('Avg Completion Rate', f'{avg_completion:.2f}%', card_colors[1], icons[1]), unsafe_allow_html=True)
    with col3:
        st.markdown(_kpi_card('Avg Employment Outlook', f'{avg_employment:.2f}', card_colors[2], icons[2]), unsafe_allow_html=True)

    # --- Render the visual filter widgets under the KPI cards ---
    st.markdown(
        f"""
        <style>
        /* Labels: compact & professional */
        .stMarkdown > div {{
            font-size: 12px !important;
            font-weight: 700 !important;
            color: {BACKGROUND_COLOR} !important; /* use page background color for label accent */
            margin-bottom: 6px !important;
            line-height: 1.05 !important;
        }}

        /* All selects: equal compact size for a uniform professional look */
        [data-testid="stSelectbox"] > div:first-child {{
            max-width: 110px !important;     /* reduced from 220px -> 110px */
            width: 100% !important;
            height: 34px !important;
            padding: 6px 10px !important;
            font-size: 13px !important;
            border-radius: 6px !important;
            background-color: #ffffff !important; /* light surface for dropdown */
            color: {BACKGROUND_COLOR} !important;  /* replace black with page bg color */
            box-shadow: 0 4px 10px rgba(2,6,23,0.06) !important;
            border: 1px solid rgba(15,23,32,0.06) !important;
            display: inline-flex !important;
            align-items: center !important;
            overflow: hidden !important;
            text-overflow: ellipsis !important;
            cursor: pointer !important;
        }}

        /* Ensure internal text & chevron use the BACKGROUND_COLOR instead of black */
        [data-testid="stSelectbox"] * {{
            color: {BACKGROUND_COLOR} !important;
            font-weight: 600 !important;
            font-size: 13px !important;
        }}
        [data-testid="stSelectbox"] svg {{
            fill: {BACKGROUND_COLOR} !important;
            height: 16px !important;
            width: 16px !important;
        }}

        /* Slightly tighter vertical spacing under KPIs */
        .row-widget.stSelectbox {{ margin: 2px 0 10px 0 !important; }}
        </style>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("""
    <div style='height:8px'></div>
    """, unsafe_allow_html=True)

    # Make all filter columns equal so each control renders the same physical size (reduced by 2)
    fcol1, fcol2, fcol3 = st.columns([0.5, 0.5, 0.5])
    with fcol1:
        district_options = ["All"] + districts
        st.markdown('<div style="font-weight:700;color:#0f1720;margin-bottom:6px;">District Name</div>', unsafe_allow_html=True)
        # Use session_state-backed widget without passing an explicit index to avoid Streamlit warnings
        st.selectbox("", district_options, key="sel_district")
    with fcol2:
        program_options = ["All"] + programs
        st.markdown('<div style="font-weight:700;color:#0f1720;margin-bottom:6px;">Program Name</div>', unsafe_allow_html=True)
        st.selectbox("", program_options, key="sel_program")
    with fcol3:
        year_options = ["All"] + [str(int(y)) for y in years]
        st.markdown('<div style="font-weight:700;color:#0f1720;margin-bottom:6px;">Year</div>', unsafe_allow_html=True)
        st.selectbox("", year_options, key="sel_year")

    st.markdown("---")

    # Charts area
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Participants by Program")
        by_prog = (
            filtered.groupby("Program Name")["Number of Participants"].sum().reset_index().sort_values("Number of Participants", ascending=False)
        )
        if by_prog.empty:
            st.info("No data for selected filters")
        else:
            fig = px.bar(
                by_prog,
                x="Program Name",
                y="Number of Participants",
                color="Program Name",
                # Use a consistent palette that matches the combined chart (fig3)
                color_discrete_sequence=["#2DA6FF", "#F5F600", "#0b6623", "#3B82F6", "#1E3A8A"],
                title="Participants by Program",
                labels={"Number of Participants": "Participants"},
            )
            # Styling: white board, dark labels, remove gridlines, tighter margins
            fig.update_layout(
                showlegend=False,
                xaxis_title=None,
                height=520,  # increase length (taller)
                margin=dict(t=30, b=60, l=40, r=20),
                paper_bgcolor="white",
                plot_bgcolor="white",
                font=dict(color="#0f1720"),
                bargap=0.06,      # smaller gap between bar groups
                bargroupgap=0.02, # smaller gap within grouped bars
            )
            fig.update_xaxes(showgrid=False, showline=False, zeroline=False, tickangle=-45, tickfont=dict(color="#0f1720"), gridcolor='rgba(0,0,0,0)')
            fig.update_yaxes(showgrid=False, showline=False, zeroline=False, tickfont=dict(color="#0f1720"), gridcolor='rgba(0,0,0,0)')
            st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.subheader("Participants Over Time")
        by_year = filtered.groupby("Year")["Number of Participants"].sum().reset_index().sort_values("Year")
        if by_year.empty:
            st.info("No data for selected filters")
        else:
            # Black trend line with markers to clearly show trend over years
            fig2 = px.line(by_year, x="Year", y="Number of Participants", markers=True, title="Participants by Year")
            # Make the line and markers use the page BACKGROUND_COLOR instead of black
            fig2.update_traces(line=dict(color=BACKGROUND_COLOR, width=3), marker=dict(color=BACKGROUND_COLOR, size=6))
            fig2.update_layout(
                height=520,  # taller
                margin=dict(t=30, b=60, l=40, r=40),
                paper_bgcolor="white",
                plot_bgcolor="white",
                font=dict(color="#0f1720"),
            )
            fig2.update_xaxes(showgrid=False, showline=False, zeroline=False, tickfont=dict(color="#0f1720"), gridcolor='rgba(0,0,0,0)')
            fig2.update_yaxes(showgrid=False, showline=False, zeroline=False, tickfont=dict(color="#0f1720"), gridcolor='rgba(0,0,0,0)')
            st.plotly_chart(fig2, use_container_width=True)

    st.subheader("Completion & Participants by Program")
    if filtered.empty:
        st.info("No data for selected filters")
    else:
        # Aggregate: sum male/female participants and average completion rate per program
        agg = (
            filtered.groupby("Program Name").agg(
                {
                    "Male Participants": "sum",
                    "Female Participants": "sum",
                    "Completion Rate": "mean",
                }
            )
        ).reset_index()
        if agg.empty:
            st.info("No data for selected filters")
        else:
            # Sort by completion rate for consistent ordering
            agg = agg.sort_values("Completion Rate", ascending=False)

            # Lighter combined chart: white background, blue/yellow bars and a black completion line
            clr_male = "#2DA6FF"    # vivid blue for male participants
            clr_female = "#F5F600"  # bright yellow for female participants
            clr_line = BACKGROUND_COLOR      # use page background color for completion line

            fig3 = go.Figure()
            # Narrow grouped bars (side-by-side) with slightly reduced bar width
            fig3.add_trace(
                go.Bar(
                    x=agg["Program Name"],
                    y=agg["Male Participants"],
                    name="Male Participants",
                    marker_color=clr_male,
                    width=0.28,
                )
            )
            fig3.add_trace(
                go.Bar(
                    x=agg["Program Name"],
                    y=agg["Female Participants"],
                    name="Female Participants",
                    marker_color=clr_female,
                    width=0.28,
                )
            )

            # Line for completion rate on a secondary y-axis (0-100)
            fig3.add_trace(
                go.Scatter(
                    x=agg["Program Name"],
                    y=agg["Completion Rate"],
                    name="Avg Completion Rate",
                    mode="lines+markers",
                    line=dict(color=clr_line, width=3),
                    marker=dict(color=clr_line, size=6),
                    yaxis="y2",
                )
            )

            # White background and darker axis text for contrast on light page background
            AXIS_TEXT = "#0f1720"

            fig3.update_layout(
                title=dict(text="Completion Rate and Participants by Program", x=0.01, xanchor="left", font=dict(color=AXIS_TEXT)),
                barmode="group",
                height=480,
                xaxis=dict(title=None, tickangle=-40, tickfont=dict(color=AXIS_TEXT, size=10), showgrid=False),
                yaxis=dict(title="Participants", tickfont=dict(color=AXIS_TEXT), showgrid=False, zeroline=False),
                yaxis2=dict(title="Completion Rate (%)", overlaying="y", side="right", range=[0, 100], tickfont=dict(color=AXIS_TEXT), showgrid=False),
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1.0, font=dict(color=AXIS_TEXT)),
                margin=dict(t=60, b=100, l=60, r=40),
                paper_bgcolor="white",
                plot_bgcolor="white",
                font=dict(color=AXIS_TEXT),
                bargap=0.10,
                bargroupgap=0.04,
                hovermode="x unified",
            )

            # Tidy axis lines and ticks
            fig3.update_xaxes(showline=False, zeroline=False, tickfont=dict(color=AXIS_TEXT))
            fig3.update_yaxes(showline=False, zeroline=False, tickfont=dict(color=AXIS_TEXT))

            # Render with a reduced fixed width so the chart doesn't span the full container width
            # (use_container_width=False allows explicit width to be used)
            st.plotly_chart(fig3, use_container_width=False, width=720)

    st.markdown("---")
    st.subheader("Filtered Data")
    total_rows = len(filtered)
    st.write(f"Showing {total_rows} rows — use the scroll area below to browse the data or download the full CSV.")

    # Render the full filtered dataframe inside a scrollable white card for readability
    df_full = filtered.reset_index(drop=True)
    df_html = df_full.to_html(index=False)

    # Small CSS to make the card scrollable and to style the download button so it's visible on the sage background
    st.markdown(
        """
        <style>
        .scroll-card { background: white; padding: 12px; border-radius: 8px; overflow: auto; max-height: 420px; }
        /* Style Streamlit's download button to be white and visible */
        [data-testid="stDownloadButton"] > button {
            background-color: white !important;
            color: #0f1720 !important;
            border-radius: 8px !important;
            border: none !important;
            padding: 8px 14px !important;
            box-shadow: 0 6px 18px rgba(2,6,23,0.08) !important;
            font-weight: 700 !important;
        }
        /* Fallback selector for other Streamlit versions */
        button[title="Download CSV of filtered data"] {
            background-color: white !important;
            color: #0f1720 !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(f"<div class='scroll-card'>{df_html}</div>", unsafe_allow_html=True)

    # CSV download (full filtered dataset)
    csv = filtered.to_csv(index=False)
    st.download_button("Download CSV of filtered data", data=csv, file_name="filtered_data.csv", mime="text/csv")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
