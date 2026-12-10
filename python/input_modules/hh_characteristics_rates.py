"""Get household characteristics rates by age, sex, and race/ethnicity."""

# TODO: (5-feature) Potentially implement smoothing function within race and sex categories.
# TODO: Implement functionality for non-launch years if needed.

import logging

import numpy as np
import pandas as pd
import sqlalchemy as sql

import python.tests as tests
import python.utils as utils

generator = np.random.default_rng(utils.RANDOM_SEED)
logger = logging.getLogger(__name__)


def run_hh_characteristics_rates(
    year: int, population: pd.DataFrame, rates: dict[str, pd.DataFrame]
) -> pd.DataFrame:
    """Orchestrator function to calculate household characteristics rates.

    This modules generates household characteristics rates broken down by
    single year of age, sex, and race/ethnicity using ACS PUMS data and
    SANDAG's Estimates Program. Rates are calculated within age groups and
    then applied uniformly to all single years of age within age groups.

    For each characteristics, if there exists a SANDAG estimates, the total
    number of households within that characteristics category is scaled to
    match the values from SANDAG's Estimates Program for the launch year.

    The final rates, when applied to the launch year households, should yield
    household characteristics counts identical to SANDAG's Estimates Program
    for the launch year.

    Functionality is split apart for code encapsulation:
        _get_hh_characteristics_rates_inputs - Get household characteristics
            rates by age group, sex, and ethnicity from the ACS 5-year PUMS
            and the total household characteristics controls from SANDAG's
            Estimates Program
        _validate_hh_characteristics_rates_inputs - Validate inputs from the
            above function
        _create_hh_characteristics_rates_outputs - Distribute household
            characteristics rates to single years of age within each
            age group and control such that the resulting rates, when applied
            to the launch year households, yield total household values
            identical to both SANDAG's Estimates Program and row-wise
            households identical to those generated in the Formation Rates
            module
        _validate_hh_characteristics_rates_outputs - Validate the output from
            the above function
    """
    if year == utils.LAUNCH_YEAR:
        logger.info("Calculating household characteristics rates for launch year")

        hh_characteristics_rates_inputs = _get_hh_characteristics_rates_inputs(year)
        _validate_hh_characteristics_rates_inputs(hh_characteristics_rates_inputs)

        hh_characteristics_rates_outputs = _create_hh_characteristics_rates_outputs(
            hh_characteristics_rates_inputs, population, rates
        )
        _validate_hh_characteristics_rates_outputs(hh_characteristics_rates_outputs)

        return hh_characteristics_rates_outputs
    else:
        # Post-launch year, households by size rates are adjusted
        # Such that the household population lies within implied min/max
        return _adjust_hh_size_rates(population=population, rates=rates)


def _get_hh_characteristics_rates_inputs(year: int) -> dict[str, pd.DataFrame]:
    """Load input datasets for household characteristics rates."""
    with utils.ESTIMATES_ENGINE.connect() as connection:
        with open(
            utils.SQL_FOLDER
            / "hh_characteristics_rates"
            / "get_hh_characteristics_rates.sql",
            "r",
        ) as file:
            hh_characteristics_rates = utils.read_sql_query_fallback(
                sql=sql.text(file.read()),
                con=connection,
                params={
                    "run_id": utils.ESTIMATES_RUN_ID,
                    "year": year,
                },  # type: ignore
            )

        with open(
            utils.SQL_FOLDER
            / "hh_characteristics_rates"
            / "get_total_hh_characteristics.sql",
            "r",
        ) as file:
            total_hh_characteristics = pd.read_sql_query(
                sql=sql.text(file.read()),
                con=connection,
                params={
                    "run_id": utils.ESTIMATES_RUN_ID,
                    "year": year,
                },  # type: ignore
            )

    return {
        "hh_characteristics_rates": hh_characteristics_rates,
        "total_hh_characteristics": total_hh_characteristics,
    }


def _validate_hh_characteristics_rates_inputs(
    hh_characteristics_rates_inputs: dict[str, pd.DataFrame],
) -> None:
    """Validate the input datasets for household characteristics rates."""
    # Validate the household characteristics rates
    tests.validate_data(
        table_name="Input Household Characteristics Rates",
        data=hh_characteristics_rates_inputs["hh_characteristics_rates"],
        row_count={"key_columns": {"age_group", "sex", "ethnicity"}},
        negative={},
        null={},
    )

    # Validate the total HH count
    tests.validate_data(
        table_name="Total Household Characteristics Counts",
        data=hh_characteristics_rates_inputs["total_hh_characteristics"],
        negative={},
        null={},
    )


def _create_hh_characteristics_rates_outputs(
    hh_characteristics_rates_inputs: dict[str, pd.DataFrame],
    population: pd.DataFrame,
    rates: dict[str, pd.DataFrame],
) -> pd.DataFrame:
    """Create outputs for household characteristics rates."""
    hh_characteristics_rates = hh_characteristics_rates_inputs[
        "hh_characteristics_rates"
    ]
    total_hh_characteristics = hh_characteristics_rates_inputs[
        "total_hh_characteristics"
    ]

    # Create a single year of age mapping from age groups
    sya_map = pd.DataFrame(
        (
            {"age": age, "age_group": age_group}
            for age_group, bounds in utils.AGE_MAPPING.items()
            for age in range(bounds["min"], bounds["max"] + 1)
        )
    )

    # Take the population and formation rate DataFrames
    # And calculate households within single year of age, sex, and race/ethnicity
    households = (
        population[["age", "sex", "ethnicity", "hhp"]].merge(
            rates["formation_gq_hh"], on=["age", "sex", "ethnicity"]
        )
        # The Household Formation rates for launch year guarantee integer household counts
        # But we still need to round due to floating point issues before setting to integer
        .assign(hh=lambda x: (x["hhp"] * x["rate_hh"]).round().astype(int))
    )

    # Distribute Household Characteristics rates to single year of age
    # And assign to the households DataFrame by age, sex, and race/ethnicity
    # Scale rates to match total household characteristics from SANDAG's Estimates Program
    # And adjust the rates ensuring they are integers and consistent with household counts
    hh_rates = (
        # Merge the household DataFrame with the household formation rates
        # Expanded to single year of age uniformly within each age group
        households.merge(
            hh_characteristics_rates.merge(sya_map, on="age_group"),
            on=["age", "sex", "ethnicity"],
        ).assign(
            # First calculate implied totals using the rates
            hh_size1=lambda x: x["hh"] * x["rate_hh_size1"],
            hh_size2=lambda x: x["hh"] * x["rate_hh_size2"],
            hh_size3=lambda x: x["hh"] * x["rate_hh_size3"],
            hh_size4=lambda x: x["hh"] * x["rate_hh_size4"],
            hh_size5=lambda x: x["hh"] * x["rate_hh_size5"],
            hh_size6=lambda x: x["hh"] * x["rate_hh_size6"],
            hh_size7=lambda x: x["hh"] * x["rate_hh_size7"],
            hh_workers0=lambda x: x["hh"] * x["rate_hh_workers0"],
            hh_workers1=lambda x: x["hh"] * x["rate_hh_workers1"],
            hh_workers2=lambda x: x["hh"] * x["rate_hh_workers2"],
            hh_workers3=lambda x: x["hh"] * x["rate_hh_workers3"],
            hh_head_lf=lambda x: x["hh"] * x["rate_hh_head_lf"],
            hh_children=lambda x: x["hh"] * x["rate_hh_children"],
            hh_seniors=lambda x: x["hh"] * x["rate_hh_seniors"],
        )
    )

    # Then adjust the implied counts to match the total counts
    # Ensuring individual counts are integerized
    for col in [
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
    ]:
        # For fields without SANDAG Estimates controls round summation to integer
        # And control to that value
        if col in ["hh_head_lf", "hh_children", "hh_seniors"]:
            hh_rates[col] = utils.integerize_1d(
                data=hh_rates[col],
                control=round(hh_rates[col].sum()),
                methodology="weighted_random",
                generator=generator,
            ).astype(int)
        # For fields with SANDAG Estimates controls
        # Control to the SANDAG Estimates total
        else:
            hh_rates[col] = utils.integerize_1d(
                data=hh_rates[col],
                control=total_hh_characteristics[col].sum(),  # type: ignore
                methodology="weighted_random",
                generator=generator,
            ).astype(int)

    # Then adjust the implied counts row-wise to ensure consistency with
    # The total household count within single year of age, sex, and race/ethnicity
    hh_rates[
        [
            "hh_size1",
            "hh_size2",
            "hh_size3",
            "hh_size4",
            "hh_size5",
            "hh_size6",
            "hh_size7",
        ]
    ] = utils.reallocate_group_integers(
        df=hh_rates,
        cols=[
            "hh_size1",
            "hh_size2",
            "hh_size3",
            "hh_size4",
            "hh_size5",
            "hh_size6",
            "hh_size7",
        ],
        total="hh",
    )

    hh_rates[["hh_workers0", "hh_workers1", "hh_workers2", "hh_workers3"]] = (
        utils.reallocate_group_integers(
            df=hh_rates,
            cols=["hh_workers0", "hh_workers1", "hh_workers2", "hh_workers3"],
            total="hh",
        )
    )

    hh_rates["hh_head_lf"] = utils.reallocate_integers(
        df=hh_rates, subset="hh_head_lf", total="hh"
    )

    hh_rates["hh_children"] = utils.reallocate_integers(
        df=hh_rates, subset="hh_children", total="hh"
    )

    hh_rates["hh_seniors"] = utils.reallocate_integers(
        df=hh_rates, subset="hh_seniors", total="hh"
    )

    # Finally, re-calculate the rates avoiding divide by zero errors
    hh_rates = hh_rates.assign(
        rate_hh_size1=lambda x: x["hh_size1"] / x["hh"].replace({0: 1}),
        rate_hh_size2=lambda x: x["hh_size2"] / x["hh"].replace({0: 1}),
        rate_hh_size3=lambda x: x["hh_size3"] / x["hh"].replace({0: 1}),
        rate_hh_size4=lambda x: x["hh_size4"] / x["hh"].replace({0: 1}),
        rate_hh_size5=lambda x: x["hh_size5"] / x["hh"].replace({0: 1}),
        rate_hh_size6=lambda x: x["hh_size6"] / x["hh"].replace({0: 1}),
        rate_hh_size7=lambda x: x["hh_size7"] / x["hh"].replace({0: 1}),
        rate_hh_workers0=lambda x: x["hh_workers0"] / x["hh"].replace({0: 1}),
        rate_hh_workers1=lambda x: x["hh_workers1"] / x["hh"].replace({0: 1}),
        rate_hh_workers2=lambda x: x["hh_workers2"] / x["hh"].replace({0: 1}),
        rate_hh_workers3=lambda x: x["hh_workers3"] / x["hh"].replace({0: 1}),
        rate_hh_head_lf=lambda x: x["hh_head_lf"] / x["hh"].replace({0: 1}),
        rate_hh_children=lambda x: x["hh_children"] / x["hh"].replace({0: 1}),
        rate_hh_seniors=lambda x: x["hh_seniors"] / x["hh"].replace({0: 1}),
    )

    # Return the final household characteristics rates DataFrame
    return hh_rates[
        [
            "age",
            "sex",
            "ethnicity",
            "rate_hh_size1",
            "rate_hh_size2",
            "rate_hh_size3",
            "rate_hh_size4",
            "rate_hh_size5",
            "rate_hh_size6",
            "rate_hh_size7",
            "rate_hh_workers0",
            "rate_hh_workers1",
            "rate_hh_workers2",
            "rate_hh_workers3",
            "rate_hh_head_lf",
            "rate_hh_children",
            "rate_hh_seniors",
        ]
    ]


def _validate_hh_characteristics_rates_outputs(
    hh_characteristics_rates_outputs: pd.DataFrame,
) -> None:
    """Validate the output household characteristics rates dataset."""
    # Validate the output household characteristics rates
    tests.validate_data(
        table_name="Output Household Characteristics Rates",
        data=hh_characteristics_rates_outputs,
        row_count={"key_columns": {"age", "sex", "ethnicity"}},
        negative={},
        null={},
    )


def _adjust_hh_size_rates(
    population: pd.DataFrame, rates: dict[str, pd.DataFrame]
) -> pd.DataFrame:
    """Adjust household size rates to match actual household population.

    Adjusts the household size rates to ensure that the implied household
    population matches the actual household population. This is done by
    iteratively adjusting the rates using exponential tilting based on
    the difference between the actual and implied household populations.

    The implied household population is calculated based on the household size
    rates for each household size, weighted by the household size where the
    7+ category is assumed to have an average household size of 7.5. See
    GitHub for more details:
        https://github.com/SANDAG/Estimates-Program/issues/112
    """
    # Get the household size rates from the input rates dictionary
    hh_size_rates = rates["hh_characteristics"][
        [
            "age",
            "sex",
            "ethnicity",
            "rate_hh_size1",
            "rate_hh_size2",
            "rate_hh_size3",
            "rate_hh_size4",
            "rate_hh_size5",
            "rate_hh_size6",
            "rate_hh_size7",
        ]
    ].sort_values(by=["age", "sex", "ethnicity"])

    # Apply household characteristics rates to the increment population
    # And calculate implied min/max household population
    hh_size = (
        population.merge(rates["formation_gq_hh"], on=["age", "sex", "ethnicity"])
        .merge(hh_size_rates, on=["age", "sex", "ethnicity"])
        .assign(
            gq_other=lambda x: x["rate_gq_other"]
            * (x["pop"] - x["gq_college"] - x["gq_mil"] - x["gq_prison"]),
            hhp=lambda x: x["pop"]
            - x["gq_college"]
            - x["gq_mil"]
            - x["gq_prison"]
            - x["gq_other"],
            hh=lambda x: x["hhp"] * x["rate_hh"],
            hh_size1=lambda x: x["hh"] * x["rate_hh_size1"],
            hh_size2=lambda x: x["hh"] * x["rate_hh_size2"],
            hh_size3=lambda x: x["hh"] * x["rate_hh_size3"],
            hh_size4=lambda x: x["hh"] * x["rate_hh_size4"],
            hh_size5=lambda x: x["hh"] * x["rate_hh_size5"],
            hh_size6=lambda x: x["hh"] * x["rate_hh_size6"],
            hh_size7=lambda x: x["hh"] * x["rate_hh_size7"],
            implied_hhp=lambda x: x["hh_size1"]
            + x["hh_size2"] * 2
            + x["hh_size3"] * 3
            + x["hh_size4"] * 4
            + x["hh_size5"] * 5
            + x["hh_size6"] * 6
            + x["hh_size7"] * 7.5,
        )
        .sort_values(by=["age", "sex", "ethnicity"])
    )

    # Compute difference between actual and implied household populations
    diff_hhp = hh_size["hhp"].sum() - hh_size["implied_hhp"].sum()

    # If minimal difference do not adjust
    if np.isclose(diff_hhp, 0):
        return rates["hh_characteristics"]
    # Otherwise, we match actual and implied by adjusting rates
    else:
        logger.info("Adjusting household size rates.")
        size_cols = [f"rate_hh_size{i}" for i in range(1, 8)]
        sizes = np.array([1, 2, 3, 4, 5, 6, 7.5], dtype=float)
        base = hh_size[size_cols].to_numpy(dtype=float)
        households = hh_size["hh"].to_numpy(dtype=float)
        target_hhp = float(hh_size["hhp"].sum())

        def _tilt_rates(theta: float) -> tuple[float, np.ndarray]:
            """Exponentially tilt household size rates by theta."""
            # Positive theta shifts rates toward larger household sizes
            # Negative theta shifts rates toward smaller household sizes
            weights = base * np.exp(theta * (sizes - 1))

            # Renormalize rates to sum to 1 for each row
            row_sums = weights.sum(axis=1, keepdims=True)
            row_sums[row_sums == 0] = 1  # Prevent division by zero
            adjusted = weights / row_sums

            # Calculate implied household population based on adjusted rates
            implied_hhp = float((households[:, None] * adjusted * sizes).sum())
            return implied_hhp, adjusted

        # Set up search interval for theta to adjust household size rates
        low, high = -100, 100  # Search interval for theta
        low_hhp, _ = _tilt_rates(low)
        high_hhp, _ = _tilt_rates(high)

        if not low_hhp <= target_hhp <= high_hhp:
            raise ValueError("Adjust theta search interval")

        while not np.isclose(diff_hhp, 0):
            theta = (low + high) / 2
            implied_hhp, adjusted = _tilt_rates(theta)
            diff_hhp = implied_hhp - target_hhp

            if diff_hhp > 0:
                high = theta
            else:
                low = theta

        # Return the adjusted household size rates after validating
        hh_size_rates[size_cols] = adjusted

        rates["hh_characteristics"] = (
            rates["hh_characteristics"]
            .merge(
                right=hh_size_rates,
                on=["age", "sex", "ethnicity"],
                how="left",
                suffixes=("_old", ""),
            )
            .drop(
                columns=[
                    "rate_hh_size1_old",
                    "rate_hh_size2_old",
                    "rate_hh_size3_old",
                    "rate_hh_size4_old",
                    "rate_hh_size5_old",
                    "rate_hh_size6_old",
                    "rate_hh_size7_old",
                ]
            )
        )

        tests.validate_data(
            table_name="Output Household Characteristics Rates",
            data=rates["hh_characteristics"],
            row_count={"key_columns": {"age", "sex", "ethnicity"}},
            negative={},
            null={},
        )

        return rates["hh_characteristics"]
