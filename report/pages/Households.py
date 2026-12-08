import report_utils

import streamlit as st

import plotly.express as px

# Households
# Sub-tabs for total households/housing units and structure type
tab1, tab2 = st.tabs(["Total", "By Structure Type"])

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
    year = st.slider(
        label="**Forecast Year:**",
        min_value=totals["Year"].min(),
        max_value=totals["Year"].max(),
        key="year",
    )

    # Filter and transform household characteristics for display
    hh_characteristics = (
        (households[households["Year"] == year])
        .drop(columns=["Year", "pop", "gq_college", "gq_prison", "gq_mil", "gq_other"])
        .melt(var_name="Category", value_name="Value")
        .assign(Metric=lambda x: x["Category"].apply(report_utils.hh_metrics))
    )

    st.dataframe(
        hh_characteristics,
        hide_index=True,
        column_order=["Metric", "Category", "Value"],
        column_config={"Value": st.column_config.NumberColumn(format="localized")},
    )

with tab2:

    sub_tab1, sub_tab2 = st.tabs(["Households", "Housing Units"])

    # Set up Range maxes
    y_max = max(
        households_structure["Households"].max(),
        households_structure["Housing Units"].max(),
    )

    with sub_tab1:

        # Show household visualization
        fig = px.line(
            households_structure,
            x="Year",
            y="Households",
            range_y=[0, y_max],
            color="Structure Type",
            title="San Diego Region: Households by Structure Type",
            labels={"Year": "", "Households": ""},
        )
        st.plotly_chart(fig)

        # Create year slider to filter dataset
        structure_year = st.slider(
            label="**Forecast Year:**",
            min_value=households_structure["Year"].min(),
            max_value=households_structure["Year"].max(),
            key="year household by structure type",
        )

        # Calculate percentage of total households by structure type
        households_pct = (
            households_structure[households_structure["Year"] == structure_year]
            .assign(
                Value=lambda x: 100 * x["Households"] / x["Households"].sum(),
                Metric="Pct of Total - Households",
            )
            .rename(columns={"Structure Type": "Category"})[
                ["Metric", "Category", "Value"]
            ]
        )

        st.dataframe(
            households_pct,
            hide_index=True,
            column_order=["Metric", "Category", "Value"],
            column_config={"Value": st.column_config.NumberColumn(format="localized")},
        )

    with sub_tab2:

        # Show housing units visualization
        fig = px.line(
            households_structure,
            x="Year",
            y="Housing Units",
            range_y=[0, y_max],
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
