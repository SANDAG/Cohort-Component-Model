/*
Get FUTUREDEV non-Mobile Home housing units by structure type.

For each increment year get the FUTUREDEV housing units for non-Mobile Home
structure types that are asserted to be constructed by Jan 1st of the
increment. Filter out projects with phase years that are beyond the maximum
allowable, typically set to a decade past launch.

Note: This must be run in the GIS SQL instance.
*/
DECLARE @year INTEGER = :year;
DECLARE @max_year INTEGER = :max_year;

WITH [shell] AS (
	SELECT [structure_type]
	FROM (
		VALUES ('Single Family'), ('Multifamily'), ('Mobile Home')
	) AS [structure_type]([structure_type])
),
[futuredev] AS (
	SELECT
		[structure_type],
		[hs]
	FROM (
		SELECT
			SUM([sfu]) AS [Single Family],
			SUM([mfu]) AS [Multifamily],
			SUM([mhu]) AS [Mobile Home]
		FROM [Forecast].[sde].[FUTUREDEV]
		WHERE
			[siteid] > 0  -- Filter out projects that are not assigned to LCKeys
			AND [phase] = @year - 1  -- Built during the [phase] so effective Jan 1st of following year
			AND [phase] < @max_year  -- Filter out projects with [phase] past maximum allowed
	) AS [to_pivot]
	UNPIVOT (
		[hs] FOR [structure_type] IN (
			[Single Family],
			[Multifamily],
			[Mobile Home]
		)
	) AS [un_pivot]
)
SELECT
	[shell].[structure_type],
	COALESCE([hs], 0) AS [hs]
FROM [shell]
LEFT OUTER JOIN [futuredev]
	ON [shell].[structure_type] = [futuredev].[structure_type]
ORDER BY [structure_type]