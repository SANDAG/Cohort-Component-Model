-- Get migration ins/outs from a given run
DECLARE @run_id INTEGER = :run_id
DECLARE @launch_year INTEGER = :launch_year;
DECLARE @horizon_year INTEGER = :horizon_year

SELECT
    [year],
    SUM([ins]) AS [ins],
    SUM([outs]) AS [outs],
    SUM([ins]) - SUM([outs]) AS [net_migration]
FROM [CohortComponentModel].[outputs].[components]
WHERE [run_id] = @run_id
    AND [year] BETWEEN @launch_year + 1 AND @horizon_year
GROUP BY [year]
ORDER BY [year]