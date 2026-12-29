import pandas as pd
import plotly.express as px
import sqlalchemy as sql

import python.utils as utils

import python.input_modules.birth_rates as birth_rates
import report.series16.mortality.forecast_mortality as mortality


def get_fertility_rates(year: int) -> pd.DataFrame:
    """Calculate single-year-of-age fertility rates for a given year."""
    fertility_inputs = birth_rates._get_fertility_inputs(year)
    birth_rates._validate_fertility_inputs(fertility_inputs["fertility_inputs"])

    fertility_outputs = birth_rates._create_fertility_outputs(fertility_inputs)
    birth_rates._validate_fertility_outputs(fertility_outputs)

    return fertility_outputs


def generate_fertility_forecast(
    rates: pd.DataFrame,
    increments: list[int],
    phi: float | dict[str, float] | None = None,
    output_path: str | None = None,
) -> pd.DataFrame:
    """Generate fertility forecast using the Lee-Carter model.

    Calculates single-year-of-age fertility rates for each training year, then
    fits a separate Lee-Carter model to each sex and race/ethnicity group. Each
    model uses the historical fertility, optionally damped by `phi`, to
    forecast rates for every age in each of the requested increment years.

    Args:
        rates (pd.DataFrame): DataFrame containing historical fertility rates
        increments (list[int]): List of increment years to forecast
        phi (float | dict[str, float] | None): Optional decay parameter. Can be a
            single float applied to all groups or a dictionary mapping race/ethnicity
            to phi values. Defaults to None.
        output_path (str | None): Path where the forecast CSV will be saved. If
            None, the forecast is not saved. Defaults to None.

    Returns:
        pd.DataFrame: Forecasted fertility rates
    """
    last_training_year = rates["year"].max()

    # Within each ethnicity group, fit a separate Lee-Carter model
    # and forecast increment years
    forecasts = []
    for ethnicity in rates["ethnicity"].unique():

        # Resolve a group-specific phi if a dict was provided
        if isinstance(phi, dict):
            if ethnicity not in phi:
                raise ValueError(f"Missing phi value for ethnicity: {ethnicity}")
            group_phi = phi[ethnicity]
        else:
            group_phi = phi

        group = rates.loc[rates["ethnicity"] == ethnicity]

        if group_phi == "constant":
            # Hold rates fixed at the last training year; skip model fitting
            constant_rates = group.loc[
                group["year"] == last_training_year, ["age", "rate_birth"]
            ]
            for increment in increments:
                result = constant_rates.assign(year=increment, ethnicity=ethnicity)[
                    ["year", "age", "ethnicity", "rate_birth"]
                ]
                forecasts.append(result)
            continue

        model = mortality.LeeCarterModel(phi=group_phi)

        # Create training data and fit Lee-Carter model
        model.fit(X=group[["year", "age"]], y=group["rate_birth"])

        # Create forecasts for specified increment years
        ages = group["age"].unique()
        for increment in increments:
            X_forecast = pd.DataFrame({"year": increment, "age": ages})
            result = X_forecast.assign(
                ethnicity=ethnicity,
                rate_birth=model.predict(X_forecast),
            )

            forecasts.append(result)

    df_forecast = pd.concat(forecasts, ignore_index=True).assign(sex="Female")

    if output_path is not None:
        df_forecast.to_csv(output_path, index=False)

    return df_forecast


def get_baseline_forecast(run_id: int) -> pd.DataFrame:
    """Retrieve the baseline forecast from a given CCM run."""
    with utils.CCM_ENGINE.connect() as connection:
        with open(
            "report/series16/fertility/get_baseline_fertility_forecast.sql"
        ) as file:
            baseline_forecast = pd.read_sql_query(
                sql=sql.text(file.read()),
                con=connection,
                params={"run_id": run_id, "year": utils.LAUNCH_YEAR},
            )

    # Raise error if there is no data found
    if baseline_forecast.empty:
        raise ValueError(
            f"No baseline forecast data found for run_id={run_id}, "
            f"year={utils.LAUNCH_YEAR}."
        )

    return baseline_forecast


def get_historical_fertility(years: list[int]) -> pd.DataFrame:
    """Calculate historical fertility rates (year, age, sex, ethnicity, rate_birth)."""
    historical_fertility = pd.concat(
        [get_fertility_rates(year).assign(year=year) for year in years],
        ignore_index=True,
    )
    return historical_fertility


def get_dof_fertility_forecast() -> pd.DataFrame:
    """Retrieve the Department of Finance fertility forecast."""
    dof_forecast = (
        pd.read_excel(
            "data/PB_Births_Report.xlsx",
            sheet_name="Age-Specific Fertility Rates",
            header=2,
        )[["Calendar Year", "Total Fertility Rate"]]
        .rename(columns={"Calendar Year": "year"})
        .assign(year=lambda x: pd.to_numeric(x["year"], errors="coerce"))
        .dropna(subset=["year"])
        .astype({"year": int})
        .reset_index(drop=True)
    )

    if dof_forecast.empty:
        raise ValueError("No Department of Finance 'Births Report' data found.")

    return dof_forecast


def calculate_weighted_fertility_rate(scenario_forecast: pd.DataFrame) -> pd.DataFrame:
    """Calculate weighted fertility rates for scenario forecasts."""
    with utils.CCM_ENGINE.connect() as connection:
        with open("report/series16/fertility/get_dof_pop_dist.sql") as file:
            pop_dist = pd.read_sql_query(
                sql=sql.text(file.read()),
                con=connection,
            )

    if pop_dist.empty:
        raise ValueError("No population distribution data found.")

    scenario_forecast = (
        scenario_forecast.merge(pop_dist, on=["year", "ethnicity"], how="left")
        .assign(
            weighted_fertility_rate=lambda x: x["Total Fertility Rate"] * x["pop_dist"]
        )
        .groupby("year", as_index=False)["weighted_fertility_rate"]
        .sum()
        .rename(columns={"weighted_fertility_rate": "Total Fertility Rate"})
    )

    return scenario_forecast


def calculate_total_fertility_rate(forecast: pd.DataFrame) -> pd.DataFrame:
    """Generate a total fertility rate table for females by race/ethnicity."""
    tfr = (
        forecast.loc[lambda x: (x["sex"] == "Female") & (x["age"].between(15, 44))]
        .groupby(["ethnicity", "year"])["rate_birth"]
        .sum()
        .reset_index()
        .rename(columns={"rate_birth": "Total Fertility Rate"})
    )

    return tfr


def fertility_chart(
    tfr: pd.DataFrame,
    color: str = "ethnicity",
    title: str = "San Diego Region: Total Fertility Rate",
) -> None:
    """Plot total fertility rates over time."""
    fig = (
        px.line(
            tfr,
            x="year",
            y="Total Fertility Rate",
            range_y=[
                tfr["Total Fertility Rate"].min() - 0.1,
                tfr["Total Fertility Rate"].max() + 0.1,
            ],
            color=color,
            title=title,
            labels={
                color: "",
                "year": "Year",
                "Total Fertility Rate": "Total Fertility Rate",
            },
        )
        .update_layout(
            title=dict(y=0.99, yanchor="top", yref="container"),
            legend=dict(
                orientation="h",
                yref="container",
                y=0.97,
                yanchor="top",
                xanchor="center",
                x=0.5,
            ),
        )
        .update_xaxes(
            range=[tfr["year"].min() - 0.5, tfr["year"].max() + 0.5],
            dtick=1,
            tickangle=-90,
        )
    )
    return fig


def fertility_table(
    tfr: pd.DataFrame, years: list[int], index: str = "ethnicity"
) -> pd.DataFrame:
    """Generate a fertility table for specified years."""
    tfr = (
        tfr.loc[lambda x: x["year"].isin(years)]
        .pivot(index=index, columns="year", values="Total Fertility Rate")
        .rename_axis(index=None, columns=None)
    ).round(4)

    return tfr
