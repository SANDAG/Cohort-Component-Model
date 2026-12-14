/* This query will be used to get launch year rates from a constant rate run to
use and present as the baseline forecast in the Mortality module.
*/
DECLARE @run_id INTEGER = :run_id;
DECLARE @year INTEGER = :year;

SELECT 
    [year],
    [age],
    [sex],
    [ethnicity],
    [rate_death]
FROM [outputs].[rates]
WHERE [run_id] = @run_id
 AND [year] = @year