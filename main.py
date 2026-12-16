"""Entry point for running the Regional Cohort Component Model."""

import logging

import python.annual_cycle as annual_cycle
import python.calculate_population as calculate_population
import python.enrollment as enrollment
import python.etl as etl
import python.housing as housing

import python.input_modules.birth_rates as birth_rates
import python.input_modules.death_rates as death_rates
import python.input_modules.formation_rates as formation_rates
import python.input_modules.hh_characteristics_rates as hh_characteristics_rates
import python.input_modules.launch_year as launch_year
import python.input_modules.migration_rates as migration_rates

import python.utils as utils

logger = logging.getLogger(__name__)


# Remove any existing output files from previous runs ------------------------
utils.wipe_output_files()


# Initialize launch year dataset ---------------------------------------------
logger.info("Initializing launch year population")
population = launch_year.run_launch_year()


# Begin Annual Cycle ---------------------------------------------------------
# Loop increment years from base year to horizon year
for increment in range(utils.LAUNCH_YEAR, utils.HORIZON_YEAR + 1):  # type: ignore
    logger.info("Starting Increment: " + str(increment))

    # Calculate rates (rates calculated up to the launch year) ----
    if increment == utils.LAUNCH_YEAR:
        logger.info("Calculating rates for launch year")

        rates = {
            # Crude Birth Rates
            "births": birth_rates.run_fertility_rates(year=increment),
            # Crude Death Rates
            "deaths": death_rates.run_mortality_rates(
                year=increment, population=population
            ),
            # Crude Migration Rates
            "migration": migration_rates.run_migration_rates(
                year=increment, population=population
            ),
            # Crude Group Quarters and Household Formation Rates
            "formation_gq_hh": formation_rates.run_formation_rates(
                year=increment, population=population
            ),
        }

        # Household Characteristics Rates
        # These require Household Formation Rates to be calculated
        rates["hh_characteristics"] = (
            hh_characteristics_rates.run_hh_characteristics_rates(
                year=increment,
                population=population,
                rates=rates,
            )
        )

    else:
        logger.info("Calculating rates for increment year")

        # Post-launch year, user can assert rates for components of change
        # If a rate is not asserted, it will retain the previous value
        if utils.FERTILITY_RATES is not None:
            rates["births"] = birth_rates.run_fertility_rates(year=increment)
        if utils.MIGRATION_CONTROLS is not None:
            rates["migration"] = migration_rates.run_migration_rates(
                year=increment, population=population
            )
        if utils.MORTALITY_RATES is not None:
            rates["deaths"] = death_rates.run_mortality_rates(
                year=increment, population=population
            )
        # Post-launch year, household characteristics rates
        # Specifically households by size, are adjusted to reflect changes
        # In the household population
        rates["hh_characteristics"] = (
            hh_characteristics_rates.run_hh_characteristics_rates(
                year=increment,
                population=population,
                rates=rates,
            )
        )

    # Calculate population for the increment ----
    logger.info("Calculating population, households, and household characteristics")
    population = calculate_population.calculate_population(
        population=population, rates=rates
    )

    # Write out calculated population and rates ----
    utils.write_df(
        year=increment, df=population, fp=utils.OUTPUT_FOLDER / "population.csv"
    )
    utils.write_rates(year=increment, rates=rates, fp=utils.OUTPUT_FOLDER / "rates.csv")

    # Calculate households and housing units by structure type ----
    logger.info("Calculating households and housing units by structure type")
    if increment > utils.LAUNCH_YEAR:
        housing_data = housing.run_housing(
            year=increment, population=population, prior_housing_data=housing_data
        )
    else:
        housing_data = housing.run_housing(year=increment, population=population)
    utils.write_df(
        year=increment, df=housing_data, fp=utils.OUTPUT_FOLDER / "housing.csv"
    )

    # Calculate school enrollment --------------------------------------------
    logger.info("Calculating school enrollment")
    enrollment_data = enrollment.run_enrollment(population=population)
    utils.write_df(
        year=increment, df=enrollment_data, fp=utils.OUTPUT_FOLDER / "enrollment.csv"
    )

    # Do not calculate components of change and incremented population for after the horizon year
    if increment < utils.HORIZON_YEAR:
        # Calculate Components of Change and create new population ----
        logger.info("Calculating components of change and incremented population")
        increment_data = annual_cycle.increment_population(
            year=increment, population=population, rates=rates
        )

        # Write out components of change ----
        utils.write_df(
            year=increment,
            df=increment_data["components"],
            fp=utils.OUTPUT_FOLDER / "components.csv",
        )

        # Set population for next increment and finish annual cycle ----
        population = increment_data["population"]

# Optionally load data to SQL database
if utils.LOAD_TO_DATABASE:
    etl.run_etl()

logger.info("Completed")
