/*
Get net migration from a given run and year.
This query will be used to get a forecast from a constant rate run to 
present as an example of the baseline forecast in the Migration module.
*/
DECLARE @run_id INTEGER = :run_id
DECLARE @launch_year INTEGER = :launch_year;
DECLARE @horizon_year INTEGER = :horizon_year

SELECT
    [year],
    SUM([ins]) AS [ins],
    SUM([outs]) AS [outs],
    SUM([ins]) - SUM([outs]) AS [net_migration]
FROM [outputs].[components]
WHERE [run_id] = @run_id
    AND [year] BETWEEN @launch_year + 1 AND @horizon_year
GROUP BY [year]
ORDER BY [year]