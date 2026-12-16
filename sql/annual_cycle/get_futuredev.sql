/*
Get FUTUREDEV Group Quarters.

For each increment year get the FUTUREDEV Group Quarters that are asserted to
be constructed by Jan 1st of the increment. Filter out projects with phase
years that are beyond the maximum allowable, typically set to a decade past
launch.

Note: This must be run in the GIS SQL instance.
*/
DECLARE @year INTEGER = :year;
DECLARE @max_year INTEGER = :max_year;

SELECT
    COALESCE (SUM([milGq]), 0) AS [gq_mil],
    COALESCE (SUM([civGqPrison]), 0) AS [gq_prison],
    COALESCE (SUM([civGqCol]), 0) AS [gq_college]
FROM
    [Forecast].[sde].[FUTUREDEV]
WHERE
    [siteid] > 0 -- Filter out projects that are not assigned to LCKeys
    AND [phase] = @year - 1 -- Built during the [phase] so effective Jan 1st of following year
    AND [phase] < @max_year;