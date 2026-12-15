import streamlit as st

# Set up navigation for the report pages
pg = st.navigation(
    [
        st.Page("pages/Home.py", title="Home", default=True),
        st.Page("pages/Population.py", title="Population"),
        st.Page("pages/Households_Housing.py", title="Households and Housing"),
        st.Page("pages/Enrollment.py", title="Enrollment"),
        st.Page("pages/Rates.py", title="Rates"),
    ]
)

# Widen the sidebar so longer nav labels aren't truncated
st.markdown(
    """
    <style>
        [data-testid="stSidebar"] {
            min-width: 250px;
            max-width: 250px;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

pg.run()
