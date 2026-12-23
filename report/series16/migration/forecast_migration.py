"""Forecast migration controls for San Diego County."""

import numpy as np
import pandas as pd
import sqlalchemy as sql

import python.utils as utils

import report.series16.housing.forecast_housing as forecast_housing


def get_baseline_forecast(run_id: int) -> pd.DataFrame:
    """Retrieve the baseline forecast from a given CCM run"""
    with utils.CCM_ENGINE.connect() as connection:
        with open("report/series16/migration/get_baseline_forecast.sql") as file:
            baseline_forecast = pd.read_sql_query(
                sql=sql.text(file.read()),
                con=connection,
                params={
                    "run_id": run_id,
                    "launch_year": utils.LAUNCH_YEAR,
                    "horizon_year": utils.HORIZON_YEAR,
                },
            )

    # Raise error if there is no data found
    if baseline_forecast.empty or baseline_forecast.isna().any().any():
        raise ValueError(
            f"No baseline forecast data found for run_id={run_id}, "
            f"year={utils.LAUNCH_YEAR}."
        )

    # Duplicate final year as horizon year for consistency with expected input
    # As there is no data for the horizon year
    # Because components are not calculated for the subsequent increment
    # Get the final year of the baseline forecast
    final_year = baseline_forecast["year"].max()
    horizon_year = utils.HORIZON_YEAR
    if final_year < horizon_year:
        baseline_forecast = pd.concat(
            [
                baseline_forecast,
                baseline_forecast[baseline_forecast["year"] == final_year].assign(
                    year=horizon_year
                ),
            ]
        )

    return baseline_forecast


def get_historical_data() -> pd.DataFrame:
    """Retrieve historical migration data"""
    # Get the historical dataset of net foreign, domestic, and total migration
    # This dataset is assume to contain data up to and including the launch year (1991-2025)
    with utils.ESTIMATES_ENGINE.connect() as connection:
        with open("report/series16/migration/get_historical_data.sql") as file:
            historical_data = pd.read_sql_query(
                sql=sql.text(file.read()),
                con=connection,
            )

    # Make sure the dataset has one row for each year from 1991 to the lauch year
    expected_years = set(range(1991, utils.LAUNCH_YEAR + 1))
    actual_years = set(historical_data["year"])
    if expected_years != actual_years:
        print(expected_years, actual_years)
        raise ValueError("Historical data is missing years or has extra years.")

    return historical_data[["year", "net_migration", "net_foreign", "net_domestic"]]


def get_census_data() -> dict[str, pd.DataFrame]:
    """Retrieve Census Bureau national net international migration data"""
    # Get Vintage 2026 Estimates from the United States Census Bureau
    popest = (
        pd.read_csv(
            "report/series16/migration/NST-EST2026-ALLDATA.csv",
            usecols=[
                "NAME",
                "INTERNATIONALMIG2020",
                "INTERNATIONALMIG2021",
                "INTERNATIONALMIG2022",
                "INTERNATIONALMIG2023",
                "INTERNATIONALMIG2024",
                "INTERNATIONALMIG2025",
                "INTERNATIONALMIG2026",
            ],
        )
        .rename(
            columns={
                "INTERNATIONALMIG2020": 2020,
                "INTERNATIONALMIG2021": 2021,
                "INTERNATIONALMIG2022": 2022,
                "INTERNATIONALMIG2023": 2023,
                "INTERNATIONALMIG2024": 2024,
                "INTERNATIONALMIG2025": 2025,
                "INTERNATIONALMIG2026": 2026,
            }
        )
        .loc[lambda df: df["NAME"] == "United States"]
        .melt(
            id_vars="NAME",
            value_vars=[
                2020,
                2021,
                2022,
                2023,
                2024,
                2025,
                2026,
            ],
            var_name="year",
            value_name="net_foreign",
        )
        .drop(columns="NAME")
    )

    # Use Pandas to read an Excel workbook
    # and manually set column names
    popproj = pd.read_excel(
        "report/series16/migration/np2023-b.xlsx",
        sheet_name="NP2023-B",
        skiprows=8,
        nrows=78,
        header=None,
        usecols="A,E,I,M",
    )

    popproj.columns = [
        "year",
        "net_foreign_main",
        "net_foreign_low",
        "net_foreign_high",
    ]

    # Multiply each of the Migration projections by 1000
    # As they are provided in units of thousands
    popproj["net_foreign_main"] *= 1000
    popproj["net_foreign_low"] *= 1000
    popproj["net_foreign_high"] *= 1000

    return {
        "popest": popest,
        "popproj": popproj,
    }


def get_census_share_forecast() -> pd.DataFrame:
    """Generate a forecast of net foreign migration using POPPROJ

    This function first calculates the relationship between San Diego County
    net foreign migration and national net internation migration using
    estimates provided by the California Department of Finance and the United
    States Census Bureau. The resulting relationship is then applied to the
    national forecast of net international migration (POPPROJ) created by the
    United States Census Bureau to forecast San Diego County net foreign
    migration.

    Returns a DataFrame from forecast launch to horizon year with a forecast
    of net foreign migration based on the San Diego County share of national
    net international migration.
    """
    # Get the historical net foreign migration for San Diego County
    sd = get_historical_data()[["year", "net_foreign"]]

    # Get the Census Bureau estimates and projections
    census = get_census_data()

    # Estimates relationship between San Diego County net foreign migration
    # And national net international migration using the historical estimates
    # Via simple linear regression
    from sklearn.linear_model import LinearRegression

    model = LinearRegression()
    X = census["popest"].loc[census["popest"]["year"].isin(sd["year"]), "net_foreign"]
    y = sd.loc[sd["year"].isin(census["popest"]["year"]), "net_foreign"]
    model.fit(X.values.reshape(-1, 1), y)

    # Use the fitted model to predict San Diego County net foreign migration
    # Using the national forecast of net international migration
    X_main = census["popproj"]["net_foreign_main"].values.reshape(-1, 1)
    X_low = census["popproj"]["net_foreign_low"].values.reshape(-1, 1)
    X_high = census["popproj"]["net_foreign_high"].values.reshape(-1, 1)

    forecast = pd.DataFrame(
        {
            "year": census["popproj"]["year"],
            "net_foreign_main": model.predict(X_main),
            "net_foreign_low": model.predict(X_low),
            "net_foreign_high": model.predict(X_high),
        }
    )

    # Filter the forecast DataFrame to the years between the launch year and horizon year
    forecast = forecast.loc[
        (forecast["year"] > utils.LAUNCH_YEAR)
        & (forecast["year"] <= utils.HORIZON_YEAR)
    ]

    return forecast


def get_dof_forecast() -> pd.DataFrame:
    """Get the California Department of Finance forecast of net migration"""
    with utils.CCM_ENGINE.connect() as connection:
        with open("report/series16/migration/get_dof_forecast.sql") as file:
            dof_forecast = pd.read_sql_query(
                sql=sql.text(file.read()),
                con=connection,
                params={
                    "launch_year": utils.LAUNCH_YEAR,
                    "horizon_year": utils.HORIZON_YEAR,
                },
            )

    # Raise error if there is no data found
    if dof_forecast.empty or dof_forecast.isna().any().any():
        raise ValueError(
            f"No DOF forecast data found for launch_year={utils.LAUNCH_YEAR}, "
            f"horizon_year={utils.HORIZON_YEAR}."
        )

    return dof_forecast


def get_historical_forecast() -> pd.DataFrame:
    """Use historical average to create a forecast of net migration"""
    historical_data = get_historical_data()

    # Calculate average net foreign, domestic, and total net migration
    avg_net_foreign = historical_data["net_foreign"].mean()
    avg_net_domestic = historical_data["net_domestic"].mean()
    avg_net_migration = historical_data["net_migration"].mean()

    forecast = pd.DataFrame(
        {
            "year": range(utils.LAUNCH_YEAR + 1, utils.HORIZON_YEAR + 1),
            "net_foreign": avg_net_foreign,
            "net_domestic": avg_net_domestic,
            "net_migration": avg_net_migration,
        }
    )

    return forecast


def get_series15_forecast() -> pd.DataFrame:
    """Get the Series 15 forecast of net migration for San Diego County"""
    return (
        pd.read_csv(
            "report/series16/migration/Migration_BaselineV2.csv",
            usecols=["year", "net"],
            dtype=int,
        )
        .rename(columns={"net": "net_migration"})
        .loc[
            lambda df: (df["year"] > utils.LAUNCH_YEAR)
            & (df["year"] <= utils.HORIZON_YEAR)
        ]
    )


def get_vacancy_rate_forecasts(ccm_run_id: int) -> pd.DataFrame:
    """Forecast domestic migration using vacancy rates.

    This function borrows from "report/series16/housing" to estimate the
    relationship between gross vacancy rates and domestic migration in San
    Diego County assuming a log-linear  relationship between vacancy rates
    and domestic migration to estimate future domestic migration based on
    projected gross vacancy rates.

    Multiple gross vacancy rate scenarios are considered to capture the range
    of possible future domestic migration outcomes. These scenarios are also
    borrowed from "report/series16/housing" and its associated HTML report.
    """
    # Merge historical gross vacancy rates and domestic migration data
    # Note that gross vacancy rates are predicting domestic migration
    # So the gross vacancy rates are lagged by one year relative to domestic migration
    vr = forecast_housing.get_historical_data()[["year", "vr"]]
    vr["year"] = vr["year"] + 1  # Lag gross vacancy rates one year
    training_set = pd.merge(
        vr,
        get_historical_data()[["year", "net_domestic"]],
        on="year",
        how="inner",
    ).sort_values(by="year")

    # Fit a log-linear model
    from sklearn.linear_model import LinearRegression

    model = LinearRegression()
    model.fit(np.log(training_set[["vr"]]), training_set["net_domestic"])

    # Get projected gross vacancy rate scenarios
    hh_horizon = forecast_housing.get_hh_horizon(run_id=ccm_run_id)

    scenarios = {
        "moderated_trend": forecast_housing.forecast(
            phi=0.8,
            hh_horizon=hh_horizon,
            mh_scenario="baseline",
            vr_target={"renter": 0.05},
        ),
        "extended_momentum": forecast_housing.forecast(
            phi=0.98,
            hh_horizon=hh_horizon,
            mh_scenario="baseline",
            vr_target={"owner": 0.02, "renter": 0.07},
        ),
        "series15": forecast_housing.forecast(
            phi=0,
            hh_horizon=hh_horizon,
            mh_scenario="baseline",
            vr_target={"owner": 0.02, "renter": 0.05},
        ),
    }

    # Get the constant baseline gross vacancy rate forecast
    # To get launch year gross vacancy rate
    vr_launch = (
        forecast_housing.get_baseline_forecast(
            run_id=ccm_run_id, mh_scenario="baseline"
        )
        .iloc[0:1]
        .assign(year=utils.LAUNCH_YEAR)
    )

    # Append the launch year gross vacancy rate to each scenario forecast
    for scenario, df in scenarios.items():
        scenarios[scenario] = pd.concat([vr_launch, df], ignore_index=True)

    # Forecast domestic migration for each scenario
    # Lagging the gross vacancy rate one year relative to net domestic migration
    forecasts = []
    for scenario, df in scenarios.items():
        vr = df[["year", "vr"]].assign(year=lambda x: x["year"] + 1).set_index("year")
        forecasts.append(
            pd.DataFrame({"year": vr.index, scenario: model.predict(np.log(vr))})
        )

    # Combine forecasts into a single DataFrame using the year field
    combined_forecast = forecasts[0]
    for df in forecasts[1:]:
        combined_forecast = combined_forecast.merge(df, on="year", how="inner")

    combined_forecast = combined_forecast[
        combined_forecast["year"] <= utils.HORIZON_YEAR
    ]

    return combined_forecast


def output_control_file(ccm_run_id: int, forecast: pd.DataFrame, fn: str) -> None:
    """Output a net migration forecast to a migration controls file.

    Takes a forecast DataFrame of net migration and translates it to the
    migration controls file format used by the model. As the forecast
    DataFrame only contains net migration, this must be translated to ins and
    outs for the migration controls file. A production model run with ins/outs
    provides the baseline for this translation.

    Args:
        ccm_run_id (int): Run identifier of a production model run
        forecast (pd.DataFrame): DataFrame containing fields (year, net_migration)
        fn (str): Name of the CSV file written to the output folder
    """
    # Get the baseline migration ins/outs from the production model run
    ins_outs = get_baseline_forecast(run_id=ccm_run_id)

    # Check that both the forecast and baseline ins/outs contain identical sets of years
    expected_years = set(range(utils.LAUNCH_YEAR + 1, utils.HORIZON_YEAR + 1))
    forecast_years = set(forecast["year"])
    ins_outs_years = set(ins_outs["year"])
    if forecast_years != expected_years or ins_outs_years != expected_years:
        missing_years = expected_years - (forecast_years & ins_outs_years)
        extra_years = (forecast_years | ins_outs_years) - expected_years
        raise ValueError(
            f"Mismatch in years between forecast and baseline ins/outs. "
            f"Missing years: {missing_years}, Extra years: {extra_years}"
        )

    # Adjust the baseline ins/outs to match the forecasted net migration
    # If positive adjustment needed, add to ins
    # If negative adjustment needed, add to outs
    merged = forecast.merge(
        right=ins_outs,
        on="year",
        how="inner",
        validate="1:1",
        suffixes=("", "_baseline"),
    ).assign(
        adjustment=lambda x: x["net_migration"] - x["net_migration_baseline"],
        ins=lambda x: x["ins"] + x["adjustment"].clip(lower=0),
        outs=lambda x: x["outs"] - x["adjustment"].clip(upper=0),
    )

    # Write the adjusted ins/outs to an output CSV file
    merged[["year", "ins", "outs"]].to_csv(
        utils.OUTPUT_FOLDER / (fn + ".csv"), index=False
    )
