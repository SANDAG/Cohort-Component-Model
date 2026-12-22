/*
Get net migration from a given run and year.
This query will be used to get a forecast from a constant rate run to 
present as an example of the baseline forecast in the Migration module.
*/
DECLARE @run_id INTEGER = :run_id;

SELECT
	[year],
	SUM([ins]) - SUM([outs]) AS [net_migration]
FROM [outputs].[components]
WHERE [run_id] = @run_id
GROUP BY [year]
ORDER BY [year]