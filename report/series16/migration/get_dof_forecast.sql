-- Get the California Department of Finance projection of net migration.
-- Years are limited to launch through horizon.
DECLARE @launch_year INTEGER = :launch_year;
DECLARE @horizon_year INTEGER = :horizon_year;

SELECT
    [start_year] AS [year],
    [net_migrants] AS [net_migration]
FROM [socioec_data].[ca_dof].[projections_pcc]
WHERE [projections_id] = 16  -- Vintage 2026 (2026.03.13)
    AND [fips] = '06073'
    AND [start_year] > @launch_year AND [start_year] < @horizon_year
ORDER BY [year]