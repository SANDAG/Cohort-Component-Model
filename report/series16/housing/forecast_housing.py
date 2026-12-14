"""Forecast housing module controls for San Diego County."""

import pandas as pd
import sympy as sp
import sqlalchemy as sql

import python.utils as utils


def get_baseline_forecast(run_id: int, mh_scenario: str) -> pd.DataFrame:
    """Retrieve the baseline forecast from a given CCM run."""
    with utils.CCM_ENGINE.connect() as connection:
        with open("report/series16/housing/get_baseline_forecast.sql") as file:
            baseline_forecast = pd.read_sql_query(
                sql=sql.text(file.read()),
                con=connection,
                params={"run_id": run_id, "year": utils.LAUNCH_YEAR},
            )

    # Raise error if there is no data found
    if baseline_forecast.empty or baseline_forecast.isna().any().any():
        raise ValueError(
            f"No baseline forecast data found for run_id={run_id}, "
            f"year={utils.LAUNCH_YEAR}."
        )

    # Expand the baseline forecast to contain every increment year
    result = []
    increments = set(range(utils.LAUNCH_YEAR + 1, utils.HORIZON_YEAR + 1))
    for year in increments:
        result.append(baseline_forecast.assign(year=year))

    baseline_forecast = (
        pd.concat(result, ignore_index=True)
        .merge(
            get_mh_forecast(mh_scenario),
            on="year",
            how="left",
        )
        .sort_values("year")
        .reset_index(drop=True)
    )

    return baseline_forecast[
        ["year", "hh_mh", "hs_mh", "hh_mf_pct", "hh_sf_pct", "vr_mf", "vr_sf", "vr"]
    ]


def get_hh_horizon(run_id: int) -> int:
    """Retrieve the total horizon households from a given CCM run."""
    with utils.CCM_ENGINE.connect() as connection:
        with open("report/series16/housing/get_hh_horizon.sql") as file:
            hh_horizon = pd.read_sql_query(
                sql=sql.text(file.read()),
                con=connection,
                params={"run_id": run_id, "year": utils.HORIZON_YEAR},
            )
    return int(hh_horizon["hh"].values[0])


def get_historical_data() -> pd.DataFrame:
    """Retrieve historical housing data."""
    # Get the historical dataset of household structure type percentages and vacancy rates
    # This dataset is assume to contain data up to and including the launch year (2010-2025)
    with utils.ESTIMATES_ENGINE.connect() as connection:
        with open("report/series16/housing/get_historical_data.sql") as file:
            historical_data = pd.read_sql_query(
                sql=sql.text(file.read()),
                con=connection,
            )

    # Make sure the dataset has one row for each year from 2010 to the lauch year
    expected_years = set(range(2010, utils.LAUNCH_YEAR + 1))
    actual_years = set(historical_data["year"])
    if expected_years != actual_years:
        print(expected_years, actual_years)
        raise ValueError("Historical data is missing years or has extra years.")

    return historical_data[
        ["year", "hh_mh", "hs_mh", "hh_mf_pct", "hh_sf_pct", "vr_mf", "vr_sf", "vr"]
    ]


def get_mh_forecast(scenario: str) -> pd.DataFrame:
    """Get the mobile home forecast for a given scenario."""
    mh_forecast = {
        # Baseline holds LUDU 2025 Forecast values constant
        # Typically, we do not alter the total mobile home households or
        # housing units unless otherwise instructed by a land use authority
        # and implemented via scheduled development
        "baseline": pd.DataFrame(
            {
                "year": range(utils.LAUNCH_YEAR + 1, utils.HORIZON_YEAR + 1),
                "hh_mh": [39209] * (utils.HORIZON_YEAR - utils.LAUNCH_YEAR),
                "hs_mh": [42348] * (utils.HORIZON_YEAR - utils.LAUNCH_YEAR),
            }
        )
    }

    return mh_forecast[scenario]


def damped_linear_trend(ts: list, phi: float, n: int) -> list:
    """Forecast a time series using a damped linear trend.

    Args:
        ts (list): The input time series
        phi (float): The damping parameter, typically between .8 and .98
        n (int): The number of periods to forecast

    Returns:
        list: Forecasted n-periods using damped linear trend
    """
    # Calculate the annualized linear trend based on historical data
    n_ts = len(ts)
    if n_ts < 2:
        raise ValueError("Time series must have at least two data points.")
    else:
        linear_trend = (ts[-1] - ts[0]) / (n_ts - 1)

    # Apply the damped linear trend to forecast future values
    # Where damping reduces the impact of the linear trend over time
    result = ts.copy()
    for t in range(n):
        result.append(result[-1] + linear_trend * phi ** (t + 1))
    return result[n_ts:]


def trend_to_target(ts: list, target: float, n: int) -> list:
    """Forecast a time series to evenly trend towards a target value.

    Args:
        ts (list): The input time series
        target (float): The target value to trend towards
        n (int): The number of periods to forecast

    Returns:
        list: Forecasted n-periods trending evenly towards the target value
    """
    n_ts = len(ts)
    if n_ts < 1:
        raise ValueError("Time series must have at least one data point.")
    result = ts.copy()
    for t in range(n):
        result.append(result[-1] + (target - result[-1]) / (n - t))
    return result[n_ts:]


def forecast(
    phi: float, hh_horizon: int, mh_scenario: str, vr_target: dict
) -> pd.DataFrame:
    """Forecast housing module controls.

    The function forecasts the housing module controls,
        hh_mh - Total Mobile Home Households
        hs_mh - Total Mobile Home Housing Units
        hh_mf_pct - Multifamily structure type proportion of Non-Mobile Home Households
        hh_sf_pct - Single Family structure type proportion of Non-Mobile Home households
        vr_mf - Gross vacancy rate for Multifamily structure type
        vr_sf - Gross vacancy rate for Single Family structure type

    Mobile Home households and housing units are asserted and assumed to be
    known/provided by land use authorities and implemented via scheduled
    development. See get_mh_forecast() for details.

    Structure type proportions are forecasted using a damped linear trend
    built from historical data, assumed to contain values up to and including
    the launch year.

    Vacancy rates are forecasted to trend towards specified target values over
    the forecast horizon. Gross vacancy rate targets are relatively simple to
    implement, assuming the launch year ratio of the multifamily vacancy rate
    to single family vacancy rate remains constant over the forecast horizon.
    For owner- and renter-specific targets, the respective vacancy rates are
    translated into a single gross vacancy rate target using the launch year
    ratio of owner- to renter-occupied units from the ACS 1-year detailed
    tables.

    Args:
        phi (float): The damping parameter, typically between .8 and .98
        hh_horizon (int): The total number of households in the horizon year
        mh_scenario(str): The scenario for the mobile home forecast
        vr_target (dict): A dictionary of target vacancy rates. Can either be a
            single value with a key of "gross" representing the overall gross
            vacancy rate, or a dictionary with keys of "owner" and/or "renter"
            representing the respective vacancy rates for owner- and renter-
            occupied housing units.

    Returns:
        pd.DataFrame: The forecasted housing module control values
    """
    # Initialize the forecast DataFrame with the forecast years
    forecast = pd.DataFrame()
    forecast["year"] = range(utils.LAUNCH_YEAR + 1, utils.HORIZON_YEAR + 1)

    # Calculate the number of periods to forecast
    n = utils.HORIZON_YEAR - utils.LAUNCH_YEAR  # type: ignore

    # Get the historical dataset of household structure type percentages and vacancy rates
    historical_data = get_historical_data()

    # Apply a damped linear trend to each household pct field
    for field in ["hh_mf_pct", "hh_sf_pct"]:
        forecast[field] = damped_linear_trend(historical_data[field].tolist(), phi, n)

    # If the vacancy rate target is specified as "gross"
    if list(vr_target.keys()) == ["gross"]:
        vr_gross_target = vr_target["gross"]
    # If either "renter" or "owner" is specified as a target
    elif any(key in vr_target for key in ["owner", "renter"]):
        # Get the launch year vacant and occupied units data from the ACS 1-year
        with utils.ESTIMATES_ENGINE.connect() as connection:
            with open("report/series16/housing/get_acs_units.sql") as file:
                acs_units = pd.read_sql_query(
                    sql=sql.text(file.read()),
                    con=connection,
                    params={
                        "year": utils.LAUNCH_YEAR,
                    },  # type: ignore
                    dtype="int",
                )

        total_vacant = int(acs_units["Total Vacant"].to_numpy()[0])
        total_occupied = int(acs_units["Total Occupied"].to_numpy()[0])
        owner_vacant = int(acs_units["Owner Vacant"].to_numpy()[0])
        renter_vacant = int(acs_units["Renter Vacant"].to_numpy()[0])
        owner_other_vacant = int(acs_units["Owner Other Vacant"].to_numpy()[0])
        renter_other_vacant = int(acs_units["Renter Other Vacant"].to_numpy()[0])
        owner_occupied = int(acs_units["Owner Occupied"].to_numpy()[0])
        renter_occupied = int(acs_units["Renter Occupied"].to_numpy()[0])

        # If an owner vacancy rate target is specified
        if "owner" in vr_target:
            # Calculate the vacant units required to meet the target
            owner_units = (
                vr_target["owner"]
                * (owner_vacant + owner_other_vacant + owner_occupied)
                - owner_vacant
            ) / (1 - vr_target["owner"])
        else:
            owner_units = 0
        # If a renter vacancy rate target is specified
        if "renter" in vr_target:
            renter_units = (
                vr_target["renter"]
                * (renter_vacant + renter_other_vacant + renter_occupied)
                - renter_vacant
            ) / (1 - vr_target["renter"])
        else:
            renter_units = 0

        # Calculate the target gross vacancy rate
        vr_gross_target = (owner_units + renter_units + total_vacant) / (
            owner_units + renter_units + total_vacant + total_occupied
        )
    else:
        raise ValueError("Invalid vacancy rate target.")

    # Get the launch year vacancy rates by structure types
    vr_mf_launch = historical_data["vr_mf"].iloc[-1]
    vr_sf_launch = historical_data["vr_sf"].iloc[-1]

    # Get the mobile home forecast for the specified scenario
    mobile_homes = get_mh_forecast(mh_scenario)
    hh_mh_horizon = mobile_homes.loc[
        mobile_homes["year"] == utils.HORIZON_YEAR, "hh_mh"
    ].values[0]
    hs_mh_horizon = mobile_homes.loc[
        mobile_homes["year"] == utils.HORIZON_YEAR, "hs_mh"
    ].values[0]

    # Estimate the horizon year households by applying the household pct fields
    # In the final year to the estimated total households in the horizon year minus the mobile homes
    hh_mf_horizon = forecast["hh_mf_pct"].iloc[-1] * (hh_horizon - hh_mh_horizon)
    hh_sf_horizon = forecast["hh_sf_pct"].iloc[-1] * (hh_horizon - hh_mh_horizon)

    # Calculate the vacancy rates by structure type based on the gross vacancy rate target
    # Keeping the ratio between multifamily and single-family vacancy rates consistent with the launch year
    # Taking into account the mobile home units in the horizon year
    # This requires solving a system of equations to solve for the multifamily and single family units
    hs_mf_horizon, hs_sf_horizon = sp.symbols("hs_mf_horizon hs_sf_horizon")

    # The first equation is the vacancy rate constraint for the horizon year
    # hs_mf_horizon + hs_sf_horizon + hs_mh_horizon= hh_horizon / (1 - vr_gross_target)
    eq1 = sp.Eq(
        hs_mf_horizon + hs_sf_horizon + hs_mh_horizon,
        hh_horizon / (1 - vr_gross_target),
    )

    # The second equation preserves the launch year ratio between multifamily and single family vacancy rates
    # vr_mf_horizon / vr_sf_horizon = vr_mf_launch / vr_sf_launch
    eq2 = sp.Eq(
        (hh_mf_horizon / hs_mf_horizon) / (hh_sf_horizon / hs_sf_horizon),
        (1 - vr_mf_launch) / (1 - vr_sf_launch),
    )

    # Solve the system of equations
    solution = sp.solve((eq1, eq2), (hs_mf_horizon, hs_sf_horizon))
    hs_mf_horizon = solution[hs_mf_horizon]
    hs_sf_horizon = solution[hs_sf_horizon]

    # And calculate the target vacancy rates for the horizon year
    vr_mf_horizon = 1 - hh_mf_horizon / hs_mf_horizon
    vr_sf_horizon = 1 - hh_sf_horizon / hs_sf_horizon

    # Trend the vacancy rates from the launch year to the horizon year
    forecast["vr_mf"] = trend_to_target(
        ts=historical_data["vr_mf"].tolist(), target=vr_mf_horizon, n=n
    )
    forecast["vr_sf"] = trend_to_target(
        ts=historical_data["vr_sf"].tolist(), target=vr_sf_horizon, n=n
    )

    forecast["vr"] = trend_to_target(
        ts=historical_data["vr"].tolist(), target=vr_gross_target, n=n
    )

    # Return the forecasted data items with the mobile home information included
    return forecast.merge(mobile_homes, on="year")[
        ["year", "hh_mh", "hs_mh", "hh_mf_pct", "hh_sf_pct", "vr_mf", "vr_sf", "vr"]
    ]
