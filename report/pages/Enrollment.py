import streamlit as st

import plotly.express as px

# School Enrollment
# Sub-tabs for enrollment
tab1, tab2 = st.tabs(["Rates", "Counts"])

# Set the order for enrollment categories
ENROLLMENT_CATEGORY_ORDER = ["K-4th", "5th-8th", "9th-12th", "College"]

with tab1:

    # Enrollment rates by age and enrollment category
    enrollment = st.session_state.enrollment_data.rename(
        columns={
            "year": "Year",
            "age": "Age",
            "enrollment_category": "Enrollment Category",
            "rate_enrollment": "Rate",
            "enrollment": "Count",
        }
    ).sort_values(by=["Year", "Enrollment Category", "Age"])

    # Create year slider to filter dataset
    year = st.slider(
        label="**Forecast Year:**",
        min_value=enrollment["Year"].min(),
        max_value=enrollment["Year"].max(),
        key="year enrollment rate",
    )

    # Show total Enrollment Rate by Age visualization
    fig = px.line(
        enrollment[enrollment["Year"] == year],
        x="Age",
        y="Rate",
        color="Enrollment Category",
        range_x=[enrollment["Age"].min(), 50],
        range_y=[0, 1],
        category_orders={"Enrollment Category": ENROLLMENT_CATEGORY_ORDER},
        title="San Diego Region: Enrollment Rates by Age",
        labels={"Age": "", "Rate": ""},
    )

    st.plotly_chart(fig)

    # Show Dataframe of Enrollment Rates by Age
    enrollment_table = (
        (
            enrollment[
                (enrollment["Year"] == year)
                & (enrollment["Age"] >= 4)
                & (enrollment["Age"] <= 50)
            ]
            .drop(columns=["Year", "Count"])
            .sort_values(by=["Age"])
            .reset_index(drop=True)
        )
        .pivot(index="Age", columns="Enrollment Category", values="Rate")
        .sort_index(
            axis=1,
            key=lambda idx: idx.map(ENROLLMENT_CATEGORY_ORDER.index),
        )
    )

    st.dataframe(enrollment_table)

with tab2:

    sub_tab1, sub_tab2 = st.tabs(["By Age", "By Category"])

    with sub_tab1:

        # Create year slider to filter dataset
        year = st.slider(
            label="**Forecast Year:**",
            min_value=enrollment["Year"].min(),
            max_value=enrollment["Year"].max(),
            key="year enrollment count by age and category",
        )

        # Show total Enrollment Counts by Age visualization
        fig = px.line(
            enrollment[enrollment["Year"] == year],
            x="Age",
            y="Count",
            range_x=[enrollment["Age"].min(), 50],
            range_y=[0, enrollment["Count"].max()],
            color="Enrollment Category",
            category_orders={"Enrollment Category": ENROLLMENT_CATEGORY_ORDER},
            title="San Diego Region: Enrollment Counts by Age",
            labels={"Age": "", "Count": ""},
        )

        st.plotly_chart(fig)

        # Show Dataframe of Enrollment Counts by Age
        enrollment_table = (
            (
                enrollment[
                    (enrollment["Year"] == year)
                    & (enrollment["Age"] >= 4)
                    & (enrollment["Age"] <= 50)
                ]
                .drop(columns=["Year", "Rate"])
                .sort_values(by=["Age"])
                .reset_index(drop=True)
            )
            .pivot(index="Age", columns="Enrollment Category", values="Count")
            .sort_index(
                axis=1,
                key=lambda idx: idx.map(ENROLLMENT_CATEGORY_ORDER.index),
            )
        )

        st.dataframe(
            enrollment_table,
            column_config={
                col: st.column_config.NumberColumn(format="localized")
                for col in enrollment_table.columns
            },
        )

    with sub_tab2:

        enrollment_grouped = (
            enrollment[(enrollment["Age"] >= 4) & (enrollment["Age"] <= 50)]
            .groupby(["Enrollment Category", "Year"], as_index=False)
            .sum()
        )

        # Show total Enrollment Counts by Category visualization
        fig2 = px.line(
            enrollment_grouped,
            x="Year",
            y="Count",
            range_y=[
                enrollment_grouped["Count"].min() - 50000,
                enrollment_grouped["Count"].max() + 50000,
            ],
            color="Enrollment Category",
            category_orders={"Enrollment Category": ENROLLMENT_CATEGORY_ORDER},
            title="San Diego Region: Enrollment Counts by Category",
            labels={"Enrollment Category": "", "Count": ""},
        )

        st.plotly_chart(fig2)

        # Show Dataframe of Enrollment Counts by Enrollment Category
        enrollment_table = (
            (enrollment_grouped.sort_values(by=["Year"]).reset_index(drop=True))
            .pivot(index="Year", columns="Enrollment Category", values="Count")
            .sort_index(
                axis=1,
                key=lambda idx: idx.map(ENROLLMENT_CATEGORY_ORDER.index),
            )
        )

        st.dataframe(
            enrollment_table,
            column_config={
                col: st.column_config.NumberColumn(format="localized")
                for col in enrollment_table.columns
            },
        )
