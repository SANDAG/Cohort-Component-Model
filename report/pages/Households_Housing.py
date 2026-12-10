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
        st.session_state.population_data.groupby("year")[
            [
                "pop",
                "gq_mil",
                "gq_prison",
                "gq_college",
                "gq_other",
                "hh",
                "hh_size1",
                "hh_size2",
                "hh_size3",
                "hh_size4",
                "hh_size5",
                "hh_size6",
                "hh_size7",
                "hh_workers0",
                "hh_workers1",
                "hh_workers2",
                "hh_workers3",
                "hh_head_lf",
                "hh_children",
                "hh_seniors",
            ]
        ]
        .sum()
        .reset_index()
        .assign(
            pph=lambda x: (
                x["pop"]
                - x["gq_college"]
                - x["gq_prison"]
                - x["gq_mil"]
                - x["gq_other"]
            )
            / x["hh"],
            hh_head_lf=lambda x: 100 * x["hh_head_lf"] / x["hh"],
            hh_children=lambda x: 100 * x["hh_children"] / x["hh"],
            hh_seniors=lambda x: 100 * x["hh_seniors"] / x["hh"],
            hh_size1=lambda x: 100 * x["hh_size1"] / x["hh"],
            hh_size2=lambda x: 100 * x["hh_size2"] / x["hh"],
            hh_size3=lambda x: 100 * x["hh_size3"] / x["hh"],
            hh_size4=lambda x: 100 * x["hh_size4"] / x["hh"],
            hh_size5=lambda x: 100 * x["hh_size5"] / x["hh"],
            hh_size6=lambda x: 100 * x["hh_size6"] / x["hh"],
            hh_size7=lambda x: 100 * x["hh_size7"] / x["hh"],
            hh_workers0=lambda x: 100 * x["hh_workers0"] / x["hh"],
            hh_workers1=lambda x: 100 * x["hh_workers1"] / x["hh"],
            hh_workers2=lambda x: 100 * x["hh_workers2"] / x["hh"],
            hh_workers3=lambda x: 100 * x["hh_workers3"] / x["hh"],
        )
        .rename(
            columns={
                "year": "Year",
                "hh": "Total Households",
                "pph": "Persons per Household",
                "hh_head_lf": "Households with Head in Labor Force",
                "hh_children": "Households with Children",
                "hh_seniors": "Households with Seniors",
                "hh_size1": "Households with 1 Person",
                "hh_size2": "Households with 2 Persons",
                "hh_size3": "Households with 3 Persons",
                "hh_size4": "Households with 4 Persons",
                "hh_size5": "Households with 5 Persons",
                "hh_size6": "Households with 6 Persons",
                "hh_size7": "Households with 7+ Persons",
                "hh_workers0": "Households with 0 Workers",
                "hh_workers1": "Households with 1 Worker",
                "hh_workers2": "Households with 2 Workers",
                "hh_workers3": "Households with 3+ Workers",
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

    # Show total households visualization
    fig = px.line(
        households,
        x="Year",
        y="Total Households",
        title="San Diego Region: Total Households",
        labels={"Year": "", "Total Households": ""},
    )
    st.plotly_chart(fig)

    # Create year slider to filter dataset
    households_year = st.slider(
        label="**Forecast Year:**",
        min_value=households["Year"].min(),
        max_value=households["Year"].max(),
        key="year households",
    )

    # Filter and transform household characteristics
    hh_characteristics = (
        households[households["Year"] == households_year]
        .drop(columns=["Year", "pop", "gq_college", "gq_prison", "gq_mil", "gq_other"])
        .melt(var_name="Category", value_name="Value")
        .assign(Metric=lambda x: x["Category"].apply(report_utils.hh_metrics))
    )

    # Calculate percentage of households by structure type
    households_pct = (
        households_structure[households_structure["Year"] == households_year]
        .assign(
            Value=lambda x: 100 * x["Households"] / x["Households"].sum(),
            Metric="Pct of Total - Households",
        )
        .rename(columns={"Structure Type": "Category"})[["Metric", "Category", "Value"]]
    )

    # Combine household structure percentages with household characteristics
    hh_table = pd.concat([hh_characteristics, households_pct], ignore_index=True)

    st.dataframe(
        hh_table,
        hide_index=True,
        column_order=["Metric", "Category", "Value"],
        column_config={"Value": st.column_config.NumberColumn(format="localized")},
    )

with tab2:

    sub_tab1, sub_tab2 = st.tabs(["Housing Units", "Vacancy Rate"])

    with sub_tab1:

        # Combine housing units by structure type with the overall total for charting
        housing_units_with_total = pd.concat(
            [
                households_structure[["Year", "Structure Type", "Housing Units"]],
                households_structure.groupby("Year", as_index=False)["Housing Units"]
                .sum()
                .assign(**{"Structure Type": "Total Housing Units"}),
            ],
            ignore_index=True,
        )

        # Show housing units visualization, excluding Mobile Home
        fig = px.line(
            housing_units_with_total[
                housing_units_with_total["Structure Type"] != "Mobile Home"
            ],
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

        # Calculate total housing units by structure type
        housing_units_total = (
            households_structure[households_structure["Year"] == structure_year]
            .assign(Metric="Total - Housing Units")
            .rename(columns={"Structure Type": "Category", "Housing Units": "Value"})[
                ["Metric", "Category", "Value"]
            ]
        )

        # Calculate total housing units across all structure types
        housing_units_gross = (
            housing_units_with_total[
                (housing_units_with_total["Year"] == structure_year)
                & (housing_units_with_total["Structure Type"] == "Total Housing Units")
            ]
            .assign(Metric="Sum of Housing Units", Category="Total Housing Units")
            .rename(columns={"Housing Units": "Value"})[["Metric", "Category", "Value"]]
        )

        # Combine the overall total, structure-type totals, and percentages
        housing_units_table = pd.concat(
            [housing_units_gross, housing_units_total, housing_units_pct],
            ignore_index=True,
        )

        st.dataframe(
            housing_units_table,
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
