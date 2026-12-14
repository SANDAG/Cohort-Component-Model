/*
Get the total households from a given run and year

This query will be used to get horizon year total households to be used in the
generation of Housing module forecasts.
*/
DECLARE @run_id INTEGER = :run_id;
DECLARE @year INTEGER = :year;

SELECT SUM([hh]) AS [hh]
FROM [outputs].[housing]
WHERE [run_id] = @run_id
	AND [year] = @year