/*
Get the following metrics from a given run and year
	- Multifamily structure type proportion of Non-Mobile Home Households
	- Single Family structure type proportion of Non-Mobile Home households
	- Gross vacancy rate for Multifamily structure type
	- Gross vacancy rate for Single Family structure type
	- Gross vacancy rate for all structure types

This query will be used to get launch year metrics from a constant rate run to
use and present as the baseline forecast in the Housing module.
*/
DECLARE @run_id INTEGER = :run_id;
DECLARE @year INTEGER = :year;

SELECT
	1.0 * SUM(CASE WHEN [structure_type] = 'Multifamily' THEN [hh] ELSE 0 END) / SUM(CASE WHEN [structure_type] != 'Mobile Home' THEN [hh] ELSE 0 END) AS [hh_mf_pct],
	1.0 * SUM(CASE WHEN [structure_type] = 'Single Family' THEN [hh] ELSE 0 END) / SUM(CASE WHEN [structure_type] != 'Mobile Home' THEN [hh] ELSE 0 END) AS [hh_sf_pct],
	1.0 * SUM(CASE WHEN [structure_type] = 'Multifamily' THEN [hs] - [hh] ELSE 0 END) / SUM(CASE WHEN [structure_type] = 'Multifamily' THEN [hs] ELSE 0 END) AS [vr_mf],
	1.0 * SUM(CASE WHEN [structure_type] = 'Single Family' THEN [hs] - [hh] ELSE 0 END) / SUM(CASE WHEN [structure_type] = 'Single Family' THEN [hs] ELSE 0 END) AS [vr_sf],
	1.0 * SUM([hs] - [hh]) / SUM([hs]) AS [vr]
FROM [outputs].[housing]
WHERE [run_id] = @run_id
	AND [year] = @year