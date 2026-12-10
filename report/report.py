import streamlit as st

# Set up navigation for the report pages
pg = st.navigation(
    [
        st.Page("pages/Home.py", title="Home", default=True),
        st.Page("pages/Population.py", title="Population"),
        st.Page("pages/Households_Housing.py", title="Households and Housing"),
        st.Page("pages/Rates.py", title="Rates"),
    ]
)
pg.run()
