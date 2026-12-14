/*
Use the ACS 1-year estimates for San Diego Count to calculate vacant and
occupied housing units segmented by tenure. This methodology mirrors the
approach used by California's Department of Housing and Community Development
in the 7th Cycle Regional Housing Needs Allocation (RHNA) process, with some
minor differences such as the use of 1-year ACS estimates as opposed to 5-year.

This data allows the housing module forecast to translate owner-/renter-
vacancy rate targets into a single gross vacancy rate target for the county.
*/
DECLARE @year INTEGER = :year;

WITH [Vacant Units] AS (
	SELECT
		SUM(CASE WHEN [label] = 'Estimate!!Total:' THEN [value] ELSE 0 END) AS [Total Vacant],
		SUM(CASE WHEN [label] = 'Estimate!!Total:!!For rent' THEN [value] ELSE 0 END) AS [Renter Vacant],
		SUM(CASE WHEN [label] = 'Estimate!!Total:!!Rented, not occupied' THEN [value] ELSE 0 END) AS [Renter Other Vacant],
		SUM(CASE WHEN [label] = 'Estimate!!Total:!!For sale only' THEN [value] ELSE 0 END) AS [Owner Vacant],
		SUM(CASE WHEN [label] = 'Estimate!!Total:!!Sold, not occupied' THEN [value] ELSE 0 END) AS [Owner Other Vacant],
		SUM(CASE WHEN [label] IN ('Estimate!!Total:!!For seasonal, recreational, or occasional use', 'Estimate!!Total:!!For migrant workers', 'Estimate!!Total:!!Other vacant') THEN [value] ELSE 0 END) AS [Other Vacant]
	FROM [acs].[detailed].[tables]
	INNER JOIN [acs].[detailed].[variables]
		ON [tables].[table_id] = [variables].[table_id]
	INNER JOIN [acs].[detailed].[values]
		ON [variables].[table_id] = [values].[table_id]
		AND [variables].[variable] = [values].[variable]
	INNER JOIN [acs].[detailed].[geography]
		ON [values].[geography_id] = [geography].[geography_id]
	WHERE
		[tables].[year] = @year
		AND [product] = '1y'
		AND [tables].[name] = 'B25004'
		AND [geography].[name] = 'San Diego County, California'
),
[Occupied Units] AS (
	SELECT
		SUM(CASE WHEN [label] = 'Estimate!!Total:' THEN [value] ELSE 0 END) AS [Total Occupied],
		SUM(CASE WHEN [label] = 'Estimate!!Total:!!Owner occupied' THEN [value] ELSE 0 END) AS [Owner Occupied],
		SUM(CASE WHEN [label] = 'Estimate!!Total:!!Renter occupied' THEN [value] ELSE 0 END) AS [Renter Occupied]
	FROM [acs].[detailed].[tables]
	INNER JOIN [acs].[detailed].[variables]
		ON [tables].[table_id] = [variables].[table_id]
	INNER JOIN [acs].[detailed].[values]
		ON [variables].[table_id] = [values].[table_id]
		AND [variables].[variable] = [values].[variable]
	INNER JOIN [acs].[detailed].[geography]
		ON [values].[geography_id] = [geography].[geography_id]
	WHERE
		[tables].[year] = @year
		AND [product] = '1y'
		AND [tables].[name] = 'B25003'
		AND [geography].[name] = 'San Diego County, California'
)
SELECT *
FROM [Vacant Units]
CROSS JOIN [Occupied Units]