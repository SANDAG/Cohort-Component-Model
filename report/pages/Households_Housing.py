import report_utils

import pandas as pd
import streamlit as st

import plotly.express as px

# Households
# Sub-tabs for total households/housing units and structure type
tab1, tab2 = st.tabs(["Households", "Housing Units"])

with tab1:

    # Load household output and summarize by year
    households = (
        st.session_state.population_data.groupby("year")[["hh"]]
        .sum()
        .reset_index()
        .rename(
            columns={
                "year": "Year",
                "hh": "Total Households",
            }
        )
    )

    # Load household structure data
    households_structure = st.session_state.housing_data.rename(
        columns={
            "year": "Year",
            "structure_type": "Structure Type",
            "hs": "Housing Units",
            "hh": "Households",
        }
    )

    # Combine total households and total housing units into one dataset
    totals = (
        households[["Year", "Total Households"]]
        .merge(
            households_structure.groupby("Year", as_index=False)["Housing Units"].sum(),
            on="Year",
        )
        .rename(columns={"Housing Units": "Total Housing Units"})
        .assign(
            Vacancy_Rate=lambda x: (x["Total Housing Units"] - x["Total Households"])
            / x["Total Housing Units"]
        )
    )

    # Show total households and total housing units together in a line chart
    fig = px.line(
        totals,
        x="Year",
        y=["Total Households", "Total Housing Units"],
        title="San Diego Region: Total Households and Housing Units",
        labels={"Year": "", "value": ""},
    )
    fig.update_layout(legend_title_text="")
    st.plotly_chart(fig)

    # Create year slider to filter dataset
    households_year = st.slider(
        label="**Forecast Year:**",
        min_value=households_structure["Year"].min(),
        max_value=households_structure["Year"].max(),
        key="year households",
    )

    # Calculate percentage of total households by structure type
    households_pct = (
        households_structure[households_structure["Year"] == households_year]
        .assign(
            Value=lambda x: 100 * x["Households"] / x["Households"].sum(),
            Metric="Pct of Total - Households",
        )
        .rename(columns={"Structure Type": "Category"})[["Metric", "Category", "Value"]]
    )

    st.dataframe(
        households_pct,
        hide_index=True,
        column_order=["Metric", "Category", "Value"],
        column_config={"Value": st.column_config.NumberColumn(format="localized")},
    )


with tab2:

    sub_tab1, sub_tab2 = st.tabs(["Housing Units", "Vacancy Rate"])

    with sub_tab1:

        # Show housing units visualization
        fig = px.line(
            households_structure,
            x="Year",
            y="Housing Units",
            color="Structure Type",
            title="San Diego Region: Housing Units by Structure Type",
            labels={"Year": "", "Housing Units": ""},
        )
        st.plotly_chart(fig)

        # Create year slider to filter dataset
        structure_year = st.slider(
            label="**Forecast Year:**",
            min_value=households_structure["Year"].min(),
            max_value=households_structure["Year"].max(),
            key="year housing unit by structure type",
        )

        # Calculate percentage of total housing units by structure type
        housing_units_pct = (
            households_structure[households_structure["Year"] == structure_year]
            .assign(
                Value=lambda x: 100 * x["Housing Units"] / x["Housing Units"].sum(),
                Metric="Pct of Total - Housing Units",
            )
            .rename(columns={"Structure Type": "Category"})[
                ["Metric", "Category", "Value"]
            ]
        )

        st.dataframe(
            housing_units_pct,
            hide_index=True,
            column_order=["Metric", "Category", "Value"],
            column_config={"Value": st.column_config.NumberColumn(format="localized")},
        )

    with sub_tab2:

        # Load housing data
        vacancy = st.session_state.housing_data.rename(
            columns={
                "year": "Year",
                "structure_type": "Structure Type",
                "hs": "Housing Units",
                "hh": "Households",
            }
        )

        # Calculate vacancy rate
        vacancy = vacancy.assign(
            Vacancy_Rate=lambda x: (x["Housing Units"] - x["Households"])
            / x["Housing Units"]
        )

        # Combine all structure types per year then calculate gross vacancy rate
        gross_vacancy = (
            vacancy.groupby("Year", as_index=False)[["Housing Units", "Households"]]
            .sum()
            .assign(
                Vacancy_Rate=lambda x: (x["Housing Units"] - x["Households"])
                / x["Housing Units"],
                **{"Structure Type": "Gross Vacancy"},
            )
        )

        # Combine structure-type and gross vacancy rates for charting/table use
        vacancy_with_gross = pd.concat(
            [
                vacancy[["Year", "Structure Type", "Vacancy_Rate"]],
                gross_vacancy[["Year", "Structure Type", "Vacancy_Rate"]],
            ],
            ignore_index=True,
        )

        # Show vacancy rates visualization
        fig = px.line(
            vacancy_with_gross,
            x="Year",
            y="Vacancy_Rate",
            range_y=[0, vacancy_with_gross["Vacancy_Rate"].max()],
            color="Structure Type",
            title="San Diego Region: Vacancy Rates by Structure Type",
            labels={"Vacancy_Rate": "", "Structure Type": ""},
            line_shape="spline",
        ).update_layout(legend=dict(orientation="h", y=1.15))

        st.plotly_chart(fig)

        # Create year slider to filter dataset
        year = st.slider(
            label="**Forecast Year:**",
            min_value=gross_vacancy["Year"].min(),
            max_value=gross_vacancy["Year"].max(),
            key="year",
        )
        # Show vacancy rate by structure type and gross in a table
        vacancy_table = (
            vacancy_with_gross[vacancy_with_gross["Year"] == year]
            .rename(columns={"Structure Type": "Category", "Vacancy_Rate": "Value"})
            .assign(Metric="Vacancy Rate")
        )

        st.dataframe(
            vacancy_table,
            hide_index=True,
            column_order=["Metric", "Category", "Value"],
            column_config={
                "Value": st.column_config.NumberColumn(format="percent"),
            },
        )
