import report_utils

import pandas as pd
import streamlit as st

import plotly.express as px

# Rates
# Sub-tabs for fertility, mortality, and migration rates
tab1, tab2, tab3, tab4 = st.tabs(["Fertility", "Mortality", "Migration", "Housing"])

# Fertility Rates
with tab1:
    # Load fertility rate data
    fertility = (
        st.session_state.rates_data[["year", "ethnicity", "sex", "age", "rate_birth"]]
        .loc[lambda x: (x["sex"] == "Female") & (x["age"] >= 15) & (x["age"] < 45)]
        .rename(columns={"year": "Year", "ethnicity": "Race/Ethnicity", "age": "Age"})
    ).sort_values(by=["Race/Ethnicity", "Age"])

    # Create year slider and filter dataset
    tab1_year = st.slider(
        label="**Forecast Year:**",
        min_value=fertility["Year"].min(),
        max_value=fertility["Year"].max(),
        key="tab1_year",
    )

    fertility = fertility.loc[fertility["Year"] == tab1_year]

    # Show fertility rates in a line chart
    fig = px.line(
        fertility,
        x="Age",
        y="rate_birth",
        range_x=[15, 45],
        range_y=[0, fertility["rate_birth"].max() + 0.02],
        color="Race/Ethnicity",
        title="San Diego Region: Fertility Rates",
        labels={"rate_birth": "", "Race/Ethnicity": ""},
        line_shape="spline",
    ).update_layout(legend=dict(orientation="h", y=1.15))

    st.plotly_chart(fig)

    # Calculate rate-based total fertiliy rate for all race/ethnicity groups
    tfr = (
        fertility.groupby("Race/Ethnicity")["rate_birth"]
        .sum()
        .reset_index()
        .rename(columns={"rate_birth": "Total Fertility Rate"})
    )

    # Calculate implied TFR for San Diego County using the components of change
    tfr_sd = (
        st.session_state.components_data.loc[
            (st.session_state.components_data["year"] == tab1_year)
            & (st.session_state.components_data["sex"] == "Female")
        ]
        .merge(
            right=st.session_state.population_data,
            on=["year", "ethnicity", "sex", "age"],
        )
        .groupby("age")[["births", "pop"]]
        .sum()
        .assign(rate_birth=lambda x: x["births"] / x["pop"])["rate_birth"]
        .sum()
    )

    # Display total fertiliy rates
    st.dataframe(
        pd.concat(
            [
                tfr,
                pd.DataFrame(
                    {
                        "Race/Ethnicity": "San Diego County",
                        "Total Fertility Rate": tfr_sd,
                    },
                    index=[0],
                ),
            ],
            ignore_index=True,
        ),
        hide_index=True,
        column_config={
            "Total Fertility Rate": st.column_config.NumberColumn(format="localized")
        },
    )

# Mortality Rates
with tab2:

    sub_tab1, sub_tab2 = st.tabs(["Mortality Rates", "Life Expectancy"])

    # Load mortality rate data
    mortality = (
        st.session_state.rates_data[["year", "ethnicity", "sex", "age", "rate_death"]]
        .rename(columns={"year": "Year", "ethnicity": "Race/Ethnicity", "age": "Age"})
        .sort_values(by=["Year", "Race/Ethnicity", "Age"])
    )

    with sub_tab1:

        df = mortality.copy()

        # Create year slider to filter dataset
        tab2_year = st.slider(
            label="**Forecast Year:**",
            min_value=df["Year"].min(),
            max_value=df["Year"].max(),
            key="tab2_year",
        )

        # Create sex selector and filter line chart
        sub_tab1_sex = st.pills(
            label="**Sex:**",
            options=["Male", "Female"],
            selection_mode="single",
            default="Male",
            key="sub_tab1_sex",
        )

        df = df.loc[(df["Year"] == tab2_year) & (df["sex"] == sub_tab1_sex)]

        # Show mortality rates in a line chart
        fig = px.line(
            df,
            x="Age",
            y="rate_death",
            range_x=[0, 99],
            range_y=[0, df["rate_death"].max() + 0.15],
            color="Race/Ethnicity",
            title="San Diego Region: Mortality Rates",
            labels={"rate_death": "", "Race/Ethnicity": ""},
            line_shape="spline",
        ).update_layout(legend=dict(orientation="h", y=1.15))

        st.plotly_chart(fig)

        # Calculate rate-based life expectancy for all race/ethnicity groups
        lfe = (
            df.groupby("Race/Ethnicity")["rate_death"]
            .apply(lambda x: report_utils.life_expectancy(q_x=x.tolist(), age=0))
            .reset_index(0)
        ).rename(columns={"rate_death": "Life Expectancy"})

        # Calculate implied life expectancy for San Diego County using the
        # components of change
        lfe_sd = report_utils.life_expectancy(
            q_x=(
                st.session_state.components_data.loc[
                    (st.session_state.components_data["year"] == tab2_year)
                    & (st.session_state.components_data["sex"] == sub_tab1_sex)
                ]
                .merge(
                    right=st.session_state.population_data,
                    on=["year", "ethnicity", "sex", "age"],
                )
                .groupby("age")[["deaths", "pop"]]
                .sum()
                .assign(rate_death=lambda x: x["deaths"] / x["pop"])["rate_death"]
                .fillna(0)  # implied mortality rates for 0 population categories
            ).tolist(),
            age=0,
        )

        # Display life expectancy
        st.dataframe(
            pd.concat(
                [
                    lfe,
                    pd.DataFrame(
                        {
                            "Race/Ethnicity": "San Diego County",
                            "Life Expectancy": lfe_sd,
                        },
                        index=[0],
                    ),
                ],
                ignore_index=True,
            ),
            hide_index=True,
            column_config={
                "Life Expectancy": st.column_config.NumberColumn(format="localized")
            },
        )

    with sub_tab2:

        df = mortality.copy()

        # Create sex selector and filter line chart
        sub_tab2_sex = st.pills(
            label="**Sex:**",
            options=["Male", "Female"],
            selection_mode="single",
            default="Male",
            key="sub_tab2_sex",
        )

        df = df.loc[df["sex"] == sub_tab2_sex]

        # Calculate rate-based life expectancy for all race/ethnicity groups
        lfe = (
            df.groupby(["Race/Ethnicity", "Year", "sex"])["rate_death"]
            .apply(lambda x: report_utils.life_expectancy(q_x=x.tolist(), age=0))
            .reset_index()
            .rename(columns={"rate_death": "Life Expectancy", "sex": "Sex"})
        )[["Race/Ethnicity", "Year", "Sex", "Life Expectancy"]]

        fig = (
            px.line(
                lfe,
                x="Year",
                y="Life Expectancy",
                range_y=[
                    lfe["Life Expectancy"].min() - 4,
                    lfe["Life Expectancy"].max() + 4,
                ],
                color="Race/Ethnicity",
                title="San Diego Region: Life Expectancy at Birth",
                labels={"Race/Ethnicity": ""},
            )
            .update_layout(
                legend=dict(orientation="h", y=1.15),
            )
            .update_xaxes(
                range=[lfe["Year"].min() - 0.5, lfe["Year"].max() + 0.5],
                dtick=1,
            )
        )
        st.plotly_chart(fig)

# Migration Rates
with tab3:
    # Load migration rate data
    migration = (
        st.session_state.rates_data[
            ["year", "ethnicity", "sex", "age", "rate_in", "rate_out"]
        ]
        .rename(columns={"year": "Year", "ethnicity": "Race/Ethnicity", "age": "Age"})
        .assign(rate_net=lambda x: x["rate_in"] - x["rate_out"])
    )

    # Create year slider to filter dataset
    tab3_year = st.slider(
        label="**Forecast Year:**",
        min_value=migration["Year"].min(),
        max_value=migration["Year"].max(),
        key="tab3_year",
    )

    # Create sex selector and filter line chart
    tab3_sex = st.pills(
        label="**Sex:**",
        options=["Male", "Female"],
        selection_mode="single",
        default="Male",
        key="tab3_sex",
    )

    migration = migration.loc[
        (migration["Year"] == tab3_year) & (migration["sex"] == tab3_sex)
    ]

    # Show net migration rates in a line chart
    fig = px.line(
        migration,
        x="Age",
        y="rate_net",
        range_x=[0, 99],
        range_y=[
            -abs(migration["rate_net"]).max() - 0.05,
            abs(migration["rate_net"]).max() + 0.05,
        ],
        color="Race/Ethnicity",
        title="San Diego Region: Net Migration Rates",
        labels={"rate_net": "", "Race/Ethnicity": ""},
        line_shape="spline",
    ).update_layout(legend=dict(orientation="h", y=1.15))

    st.plotly_chart(fig)

    # Display the Race/Ethnicity composition of migrants in a table
    migrants = (
        st.session_state.components_data.loc[
            (st.session_state.components_data["year"] == tab3_year)
            & (st.session_state.components_data["sex"] == tab3_sex)
        ]
        .groupby("ethnicity")[["ins", "outs"]]
        .sum()
        .assign(net=lambda x: x["ins"] - x["outs"])
        .reset_index()
        .rename(
            columns={
                "ethnicity": "Race/Ethnicity",
                "net": "Net Migrants",
                "ins": "In-Migrants",
                "outs": "Out-Migrants",
            }
        )
    )

    st.dataframe(
        migrants,
        hide_index=True,
        column_order=[
            "Race/Ethnicity",
            "Net Migrants",
            "In-Migrants",
            "Out-Migrants",
        ],
        column_config={
            k: st.column_config.NumberColumn(format="localized")
            for k in [
                "Net Migrants",
                "In-Migrants",
                "Out-Migrants",
            ]
        },
    )

with tab4:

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

    # Show vacancy rates visualization
    fig = px.line(
        vacancy,
        x="Year",
        y="Vacancy_Rate",
        color="Structure Type",
        title="San Diego Region: Vacancy Rates by Structure Type",
        labels={"Vacancy_Rate": "", "Structure Type": ""},
        line_shape="spline",
    ).update_layout(legend=dict(orientation="h", y=1.15))

    st.plotly_chart(fig)

    # Combine all structure types per year then calculate gross vacancy rate
    gross_vacancy = (
        vacancy.groupby("Year", as_index=False)[["Housing Units", "Households"]]
        .sum()
        .assign(
            Gross_Vacancy_Rate=lambda x: (x["Housing Units"] - x["Households"])
            / x["Housing Units"]
        )
    )

    # Create year slider to filter dataset
    year = st.slider(
        label="**Forecast Year:**",
        min_value=gross_vacancy["Year"].min(),
        max_value=gross_vacancy["Year"].max(),
        key="year",
    )

    # Show gross vacancy rate in a table
    st.dataframe(
        gross_vacancy[gross_vacancy["Year"] == year],
        hide_index=True,
        column_order=[
            "Housing Units",
            "Households",
            "Gross_Vacancy_Rate",
        ],
        column_config={
            "Housing Units": st.column_config.NumberColumn(format="localized"),
            "Households": st.column_config.NumberColumn(format="localized"),
            "Gross_Vacancy_Rate": st.column_config.NumberColumn(
                "Gross Vacancy Rate", format="percent"
            ),
        },
    )
